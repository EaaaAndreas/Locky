import sys

sys.path.append("")


from micropython import const

import asyncio
import aioble
import bluetooth as bt

import random
import struct

_SERVICE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef0")
_COMMAND_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef1")
_STATE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef2")
_BATTERY_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef3")


async def find_lock():
    async with aioble.scan(5000, interval_us=30_000, window_us=30_000, active=True) as scanner:
        async for result in scanner:
            if result.name() and result.name().startswith("LOCK"):
                    return result.device
        return None

async def main():
    device = await find_lock()
    if not device:
        print("No devices found")
        return

    try:
        print("Connecting to", device)
        connection = await device.connect()
    except asyncio.TimeoutError:
        print("Timeout during connection")
        return
    async with connection:
        try:
            lock_service = await connection.service(_SERVICE_UUID)
            print(lock_service)
            command_characteristic = await lock_service.characteristic(_COMMAND_UUID)
            state_characteristic = await lock_service.characteristic(_STATE_UUID)
            print(state_characteristic)
        except asyncio.TimeoutError:
            print("Timeout discovering services/characteristics")
            return
        if connection.is_connected():
            lock_state = await state_characteristic.read()
            print("Lock state:", lock_state)
            await asyncio.sleep_ms(1000)
            await command_characteristic.write(b"\xff\x00\x00")
            await asyncio.sleep_ms(1000)
            await state_characteristic.read()
            await asyncio.sleep_ms(1000)

asyncio.run(main())