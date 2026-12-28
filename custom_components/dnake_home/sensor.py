"""新风 PM2.5 传感器。"""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONCENTRATION_MICROGRAMS_PER_CUBIC_METER
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .core.constant import DEV_TYPE_AIR_FRESH
from .coordinator import DnakeCoordinator
from .entity import DnakeEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DnakeCoordinator = entry.runtime_data
    async_add_entities(
        DnakePM25Sensor(coordinator, device)
        for device in coordinator.devices
        if device.get("ty") == DEV_TYPE_AIR_FRESH
    )


class DnakePM25Sensor(DnakeEntity, SensorEntity):
    """挂在对应新风设备下的 PM2.5 实体。"""

    _entity_prefix = "air_fresh_fan"  # 与新风实体共用同一个设备
    _model = "新风系统"

    _attr_has_entity_name = True
    _attr_name = "PM2.5"
    _attr_device_class = SensorDeviceClass.PM25
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = CONCENTRATION_MICROGRAMS_PER_CUBIC_METER

    def __init__(self, coordinator: DnakeCoordinator, device: dict) -> None:
        super().__init__(coordinator, device)
        self._attr_name = "PM2.5"
        self._attr_unique_id = f"dnake_air_fresh_pm25_{self._dev_no}_{self._dev_ch}"

    @property
    def native_value(self) -> int | None:
        return self._state.get("pm25")
