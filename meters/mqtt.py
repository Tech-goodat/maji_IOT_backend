import os
import json

import paho.mqtt.client as mqtt
from dotenv import load_dotenv


load_dotenv()


def publish_valve_command(
    meter_id,
    valve_open,
    closure_source
):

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

    client.connect(
        broker,
        port
    )

    client.loop_start()

    topic = (
        f"maji/meters/"
        f"{meter_id}/command"
    )

    payload = {
        "meter_id": meter_id,
        "valve_open": valve_open,
        "closure_source": closure_source
    }

    result = client.publish(
        topic,
        json.dumps(payload)
    )

    result.wait_for_publish()

    client.loop_stop()

    client.disconnect()

    return result.rc == mqtt.MQTT_ERR_SUCCESS