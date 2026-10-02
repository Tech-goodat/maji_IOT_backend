from django.db import models
from django.conf import settings


class Meter(models.Model):

    class ClosureSource(models.TextChoices):
        NONE = "NONE", "None"
        CLIENT = "CLIENT", "Client"
        MANAGEMENT = "MANAGEMENT", "Management"

    class BalanceStatus(models.TextChoices):
        NORMAL = "NORMAL", "Normal"
        LOW = "LOW", "Low"
        CRITICAL = "CRITICAL", "Critical"
        DEPLETED = "DEPLETED", "Depleted"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="meter"
    )

    meter_number = models.CharField(
        max_length=50,
        unique=True
    )

    status = models.CharField(
        max_length=20,
        default="ONLINE"
    )

    is_active = models.BooleanField(
        default=False
    )

    balance = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=10.00
    )

    last_total_consumption = models.FloatField(
        default=0
    )

    low_balance_notified = models.BooleanField(
        default=False
    )

    balance_status = models.CharField(
        max_length=20,
        choices=BalanceStatus.choices,
        default=BalanceStatus.NORMAL
    )

    consumption_rate_units_per_day = models.FloatField(
        default=0
    )

    estimated_days_remaining = models.FloatField(
        null=True,
        blank=True
    )

    valve_open = models.BooleanField(
        default=True
    )

    closure_source = models.CharField(
        max_length=20,
        choices=ClosureSource.choices,
        default=ClosureSource.NONE
    )

    def __str__(self):
        return self.meter_number


class Telemetry(models.Model):

    meter = models.ForeignKey(
        Meter,
        on_delete=models.CASCADE,
        related_name="telemetry"
    )

    flow_rate = models.FloatField()

    total_consumption = models.FloatField()

    timestamp = models.DateTimeField()

    def __str__(self):
        return (
            f"{self.meter.meter_number} - "
            f"{self.timestamp}"
        )