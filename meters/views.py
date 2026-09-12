from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Meter, Telemetry
from .serializers import MeterSerializer, TelemetrySerializer


class MeterViewSet(viewsets.ViewSet):

    permission_classes = [IsAuthenticated]

    def list(self, request):

        meters = Meter.objects.all().order_by("meter_number")

        serializer = MeterSerializer(
            meters,
            many=True
        )

        return Response(serializer.data)


    @action(
        detail=False,
        methods=["get"]
    )
    def mine(self, request):

        try:
            meter = Meter.objects.get(
                user=request.user
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "No meter is assigned to this user."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = MeterSerializer(meter)

        return Response(serializer.data)


    @action(
        detail=False,
        methods=["get"],
        url_path="mine/telemetry"
    )
    def mine_telemetry(self, request):

        try:
            meter = Meter.objects.get(
                user=request.user
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "No meter is assigned to this user."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by("-timestamp")

        serializer = TelemetrySerializer(
            telemetry,
            many=True
        )

        return Response(serializer.data)


    @action(
        detail=False,
        methods=["get"],
        url_path="mine/latest"
    )
    def mine_latest(self, request):

        try:
            meter = Meter.objects.get(
                user=request.user
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "No meter is assigned to this user."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by("-timestamp").first()

        if telemetry is None:

            return Response(
                {
                    "message": "No telemetry available for your meter."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = TelemetrySerializer(telemetry)

        return Response(serializer.data)


    def retrieve(self, request, pk=None):

        try:
            meter = Meter.objects.get(pk=pk)

        except Meter.DoesNotExist:

            return Response(
                {"error": "Meter not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = MeterSerializer(meter)

        return Response(serializer.data)


    def create(self, request):

        serializer = MeterSerializer(
            data=request.data
        )

        if serializer.is_valid():

            meter = serializer.save()

            return Response(
                MeterSerializer(meter).data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


    def update(self, request, pk=None):

        try:
            meter = Meter.objects.get(pk=pk)

        except Meter.DoesNotExist:

            return Response(
                {"error": "Meter not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = MeterSerializer(
            meter,
            data=request.data
        )

        if serializer.is_valid():

            meter = serializer.save()

            return Response(
                MeterSerializer(meter).data
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


    def partial_update(self, request, pk=None):

        try:
            meter = Meter.objects.get(pk=pk)

        except Meter.DoesNotExist:

            return Response(
                {"error": "Meter not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = MeterSerializer(
            meter,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            meter = serializer.save()

            return Response(
                MeterSerializer(meter).data
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


    def destroy(self, request, pk=None):

        try:
            meter = Meter.objects.get(pk=pk)

        except Meter.DoesNotExist:

            return Response(
                {"error": "Meter not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        meter.delete()

        return Response(
            {"message": "Meter deleted successfully"},
            status=status.HTTP_204_NO_CONTENT
        )


    @action(
        detail=True,
        methods=["get"]
    )
    def telemetry(self, request, pk=None):

        try:
            meter = Meter.objects.get(pk=pk)

        except Meter.DoesNotExist:

            return Response(
                {"error": "Meter not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by("-timestamp")

        serializer = TelemetrySerializer(
            telemetry,
            many=True
        )

        return Response(serializer.data)


    @action(
        detail=True,
        methods=["get"]
    )
    def latest(self, request, pk=None):

        try:
            meter = Meter.objects.get(pk=pk)

        except Meter.DoesNotExist:

            return Response(
                {"error": "Meter not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by("-timestamp").first()

        if telemetry is None:

            return Response(
                {
                    "message": "No telemetry available for this meter"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = TelemetrySerializer(telemetry)

        return Response(serializer.data)


class TelemetryViewSet(viewsets.ViewSet):

    permission_classes = [IsAuthenticated]

    def list(self, request):

        telemetry = Telemetry.objects.filter(
            meter__user=request.user
        ).order_by("-timestamp")

        serializer = TelemetrySerializer(
            telemetry,
            many=True
        )

        return Response(serializer.data)


    def retrieve(self, request, pk=None):

        try:
            telemetry = Telemetry.objects.get(
                pk=pk,
                meter__user=request.user
            )

        except Telemetry.DoesNotExist:

            return Response(
                {"error": "Telemetry not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = TelemetrySerializer(telemetry)

        return Response(serializer.data)


    def destroy(self, request, pk=None):

        try:
            telemetry = Telemetry.objects.get(
                pk=pk,
                meter__user=request.user
            )

        except Telemetry.DoesNotExist:

            return Response(
                {"error": "Telemetry not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry.delete()

        return Response(
            {"message": "Telemetry deleted successfully"},
            status=status.HTTP_204_NO_CONTENT
        )