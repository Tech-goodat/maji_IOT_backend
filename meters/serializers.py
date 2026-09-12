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
        ]

        read_only_fields = [
            "user",
            "meter_number",
        ]


class TelemetrySerializer(serializers.ModelSerializer):

    class Meta:
        model = Telemetry

        fields = "__all__"

        read_only_fields = [
            "meter",
        ]