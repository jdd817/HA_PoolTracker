"""Config and options flow: choose the pool temperature entity."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

from .const import CONF_TEMPERATURE_ENTITY, DOMAIN


def _schema(default: str | None = None) -> vol.Schema:
    key = (
        vol.Required(CONF_TEMPERATURE_ENTITY, default=default)
        if default
        else vol.Required(CONF_TEMPERATURE_ENTITY)
    )
    return vol.Schema(
        {
            key: selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor", "number", "input_number"])
            )
        }
    )


class PoolChemistryConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="Pool Chemistry", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema())

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return PoolChemistryOptionsFlow()


class PoolChemistryOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            entity = er.async_get(self.hass).async_get(user_input[CONF_TEMPERATURE_ENTITY])
            if entity and entity.platform == DOMAIN:
                errors[CONF_TEMPERATURE_ENTITY] = "own_entity"
            else:
                return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(
            CONF_TEMPERATURE_ENTITY, self.config_entry.data[CONF_TEMPERATURE_ENTITY]
        )
        return self.async_show_form(step_id="init", data_schema=_schema(current), errors=errors)
