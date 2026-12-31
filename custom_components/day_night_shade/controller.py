"""One command queue and one source of state for both entities."""
import asyncio
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo, Entity
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store

from . import DOMAIN
from .model import axis, measured, percent, plan


class Controller:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.cfg = entry.options
        self.sources = [self.cfg[k] for k in ("middle", "bottom")]
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.listeners = set()
        self.lock = asyncio.Lock()
        self.pending = {}
        self.generation = 0
        self.stopped = False
        self.estimated = True
        self.saved = 50
        self.bottom = None
        self.shade = 50

    async def start(self):
        data = await self.store.async_load() or {}
        if data.get("sources") == self.sources:
            self.saved = data["shade"]
            self.estimated = data["estimated"]
        self.unsubscribe = async_track_state_change_event(self.hass, self.sources, self.refresh)
        self.refresh()

    async def close(self):
        self.unsubscribe()
        self.stopped = True
        self.cancel()
        async with self.lock:
            await self.store.async_save(self.snapshot())

    def snapshot(self):
        return {"shade": self.saved, "estimated": self.estimated, "sources": self.sources}

    def remember(self, shade, estimated):
        if (self.saved, self.estimated) != (shade, estimated):
            self.saved, self.estimated = shade, estimated
            self.store.async_delay_save(self.snapshot, 2)

    def source(self, key):
        state = self.hass.states.get(self.cfg[key])
        if not state or state.state in ("unknown", "unavailable"):
            raise ValueError(key)
        if key == "middle" and self.cfg["memory"]:
            return None
        return axis(state.attributes.get("current_position"), self.cfg["invert_" + key])

    @callback
    def refresh(self, event=None):
        try:
            middle = self.source("middle")
            self.bottom = self.source("bottom")
        except (TypeError, ValueError):
            self.bottom = None
        else:
            self.shade = measured(self.bottom, middle, self.saved)
            # Preserve the mix when both rails converge at the top.
            if middle is not None and self.bottom < 100 and middle >= self.bottom and not self.lock.locked():
                self.remember(self.shade, False)
        for notify in tuple(self.listeners):
            notify()

    def cancel(self):
        self.generation += 1
        self.pending.clear()

    async def send(self, key, value):
        await self.hass.services.async_call(
            "cover", "set_cover_position",
            {"entity_id": self.cfg[key], "position": axis(value, self.cfg["invert_" + key])},
            blocking=True,
        )

    async def move(self, opening=None, shade=None):
        if self.stopped:
            raise HomeAssistantError("Shade unloaded")
        if opening is not None:
            self.pending["opening"] = percent(opening)
        if shade is not None:
            self.pending["shade"] = percent(shade)
        self.generation += 1
        ticket = self.generation
        await asyncio.sleep(0.35)
        async with self.lock:
            if ticket != self.generation:
                return
            request, self.pending = self.pending, {}
            self.refresh()
            if self.bottom is None:
                raise HomeAssistantError("Rail position unavailable")
            goal = request.get("opening", self.bottom)
            mix = request.get("shade", self.shade)
            try:
                for key, target in plan(self.bottom, goal, mix):
                    if ticket != self.generation:
                        return
                    await self.send(key, target)
                if ticket == self.generation:
                    self.remember(mix, self.cfg["memory"])
            finally:
                self.refresh()

    async def stop(self):
        self.cancel()
        async with self.lock:
            if self.stopped:
                return
            await self.hass.services.async_call(
                "cover", "stop_cover", {"entity_id": self.sources}, blocking=True
            )
            self.refresh()

    async def calibrate(self, shade):
        if not self.cfg["memory"] or self.lock.locked() or self.pending or self.stopped:
            raise HomeAssistantError("Calibration requires an idle shade in memory mode")
        self.remember(percent(shade), True)
        self.refresh()
        await self.store.async_save(self.snapshot())


class ShadeEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, controller, key):
        self.ctrl = controller
        entry = controller.entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title,
            model="Day Night Shade", manufacturer="Day Night Shade",
        )

    @property
    def available(self):
        return self.ctrl.bottom is not None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        notify = self.async_write_ha_state
        self.ctrl.listeners.add(notify)
        self.async_on_remove(lambda: self.ctrl.listeners.discard(notify))
