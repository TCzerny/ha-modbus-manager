"""Constants for the Modbus Manager integration."""

from datetime import timedelta
from enum import Enum, StrEnum
from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "modbus_manager"
CONF_DEVICE_TYPE: Final = "device_type"
CONF_ENTITY_ID_STRATEGY: Final = "entity_id_strategy"
CONF_ENTRY_TYPE: Final = "entry_type"
ENTRY_TYPE_HUB: Final = "hub"
ENTRY_TYPE_COMBINED_DEVICE: Final = "combined_device"
GENERIC_TEMPLATE_SENTINEL: Final = "__generic_device__"
CONF_GENERIC_REGISTERS: Final = "generic_registers"
SERVICE_EXPORT_GENERIC_DEVICE: Final = "export_generic_device"
GENERIC_EXPORT_API_PATH: Final = "/api/modbus_manager/generic_export/{filename}"
GENERIC_EXPORT_LINK_VALID: Final = timedelta(hours=1)


class EntityIdStrategy(StrEnum):
    """How entity_id is assigned for a device (per-device setting)."""

    HA_GENERATED = "ha_generated"
    LEGACY_UNPREFIXED = "legacy_unprefixed"
    LEGACY_PREFIXED = "legacy_prefixed"


# Configuration keys
CONF_SERVICES: Final = "services"
CONF_REGISTER: Final = "register"
CONF_MIN: Final = "min"
CONF_MAX: Final = "max"
CONF_STEP: Final = "step"
CONF_OPTIONS: Final = "options"
CONF_HUB: Final = "hub"
CONF_SLAVE_ID: Final = "slave_id"
CONF_ADDRESS: Final = "address"
CONF_DATA_TYPE: Final = "data_type"
CONF_SCALE: Final = "scale"
CONF_PRECISION: Final = "precision"
CONF_MIN_VALUE: Final = "min_value"
CONF_MAX_VALUE: Final = "max_value"
CONF_MM_GROUP: Final = "mm_group"
CONF_READ_GROUP: Final = "read_group"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_SCAN_GROUP: Final = "scan_group"
CONF_SCAN_GROUP_FAST: Final = "scan_group_fast"
CONF_SCAN_GROUP_MEDIUM: Final = "scan_group_medium"
CONF_SCAN_GROUP_SLOW: Final = "scan_group_slow"
SCAN_GROUP_FAST: Final = "fast"
SCAN_GROUP_MEDIUM: Final = "medium"
SCAN_GROUP_SLOW: Final = "slow"
SCAN_GROUPS: Final = (SCAN_GROUP_FAST, SCAN_GROUP_MEDIUM, SCAN_GROUP_SLOW)
DEFAULT_SCAN_GROUP_FAST: Final = 10
DEFAULT_SCAN_GROUP_MEDIUM: Final = 30
DEFAULT_SCAN_GROUP_SLOW: Final = 600
MIN_SCAN_GROUP_SECONDS: Final = 1
MAX_SCAN_GROUP_SECONDS: Final = 3600
DEFAULT_SCAN_GROUP_SECONDS: Final = {
    SCAN_GROUP_FAST: DEFAULT_SCAN_GROUP_FAST,
    SCAN_GROUP_MEDIUM: DEFAULT_SCAN_GROUP_MEDIUM,
    SCAN_GROUP_SLOW: DEFAULT_SCAN_GROUP_SLOW,
}
SCAN_GROUP_CONF_KEYS: Final = {
    SCAN_GROUP_FAST: CONF_SCAN_GROUP_FAST,
    SCAN_GROUP_MEDIUM: CONF_SCAN_GROUP_MEDIUM,
    SCAN_GROUP_SLOW: CONF_SCAN_GROUP_SLOW,
}
CONF_INPUT_TYPE: Final = "input_type"
CONF_UNIT_OF_MEASUREMENT: Final = "unit_of_measurement"
CONF_DEVICE_CLASS: Final = "device_class"
CONF_STATE_CLASS: Final = "state_class"
CONF_FORCE_UPDATE: Final = "force_update"

