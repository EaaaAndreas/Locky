import time

import bluetooth as bt
import struct
import machine
from machine import Pin, Timer
from neopixel import NeoPixel
from base import log
from base import ble_constants as bc
from micropython import schedule

if machine.reset_cause() == machine.DEEPSLEEP_RESET:
    log.write("Woke from deep sleep")
log.write("Running main")

DEVICE_ID = 101
_SERVICE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef0")
_COMMAND_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef1")
_STATE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef2")
_BATTERY_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef3")

# ======================================== Methods ========================================
board_led = NeoPixel(Pin(10), 1)

def led_on(rgb=(255,255,255)):
    log.write(f"LED ON: {rgb}" if any(rgb) else "LED OFF")
    board_led.fill(rgb)
    board_led.write()

def led_off():
    led_on((0,0,0))

# ======================================== BLE Init ========================================


log.write("Initializing BLE")

ble = bt.BLE()
ble.active(False)
time.sleep_ms(500)
ble.active(True)

service = (
    _SERVICE_UUID,
    (
        (_COMMAND_UUID, bt.FLAG_WRITE | bt.FLAG_NOTIFY),
        (_STATE_UUID, bt.FLAG_READ),
        (_BATTERY_UUID, bt.FLAG_NOTIFY)
    ),
)

((command_handle, state_handle, battery_handle),) = ble.gatts_register_services((service,))

log.write(
    "BLE Services Registered",
    "Service UUID:  %s" % _SERVICE_UUID,
    "Command UUID:  %s:%s" % (_COMMAND_UUID, command_handle),
    "State UUID:    %s:%s" % (_STATE_UUID, state_handle),
    "Battery UUID:  %s:%s" % (_BATTERY_UUID, battery_handle)
)

state = b"\xff\xff\xff"

def connection_timeout(t):
    log.write("CONNECTION TIMEOUT")
    if ble.active():
        ble.active(False)
    machine.deepsleep(2000)


timer = Timer(1)
timer.init(period=30_000, mode=Timer.ONE_SHOT, callback=connection_timeout)



def change_state(new_state:bytes):
    global state
    log.write("STATE CHANGE - Got state: %s" % new_state)
    if new_state == state:
        log.write("STATE CHANGE - Same state")
        return
    r,g,b = new_state
    rgb = (r, g, b)
    if all((0 <= c <=255 for c in rgb)):
        log.write("STATE CHANGE - Changing LED color: '(%d, %d, %d)'" % rgb)
        led_on(rgb)
    else:
        log.write(f"STATE CHANGE - Invalid state: {new_state}")
        return
    state = new_state


def bt_irq(event, data):
    global state
    log.write(f"BT IRQ - {bc.get_name("IRQ", event)}")

    if event == bc.IRQ_CENTRAL_CONNECT:
        log.write("BLE IRQ - Connected")

    elif event == bc.IRQ_CENTRAL_DISCONNECT:
        log.write("BLE IRQ - Disconnected")

    elif event == bc.IRQ_GATTS_READ_REQUEST:
        conn_handle, attr_handle = data
        log.write(f"BLE IRQ - read request")
        if attr_handle == state_handle:
            ble.gatts_write(state_handle, state)
        else:
            return 1


    elif event == bc.IRQ_GATTS_WRITE:
        conn_handle, attr_handle = data
        log.write(f"BLE IRQ - GATTS write", *data)
        if attr_handle == command_handle:
            value = ble.gatts_read(command_handle).strip()
            log.write(f"BLE IRQ - CMD: '{value}'")
            try:
                schedule(change_state, value)
            except RuntimeError:
                log.write(f"BLE IRQ - Scheduler full. Dropping command")

ble.irq(bt_irq)

def advertising_payload():
    name = "LOCK_%d" % DEVICE_ID

    payload = bytearray()

    # Flags
    payload += struct.pack("BB", 2, 0x01)
    payload += b"\x06"

    # Complete name
    name_bytes = name.encode()
    payload += struct.pack("BB", len(name_bytes) + 1, 0x09)
    payload += name_bytes

    return payload

def start_advertising(interval_us=100_000):
    payload = advertising_payload()
    log.write(f"BLE Advertising: '{payload}'")

    ble.gap_advertise(
        interval_us,
        payload
    )


led_on((255,255,255))

start_advertising()