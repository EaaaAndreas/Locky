import sys
import ntptime
import utime as time
import uasyncio as asyncio

_time_init = time.ticks_ms()
_time_synced = False

__logfile = "/log.txt"

_queue = []
_write_event = asyncio.Event()
_empty_event = asyncio.Event()

def _get_timestamp():
    if _time_synced:
        return "%d/%d/%d %d:%d:%d" % time.gmtime()[:6]
    else:
        return str(time.ticks_ms()) + "ms"

def write(*data, sep="\n\t"):
    _queue.append((data, _get_timestamp(), sep))
    _write_event.set()

async def sync_time():
    global _time_synced
    if _time_synced:
        return

    ntptime.host = "pool.ntp.org"

    for _ in range(5):
        try:
            ntptime.settime()
            _time_synced = True
            return
        except Exception as e:
            await write("NTP failed:", str(e))

async def write_task():
    while True:
        await _write_event.wait()
        _write_event.clear()
        with open(__logfile, "a") as f:
            while _queue:
                data, timestamp, sep = _queue.pop(0)
                msg = f"[{timestamp}] {sep.join(data)}\n"
                f.write(msg)
                sys.stdout.write(msg)
        if len(_queue) == 0:
            _empty_event.set()
        await asyncio.sleep_ms(100)

async def wait_empty_queue(wait_ms=5000):
    while True:
        try:
            await asyncio.wait_for_ms(_write_event.wait(), timeout=wait_ms)
        except asyncio.TimeoutError:
            return

def _finish_write(wait_ms=5000):
    loop = asyncio.get_event_loop()
    loop.run_until_complete(wait_empty_queue(wait_ms))
    loop.stop()
    loop.close()


if __name__ == "__main__":
    write("Hello, world!")
    loop = asyncio.get_event_loop()
    loop.create_task(write_task())
    _finish_write(0)