# Service types
SERVICE_TYPE_NUMBER: Final = "number"
SERVICE_TYPE_SELECT: Final = "select"
SERVICE_TYPE_BUTTON: Final = "button"

# Default values
DEFAULT_TIMEOUT: Final = 3  # Sekunden
MIN_TIMEOUT: Final = 1  # Minimum timeout in seconds
MAX_TIMEOUT: Final = 30  # Maximum timeout in seconds
DEFAULT_DELAY: Final = 0  # Default delay in seconds
DEFAULT_FORCE_UPDATE: Final = False  # Default force_update value
MIN_DELAY: Final = 0  # Minimum delay in seconds
DEFAULT_MESSAGE_WAIT_MS: Final = 100  # Default message wait in milliseconds
DEFAULT_POST_WRITE_SETTLE_MS: Final = 500  # Delay after control writes before next poll
MIN_POST_WRITE_SETTLE_MS: Final = 0
MAX_POST_WRITE_SETTLE_MS: Final = 5000
POST_WRITE_SETTLE_SECONDS: Final = 0.5  # Fallback when hub option not set (LAN)
POST_WRITE_SETTLE_WINET_SECONDS: Final = (
    1.0  # Fallback when hub option not set (WiNet-S)
)
MIN_MESSAGE_WAIT_MS: Final = 10  # Minimum message wait in milliseconds
MAX_MESSAGE_WAIT_MS: Final = 1000  # Maximum message wait in milliseconds
DEFAULT_RETRY_ON_EMPTY: Final = True
DEFAULT_RETRIES: Final = 3
DEFAULT_RETRY_DELAY: Final = 0.1

# Standard-Werte
DEFAULT_UPDATE_INTERVAL = 10  # Sekunden - Reduced for better control responsiveness
# Registers merged into one Modbus read (uint16 count). Modbus allows up to 125 per FC3/4;
# 8 was very conservative; 64 batch typical Sungrow/RS485-TCP well while keeping frames reasonable.
DEFAULT_MAX_REGISTER_READ = 64
DEFAULT_PRECISION = 2  # Standard-Präzision
DEFAULT_MIN_VALUE = 0.0  # Standard-Minimum
DEFAULT_MAX_VALUE = 100.0  # Standard-Maximum

# Home Assistant rejects entity states longer than this (see homeassistant.core)
MAX_ENTITY_STATE_LENGTH: Final = 255

DEFAULT_SLAVE = 1
DEFAULT_PORT = 502
CONF_TLS: Final = "tls"
CONF_REUSE_PROBE_CONNECTION: Final = "reuse_probe_connection"
CONF_RECONNECT_DELAY: Final = "reconnect_delay"
DEFAULT_TLS_PORT: Final = 516

# Dual I/O path: Core ``async_get_unit`` on HA 2026.9+; ``ModbusHub`` until then.
# Remove the hub fallback after this Core version (target: end of 2026).
MODBUS_HUB_FALLBACK_UNTIL_HA: Final = "2026.12"

# Service Namen
SERVICE_SET_BATTERY_MODE = "set_battery_mode"

# Modbus Function Codes
MODBUS_FC_READ_HOLDING_REGISTERS = 3  # Read Holding Registers
MODBUS_FC_READ_INPUT_REGISTERS = 4  # Read Input Registers
MODBUS_FC_PRESET_SINGLE_REGISTER = 6  # Preset Single Register (Write Single)
MODBUS_FC_PRESET_MULTIPLE_REGISTERS = 16  # Preset Multiple Registers (Write Multiple)
MODBUS_FC_READ_DEVICE_IDENTIFICATION = 0x2B  # MEI Read Device Identification

