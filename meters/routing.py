from django.urls import re_path

from .consumers import TelemetryConsumer


websocket_urlpatterns = [
    re_path(
        r"ws/telemetry/(?P<meter_id>\d+)/$",
        TelemetryConsumer.as_asgi(),
    ),
]