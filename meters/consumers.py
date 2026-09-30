import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Meter


class TelemetryConsumer(AsyncWebsocketConsumer):

    async def connect(self):

        self.meter_id = self.scope["url_route"]["kwargs"]["meter_id"]

        self.meter_group = f"meter_{self.meter_id}"

        await self.channel_layer.group_add(
            self.meter_group,
            self.channel_name,
        )

        await self.accept()

        # Send the current valve state immediately when
        # the dashboard connects or refreshes.
        meter_state = await self.get_meter_state()

        if meter_state:

            await self.send(
                text_data=json.dumps(
                    {
                        "type": "valve_status",
                        "data": meter_state,
                    }
                )
            )

    async def disconnect(self, close_code):

        await self.channel_layer.group_discard(
            self.meter_group,
            self.channel_name,
        )

    async def telemetry_update(self, event):

        print(
            "🔥 WEBSOCKET TELEMETRY EVENT RECEIVED:",
            event
        )

        # Send telemetry to connected clients.
        #
        # The tenant frontend will decide whether to process
        # telemetry based on the current valve state.
        #
        # This allows management/admin dashboards to continue
        # receiving telemetry even when the valve is closed.

        await self.send(
            text_data=json.dumps(
                {
                    "type": "telemetry_update",
                    "data": event["data"],
                }
            )
        )

    async def valve_status(self, event):

        print(
            "🚰 WEBSOCKET VALVE STATUS EVENT:",
            event
        )

        await self.send(
            text_data=json.dumps(
                {
                    "type": "valve_status",
                    "data": event["data"],
                }
            )
        )

    @database_sync_to_async
    def get_meter_state(self):

        try:

            meter = Meter.objects.get(
                pk=self.meter_id
            )

            return {
                "meter_id": meter.id,
                "valve_open": meter.valve_open,
                "closure_source": meter.closure_source,
            }

        except Meter.DoesNotExist:

            return None