print("MQTT - Initializing")
from machine import Pin
#import ble
from network import WLAN
import uasyncio as asyncio

l1_open = Pin(0, Pin.OUT, value=0)
l1_lock = Pin(2, Pin.OUT, value=0)
l2_open = Pin(3, Pin.OUT, value=0)
l2_lock = Pin(5, Pin.OUT, value=0)

try:
    from umqtt.simple import MQTTClient
except ImportError:
    try:
        print("MQTT - Installing umqtt library")
        import mip
        mip.install("umqtt.simple")
        from umqtt.simple import MQTTClient
        print("MQTT - Successfully installed umqtt library")
    except ImportError as e:
        print("MQTT - Failed to install umqtt library.")
        raise e

import ssl

# ── MQTT ──────────────────────────────────────────────────
MQTT_HOST  = "10.120.0.241"
MQTT_PORT  = 8883
MQTT_USER  = "controller"
with open(".env") as f:
    MQTT_PASS = f.readline().strip()
MQTT_TOPIC = b"locker/#"

mqtt_client = None

# ── MQTT callback ─────────────────────────────────────────
on_message = None

async def mqtt_init():
    global mqtt_client
    if not WLAN().isconnected():
        raise Exception("WLAN not connected!")
    if mqtt_client is not None:
        print("MQTT - Already connected to client", repr(mqtt_client))
        return
    print("MQTT - Connecting to broker")
    ssl_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    with open("ca.der", "rb") as f:
        ssl_ctx.load_verify_locations(cadata=f.read())
    print("MQTT", f"server: {MQTT_HOST}", f"port: {MQTT_PORT}", f"user: {MQTT_USER}", f"password: {MQTT_PASS}")
    mqtt_client = MQTTClient(
        client_id="controller",
        server=MQTT_HOST,
        port=MQTT_PORT,
        user=MQTT_USER,
        password=MQTT_PASS,
        ssl=ssl_ctx,
        keepalive=0,
    )
    try:
        mqtt_client.set_callback(on_message)
        mqtt_client.connect(timeout=5)
        mqtt_client.subscribe(MQTT_TOPIC)
        print("MQTT - Connected to broker on: " + MQTT_TOPIC.decode("utf-8"))
    except Exception as e:
        print("MQTT - Got exception while connecting:", str(e))
        mqtt_client = None

async def mqtt_task():
    while True:
        if mqtt_client is None:
            print("MQTT - Not connected to broker. Trying to connect")
            await mqtt_init()
            mqtt_client.check_msg()
        else:
            mqtt_client.check_msg()
            print("MQTT - Check message done")
        await asyncio.sleep_ms(200)


async def main():
    await asyncio.sleep(1)
    print("TEST - Running main loop")
    loop = asyncio.get_event_loop()
    loop.stop()
    #await log.start(loop)
    loop.create_task(mqtt_task())
    loop.run_forever()