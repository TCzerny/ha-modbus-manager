# Sungrow AC011E Wallbox

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Sungrow AC011E Wallbox
- **Manufacturer**: Sungrow
- **Model**: AC007 / AC011 / AC22
- **Type**: ev_charger
- **Default prefix**: WB
- **Default slave ID**: 3
- **Template version**: 1.1.6
- **Detect slave IDs**: [3, 2, 4, 5]
- **Description**: Sungrow AC011E-01 EV wallbox (L1). Supports AC007-00, AC011E-01, AC22E-01.

## Dynamic Configuration

### valid models

| Model | type_code | min_current | max_current | phases | max_power_w |
| --- | --- | --- | --- | --- | --- |
| AC007-00 | 0x20ED | 6 | 32 | 1 | 7400 |
| AC011E-01 | 0x20DA | 6 | 16 | 3 | 11000 |
| AC22E-01 | 0x3F80 | 6 | 32 | 3 | 22000 |

WiNet-S: host = dongle IP, slave = Forwarding Modbus ID (often 2 or 3, check Device List). Not inverter LAN. Dedicated charger Ethernet: enable TLS, port 516, slave 248 (HA 2026.9+). Do not use TLS if iHomeManager already holds charger :516.

<!-- mm-info:sungrow_ac011e_wallbox.yaml start -->
Wiring, ports, and slaves: [Sungrow AC wallbox connection topologies](README_sungrow_wallbox_connection.md).

Inverter LAN only exposes proxy registers `33540–33549` on the SHx. This template is the full `21xxx` map: hub host is the WiNet-S IP and the slave is the dongle forwarding Modbus ID, or a dedicated charger LAN hub with TLS. Do not add this template while iHomeManager holds charger port 516. Use the [iHomeManager](README_iHomeManager.md) template with `charger_enabled` instead ([#127](https://github.com/TCzerny/ha-modbus-manager/issues/127)).

Plug and Play, Offline Charging Current, and Power Limit exist only when the connection type is not WiNet. A WiNet-S forwards holding registers only below 21250. Those three are off by default.
<!-- mm-info:sungrow_ac011e_wallbox.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Device Type Code | device_type_code | 21223 | input | uint16 |  |  |  |
| Power Phases | power_phases | 21224 | input | uint16 |  |  |  |
| Rated Voltage | rated_voltage | 21261 | input | uint16 | V |  |  |
| Phase Switching Status | phase_switching_status_raw | 21269 | input | uint16 |  |  |  |
| Minimum Charging Power | minimum_charging_power | 21271 | input | uint16 | W | 1 |  |
| Maximum Charging Power | maximum_charging_power | 21272 | input | uint16 | W | 1 |  |
| Total Energy | total_energy | 21299 | input | uint32 | Wh | 1 |  |
| Phase A Charging Voltage | phase_a_charging_voltage | 21301 | input | uint16 | V | 0.1 |  |
| Phase A Charging Current | phase_a_charging_current | 21302 | input | uint16 | A | 0.1 |  |
| Phase B Charging Voltage | phase_b_charging_voltage | 21303 | input | uint16 | V | 0.1 |  |
| Phase B Charging Current | phase_b_charging_current | 21304 | input | uint16 | A | 0.1 |  |
| Phase C Charging Voltage | phase_c_charging_voltage | 21305 | input | uint16 | V | 0.1 |  |
| Phase C Charging Current | phase_c_charging_current | 21306 | input | uint16 | A | 0.1 |  |
| Charging Power | charging_power | 21307 | input | uint32 | W |  |  |
| Charging Energy | charging_energy | 21309 | input | uint32 | Wh | 1 |  |
| Charging Status | charging_status_raw | 21316 | input | uint16 |  |  |  |
| Charging Start Time | charging_start_time_raw | 21317 | input | uint32 |  |  |  |
| Charging End Time | charging_end_time_raw | 21319 | input | uint32 |  |  |  |
| Start Mode | start_mode_raw | 21313 | input | uint16 |  |  |  |
| Remote Control | remote_control | 21211 | holding | uint16 |  |  |  |
| Plug and Play | plug_and_play | 21297 | holding | uint16 |  |  | connection_type != 'WINET' |
| Offline Charging Current | offline_charging_current | 21298 | holding | uint16 | A | 0.1 | connection_type != 'WINET' |
| Power Limit | power_limit | 21312 | holding | uint16 | kW | 0.1 | connection_type != 'WINET' |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Output Current | output_current | number | 21202 | holding | uint16 | A | 0.1 |  |
| Phase Mode | phase_mode | select | 21203 | holding | uint16 |  |  |  |
| Charger Enable | charger_enable | switch | 21210 | holding | uint16 |  |  |  |
| Mileage per kWh | mileage_per_kwh_set | number | 21231 | holding | uint16 | km/kWh | 0.1 |  |
| Working Mode | working_mode | select | 21262 | holding | uint16 |  |  |  |
| Start Charging | start_charging | button | 21211 | holding | uint16 |  |  |  |
| Stop Charging | stop_charging | button | 21211 | holding | uint16 |  |  |  |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Charging Active | charging_active | binary_sensor |  |

### Calculated sensors

| Name | Unique ID | Type | Unit | Condition |
| --- | --- | --- | --- | --- |
| Charging Start Time | charging_start_time | sensor |  |  |
| Charging End Time | charging_end_time | sensor |  |  |
| Charging Duration | charging_duration | sensor |  |  |
| Charged Range | charged_range | sensor | km |  |

## Additional information

<!-- mm-kept start -->
The Address column is the protocol address stored in the template. The Sungrow document register is that address plus 1.

Start Charging writes 0. Stop Charging writes 1. Both use address 21211.

Register map source: [Sungrow-Wallbox-Modbus-HomeAssistant](https://github.com/Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant) by Louis Bertelsmann.
<!-- mm-kept end -->