# Home Assistant services (modbus_manager.*)
SERVICE_READ_DEVICE_IDENTIFICATION = "read_device_identification"
SERVICE_SET_INVERTER_MODE = "set_inverter_mode"
SERVICE_SET_EXPORT_POWER_LIMIT = "set_export_power_limit"

# Event Namen
EVENT_MODBUS_MANAGER_REGISTER_UPDATED = "modbus_manager_register_updated"
EVENT_MODBUS_MANAGER_DEVICE_UPDATED = "modbus_manager_device_updated"
EVENT_MODBUS_MANAGER_ERROR = "modbus_manager_error"

# Platforms used by a hub entry.
PLATFORMS = [
    Platform.SENSOR,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.TEXT,
]

# A combined entry only aggregates sensors. Controls stay on the source hubs.
COMBINED_PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]


# Neue Entity-Typen basierend auf modbus_connect
class EntityType(Enum):
    """Definiert die verschiedenen Entity-Typen."""

    SENSOR = "sensor"
    NUMBER = "number"
    SWITCH = "switch"
    SELECT = "select"
    BINARY_SENSOR = "binary_sensor"
    BUTTON = "button"


# Erweiterte Datenverarbeitungsoptionen
class DataProcessingType(Enum):
    """Definiert die verschiedenen Datenverarbeitungsoptionen."""

    SCALE = "scale"
    OFFSET = "offset"
    SUM_SCALE = "sum_scale"
    SHIFT_BITS = "shift_bits"
    BITS = "bits"
    MULTIPLIER = "multiplier"
    PRECISION = "precision"
    SWAP = "swap"
    BIT_MASK = "bitmask"
    BIT_POSITION = "bit_position"
    BIT_SHIFT = "bit_shift"
    BIT_ROTATE = "bit_rotate"
    BIT_RANGE = "bit_range"


# Byte-Reihenfolge für Float-Werte
class ByteOrder(Enum):
    """Definiert die verschiedenen Byte-Reihenfolgen."""

    BIG_ENDIAN = "big"  # ABCD - Standard
    LITTLE_ENDIAN = "little"  # DCBA - Umgekehrte Reihenfolge
    BIG_ENDIAN_SWAP = "big_swap"  # BADC - Big Endian mit Wortvertauschung
    LITTLE_ENDIAN_SWAP = "little_swap"  # CDAB - Little Endian mit Wortvertauschung


# Control-Typen für read/write Register
class ControlType(Enum):
    """Definiert die verschiedenen Control-Typen."""

    NONE = "none"
    NUMBER = "number"
    SELECT = "select"
    SWITCH = "switch"
    TEXT = "text"


# Daten-Typen
class DataType(Enum):
    """Definiert die verschiedenen Daten-Typen."""

    UINT16 = "uint16"
    INT16 = "int16"
    UINT32 = "uint32"
    INT32 = "int32"
    FLOAT = "float"  # IEEE 754 32-bit float
    FLOAT64 = "float64"  # IEEE 754 64-bit float
    STRING = "string"
    BOOLEAN = "boolean"


# Register-Typen
class RegisterType(Enum):
    """Definiert die verschiedenen Register-Typen."""

    INPUT = "input"
    HOLDING = "holding"
    COIL = "coil"
    DISCRETE = "discrete"


class NameType(Enum):
    """Definiert die verschiedenen Typen von Namen/IDs."""

    ENTITY_ID = (
        "entity_id"  # Für Entity IDs (z.B. sensor.sungrow_inverter_battery_level)
    )
    UNIQUE_ID = "unique_id"  # Für eindeutige IDs (z.B. sungrow_inverter_battery_level)
    DISPLAY_NAME = "display_name"  # Für UI-Anzeigenamen (z.B. Sungrow Battery Level)
    BASE_NAME = "base_name"  # Für interne Referenzen (z.B. sungrow_battery_level)
    REGISTER = "register"  # Für Register-Namen (z.B. battery_level)
    SERVICE_NAME = "service_name"  # Für Service-Namen (z.B. set_battery_level)
