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

        def on_subscribe(
            client,
            userdata,
            mid,
            granted_qos
        ):

            self.stdout.write(
                self.style.SUCCESS(
                    f"MQTT subscription granted: {granted_qos}"
                )
            )

        def on_message(client, userdata, msg):

            try:

                payload = msg.payload.decode()

                data = json.loads(payload)

                meter_id = data["meter_id"]

                incoming_valve_open = data["valve_open"]

                incoming_closure_source = data[
                    "closure_source"
                ]

                meter, created = Meter.objects.get_or_create(
                    meter_number=meter_id
                )

                if created:

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"Registered new meter "
                            f"{meter.meter_number}"
                        )
                    )

                # --------------------------------------------------
                # VALVE STATE
                # --------------------------------------------------
                #
                # Django is the source of truth for commanded
                # valve state.
                #
                # If the database says the valve was explicitly
                # closed by management or the client, telemetry
                # must NOT be allowed to reopen it.
                #
                if (
                    meter.valve_open is False
                    and meter.closure_source
                    in [
                        Meter.ClosureSource.MANAGEMENT,
                        Meter.ClosureSource.CLIENT,
                    ]
                ):

                    self.stdout.write(
                        self.style.WARNING(
                            f"{meter.meter_number} is "
                            f"closed by "
                            f"{meter.closure_source}. "
                            f"Preserving database valve state."
                        )
                    )

                else:

                    meter.valve_open = (
                        incoming_valve_open
                    )

                    meter.closure_source = (
                        incoming_closure_source
                    )

                    meter.save(
                        update_fields=[
                            "valve_open",
                            "closure_source",
                        ]
                    )

                # --------------------------------------------------
                # SAVE TELEMETRY
                # --------------------------------------------------

                telemetry = Telemetry.objects.create(
                    meter=meter,
                    flow_rate=data["flow_rate"],
                    total_consumption=data[
                        "total_consumption"
                    ],
                    timestamp=parse_datetime(
                        data["timestamp"]
                    )
                )

                # --------------------------------------------------
                # BROADCAST TELEMETRY
                # --------------------------------------------------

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
                            "total_consumption": (
                                telemetry.total_consumption
                            ),
                            "timestamp": (
                                telemetry.timestamp.isoformat()
                            ),
                        },
                    },
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Saved telemetry for "
                        f"{meter.meter_number}"
                    )
                )

            except Exception as error:

                self.stdout.write(
                    self.style.ERROR(
                        f"Failed to process MQTT message: "
                        f"{error}"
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