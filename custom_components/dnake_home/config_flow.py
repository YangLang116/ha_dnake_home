"""配置流程与选项流程。"""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .core.assistant import DnakeClient, DnakeError
from .core.constant import DOMAIN, TITLE

DEFAULT_GATEWAY_IP = "192.168.1.2"
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "123456"
DEFAULT_SCAN_INTERVAL = 10
MIN_SCAN_INTERVAL = 1
MAX_SCAN_INTERVAL = 3600

_SCAN_INTERVAL = vol.All(
    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
)


class DNakeConfigFlow(ConfigFlow, domain=DOMAIN):
    """添加 Dnake 网关。"""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            gateway_ip = user_input["gateway_ip"]
            await self.async_set_unique_id(gateway_ip)
            self._abort_if_unique_id_configured()

            client = DnakeClient(
                gateway_ip,
                user_input["auth_username"],
                user_input["auth_password"],
            )
            try:
                await self.hass.async_add_executor_job(client.query_iot_info)
            except DnakeError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"{TITLE} ({gateway_ip})", data=user_input
                )
            finally:
                client.close()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("gateway_ip", default=DEFAULT_GATEWAY_IP): str,
                    vol.Required("auth_username", default=DEFAULT_USERNAME): str,
                    vol.Required(
                        "auth_password", default=DEFAULT_PASSWORD
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Required(
                        "scan_interval", default=DEFAULT_SCAN_INTERVAL
                    ): _SCAN_INTERVAL,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return DnakeOptionsFlow()


class DnakeOptionsFlow(OptionsFlow):
    """修改状态刷新间隔。"""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        current = self.config_entry.options.get(
            "scan_interval",
            self.config_entry.data.get("scan_interval", DEFAULT_SCAN_INTERVAL),
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Required("scan_interval", default=current): _SCAN_INTERVAL}
            ),
        )
