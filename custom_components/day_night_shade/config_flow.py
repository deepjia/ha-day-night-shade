"""Pair two absolute-position cover entities without moving either rail."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.cover import CoverEntityFeature
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

from . import DOMAIN


def schema(values, initial):
    cover = selector.EntitySelector(selector.EntitySelectorConfig(domain="cover"))
    fields = {}
    if initial:
        fields[vol.Required("name", default="Day Night Shade")] = vol.All(
            str, vol.Strip, vol.Length(min=1)
        )
    for key in ("middle", "bottom"):
        fields[vol.Required(key, **({"default": values[key]} if key in values else {}))] = cover
    for key in ("invert_middle", "invert_bottom", "memory"):
        fields[vol.Required(key, default=values.get(key, False))] = bool
    fields[vol.Required("mixed", default=values.get("mixed", 50))] = vol.All(
        vol.Coerce(int), vol.Range(min=5, max=95)
    )
    # Retain the original storage key for existing installations.
    fields[vol.Required("vent", default=values.get("vent", 74))] = vol.All(
        vol.Coerce(int), vol.Range(min=5, max=95)
    )
    fields[vol.Required("language", default=values.get("language", "en"))] = vol.In(["en", "zh"])
    return vol.Schema(fields)


def validate(hass, data, exclude=None):
    pair = {data["middle"], data["bottom"]}
    if len(pair) != 2:
        return "same"
    registry = er.async_get(hass)
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.entry_id != exclude and pair.intersection(
            entry.options[k] for k in ("middle", "bottom")
        ):
            return "used"
    for entity_id in pair:
        entity = registry.async_get(entity_id)
        if entity and entity.platform == DOMAIN:
            return "recursive"
        state = hass.states.get(entity_id)
        if not state or not state.attributes.get("supported_features", 0) & CoverEntityFeature.SET_POSITION:
            return "unsupported"
        if entity_id == data["bottom"] or not data["memory"]:
            if state.attributes.get("current_position") is None:
                return "feedback"
    return None


class ShadeFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ShadeOptions()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            if error := validate(self.hass, user_input):
                errors["base"] = error
            else:
                options = dict(user_input)
                return self.async_create_entry(title=options.pop("name"), data={}, options=options)
        return self.async_show_form(step_id="user", data_schema=schema(user_input or {}, True), errors=errors)


class ShadeOptions(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            if error := validate(self.hass, user_input, self.config_entry.entry_id):
                errors["base"] = error
            else:
                return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init", data_schema=schema(user_input or self.config_entry.options, False), errors=errors
        )
