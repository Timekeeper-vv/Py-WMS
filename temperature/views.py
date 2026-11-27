import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.shortcuts import render
from .models import TemperatureRecord, TemperatureAlert
from .utils import save_temperature, batch_has_pending_alert


def _ok(data=None, msg='ok'):
    return JsonResponse({'code': 0, 'msg': msg, 'data': data}, json_dumps_params={'ensure_ascii': False})


def _fail(msg, code=1):
    return JsonResponse({'code': code, 'msg': msg, 'data': None}, json_dumps_params={'ensure_ascii': False})


@csrf_exempt
def report(request):
    """温度上报接口（模拟器 / 真实传感器调用）
    POST body: {"source_type":"warehouse","source_id":1,"location":"A-01","batch_no":"BC001","temperature":5.2,"humidity":60}
    """
    if request.method != 'POST':
        return _fail('仅支持 POST')
    try:
        data = json.loads(request.body.decode())
    except Exception:
        return _fail('请求体不是合法 JSON')
    try:
        rec, alert = save_temperature(
            source_type=data.get('source_type', 'warehouse'),
            source_id=int(data.get('source_id', 0) or 0),
            location=data.get('location', ''),
            batch_no=data.get('batch_no', ''),
            temperature=float(data.get('temperature')),
            humidity=float(data.get('humidity', 0) or 0),
        )
    except (TypeError, ValueError) as e:
        return _fail(f'参数错误: {e}')
    return _ok({'id': rec.id, 'is_abnormal': rec.is_abnormal}, '上报成功')


def recent(request):
    """最近 N 条温度记录（大屏轮询曲线用），按时间正序返回"""
    source = request.GET.get('source', '')
    limit = int(request.GET.get('limit', 60))
    qs = TemperatureRecord.objects.all()
    if source:
        qs = qs.filter(source_type=source)
    rows = list(qs.order_by('-recorded_at')[:limit])
    data = [{
        'id': r.id, 'source_type': r.source_type, 'location': r.location,
        'batch_no': r.batch_no, 'temperature': r.temperature, 'humidity': r.humidity,
        'is_abnormal': r.is_abnormal, 'recorded_at': r.recorded_at.strftime('%H:%M:%S'),
    } for r in reversed(rows)]
    return _ok(data)


def overview(request):
    """各监控点位当前温度汇总（大屏卡片）"""
    result = []
    locations = TemperatureRecord.objects.values_list('location', flat=True).distinct()
    for loc in locations:
        latest = TemperatureRecord.objects.filter(location=loc).order_by('-recorded_at').first()
        if latest:
            result.append({
                'location': loc, 'source_type': latest.source_type,
                'temperature': latest.temperature, 'humidity': latest.humidity,
                'is_abnormal': latest.is_abnormal,
                'recorded_at': latest.recorded_at.strftime('%H:%M:%S'),
            })
    pending = TemperatureAlert.objects.filter(status=TemperatureAlert.STATUS_PENDING).count()
    total = TemperatureAlert.objects.count()
    return _ok({'locations': result, 'pending_alerts': pending, 'total_alerts': total})


def alerts(request):
    """告警列表"""
    status = request.GET.get('status', '')
    limit = int(request.GET.get('limit', 50))
    qs = TemperatureAlert.objects.select_related('record').all()
    if status:
        qs = qs.filter(status=status)
    rows = qs[:limit]
    data = [{
        'id': a.id, 'alert_type': a.get_alert_type_display(), 'status': a.get_status_display(),
        'message': a.message, 'location': a.record.location, 'temperature': a.record.temperature,
        'create_time': a.create_time.strftime('%m-%d %H:%M:%S'),
    } for a in rows]
    return _ok(data)


@csrf_exempt
def handle_alert(request, alert_id):
    """处理告警（标记已处理）"""
    if request.method != 'POST':
        return _fail('仅支持 POST')
    try:
        alert = TemperatureAlert.objects.get(id=alert_id)
    except TemperatureAlert.DoesNotExist:
        return _fail('告警不存在')
    alert.status = TemperatureAlert.STATUS_HANDLED
    alert.handled_by = request.GET.get('operator', 'admin')
    alert.handled_at = timezone.now()
    alert.save(update_fields=['status', 'handled_by', 'handled_at'])
    return _ok(msg='已处理')


def trace(request):
    """批次全程温度追溯（时间轴）"""
    batch_no = request.GET.get('batch_no', '')
    if not batch_no:
        return _ok([])
    rows = TemperatureRecord.objects.filter(batch_no=batch_no).order_by('recorded_at')
    data = [{
        'time': r.recorded_at.strftime('%m-%d %H:%M:%S'),
        'source_type': r.get_source_type_display(), 'location': r.location,
        'temperature': r.temperature, 'is_abnormal': r.is_abnormal,
    } for r in rows]
    return _ok(data)


def monitor_dashboard(request):
    """温控监控大屏页"""
    return render(request, 'temperature/monitor.html')


def outbound_check(request):
    """出库前温控校验：某批次是否存在未处理超温告警"""
    batch_no = request.GET.get('batch_no', '')
    if not batch_no:
        return _fail('请提供批次号 batch_no')
    pending = TemperatureAlert.objects.filter(
        record__batch_no=batch_no, status=TemperatureAlert.STATUS_PENDING
    ).select_related('record')
    alerts = [{
        'id': a.id, 'message': a.message,
        'location': a.record.location, 'temperature': a.record.temperature,
        'create_time': a.create_time.strftime('%m-%d %H:%M:%S'),
    } for a in pending]
    return _ok({
        'batch_no': batch_no,
        'can_outbound': not alerts,
        'pending_count': len(alerts),
        'alerts': alerts,
    })


@csrf_exempt
def simulate_outbound(request):
    """模拟出库演示：批次有未处理超温告警则拦截，否则放行"""
    if request.method != 'POST':
        return _fail('仅支持 POST')
    try:
        payload = json.loads(request.body.decode() or '{}')
    except Exception:
        payload = {}
    batch_no = payload.get('batch_no') or request.POST.get('batch_no', '')
    if not batch_no:
        return _fail('请提供批次号 batch_no')
    if batch_has_pending_alert(batch_no):
        return _ok({'allowed': False, 'message': f'出库拦截：批次 {batch_no} 存在未处理的超温告警，禁止出库'}, '已拦截')
    return _ok({'allowed': True, 'message': f'批次 {batch_no} 温控正常，准予出库'}, '已放行')
