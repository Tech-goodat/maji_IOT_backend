
import os
import json
import paho.mqtt.client as mqtt

from dotenv import load_dotenv
from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime
from meters.models import Meter, Telemetry

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


load_dotenv()


class Command(BaseCommand):
    help = "Listen for majismart MQTT telemetry"

    def handle(self, *args, **options):

        broker = os.getenv(
            "MQTT_BROKER_HOST",
            "localhost"
        )

        port = int(
            os.getenv(
                "MQTT_BROKER_PORT",
                "1883"
            )
        )

        username = os.getenv("MQTT_USERNAME")
        password = os.getenv("MQTT_PASSWORD")

        use_tls = os.getenv(
            "MQTT_USE_TLS",
            "False"
        ) == "True"

        client = mqtt.Client()

        if username and password:
            client.username_pw_set(
                username,
                password
            )

        if use_tls:
            client.tls_set()

        def on_connect(client, userdata, flags, rc):
            if rc == 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        "Connected to MQTT broker"
                    )
                )

                result, mid = client.subscribe(
                    "maji/meters/+/telemetry"
                )

                self.stdout.write(
                    f"Subscribe result: {result}, MID: {mid}"
                )

            else:
                self.stdout.write(
                    self.style.ERROR(
                        f"MQTT connection suffered: {rc}"
                    )
                )

        def on_subscribe(client, userdata, mid, granted_qos):
            self.stdout.write(
                self.style.SUCCESS(
                    f"MQTT subscription granted: {granted_qos}"
                )
            )

        def on_message(client, userdata, msg):
            payload = msg.payload.decode()
            data = json.loads(payload)

            meter, created = Meter.objects.get_or_create(
                meter_number=data["meter_id"]
            )

            if created:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Registered new meter {meter.meter_number}"
                    )
                )

            telemetry = Telemetry.objects.create(
                meter=meter,
                flow_rate=data["flow_rate"],
                total_consumption=data["total_consumption"],
                timestamp=parse_datetime(
                    data["timestamp"]
                )
            )

            channel_layer = get_channel_layer()

            async_to_sync(
                channel_layer.group_send
            )(
                f"meter_{meter.id}",
                {
                    "type": "telemetry_update",
                    "data": {
                        "id": telemetry.id,
                        "meter": meter.id,
                        "flow_rate": telemetry.flow_rate,
                        "total_consumption": telemetry.total_consumption,
                        "timestamp": telemetry.timestamp.isoformat(),
                    },
                },
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"saved telemetry for {meter.meter_number}"
                )
            )

        client.on_connect = on_connect
        client.on_message = on_message
        client.on_subscribe = on_subscribe

        self.stdout.write(
            f"Connecting to MQTT broker at "
            f"{broker}:{port}"
        )

        client.connect(
            broker,
            port
        )

        client.loop_forever()