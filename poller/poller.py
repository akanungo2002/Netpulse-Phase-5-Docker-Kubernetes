import asyncio
import os
import time

import requests
from pysnmp.hlapi.asyncio import (
    SnmpEngine,
    UsmUserData,
    UdpTransportTarget,
    ContextData,
    ObjectType,
    ObjectIdentity,
    getCmd,
)


target = os.environ["SNMP_TARGET"]
username = os.environ["SNMP_USER"]
auth_key = os.environ["SNMP_AUTH_KEY"]
api_url = os.getenv("BACKEND_URL", "http://netpulse-backend:8000")


async def collect_once():
    transport = UdpTransportTarget((target, 161), timeout=2, retries=1)
    error, status, index, bindings = await getCmd(
        SnmpEngine(),
        UsmUserData(username, authKey=auth_key),
        transport,
        ContextData(),
        ObjectType(ObjectIdentity("SNMPv2-MIB", "sysName", 0)),
        ObjectType(ObjectIdentity("SNMPv2-MIB", "sysDescr", 0)),
    )
    if error:
        raise RuntimeError(str(error))
    if status:
        raise RuntimeError(str(status))
    values = [str(item[1]) for item in bindings]
    requests.post(
        f"{api_url}/devices",
        json={"name": values[0], "address": target, "description": values[1]},
        timeout=5,
    ).raise_for_status()
    print(f"Collected {values[0]} ({target})", flush=True)


def collect():
    asyncio.run(collect_once())


while True:
    try:
        collect()
    except Exception as exc:
        print(f"Collection failed: {exc}", flush=True)
    time.sleep(int(os.getenv("POLL_INTERVAL", "60")))
