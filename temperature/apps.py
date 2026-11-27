from django.apps import AppConfig
from django.db.models.signals import post_migrate


def init_demo_data(sender, **kwargs):
    """迁移后自动初始化冷链演示数据：4 个监控批次的温控阈值 + 对应货品"""
    if sender.name != 'temperature':
        return
    from .models import TemperatureThreshold
    demo = [
        ('BC001', '生鲜冷藏品-001', 2, 8),
        ('BC002', '生鲜冷藏品-002', 2, 8),
        ('BC003', '生鲜冷藏品-003', 2, 8),
        ('BC004', '冷冻品-004', -20, -15),
    ]
    for code, desc, lo, hi in demo:
        TemperatureThreshold.objects.get_or_create(
            goods_code=code,
            defaults={'goods_desc': desc, 'min_temp': lo, 'max_temp': hi},
        )
    # 创建冷链演示货品（编码与批次号一致，便于出库拦截演示）
    try:
        from goods.models import ListModel as Goods
        for code, desc, lo, hi in demo:
            Goods.objects.get_or_create(
                openid='default', goods_code=code,
                defaults={
                    'goods_desc': desc, 'goods_supplier': '冷链演示供应商',
                    'goods_unit': '箱', 'goods_class': '冷链食品', 'goods_brand': '演示品牌',
                    'goods_color': '-', 'goods_shape': '箱装', 'goods_specs': '标准',
                    'goods_origin': '本地', 'creater': 'admin', 'bar_code': code,
                },
            )
    except Exception:
        pass


class TemperatureConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'temperature'
    verbose_name = '温控管理'

    def ready(self):
        post_migrate.connect(init_demo_data, sender=self)
