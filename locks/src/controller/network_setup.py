from werkzeug.debug import tbtools

from base import log
import asyncio
import network

wlan = network.WLAN(network.STA_IF)

async def connect(ssid:str, password:str|None=None, bssid:bytes|None=None, timeout_s:int=30) -> bool:
    global wlan
    wlan.active(True)
    scan = [ap[0] for ap in wlan.scan()]
    if ssid not in scan:
        log.write(f"NETWORK CONNECT - Couldn't find accesspoint for '{ssid}'")
        return False
    wlan.connect(ssid, password, bssid=bssid)
    try:
        async with asyncio.timeout(timeout_s):
            while not wlan.isconnected():
                await asyncio.sleep_ms(100)
    except asyncio.TimeoutError:
        wlan.active(False)
        log.write(f"NETWORK CONNECT - Timed out while connecting to '{ssid}", wlan.ipconfig("addr4"))
        return False
    log.write(f"NETWORK CONNECT - Successfully connected to '{ssid}'")
    return True
