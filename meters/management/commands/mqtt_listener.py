import json
import paho.mqtt.client as mqtt
from django.core.management.base import BaseCommand
from meters.models import *


class Command(BaseCommand):
    help = "Listen for majismart MQTT telemetry"

    def handle(self, *args, **options):
        client = mqtt.Client()

        def on_connect(client, userdata, flags, rc):

            if rc == 0:

                self.stdout.write(
                    self.style.SUCCESS(
                        "Connected to MQTT broker"
                    )
                )

                client.subscribe("maji/meters/+/telemetry")

                self.stdout.write("subscribed to meter telemetry")

            else:
                self.stdout.write(
                    self.style.ERROR(
                        f"MQTT connection suffered: {rc}"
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
                timestamp=data["timestamp"]
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"saved telemetry for {meter.meter_number}"
                )
            )

        client.on_connect = on_connect
        client.on_message = on_message

        client.connect(
            "localhost",
            1883
        )

        client.loop_forever()