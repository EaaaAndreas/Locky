import time
BOOT_TIME = time.time()

import network
import machine

wlan = network.WLAN(network.STA_IF)
wlan.active(True)

wlan.connect("ITEK 2nd", "2nd_Semester_E25")

tout = time.ticks_add(time.ticks_ms(), 30000)
while not wlan.isconnected():
    if time.ticks_ms() > tout:
        print("Connection failed")
        break

if wlan.isconnected():
    try:
        import aioble
    except ImportError:
        print("Installing aioble")
        import mip
        mip.install("aioble")


