"""Wanderpin - a free GPS location changer for iPhone (iOS 17+), built on pymobiledevice3.

Run:  python server.py   then open http://127.0.0.1:8765
"""
import asyncio
import logging
import math
import webbrowser
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

from pymobiledevice3.exceptions import AlreadyMountedError
from pymobiledevice3.lockdown import create_using_usbmux
from pymobiledevice3.remote.userspace_tunnel import UserspaceRsdTunnel
from pymobiledevice3.services.amfi import AmfiService
from pymobiledevice3.services.dvt.instruments.dvt_provider import DvtProvider
from pymobiledevice3.services.dvt.instruments.location_simulation import LocationSimulation
from pymobiledevice3.services.mobile_image_mounter import auto_mount

PORT = 8765
HERE = Path(__file__).parent
log = logging.getLogger("wanderpin")


class Phone:
    """Holds one live connection to the iPhone. iOS drops the fake location when it closes."""

    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self.stack: Optional[AsyncExitStack] = None
        self.sim: Optional[LocationSimulation] = None
        self.info: dict = {}
        self.position: Optional[tuple[float, float]] = None  # what we last sent
        self.walk_task: Optional[asyncio.Task] = None
        self.walk_state: dict = {"active": False}
        self.last_error: Optional[str] = None

    @property
    def connected(self) -> bool:
        return self.sim is not None

    async def _close(self) -> None:
        stack, self.stack, self.sim = self.stack, None, None
        if stack:
            try:
                await asyncio.wait_for(stack.aclose(), timeout=5)
            except Exception:
                log.debug("close failed", exc_info=True)

    async def connect(self) -> None:
        async with self.lock:
            await self._connect_locked()

    async def _connect_locked(self) -> None:
        await self._close()
        try:
            lockdown = await create_using_usbmux(autopair=True)
        except Exception as e:
            raise RuntimeError(
                "No iPhone found. Plug it in with a USB cable, unlock it and tap 'Trust This Computer'."
            ) from e
        try:
            self.info = {
                "name": lockdown.display_name or lockdown.short_info.get("DeviceName", "iPhone"),
                "ios": lockdown.product_version,
                "udid": lockdown.udid,
            }
            try:
                dev_mode = await lockdown.get_developer_mode_status()
            except Exception:
                dev_mode = True  # unknown - try anyway
            if not dev_mode:
                try:
                    await AmfiService(lockdown).reveal_developer_mode_option_in_ui()
                except Exception:
                    pass
                raise RuntimeError(
                    "Developer Mode is off. On the iPhone open Settings > Privacy & Security > "
                    "Developer Mode, turn it on, let it restart, then confirm 'Turn On'. Then press Connect again."
                )
        finally:
            await lockdown.close()

        stack = AsyncExitStack()
        try:
            rsd = await stack.enter_async_context(UserspaceRsdTunnel(serial=self.info["udid"]))
            try:
                await auto_mount(rsd)
            except AlreadyMountedError:
                pass
            dvt = await stack.enter_async_context(DvtProvider(rsd))
            self.sim = await stack.enter_async_context(LocationSimulation(dvt))
            self.stack = stack
            self.last_error = None
        except Exception:
            await stack.aclose()
            raise

    async def _send(self, lat: float, lon: float) -> None:
        """Send a location, reconnecting once if the link dropped."""
        async with self.lock:
            for attempt in (1, 2):
                try:
                    if not self.connected:
                        await self._connect_locked()
                    await self.sim.set(lat, lon)
                    self.position = (lat, lon)
                    return
                except Exception as e:
                    log.warning("set location failed (attempt %d): %s", attempt, e)
                    await self._close()
                    if attempt == 2:
                        raise

    async def teleport(self, lat: float, lon: float) -> None:
        await self.stop_walk()
        await self._send(lat, lon)

    async def reset(self) -> None:
        await self.stop_walk()
        async with self.lock:
            if self.sim:
                try:
                    await self.sim.clear()
                except Exception:
                    log.debug("clear failed", exc_info=True)
            await self._close()
            self.position = None

    async def stop_walk(self) -> None:
        task, self.walk_task = self.walk_task, None
        if task and not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass
        self.walk_state = {"active": False}

    async def start_walk(self, points: list[tuple[float, float]], kmh: float, loop: bool) -> None:
        await self.stop_walk()
        if not self.connected:
            async with self.lock:
                await self._connect_locked()
        self.walk_task = asyncio.create_task(self._walk(points, kmh, loop))

    async def _walk(self, points, kmh, loop) -> None:
        step_s = 1.0
        metres_per_tick = kmh / 3.6 * step_s
        self.walk_state = {"active": True, "kmh": kmh, "loop": loop, "done_m": 0.0,
                           "total_m": _path_length(points)}
        try:
            while True:
                for (a, b) in zip(points, points[1:]):
                    seg = _dist(a, b)
                    n = max(1, int(seg / metres_per_tick))
                    for i in range(1, n + 1):
                        t = i / n
                        lat = a[0] + (b[0] - a[0]) * t
                        lon = a[1] + (b[1] - a[1]) * t
                        await self._send(lat, lon)
                        self.walk_state["done_m"] += seg / n
                        await asyncio.sleep(step_s)
                if not loop:
                    break
                points = points[::-1]  # walk back the way we came
                self.walk_state["done_m"] = 0.0
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self.last_error = f"Route stopped: {e}"
            log.exception("walk failed")
        finally:
            self.walk_state["active"] = False


