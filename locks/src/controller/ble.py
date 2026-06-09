print("BLE version 001")
import sys
sys.path.append("")
import time
import asyncio
import aioble
import bluetooth as bt
import struct

command_event = asyncio.Event()

CHECK_BATTERY_CADENCE_S = 120
CHECK_STATE_CADENCE_S = 60

class Device:
    __battery = 0
    __battery_timeout = None
    __state = None
    __state_timeout = None
    __command = 0
    has_new_command = False
    def __init__(self, name:bytes):
        self.name = name

    @property
    def battery(self):
        return self.__battery

    @battery.setter
    def battery(self, value):
        __battery = value
        __battery_timeout = time.time() + CHECK_BATTERY_CADENCE_S

    @property
    def battery_outdated(self):
        return self.__battery_timeout is None or time.time() > self.__battery_timeout

    @property
    def current_state(self):
        return self.__state

    @current_state.setter
    def current_state(self, value):
        self.__state = value
        self.__state_timeout = time.time() + CHECK_STATE_CADENCE_S

    @property
    def state_outdated(self):
        return self.__state_timeout is None or time.time() > self.__state_timeout

    @property
    def command(self):
        return self.__command

    @command.setter
    def command(self, value):
        self.__command = value
        self.__state_timeout = None

lock_states:dict[bytes, Device] = {}

_SERVICE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef0")
_COMMAND_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef1")
_STATE_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef2")
_BATTERY_UUID = bt.UUID("12345678-1234-5678-1234-56789abcdef3")


async def find_lock() -> tuple[Device,tuple]|tuple[None,None]:
    async with aioble.scan(5000, interval_us=30_000, window_us=30_000, active=True) as scanner:
        async for result in scanner:
            if result.name() and result.name().startswith("locker_nr"):
                name:str = result.name()
                name = name.strip()
                name:bytes = name.encode("utf-8")
                print(lock_states)
                if name in lock_states.keys():
                    lock = lock_states[name]
                    print(f"Found device: {lock.name}", f"saved_state: {lock.current_state}", f"saved_battery: {lock.battery}", f"command: {lock.command}", sep="\n\t")
                    # Sort out devices that are up to date
                    if lock.command != lock.current_state or lock.state_outdated or lock.battery_outdated:
                        return lock, result.device
                else:
                    print("New ")
                    lock = Device(name)
                    lock_states[name] = lock
                    return lock, result.device
        return None, None

async def main():
    # Scan for devices
    print("BLE - Running task")
    lock, device = await find_lock()
    if not device:
        print("BLE - No devices found")
        return
    lock_name = lock.name
    # Connect to device
    try:
        print("BLE - Connecting to", lock_name)
        connection = await device.connect()
    except asyncio.TimeoutError:
        print("BLE - Timeout during connection")
        return

    # Discover device services and characteristics
    async with connection:
        if lock_name not in lock_states.keys():
            lock_states[lock_name] = Device(lock_name)
        lock = lock_states[lock_name]
        try:
            # Discover service
            print(f"BLE - Discovering device '{lock.name}' services")
            lock_service = await connection.service(_SERVICE_UUID)
            print(f"BLE - Found lock service '{lock_service}'")

            # Write state
            if lock.command != lock.current_state:
                print(f"BLE - Sending command '{lock.command}' to device '{lock.name}'")
                command_char = await lock_service.characteristic(_COMMAND_UUID)
                cmd = struct.pack("B", int(lock.command))
                await command_char.write(cmd)

            # Read state
            if lock.state_outdated:
                print(f"BLE - Updating state of device 'lock.name'")
                state_char = await lock_service.characteristic(_STATE_UUID)
                s = await state_char.read()
                try:
                    s = struct.unpack("B", s)[0]
                    print(f"BLE - Got state: '{s}' for device '{lock.name}'")
                    lock.current_state = s
                except:
                    print(f"BLE - Could not read state '{s}' for device '{lock.name}'")

            # Read battery
            if lock.battery_outdated:
                print(f"BLE - Updating battery of device '{lock.name}'")
                battery_char = await lock_service.characteristic(_BATTERY_UUID)
                s = await battery_char.read()
                print(s, type(s))
                try:
                    s = struct.unpack("<h", s)[0]
                    print(f"BLE - Got battery '{s}' for device '{lock.name}'")
                    lock.battery = s
                except ValueError:
                    print(f"BLE Could not read battery status '{s}' for device '{lock.name}'")


        except asyncio.TimeoutError:
            print(f"Connection timeout to '{lock.name}'")

        #Disconnect
        if connection.is_connected():
            print(f"BLE - Disconnecting from device '{lock_name}'")
            connection.disconnect()

async def ble_loop():
    while True:
        await main()
        await asyncio.sleep_ms(100)