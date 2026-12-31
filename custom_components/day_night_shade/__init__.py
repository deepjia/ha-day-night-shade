"""Day Night Shade."""
import voluptuous as vol
from homeassistant.helpers import config_validation as cv, service
from homeassistant.helpers.storage import Store

DOMAIN = "day_night_shade"
PLATFORMS = ["cover", "select"]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass, config):
    service.async_register_platform_entity_service(
        hass, DOMAIN, "calibrate", entity_domain="cover",
        schema={vol.Required("shade"): vol.All(vol.Coerce(int), vol.Range(min=0, max=100))},
        func="async_calibrate",
    )
    return True


async def async_setup_entry(hass, entry):
    from .controller import Controller

    controller = Controller(hass, entry)
    entry.runtime_data = controller
    await controller.start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.close()
    return True


async def async_remove_entry(hass, entry):
    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}").async_remove()
