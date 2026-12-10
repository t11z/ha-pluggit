"""Sensors for Pluggit ventilation units."""

from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum
from typing import override

from pypluggit import Alarm, BypassState, PluggitState, UnitMode

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    REVOLUTIONS_PER_MINUTE,
    EntityCategory,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .coordinator import PluggitConfigEntry, PluggitCoordinator
from .entity import PluggitEntity

# All entities read from the coordinator; no requests of their own.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PluggitSensorEntityDescription(SensorEntityDescription):
    """Describes a Pluggit sensor."""

    value_fn: Callable[[PluggitState], StateType]
    exists_fn: Callable[[PluggitState], bool] = lambda _: True


def _options(enum: type[IntEnum]) -> list[str]:
    return [member.name.lower() for member in enum]


def _enum_state(value: IntEnum | int) -> str | None:
    """Return the option for a known enum value; None for codes we don't know."""
    return value.name.lower() if isinstance(value, IntEnum) else None


def _temperature(
    key: str, value_fn: Callable[[PluggitState], float | None]
) -> PluggitSensorEntityDescription:
    return PluggitSensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=value_fn,
    )


SENSORS: tuple[PluggitSensorEntityDescription, ...] = (
    _temperature("outdoor_temperature", lambda s: s.outdoor_temperature),
    _temperature("supply_temperature", lambda s: s.supply_temperature),
    _temperature("extract_temperature", lambda s: s.extract_temperature),
    _temperature("exhaust_temperature", lambda s: s.exhaust_temperature),
    PluggitSensorEntityDescription(
        key="room_temperature",
        translation_key="room_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda s: s.room_temperature,
        # Only units with a T5 room sensor report a value.
        exists_fn=lambda s: s.room_temperature is not None,
    ),
    PluggitSensorEntityDescription(
        key="fan1_speed",
        translation_key="fan1_speed",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=REVOLUTIONS_PER_MINUTE,
        value_fn=lambda s: s.fan1_speed,
    ),
    PluggitSensorEntityDescription(
        key="fan2_speed",
        translation_key="fan2_speed",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=REVOLUTIONS_PER_MINUTE,
        value_fn=lambda s: s.fan2_speed,
    ),
    PluggitSensorEntityDescription(
        key="fan_level",
        translation_key="fan_level",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: s.fan_level,
    ),
    PluggitSensorEntityDescription(
        key="unit_mode",
        translation_key="unit_mode",
        device_class=SensorDeviceClass.ENUM,
        options=_options(UnitMode),
        value_fn=lambda s: _enum_state(s.unit_mode),
    ),
    PluggitSensorEntityDescription(
        key="alarm",
        translation_key="alarm",
        device_class=SensorDeviceClass.ENUM,
        options=_options(Alarm),
        value_fn=lambda s: _enum_state(s.alarm),
    ),
    PluggitSensorEntityDescription(
        key="bypass_state",
        translation_key="bypass_state",
        device_class=SensorDeviceClass.ENUM,
        options=_options(BypassState),
        value_fn=lambda s: _enum_state(s.bypass_state),
    ),
    PluggitSensorEntityDescription(
        key="filter_remaining",
        translation_key="filter_remaining",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        value_fn=lambda s: s.filter_remaining_days,
    ),
    PluggitSensorEntityDescription(
        key="filter_interval",
        translation_key="filter_interval",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.filter_interval_days,
    ),
    PluggitSensorEntityDescription(
        key="work_time",
        translation_key="work_time",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfTime.HOURS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda s: s.work_time_hours,
    ),
    PluggitSensorEntityDescription(
        key="preheater_duty_cycle",
        translation_key="preheater_duty_cycle",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.preheater_duty_cycle,
    ),
    PluggitSensorEntityDescription(
        key="humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        # The unit's component flags are unreliable; users with an RH sensor
        # enable this themselves.
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.humidity,
    ),
    PluggitSensorEntityDescription(
        key="bypass_min_temperature",
        translation_key="bypass_min_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.bypass_min_temperature,
    ),
    PluggitSensorEntityDescription(
        key="bypass_max_temperature",
        translation_key="bypass_max_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.bypass_max_temperature,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PluggitConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Pluggit sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        PluggitSensor(coordinator, description)
        for description in SENSORS
        if description.exists_fn(coordinator.data)
    )


class PluggitSensor(PluggitEntity, SensorEntity):
    """A Pluggit sensor."""

    entity_description: PluggitSensorEntityDescription

    def __init__(
        self,
        coordinator: PluggitCoordinator,
        description: PluggitSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    @override
    def native_value(self) -> StateType:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)
