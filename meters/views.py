
from rest_framework import status, viewsets

from rest_framework.decorators import action

from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
)

from rest_framework.response import Response

from .models import Meter, Telemetry

from .serializers import (
    MeterSerializer,
    TelemetrySerializer,
)

from .mqtt import publish_valve_command


class MeterViewSet(viewsets.ViewSet):

    permission_classes = [IsAuthenticated]

    def _is_management(self, user):

        return (
            user.is_staff
            or user.is_superuser
        )

    def _get_meter(self, request, pk):

        try:

            meter = Meter.objects.get(
                pk=pk
            )

        except Meter.DoesNotExist:

            return None

        if self._is_management(request.user):

            return meter

        if meter.user_id != request.user.id:

            return None

        return meter

    def list(self, request):

        if self._is_management(request.user):

            meters = Meter.objects.all().order_by(
                "meter_number"
            )

        else:

            meters = Meter.objects.filter(
                user=request.user
            ).order_by(
                "meter_number"
            )

        serializer = MeterSerializer(
            meters,
            many=True
        )

        return Response(
            serializer.data
        )

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[AllowAny]
    )
    def active(self, request):

        meters = Meter.objects.filter(
            is_active=True
        ).order_by(
            "meter_number"
        )

        serializer = MeterSerializer(
            meters,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    @action(
        detail=True,
        methods=["post"]
    )
    def activate(self, request, pk=None):

        if not self._is_management(request.user):

            return Response(
                {
                    "error": (
                        "Only management can "
                        "activate a meter."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        try:

            meter = Meter.objects.get(
                pk=pk
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "Meter not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        if meter.is_active:

            return Response(
                {
                    "message": (
                        "Meter is already active."
                    ),
                    "meter": meter.id,
                    "meter_number": (
                        meter.meter_number
                    ),
                    "is_active": meter.is_active
                },
                status=status.HTTP_200_OK
            )

        meter.is_active = True

        meter.save(
            update_fields=[
                "is_active"
            ]
        )

        return Response(
            {
                "message": (
                    "Meter activated successfully."
                ),
                "meter": meter.id,
                "meter_number": (
                    meter.meter_number
                ),
                "is_active": meter.is_active
            },
            status=status.HTTP_200_OK
        )

    @action(
        detail=True,
        methods=["post"]
    )
    def deactivate(self, request, pk=None):

        if not self._is_management(request.user):

            return Response(
                {
                    "error": (
                        "Only management can "
                        "deactivate a meter."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        try:

            meter = Meter.objects.get(
                pk=pk
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "Meter not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        if not meter.is_active:

            return Response(
                {
                    "message": (
                        "Meter is already inactive."
                    ),
                    "meter": meter.id,
                    "meter_number": (
                        meter.meter_number
                    ),
                    "is_active": meter.is_active
                },
                status=status.HTTP_200_OK
            )

        meter.is_active = False

        meter.save(
            update_fields=[
                "is_active"
            ]
        )

        return Response(
            {
                "message": (
                    "Meter deactivated successfully."
                ),
                "meter": meter.id,
                "meter_number": (
                    meter.meter_number
                ),
                "is_active": meter.is_active
            },
            status=status.HTTP_200_OK
        )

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
                    "error": (
                        "No meter is assigned "
                        "to this user."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = MeterSerializer(
            meter
        )

        return Response(
            serializer.data
        )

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
                    "error": (
                        "No meter is assigned "
                        "to this user."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by(
            "-timestamp"
        )

        serializer = TelemetrySerializer(
            telemetry,
            many=True
        )

        return Response(
            serializer.data
        )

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
                    "error": (
                        "No meter is assigned "
                        "to this user."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by(
            "-timestamp"
        ).first()

        if telemetry is None:

            return Response(
                {
                    "message": (
                        "No telemetry available "
                        "for your meter."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = TelemetrySerializer(
            telemetry
        )

        return Response(
            serializer.data
        )

    @action(
        detail=True,
        methods=["post"]
    )
    def valve(self, request, pk=None):

        meter = self._get_meter(
            request,
            pk
        )

        if meter is None:

            return Response(
                {
                    "error": (
                        "Meter not found or "
                        "you do not have permission "
                        "to control it."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        valve_open = request.data.get(
            "valve_open"
        )

        if valve_open is None:

            return Response(
                {
                    "error": (
                        "valve_open is required"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not isinstance(
            valve_open,
            bool
        ):

            return Response(
                {
                    "error": (
                        "valve_open must be "
                        "true or false"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        is_management = (
            self._is_management(
                request.user
            )
        )

        if not is_management:

            if (
                valve_open
                and meter.closure_source
                == Meter.ClosureSource.MANAGEMENT
            ):

                return Response(
                    {
                        "error": (
                            "This valve was closed by "
                            "management and cannot be "
                            "reopened by the client."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

        if valve_open:

            closure_source = (
                Meter.ClosureSource.NONE
            )

        else:

            if is_management:

                closure_source = (
                    Meter.ClosureSource.MANAGEMENT
                )

            else:

                closure_source = (
                    Meter.ClosureSource.CLIENT
                )

        success = publish_valve_command(
            meter_id=meter.meter_number,
            valve_open=valve_open,
            closure_source=closure_source
        )

        if not success:

            return Response(
                {
                    "error": (
                        "Failed to send valve command."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        meter.valve_open = valve_open

        meter.closure_source = (
            closure_source
        )

        if valve_open:

            meter.is_active = True

        else:

            meter.is_active = False

        meter.save(
            update_fields=[
                "valve_open",
                "closure_source",
                "is_active"
            ]
        )

        return Response(
            {
                "meter": meter.id,
                "meter_number": (
                    meter.meter_number
                ),
                "valve_open": (
                    meter.valve_open
                ),
                "closure_source": (
                    meter.closure_source
                ),
                "is_active": (
                    meter.is_active
                )
            },
            status=status.HTTP_200_OK
        )

    def retrieve(self, request, pk=None):

        meter = self._get_meter(
            request,
            pk
        )

        if meter is None:

            return Response(
                {
                    "error": (
                        "Meter not found or "
                        "you do not have permission "
                        "to access it."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = MeterSerializer(
            meter
        )

        return Response(
            serializer.data
        )

    def create(self, request):

        if not self._is_management(
            request.user
        ):

            return Response(
                {
                    "error": (
                        "Only management can "
                        "create meters."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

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

        if not self._is_management(
            request.user
        ):

            return Response(
                {
                    "error": (
                        "Only management can "
                        "update meters."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        try:

            meter = Meter.objects.get(
                pk=pk
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "Meter not found"
                },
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

    def partial_update(
        self,
        request,
        pk=None
    ):

        if not self._is_management(
            request.user
        ):

            return Response(
                {
                    "error": (
                        "Only management can "
                        "update meters."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        try:

            meter = Meter.objects.get(
                pk=pk
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "Meter not found"
                },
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

        if not self._is_management(
            request.user
        ):

            return Response(
                {
                    "error": (
                        "Only management can "
                        "delete meters."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        try:

            meter = Meter.objects.get(
                pk=pk
            )

        except Meter.DoesNotExist:

            return Response(
                {
                    "error": "Meter not found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        meter.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )

    @action(
        detail=True,
        methods=["get"]
    )
    def telemetry(self, request, pk=None):

        meter = self._get_meter(
            request,
            pk
        )

        if meter is None:

            return Response(
                {
                    "error": (
                        "Meter not found or "
                        "you do not have permission "
                        "to access it."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by(
            "-timestamp"
        )

        serializer = TelemetrySerializer(
            telemetry,
            many=True
        )

        return Response(
            serializer.data
        )

    @action(
        detail=True,
        methods=["get"]
    )
    def latest(self, request, pk=None):

        meter = self._get_meter(
            request,
            pk
        )

        if meter is None:

            return Response(
                {
                    "error": (
                        "Meter not found or "
                        "you do not have permission "
                        "to access it."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        telemetry = Telemetry.objects.filter(
            meter=meter
        ).order_by(
            "-timestamp"
        ).first()

        if telemetry is None:

            return Response(
                {
                    "message": (
                        "No telemetry available "
                        "for this meter"
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = TelemetrySerializer(
            telemetry
        )

        return Response(
            serializer.data
        )


class TelemetryViewSet(viewsets.ViewSet):

    permission_classes = [IsAuthenticated]

    def list(self, request):

        telemetry = Telemetry.objects.filter(
            meter__user=request.user
        ).order_by(
            "-timestamp"
        )

        serializer = TelemetrySerializer(
            telemetry,
            many=True
        )

        return Response(
            serializer.data
        )

    def retrieve(self, request, pk=None):

        try:

            telemetry = Telemetry.objects.get(
                pk=pk,
                meter__user=request.user
            )

        except Telemetry.DoesNotExist:

            return Response(
                {
                    "error": "Telemetry not found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = TelemetrySerializer(
            telemetry
        )

        return Response(
            serializer.data
        )

    def destroy(self, request, pk=None):

        return Response(
            {
                "error": (
                    "Telemetry records cannot "
                    "be deleted."
                )
            },
            status=status.HTTP_403_FORBIDDEN
        )