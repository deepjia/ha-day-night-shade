"""Opening exposes glass. Tilt is the night fraction of the remaining fabric."""
from homeassistant.components.cover import CoverDeviceClass, CoverEntity, CoverEntityFeature as F
from .controller import ShadeEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ShadeCover(entry.runtime_data)])


class ShadeCover(ShadeEntity, CoverEntity):
    _attr_name = None
    _attr_device_class = CoverDeviceClass.CURTAIN
    _attr_open_tilt_position = 0
    _attr_closed_tilt_positions = [100]

    def __init__(self, controller):
        super().__init__(controller, "cover")
        self._attr_supported_features = (
            F.OPEN | F.CLOSE | F.SET_POSITION | F.OPEN_TILT | F.CLOSE_TILT | F.SET_TILT_POSITION
        )
        if all((s := controller.hass.states.get(e)) and
               s.attributes.get("supported_features", 0) & F.STOP for e in controller.sources):
            self._attr_supported_features |= F.STOP | F.STOP_TILT

    @property
    def current_cover_position(self):
        return self.ctrl.bottom

    @property
    def current_cover_tilt_position(self):
        return self.ctrl.shade

    @property
    def is_closed(self):
        return self.ctrl.bottom == 0 if self.available else None

    @property
    def extra_state_attributes(self):
        return {"tilt_source": "memory" if self.ctrl.cfg["memory"] or self.ctrl.bottom == 100 else "rails"}

    async def async_open_cover(self, **kwargs):
        await self.ctrl.move(opening=100)

    async def async_close_cover(self, **kwargs):
        await self.ctrl.move(opening=0)

    async def async_set_cover_position(self, **kwargs):
        await self.ctrl.move(opening=kwargs["position"])

    async def async_set_cover_tilt_position(self, **kwargs):
        await self.ctrl.move(shade=kwargs["tilt_position"])

    async def async_open_cover_tilt(self, **kwargs):
        await self.ctrl.move(shade=0)

    async def async_close_cover_tilt(self, **kwargs):
        await self.ctrl.move(shade=100)

    async def async_stop_cover(self, **kwargs):
        await self.ctrl.stop()

    async_stop_cover_tilt = async_stop_cover

    async def async_calibrate(self, shade):
        await self.ctrl.calibrate(shade)
