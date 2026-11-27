from django.urls import path
from . import views

urlpatterns = [
    path('report/', views.report, name='temp_report'),
    path('recent/', views.recent, name='temp_recent'),
    path('overview/', views.overview, name='temp_overview'),
    path('alerts/', views.alerts, name='temp_alerts'),
    path('alerts/<int:alert_id>/handle/', views.handle_alert, name='temp_handle_alert'),
    path('trace/', views.trace, name='temp_trace'),
    path('outbound/check/', views.outbound_check, name='temp_outbound_check'),
    path('outbound/simulate/', views.simulate_outbound, name='temp_outbound_simulate'),
    path('monitor/', views.monitor_dashboard, name='temp_monitor'),
]
