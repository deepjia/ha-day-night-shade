"""Named presets, with stable option values for automations."""
from homeassistant.components.select import SelectEntity
from .controller import ShadeEntity
from .model import MODES, mode, preset


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ShadeMode(entry.runtime_data)])


class ShadeMode(ShadeEntity, SelectEntity):
    _attr_icon = "mdi:window-shutter-cog"
    _attr_translation_key = "mode"

    def __init__(self, controller):
        super().__init__(controller, "mode")
        self._attr_options = list(MODES[controller.cfg["language"]])
        self.mixed = controller.cfg.get("mixed", 50)
        self.partial = controller.cfg["vent"]

    @property
    def extra_state_attributes(self):
        return {
            "shade_presets": self.options[:5],
            "mixed_shade": self.mixed,
            "partial_opening": self.partial,
        }

    @property
    def current_option(self):
        if not self.available:
            return None
        return self.options[mode(self.ctrl.bottom, self.ctrl.shade, self.partial, self.mixed)]

    async def async_select_option(self, option):
        index = self.options.index(option)
        if index < 5:
            await self.ctrl.move(*preset(index, self.partial, self.mixed))
