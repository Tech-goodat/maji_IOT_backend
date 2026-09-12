from django.contrib import admin

from meters.models import Meter
from meters.models import Telemetry

# Register your models here.
admin.site.register(Meter)
admin.site.register(Telemetry)
