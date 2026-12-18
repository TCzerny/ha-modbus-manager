# Victron EV Charging Station

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Victron EV Charging Station
- **Manufacturer**: Victron
- **Model**: EV Charging Station
- **Type**: ev_charger
- **Default prefix**: evcs
- **Default slave ID**: 1
- **Firmware**: 2.05
- **Template version**: 0.2.1
- **Description**: Victron EV Charging Station (including NS)

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| phases | Number of phases | 1, 3 | 1 |
| display | Charging Station has a screen? | Yes, No | No |
| firmware_version | Firmware version | 2.05 | 2.05 |

<!-- mm-info:victron_ev_charging_station.yaml start -->
`phases` 3 creates Power Phase 1, 2, and 3. With 1 phase those sensors are omitted and the total Power sensor remains. The hardware can still be three-phase. This only hides the extra sensors.

`display` `Yes` creates the screen controls: backlight, timeout, and control from the display. `No` omits them. Firmware 2.05 matches register list v3.8. Other firmware is not checked.
<!-- mm-info:victron_ev_charging_station.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Product ID | id | 5000 | holding | uint16 |  |  |  |
| Serial Number | serial_number | 5001 | holding | string |  |  |  |
| Firmware Version (raw) | firmware_version_raw | 5007 | holding | uint32 |  |  |  |
| Device Name | device_name | 5027 | holding | string |  |  |  |
| Power Supply Temperature | temperature_power_supply | 5127 | holding | uint16 |  | 0.1 |  |
| Charging Current (Maximum) | charging_current_maximum | 5017 | holding | uint16 | A |  |  |
| Uptime | uptime | 5111 | holding | uint32 | s |  |  |
| Total Energy | total_energy | 5023 | holding | uint32 | kWh | 0.01 |  |
| Reboot Count | reboot_count | 5113 | holding | uint16 |  |  |  |
| Last Reboot Reason | last_reboot_reason | 5114 | holding | uint16 |  |  |  |
| Status (raw) | status_raw | 5015 | holding | uint16 |  |  |  |
| Status | status | 5015 | holding | uint16 |  |  |  |
| Power Phase 1 | power_phase_1 | 5011 | holding | uint16 | W |  | phases == 3 |
| Power Phase 2 | power_phase_2 | 5012 | holding | uint16 | W |  | phases == 3 |
| Power Phase 3 | power_phase_3 | 5013 | holding | uint16 | W |  | phases == 3 |
| Power | power | 5014 | holding | uint16 | W |  |  |
| Current | current | 5018 | holding | uint16 | A | 0.1 |  |
| Session Charging Time | session_time | 5019 | holding | uint32 | s |  |  |
| Session Energy | session_energy | 5021 | holding | uint16 | kWh | 0.01 |  |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Charging Current Setpoint | charging_current_setpoint | number | 5016 | holding | uint16 | A |  |  |
| Charging Enabled | charging_enable | switch | 5010 | holding | uint16 |  |  |  |
| Charging Auto-start | charging_autostart | switch | 5049 | holding | uint16 |  |  |  |
| Control via display | display_controlled | switch | 5050 | holding | uint16 |  |  | display == 'Yes' |
| Display Backlight (Active) | backlight_active | number | 5051 | holding | uint16 | % |  | display == 'Yes' |
| Display Backlight (Idle) | backlight_idle | number | 5052 | holding | uint16 | % |  | display == 'Yes' |
| Display Timeout | backlight_timeout | number | 5053 | holding | uint16 | s |  | display == 'Yes' |
| Charging Mode | charging_mode | select | 5009 | holding | uint16 |  |  |  |
| Light Ring Brightness Limit | light_ring_brightness | number | 5132 | holding | uint16 | % |  |  |
| Charging Current (Minimum) | charging_current_minimum | number | 5062 | holding | uint16 | A |  |  |
| Power Calibration | power_calibration | number | 5063 | holding | uint16 |  | 0.01 |  |
| Restart | restart | button | 5064 | holding | uint16 |  |  |  |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| EV Connected | connected | binary_sensor |  |
| Error | error_detected | binary_sensor |  |

### Calculated sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Firmware Version | firmware_version | sensor |  |

## Additional information

<!-- mm-kept start -->
The LCD station and the NS station (no screen) use the same Modbus TCP map. Victron lists the registers as function code 3. Read-only cells are still holding reads. Do not raise the installation current above the wiring rating. Maximum current is read-only here. Change that limit in the Victron interface.

Checked on firmware 2.05 with a single-phase supply. Register list: [EVCS Modbus TCP v3.8](https://www.victronenergy.com/upload/documents/EVCS-Modbus-TCP-register-list-v3.8.xlsx). Contributed by Sean Lano ([@seanlano](https://github.com/seanlano)) in [PR #45](https://github.com/TCzerny/ha-modbus-manager/pull/45).
<!-- mm-kept end -->
