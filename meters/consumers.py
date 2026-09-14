import json

from channels.generic.websocket import AsyncWebsocketConsumer


class TelemetryConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.meter_id = self.scope["url_route"]["kwargs"]["meter_id"]

        self.meter_group = f"meter_{self.meter_id}"

        await self.channel_layer.group_add(
            self.meter_group,
            self.channel_name,
        )

        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.meter_group,
            self.channel_name,
        )

    async def telemetry_update(self, event):

        print("🔥 WEBSOCKET EVENT RECEIVED:", event)

        await self.send(
            text_data=json.dumps(event["data"])
        )