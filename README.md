# Majismart — Backend

The Majismart backend is a Django-based IoT platform responsible for ingesting water-meter telemetry, persisting data, exposing REST APIs, and delivering real-time updates to the frontend.

It acts as the bridge between the IoT infrastructure and the Majismart monitoring dashboard.

## Architecture

```text
                    HiveMQ Cloud
                         │
                         │ MQTT
                         ▼
                Django MQTT Listener
                         │
                         ▼
                  PostgreSQL
                         │
              ┌──────────┴──────────┐
              │                     │
           REST API              Redis
              │                     │
              │                  Channels
              │                     │
              └──────────┬──────────┘
                         ▼
                   Next.js Frontend
```

## Responsibilities

The backend is responsible for:

* Receiving MQTT telemetry
* Registering water meters
* Storing telemetry in PostgreSQL
* Exposing meter and telemetry REST APIs
* Broadcasting telemetry through WebSockets
* User authentication
* Managing real-time communication with the frontend
* Providing the foundation for anomaly detection and intelligent recommendations

## Tech Stack

* **Python**
* **Django**
* **Django REST Framework**
* **Daphne**
* **Django Channels**
* **Redis**
* **PostgreSQL**
* **MQTT**
* **Paho MQTT**
* **Knox Authentication**
* **HiveMQ Cloud**

## MQTT Flow

The backend subscribes to:

```text
maji/meters/+/telemetry
```

Each meter publishes telemetry using its meter ID.

Example:

```text
maji/meters/MTR-00001/telemetry
```

Example payload:

```json
{
  "meter_id": "MTR-00001",
  "flow_rate": 2.31,
  "total_consumption": 3299.34,
  "status": "ONLINE",
  "timestamp": "2026-09-17T10:30:00+00:00"
}
```

The MQTT listener receives the message, identifies the meter, stores the telemetry, and broadcasts the new reading through Django Channels.

## Data Flow

```text
MQTT Message
     ↓
Paho MQTT Client
     ↓
Django MQTT Listener
     ↓
Meter lookup / creation
     ↓
Telemetry saved
     ↓
Redis Channel Layer
     ↓
WebSocket Consumer
     ↓
Next.js Dashboard
```

## Database Models

### Meter

Stores information about individual water meters.

```text
meter_number
status
balance
```

### Telemetry

Stores individual meter readings.

```text
meter
flow_rate
total_consumption
timestamp
```

A meter can have many telemetry records.

```text
Meter
  │
  ├── Telemetry
  ├── Telemetry
  ├── Telemetry
  └── Telemetry
```

## WebSockets

Majismart uses Django Channels for real-time telemetry.

The WebSocket endpoint follows:

```text
/ws/telemetry/<meter_id>/
```

Example:

```text
ws://localhost:8000/ws/telemetry/3/
```

Production:

```text
wss://your-backend-domain/ws/telemetry/3/
```

When new telemetry arrives, the backend broadcasts the update to the appropriate meter group.

## REST API

The backend exposes REST endpoints for interacting with:

* Authentication
* Meters
* Telemetry
* User accounts

The API is consumed by the Next.js frontend.

## Local Development

### Requirements

* Python 3
* PostgreSQL or SQLite
* Redis
* MQTT broker
* Git

### Clone the repository

```bash
git clone <your-repository-url>
cd MQTTSubscriber
```

### Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file:

```env
DJANGO_SECRET_KEY=your-secret-key
DEBUG=True

DATABASE_URL=your-database-url

REDIS_URL=redis://127.0.0.1:6379

MQTT_BROKER_HOST=your-hivemq-host
MQTT_BROKER_PORT=8883
MQTT_USERNAME=your-mqtt-username
MQTT_PASSWORD=your-mqtt-password
MQTT_USE_TLS=True

ALLOWED_HOSTS=localhost,127.0.0.1

CORS_ALLOWED_ORIGINS=http://localhost:3000
```

Never commit `.env` or production credentials to Git.

### Run migrations

```bash
python manage.py migrate
```

### Start Django

```bash
python manage.py runserver
```

### Start the MQTT listener

In another terminal:

```bash
python manage.py mqtt_listener
```

The listener should connect to HiveMQ Cloud and subscribe to:

```text
maji/meters/+/telemetry
```

## Production

The backend is designed to run as separate processes:

```text
Render Web Service
        │
        └── Daphne
             ├── REST API
             └── WebSockets


Background Worker
        │
        └── MQTT Listener
             │
             ▼
        HiveMQ Cloud
```

Both services use the same PostgreSQL database and Redis instance.

## Future Intelligence Layer

The backend is designed to eventually process telemetry for:

* Leak detection
* Abnormal consumption detection
* Usage-pattern recognition
* Automated alerts
* Consumption recommendations
* AI-assisted decision making

The goal is to transform raw IoT telemetry into actionable information rather than simply displaying sensor readings.

## Author

**Felix Kiprotich Cheruiyot**

Focused on backend systems, IoT applications, applied AI, and intelligent software systems.
