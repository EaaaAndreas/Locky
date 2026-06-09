print("Running main")
import asyncio
import ble
import mqtt_async
from machine import Pin



l1_open = Pin(0, Pin.OUT, value=0)
l1_close = Pin(2, Pin.OUT, value=0)
l2_open = Pin(3, Pin.OUT, value=0)
l2_close = Pin(5, Pin.OUT, value=0)


btn_1 = Pin(6, Pin.IN, Pin.PULL_UP)
btn_2 = Pin(7, Pin.IN, Pin.PULL_UP)

def on_message(topic:bytes, msg:bytes):
    print(f"MQTT - Got message '{topic}' : '{msg}'")
    name = topic.split(b"/")[1]
    print(msg, type(msg))
    cmd = b'1' if msg == b"open" else b'0'
    print(msg, cmd)
    if name in ble.lock_states.keys():
        ble.lock_states[name].command = cmd
    else:
        device = ble.Device(name)
        device.command = cmd
        ble.lock_states[name] = device
    print("MQTT - command verify:", ble.lock_states[name].command)
    if name == b'locker_nr02':
        if cmd == b"1":
            l1_open.on()
            l1_close.off()
        elif cmd == b"0":
            l1_open.off()
            l1_close.on()
    elif name == b'locker_nr03':
        if cmd == b"1":
            l2_open.on()
            l2_close.off()
        elif cmd == b"0":
            l2_open.off()
            l2_close.on()

mqtt_async.on_message = on_message

async def main():
    print("Starting loop")
    event_loop = asyncio.get_event_loop()
    event_loop.stop()
    event_loop.create_task(ble.ble_loop())
    event_loop.create_task(mqtt_async.mqtt_task())
    print("All tasks created")
    event_loop.run_forever()

try:
    asyncio.run(main())
finally:
    loop = asyncio.get_event_loop()
    loop.stop()
    loop.close()