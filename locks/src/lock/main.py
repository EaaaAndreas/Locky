import machine
import sys

LED_PIN = 10
PWM_PIN = 0
BATTERY_PIN = 2 # ADC_PIN
BATTERY_R_1 = 1000
BATTERY_R_2 = 9000

import time

import bluetooth as bt
import struct
from machine import Pin, Timer, PWM, deepsleep, ADC, soft_reset
from neopixel import NeoPixel
from base import ble_constants as bc
from micropython import schedule


led = NeoPixel(Pin(LED_PIN, Pin.OUT), 1)

debug_pin = Pin(0, Pin.IN, Pin.PULL_UP)
if debug_pin.value() == 0:
    print("Debug pin enabled")
    led.fill((50,50,50))
    led.write()
    raise KeyboardInterrupt

print("="*100)
print("Running main")

with open("/device_name", "rb") as f:
    DEVICE_NAME = f.read()

_SERVICE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef0")
_COMMAND_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef1")
_STATE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef2")
_BATTERY_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef3")

# ======================================== BLE Init ========================================

print("Initializing BLE")

ble = bt.BLE()
print("BLE_STATE:", ble.active())
time.sleep_ms(50)
if not ble.active():
    ble.active(True)

service = (
    _SERVICE_UUID,
    (
        (_COMMAND_UUID, bt.FLAG_WRITE | bt.FLAG_NOTIFY),
        (_STATE_UUID, bt.FLAG_READ),
        (_BATTERY_UUID, bt.FLAG_READ)
    ),
)

((command_handle, state_handle, battery_handle),) = ble.gatts_register_services((service,))

print(
    "BLE Services Registered",
    "Service UUID:  %s" % _SERVICE_UUID,
    "Command UUID:  %s:%s" % (_COMMAND_UUID, command_handle),
    "State UUID:    %s:%s" % (_STATE_UUID, state_handle),
    "Battery UUID:  %s:%s" % (_BATTERY_UUID, battery_handle),
    sep="\n\t"
)

# ==================== Motor ====================

pwm = PWM(PWM_PIN)

state:bytes = b'0'

def set_state(new_state:bytes, save=True):
    global state
    print("Setting state: ", new_state)
    if state is not b'':
        if new_state == b'1':
            print("New state green!")
            pwm.init(freq=50, duty_u16=4000)
            pwm.duty_u16(0)
            led[0] = (0,100,0)
            led.write()
        elif new_state == b'0':
            print("New state red!")
            pwm.init(freq=50, duty_u16=0)
            led[0] = (100,0,0)
            led.write()
        if save:
            state = new_state
            print("Saving state:", state)
            with open("/state", "wb") as f:
                f.write(state)
            with open("/state", "rb") as f:
                print("State verify:", f.read())
        ble.gatts_write(state_handle, struct.pack("B", int(state)))

print("Reading state")
try:
    with open("/state", "rb") as f:
        state = f.read()
    state = state if state in (b'0', b'1') else b'0'
    set_state(state, False)
except OSError:
    print("State file not found. Making new")
    set_state(b'0')

# ==================== Battery ====================
def read_battery():
    adc = ADC(BATTERY_PIN)
    val = adc.read_uv() * BATTERY_R_1 / (BATTERY_R_1 + BATTERY_R_2)
    return struct.pack("<h", int(val))

# ==================== Timeout ====================

timer = Timer(1)

def go_sleep():
    if ble.active():
        ble.gap_advertise(0)
    time.sleep_ms(50)
    pwm.deinit()
    print("Stopping timer")
    timer.deinit()
    print("Deactivating LED")
    #led.fill((20,0,20))
    #led.write()
    #print("Setting wake timer")
    #timer.init(period=500, mode=Timer.ONE_SHOT, callback=lambda _: machine.reset())
    print("Sleeping")
    deepsleep(2000)


def connection_timeout(t):
    print("CONNECTION TIMEOUT")
    go_sleep()

timer.init(period=20000, mode=Timer.ONE_SHOT, callback=connection_timeout)

# ==================== BLE IRQ ====================

def bt_irq(event, data):
    print(f"BT IRQ - {bc.get_name("IRQ", event)}")

    if event == bc.IRQ_CENTRAL_CONNECT:
        print("BLE IRQ - Connected")
        timer.deinit()
        timer.init(period=120_000, mode=Timer.ONE_SHOT, callback=connection_timeout)
        schedule(lambda _: ble.gatts_write(battery_handle, read_battery()), ())
        ble.gap_advertise(0)
    elif event == bc.IRQ_CENTRAL_DISCONNECT:
        print("BLE IRQ - Disconnected")
        go_sleep()

    elif event == bc.IRQ_GATTS_READ_REQUEST:
        conn_handle, attr_handle = data
        print(f"BLE IRQ - read request")
        if attr_handle == state_handle:
            print("BLE IRQ - Read state")
            #ble.gatts_write(state_handle, state)
            #return 0
        elif attr_handle == battery_handle:
            print("BLE IRQ - Read battery")
            #ble.gatts_write(battery_handle, b'42')
            #return 0
        else:
            pass
            #return 1

    elif event == bc.IRQ_GATTS_WRITE:
        conn_handle, attr_handle = data
        print("BLE IRQ - GATTS write", *data, sep="\n\t")
        if attr_handle == command_handle:
            value = struct.unpack("B", ble.gatts_read(command_handle))[0]
            value = b'1' if value == 1 else b'0'
            print(f"BLE IRQ - CMD: '{value}'")
            try:
                schedule(set_state, value)
            except RuntimeError:
                print(f"BLE IRQ - Scheduler full. Dropping command")
    else:
        print("UNCAUGHT BLE IRQ:", bc.get_name("BLE IRQ", event), sep="\n\t")
    #return None
ble.irq(bt_irq)

def advertising_payload():
    payload = bytearray()

    # Flags
    payload += struct.pack("BB", 2, 0x01)
    payload += b"\x06"

    # Complete name
    name_bytes = DEVICE_NAME
    payload += struct.pack("BB", len(name_bytes) + 1, 0x09)
    payload += name_bytes

    return payload

def start_advertising(interval_us=100_000):
    payload = advertising_payload()
    print(f"BLE Advertising: '{payload}'")

    ble.gap_advertise(
        interval_us,
        payload,
        connectable=True
    )
try:
    start_advertising()
except:
    timer.deinit()
