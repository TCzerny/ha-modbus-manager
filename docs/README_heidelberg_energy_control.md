# Heidelberg Energy Control

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Heidelberg Energy Control
- **Manufacturer**: Amperfied
- **Model**: Heidelberg Energy Control
- **Type**: ev_charger
- **Default prefix**: HEC
- **Default slave ID**: 1
- **Firmware**: 1.0.8
- **Template version**: 1.0.1
- **Description**: Amperfied Heidelberg Energy Control Wallbox EV Charger (Modbus RTU)

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| firmware_version | Modbus register layout version (check reg 4) | 1.0.7, 1.0.8 | 1.0.8 |

### valid models

| Model | max_current | phases |
| --- | --- | --- |
| Energy Control | 16 | 3 |
| Energy Control PLUS 11kW | 16 | 3 |
| Energy Control Climate | 16 | 3 |

<!-- mm-info:heidelberg_energy_control.yaml start -->
All three models use one register map. The model choice does not hide entities. Every row is three phases with a 16 A current limit.

`firmware_version` is the Modbus layout from register 4. Energy since Installation needs 1.0.7 or newer. The register table does not show this firmware gate.
<!-- mm-info:heidelberg_energy_control.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Modbus Register Version | modbus_register_version | 4 | input | uint16 |  |  |  |
| Status | status | 5 | input | uint16 |  |  |  |
| Current Phase 1 | current_phase_1 | 6 | input | uint16 | A | 0.1 |  |
| Current Phase 2 | current_phase_2 | 7 | input | uint16 | A | 0.1 |  |
| Current Phase 3 | current_phase_3 | 8 | input | uint16 | A | 0.1 |  |
| PCB Temperature | pcb_temperature | 9 | input | int16 | °C | 0.1 |  |
| Voltage Phase 1 | voltage_phase_1 | 10 | input | uint16 | V |  |  |
| Voltage Phase 2 | voltage_phase_2 | 11 | input | uint16 | V |  |  |
| Voltage Phase 3 | voltage_phase_3 | 12 | input | uint16 | V |  |  |
| External Lock State | external_lock_state | 13 | input | uint16 |  |  |  |
| Charging Power | charging_power | 14 | input | uint16 | VA |  |  |
| Energy since PowerOn | energy_since_poweron | 15 | input | uint32 | VAh |  |  |
| Energy since Installation | energy_since_installation | 17 | input | uint32 | VAh |  |  |
| HW Max Current | hw_max_current | 100 | input | uint16 | A |  |  |
| HW Min Current | hw_min_current | 101 | input | uint16 | A |  |  |
| Hardware Variant | hardware_variant | 200 | input | uint16 |  |  |  |
| Application Software Version | application_software_version | 203 | input | uint16 |  |  |  |
| Actual Max Current | actual_max_current | 261 | holding | uint16 | A | 0.1 |  |
| FailSafe Current | failsafe_current_raw | 262 | holding | uint16 | A | 0.1 |  |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Max Current | max_current | number | 261 | holding | uint16 | A | 0.1 |  |
| FailSafe Current | failsafe_current | number | 262 | holding | uint16 | A | 0.1 |  |
| Remote Lock | remote_lock | switch | 259 | holding | uint16 |  |  |  |
| Standby Function | standby_function | select | 258 | holding | uint16 |  |  |  |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Charging Active | charging_active | binary_sensor |  |
| Vehicle Connected | vehicle_connected | binary_sensor |  |
| Remote Unlocked | remote_unlocked | binary_sensor |  |
| Charging Enabled | charging_enabled | binary_sensor |  |

### Calculated sensors

| Name | Unique ID | Type | Unit | Condition |
| --- | --- | --- | --- | --- |
| Total Current | total_current | sensor | A |  |
| Average Voltage | average_voltage | sensor | V |  |

## Additional information

<!-- mm-kept start -->
The wallbox speaks Modbus RTU over RS-485. It has no Modbus TCP port, and a direct serial hub is not supported. Use RTU over TCP through a proxy such as [ha-modbusproxy](https://github.com/TCzerny/ha-modbusproxy). Typical serial settings are 19200 baud, 8 data bits, even parity, and 1 stop bit. The hub host is the proxy, the port is the proxy listen port, and the slave id is 1.

Max Current writes 0 to stop charging, or about 6–16 A. The upper limit follows HW Max Current. FailSafe Current 0 is the current used when Modbus contact is lost. Remote Lock writes only while the external lock is open: 0 locks, 1 unlocks. Standby writes 0 to enable power saving and 4 to disable it. Watchdog timeout on register 257 is not in this template.

Status values: A1 and A2 mean no vehicle, B1 and B2 mean a vehicle is plugged with no charge request, C1 and C2 mean charging. Derating, E, F, and Error are the other states. The two energy counters are volt-ampere-hours and swap the two words.

Register table: [EC_ModBus_register_table_20210222_LW.pdf](https://www.amperfied.de/wp-content/uploads/2023/03/EC_ModBus_register_table_20210222_LW.pdf).
<!-- mm-kept end -->
