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
            "balance",
            "valve_open",
            "closure_source",
        ]

        read_only_fields = [
            "user",
            "meter_number",
            "valve_open",
            "closure_source",
        ]


class TelemetrySerializer(serializers.ModelSerializer):

    class Meta:
        model = Telemetry

        fields = "__all__"

        read_only_fields = [
            "meter",
        ]