import os
import json
from decimal import Decimal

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

                # --------------------------------------------------
                # READ MQTT MESSAGE
                # --------------------------------------------------

                payload = msg.payload.decode()

                data = json.loads(payload)

                meter_id = data["meter_id"]

                incoming_valve_open = data["valve_open"]

                incoming_closure_source = data[
                    "closure_source"
                ]

                current_total_consumption = float(
                    data["total_consumption"]
                )

                # --------------------------------------------------
                # FIND EXISTING METER
                # --------------------------------------------------
                #
                # Meters are created when users register.
                #
                # MQTT telemetry should therefore never create
                # a new meter.
                #

                try:

                    meter = Meter.objects.get(
                        meter_number=meter_id
                    )

                except Meter.DoesNotExist:

                    self.stdout.write(
                        self.style.ERROR(
                            f"Received telemetry for unknown "
                            f"meter: {meter_id}"
                        )
                    )

                    return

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
                # CALCULATE NEW CONSUMPTION
                # --------------------------------------------------
                #
                # total_consumption is cumulative.
                #
                # Example:
                #
                # Previous = 500 L
                # Current  = 530 L
                #
                # New consumption = 30 L
                #

                previous_total_consumption = (
                    meter.last_total_consumption
                )

                if previous_total_consumption == 0:

                    # First reading establishes the baseline.
                    #
                    # We do not charge the customer for the
                    # consumption that existed before Django
                    # started tracking this meter.

                    litres_consumed = 0

                elif current_total_consumption >= (
                    previous_total_consumption
                ):

                    litres_consumed = (
                        current_total_consumption
                        - previous_total_consumption
                    )

                else:

                    # The simulator may have restarted and reset
                    # its cumulative counter.
                    #
                    # Example:
                    #
                    # Previous = 500 L
                    # Current  = 20 L
                    #
                    # We do not charge -480 L.
                    # Instead, we treat 20 L as the new baseline.

                    self.stdout.write(
                        self.style.WARNING(
                            f"{meter.meter_number} cumulative "
                            f"consumption reset from "
                            f"{previous_total_consumption} L "
                            f"to {current_total_consumption} L."
                        )
                    )

                    litres_consumed = 0

                # --------------------------------------------------
                # CONVERT LITRES TO UNITS
                # --------------------------------------------------
                #
                # 1 unit = 1,000 litres.
                #

                units_consumed = (
                    Decimal(str(litres_consumed))
                    / Decimal("1000")
                )

                # --------------------------------------------------
                # UPDATE BALANCE
                # --------------------------------------------------
                #
                # Django is the source of truth for the customer's
                # water balance.
                #

                if units_consumed > 0:

                    meter.balance = max(
                        Decimal("0"),
                        meter.balance - units_consumed
                    )

                # --------------------------------------------------
                # LOW BALANCE CHECK
                # --------------------------------------------------
                #
                # When the balance reaches 0.5 units or below,
                # we mark the meter as having entered a
                # low-balance notification period.
                #
                # WhatsApp integration will be added later.
                #

                if meter.balance <= Decimal("0.5"):

                    if not meter.low_balance_notified:

                        self.stdout.write(
                            self.style.WARNING(
                                f"LOW BALANCE: "
                                f"{meter.meter_number} has "
                                f"{meter.balance} units remaining. "
                                f"WhatsApp notification should "
                                f"be triggered."
                            )
                        )

                        meter.low_balance_notified = True

                else:

                    # If the customer's balance is topped up
                    # above the threshold, allow a new low-balance
                    # notification to be sent in the future.

                    meter.low_balance_notified = False

                # --------------------------------------------------
                # SAVE BALANCE STATE
                # --------------------------------------------------

                meter.last_total_consumption = (
                    current_total_consumption
                )

                meter.save(
                    update_fields=[
                        "balance",
                        "last_total_consumption",
                        "low_balance_notified",
                    ]
                )

                # --------------------------------------------------
                # SAVE TELEMETRY
                # --------------------------------------------------

                telemetry = Telemetry.objects.create(
                    meter=meter,
                    flow_rate=data["flow_rate"],
                    total_consumption=(
                        current_total_consumption
                    ),
                    timestamp=parse_datetime(
                        data["timestamp"]
                    )
                )

                # --------------------------------------------------
                # BROADCAST TELEMETRY + BALANCE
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
                            "balance": float(
                                meter.balance
                            ),
                            "valve_open": (
                                meter.valve_open
                            ),
                            "closure_source": (
                                meter.closure_source
                            ),
                            "timestamp": (
                                telemetry.timestamp.isoformat()
                            ),
                        },
                    },
                )

                # --------------------------------------------------
                # LOG RESULT
                # --------------------------------------------------

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Saved telemetry for "
                        f"{meter.meter_number} | "
                        f"Consumed: "
                        f"{litres_consumed:.2f} L | "
                        f"Used: "
                        f"{units_consumed:.4f} units | "
                        f"Balance: "
                        f"{meter.balance} units"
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