from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import MeterViewSet, TelemetryViewSet


router = DefaultRouter()

router.register(
    "meters",
    MeterViewSet,
    basename="meter"
)

router.register(
    "telemetry",
    TelemetryViewSet,
    basename="telemetry"
)


urlpatterns = router.urls

urlpatterns += [
    path(
        "meters/<int:pk>/telemetry/",
        MeterViewSet.as_view({
            "get": "telemetry"
        }),
        name="meter-telemetry"
    ),

    path(
        "meters/<int:pk>/latest/",
        MeterViewSet.as_view({
            "get": "latest"
        }),
        name="meter-latest"
    ),
]