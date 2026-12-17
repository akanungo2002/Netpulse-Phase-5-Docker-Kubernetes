import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="NetPulse API", version="1.1.0")
Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
devices = []
alerts = []

class Device(BaseModel):
    name: str
    address: str
    description: str = "Unknown"

@app.on_event("startup")
def startup():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        return

    import psycopg2

    connection = psycopg2.connect(database_url)
    connection.autocommit = True
    with connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS devices (
                address TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id SERIAL PRIMARY KEY,
                device_address TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
    connection.close()


def use_database():
    return bool(os.getenv("DATABASE_URL"))


def database_connection():
    import psycopg2

    return psycopg2.connect(os.environ["DATABASE_URL"])


@app.get("/health")
def health():
    return {"status": "ok", "service": "netpulse-backend"}


@app.get("/simulate-error")
def simulate_error():
    raise HTTPException(status_code=500, detail="Simulated backend fault for observability testing")


@app.get("/devices")
def list_devices():
    if not use_database():
        return devices

    connection = database_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT name, address, description FROM devices ORDER BY name")
            return [
                {"name": name, "address": address, "description": description}
                for name, address, description in cursor.fetchall()
            ]
    finally:
        connection.close()


@app.post("/devices")
def add_device(device: Device):
    record = device.model_dump()
    if use_database():
        connection = database_connection()
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO devices (address, name, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (address)
                    DO UPDATE SET name = EXCLUDED.name,
                                  description = EXCLUDED.description
                    """,
                    (record["address"], record["name"], record["description"]),
                )
        finally:
            connection.close()
    else:
        devices[:] = [d for d in devices if d["address"] != record["address"]]
        devices.append(record)
    return record


@app.put("/devices/{address}")
def update_device(address: str, device: Device):
    if address != device.address:
        raise HTTPException(status_code=400, detail="Device address cannot be changed")

    if use_database():
        connection = database_connection()
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE devices SET name = %s, description = %s WHERE address = %s",
                    (device.name, device.description, address),
                )
                if cursor.rowcount == 0:
                    raise HTTPException(status_code=404, detail="Device not found")
        finally:
            connection.close()
    else:
        for index, existing in enumerate(devices):
            if existing["address"] == address:
                devices[index] = device.model_dump()
                break
        else:
            raise HTTPException(status_code=404, detail="Device not found")

    return device.model_dump()


@app.delete("/devices/{address}")
def delete_device(address: str):
    if use_database():
        connection = database_connection()
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM alerts WHERE device_address = %s", (address,))
                cursor.execute("DELETE FROM devices WHERE address = %s", (address,))
                if cursor.rowcount == 0:
                    raise HTTPException(status_code=404, detail="Device not found")
        finally:
            connection.close()
    else:
        original_count = len(devices)
        devices[:] = [device for device in devices if device["address"] != address]
        alerts[:] = [alert for alert in alerts if alert.get("device_address") != address]
        if len(devices) == original_count:
            raise HTTPException(status_code=404, detail="Device not found")

    return {"deleted": address}


@app.get("/alerts")
def list_alerts():
    if not use_database():
        return alerts

    connection = database_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, device_address, severity, message, created_at
                FROM alerts
                ORDER BY created_at DESC
                """
            )
            return [
                {
                    "id": id,
                    "device_address": address,
                    "severity": severity,
                    "message": message,
                    "created_at": created_at.isoformat(),
                }
                for id, address, severity, message, created_at in cursor.fetchall()
            ]
    finally:
        connection.close()


@app.post("/seed-demo")
def seed_demo():
    demo_devices = [
        {"name": "edge-sw-01", "address": "192.168.10.11", "description": "Cisco Catalyst access switch"},
        {"name": "core-rtr-01", "address": "192.168.10.1", "description": "Cisco core router"},
        {"name": "dist-sw-01", "address": "192.168.10.21", "description": "Cisco distribution switch"},
    ]

    if use_database():
        connection = database_connection()
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.executemany(
                    """
                    INSERT INTO devices (address, name, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (address)
                    DO UPDATE SET name = EXCLUDED.name,
                                  description = EXCLUDED.description
                    """,
                    [(device["address"], device["name"], device["description"])
                     for device in demo_devices],
                )
                cursor.execute("SELECT COUNT(*) FROM alerts")
                alert_count = cursor.fetchone()[0]
                if alert_count == 0:
                    cursor.executemany(
                        """
                        INSERT INTO alerts (device_address, severity, message)
                        VALUES (%s, %s, %s)
                        """,
                        [
                            ("192.168.10.11", "warning", "High interface utilization detected on Gi1/0/24"),
                            ("192.168.10.1", "critical", "BGP peer 10.255.0.2 is down"),
                            ("192.168.10.21", "info", "Configuration backup completed successfully"),
                        ],
                    )
        finally:
            connection.close()
    else:
        devices[:] = demo_devices
        alerts[:] = [
            {"id": 1, "device_address": "192.168.10.11", "severity": "warning", "message": "High interface utilization detected on Gi1/0/24"},
            {"id": 2, "device_address": "192.168.10.1", "severity": "critical", "message": "BGP peer 10.255.0.2 is down"},
            {"id": 3, "device_address": "192.168.10.21", "severity": "info", "message": "Configuration backup completed successfully"},
        ]

    return {"devices": len(demo_devices), "seeded": True}


@app.get("/ai-explainer")
def explain():
    return {
        "explanation": (
            "NetPulse monitors Cisco devices through SNMPv3 and stores the latest "
            "device inventory in PostgreSQL."
        )
    }
