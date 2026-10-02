from rest_framework import serializers

from .models import Meter, Telemetry


class MeterSerializer(serializers.ModelSerializer):

    class Meta:
        model = Meter

        fields = [
            "id",
            "user",
            "meter_number",
            "status",
            "is_active",
            "balance",
            "balance_status",
            "consumption_rate_units_per_day",
            "estimated_days_remaining",
            "valve_open",
            "closure_source",
        ]

        read_only_fields = [
            "id",
            "user",
            "meter_number",
            "status",
            "balance",
            "balance_status",
            "consumption_rate_units_per_day",
            "estimated_days_remaining",
            "valve_open",
            "closure_source",
        ]


class TelemetrySerializer(serializers.ModelSerializer):

    class Meta:
        model = Telemetry

        fields = "__all__"

        read_only_fields = [
            "id",
            "meter",
        ]