def _dist(a, b) -> float:
    """Metres between two (lat, lon) points (haversine)."""
    r = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def _path_length(points) -> float:
    return sum(_dist(a, b) for a, b in zip(points, points[1:]))


phone = Phone()
app = FastAPI(title="Wanderpin", docs_url=None, redoc_url=None, openapi_url=None)

# Only this computer's own Wanderpin page may use the API. This blocks other websites open in
# your browser from controlling the phone or reading its info (cross-site requests and
# "DNS rebinding" tricks), even though the server is already unreachable from the network.
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ALLOWED_ORIGINS = {f"http://{h}" for h in ALLOWED_HOSTS}


@app.middleware("http")
async def only_local_page(request: Request, call_next):
    if request.headers.get("host", "") not in ALLOWED_HOSTS:
        return PlainTextResponse("Forbidden", status_code=403)
    if request.method != "GET":
        origin = request.headers.get("origin")
        if origin is not None and origin not in ALLOWED_ORIGINS:
            return PlainTextResponse("Forbidden", status_code=403)
        # Browsers can't send this header cross-site without asking first, so it proves the
        # request came from our own page.
        if request.headers.get("x-wanderpin") != "1":
            return PlainTextResponse("Forbidden", status_code=403)
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    # OpenStreetMap refuses map tiles without a Referer. This sends only "http://127.0.0.1:8765/".
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


class Point(BaseModel):
    lat: float
    lon: float


class Route(BaseModel):
    points: list[Point]
    kmh: float = 5.0
    loop: bool = False


def _check(lat: float, lon: float) -> None:
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(400, "Coordinates out of range")


async def _run(coro):
    try:
        return await coro
    except HTTPException:
        raise
    except Exception as e:
        phone.last_error = str(e)
        raise HTTPException(500, str(e) or e.__class__.__name__)


@app.get("/")
async def index():
    return FileResponse(HERE / "index.html")


@app.get("/api/status")
async def status():
    return {
        "connected": phone.connected,
        "device": phone.info if phone.connected else None,
        "position": phone.position,
        "walk": phone.walk_state,
        "error": phone.last_error,
    }


@app.post("/api/connect")
async def connect():
    await _run(phone.connect())
    return await status()


@app.post("/api/teleport")
async def teleport(p: Point):
    _check(p.lat, p.lon)
    await _run(phone.teleport(p.lat, p.lon))
    return await status()


@app.post("/api/walk")
async def walk(r: Route):
    pts = [(p.lat, p.lon) for p in r.points]
    if len(pts) < 2:
        raise HTTPException(400, "A route needs at least two points")
    for lat, lon in pts:
        _check(lat, lon)
    if not (0.5 <= r.kmh <= 300):
        raise HTTPException(400, "Speed must be between 0.5 and 300 km/h")
    await _run(phone.start_walk(pts, r.kmh, r.loop))
    return await status()


@app.post("/api/stop")
async def stop():
    await phone.stop_walk()
    return await status()


@app.post("/api/reset")
async def reset():
    await _run(phone.reset())
    return await status()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(f"\n  Wanderpin is running.  Open http://127.0.0.1:{PORT}  (close this window to stop)\n")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
