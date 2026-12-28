"""Dnake 实体基类：设备信息、唯一 ID、状态读取与控制调用。"""
from __future__ import annotations

import logging
from typing import Any, Callable

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import DnakeCoordinator
from .core.assistant import DnakeError, DnakeUnsupportedError
from .core.constant import DOMAIN, MANUFACTURER

_LOGGER = logging.getLogger(__name__)


class DnakeEntity(CoordinatorEntity[DnakeCoordinator]):
    """所有 Dnake 实体的公共部分。

    子类通过类属性声明 ``_entity_prefix``（同时用作 unique_id 前缀与设备标识前缀）
    与 ``_model``（设备型号描述）。
    """

    _entity_prefix: str = ""
    _model: str = ""

    def __init__(self, coordinator: DnakeCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._dev_no: int = device["nm"]
        self._dev_ch: int = device["ch"]
        self._device_name: str = (
            device.get("na") or f"{self._entity_prefix}_{self._dev_no}_{self._dev_ch}"
        )
        self._attr_name = self._device_name
        self._attr_unique_id = f"dnake_{self._entity_prefix}_{self._dev_no}_{self._dev_ch}"

    @property
    def _state(self) -> dict[str, Any]:
        """当前设备状态（来自协调器缓存）；无数据时返回空字典。"""
        return self.coordinator.data.get((self._dev_no, self._dev_ch), {})

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, f"{self._entity_prefix}_{self._dev_no}_{self._dev_ch}")},
            name=self._device_name,
            manufacturer=MANUFACTURER,
            model=self._model,
            via_device=(DOMAIN, self.coordinator.gateway_id),
        )

    async def _async_call(self, func: Callable[..., Any], *args: Any, refresh: bool = True) -> bool:
        """在 executor 中调用网关命令；成功后可选择立即刷新协调器数据。"""
        try:
            await self.hass.async_add_executor_job(func, *args)
        except DnakeUnsupportedError as err:
            _LOGGER.warning("%s 不支持该操作: %s", self.entity_id, err)
            return False
        except DnakeError as err:
            _LOGGER.error("控制 %s 失败: %s", self.entity_id, err)
            return False
        if refresh:
            await self.coordinator.async_refresh()
        return True
