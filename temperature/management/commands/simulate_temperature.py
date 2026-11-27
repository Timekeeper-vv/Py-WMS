"""温度模拟器（代替真实传感器）
用法：
  python manage.py simulate_temperature                # 持续运行，每 3 秒采集一轮
  python manage.py simulate_temperature --interval 2   # 每 2 秒一轮
  python manage.py simulate_temperature --count 10     # 只跑 10 轮后停止
"""
import random
import time
from django.core.management.base import BaseCommand
from temperature.utils import save_temperature


# 监控点位：冷库默认 2~8℃（base 5），冷藏车默认 -20~-15℃（base -18）
POINTS = [
    {'source_type': 'warehouse', 'source_id': 1, 'location': 'A-01', 'batch_no': 'BC001', 'base': 5.0, 'amp': 1.5},
    {'source_type': 'warehouse', 'source_id': 1, 'location': 'A-02', 'batch_no': 'BC002', 'base': 5.0, 'amp': 1.5},
    {'source_type': 'warehouse', 'source_id': 1, 'location': 'B-01', 'batch_no': 'BC003', 'base': 5.0, 'amp': 1.5},
    {'source_type': 'truck', 'source_id': 1, 'location': '冷藏车-1', 'batch_no': 'BC004', 'base': -18.0, 'amp': 1.0},
]


class Command(BaseCommand):
    help = '温度模拟器：定时生成冷库/冷藏车温度数据（代替真实传感器）'

    def add_arguments(self, parser):
        parser.add_argument('--interval', type=int, default=3, help='采集间隔秒数（默认 3）')
        parser.add_argument('--count', type=int, default=0, help='生成轮数，0 表示持续运行')
        parser.add_argument('--abnormal-rate', type=int, default=40, help='每 N 条制造一次超温（默认 40）')

    def handle(self, *args, **options):
        interval = options['interval']
        count = options['count']
        abnormal_rate = options['abnormal_rate']
        self.stdout.write(self.style.SUCCESS('温度模拟器已启动，按 Ctrl+C 停止'))
        self.stdout.write(f'  间隔 {interval}s，点位 {len(POINTS)} 个，超温概率 1/{abnormal_rate}')
        i = 0
        try:
            while count == 0 or i < count:
                abnormal_here = 0
                for p in POINTS:
                    temp = round(p['base'] + random.uniform(-p['amp'], p['amp']), 2)
                    # 偶发超温：模拟制冷故障 / 车门未关
                    if random.randint(1, abnormal_rate) == 1:
                        temp = round(p['base'] + p['amp'] + random.uniform(3, 6), 2)
                    humidity = round(random.uniform(55, 75), 1)
                    _rec, alert = save_temperature(
                        source_type=p['source_type'], source_id=p['source_id'],
                        location=p['location'], batch_no=p['batch_no'],
                        temperature=temp, humidity=humidity,
                    )
                    if alert:
                        abnormal_here += 1
                i += 1
                tip = '' if abnormal_here == 0 else f'  ⚠ {abnormal_here} 条超温'
                self.stdout.write(f'第 {i:>3} 轮：采集 {len(POINTS)} 条{tip}')
                if count == 0 or i < count:
                    time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING('\n已停止'))
