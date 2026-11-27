"""温控业务工具：温度记录入库 + 超温判断（上报接口与模拟器共用，保证逻辑一致）"""
from .models import TemperatureRecord, TemperatureThreshold, TemperatureAlert


def get_threshold(source_type, batch_no):
    """获取某来源/批次的允许温度区间：优先匹配货品阈值，否则用来源默认值"""
    if batch_no:
        threshold = TemperatureThreshold.objects.filter(goods_code=batch_no).first()
        if threshold:
            return threshold.min_temp, threshold.max_temp
    # 冷库默认 2~8℃，冷藏车默认 -20~-15℃
    if source_type == 'truck':
        return -20, -15
    return 2, 8


def save_temperature(source_type, source_id, location, batch_no, temperature, humidity):
    """保存一条温度记录并判断是否超温，超温则生成告警。返回 (record, alert_or_None)"""
    rec = TemperatureRecord.objects.create(
        source_type=source_type,
        source_id=source_id,
        location=location,
        batch_no=batch_no,
        temperature=temperature,
        humidity=humidity,
    )
    min_t, max_t = get_threshold(source_type, batch_no)

    alert_type = None
    if temperature > max_t:
        alert_type = TemperatureAlert.ALERT_OVER_TEMP
    elif temperature < min_t:
        alert_type = TemperatureAlert.ALERT_UNDER_TEMP

    alert = None
    if alert_type:
        rec.is_abnormal = True
        rec.save(update_fields=['is_abnormal'])
        msg = f'【{location}】温度 {temperature}℃ 超出允许区间 [{min_t}, {max_t}]℃'
        alert = TemperatureAlert.objects.create(record=rec, alert_type=alert_type, message=msg)
    return rec, alert


def batch_has_pending_alert(batch_no):
    """判断某批次是否存在待处理的超温告警（出库拦截用）"""
    if not batch_no:
        return False
    return TemperatureAlert.objects.filter(
        record__batch_no=batch_no,
        status=TemperatureAlert.STATUS_PENDING,
    ).exists()
