from django.db import models


class TemperatureRecord(models.Model):
    """温度采集记录（冷库 / 冷藏车）—— 代替真实传感器上报的数据载体"""

    SOURCE_WAREHOUSE = 'warehouse'
    SOURCE_TRUCK = 'truck'
    SOURCE_CHOICES = (
        (SOURCE_WAREHOUSE, '冷库'),
        (SOURCE_TRUCK, '冷藏车'),
    )

    source_type = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_WAREHOUSE, verbose_name='采集来源')
    source_id = models.IntegerField(default=0, verbose_name='来源ID(仓库/车厢)')
    location = models.CharField(max_length=255, default='', verbose_name='位置/库位')
    batch_no = models.CharField(max_length=255, default='', blank=True, verbose_name='批次号')
    temperature = models.FloatField(verbose_name='温度(℃)')
    humidity = models.FloatField(default=0, verbose_name='湿度(%)')
    is_abnormal = models.BooleanField(default=False, verbose_name='是否超温')
    recorded_at = models.DateTimeField(auto_now_add=True, verbose_name='采集时间')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'temperature_record'
        verbose_name = '温度记录'
        verbose_name_plural = verbose_name
        ordering = ['-recorded_at']

    def __str__(self):
        return f'{self.get_source_type_display()}-{self.location} {self.temperature}℃'


class TemperatureThreshold(models.Model):
    """货品温控阈值配置 —— 某类货品允许的温湿度区间"""

    goods_code = models.CharField(max_length=255, unique=True, verbose_name='货品编码')
    goods_desc = models.CharField(max_length=255, default='', verbose_name='货品描述')
    min_temp = models.FloatField(default=2, verbose_name='温度下限(℃)')
    max_temp = models.FloatField(default=8, verbose_name='温度上限(℃)')
    min_humidity = models.FloatField(default=0, verbose_name='湿度下限(%)')
    max_humidity = models.FloatField(default=100, verbose_name='湿度上限(%)')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'temperature_threshold'
        verbose_name = '温控阈值'
        verbose_name_plural = verbose_name
        ordering = ['goods_code']


class TemperatureAlert(models.Model):
    """超温告警记录 —— 温度超出阈值时生成，出库拦截的依据"""

    ALERT_OVER_TEMP = 'over_temp'
    ALERT_UNDER_TEMP = 'under_temp'
    ALERT_HUMIDITY = 'humidity'
    ALERT_TYPE_CHOICES = (
        (ALERT_OVER_TEMP, '温度过高'),
        (ALERT_UNDER_TEMP, '温度过低'),
        (ALERT_HUMIDITY, '湿度异常'),
    )
    STATUS_PENDING = 'pending'
    STATUS_HANDLED = 'handled'
    STATUS_IGNORED = 'ignored'
    STATUS_CHOICES = (
        (STATUS_PENDING, '待处理'),
        (STATUS_HANDLED, '已处理'),
        (STATUS_IGNORED, '已忽略'),
    )

    record = models.ForeignKey(TemperatureRecord, on_delete=models.CASCADE, related_name='alerts', verbose_name='温度记录')
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPE_CHOICES, verbose_name='告警类型')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, verbose_name='处理状态')
    message = models.CharField(max_length=255, default='', verbose_name='告警内容')
    handled_by = models.CharField(max_length=255, default='', blank=True, verbose_name='处理人')
    handled_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'temperature_alert'
        verbose_name = '超温告警'
        verbose_name_plural = verbose_name
        ordering = ['-create_time']
