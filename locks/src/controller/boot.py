import time
BOOT_TIME = time.time()
import machine
import sys
print("BOOT - Starting boot...")
led = machine.Pin("LED", machine.Pin.OUT, value=0)
btn = machine.Pin(7, machine.Pin.IN, machine.Pin.PULL_UP)

import network
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
if not wlan.isconnected():
    #wlan.connect("HoloNet", "C-3PO_BabyYoda")
    wlan.connect("ITEK 2nd", "2nd_Semester_E25")
    tout = time.ticks_add(time.ticks_ms(), 5000)
    while not wlan.isconnected():
        if time.ticks_ms() > tout:
            print("BOOT - Connection timed out.")
            sys.exit()
        machine.idle()

if wlan.isconnected():
    print("BOOT NETWORK - Connected to WLAN: %s : %s" % wlan.ipconfig("addr4"))
    print("BOOT - Boot successful")
    # Check if usb connected
    sie_status = machine.mem32[0x50110000 + 0x50]
    if bool(sie_status & 0x100000):
        print("BOOT - No usb detected. Running main.")
        led.on()
        if btn.value() == 1:
            import run
        else:
            print("REPL-button pressed")
    else:
        print(" BOOT - Detected usb-connection. Exiting to repl.")
        led.on()
        if btn.value() == 1:
            import run
        else:
            print("REPL-button pressed")
else:
    print("BOOT - Booted without network")

led.on()
