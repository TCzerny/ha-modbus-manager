# AEFA EVSE

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: AEFA EVSE
- **Manufacturer**: AEFA (EM2GO/Greenlight/evpartner/Kallik/AMPHAWK/ANS)
- **Model**: EVSE
- **Type**: ev_charger
- **Default prefix**: AEFA
- **Default slave ID**: 255
- **Firmware**: 1.0
- **Template version**: 1.0.0
- **Description**: AEFA EVSE, sold under EM2GO, Greenlight GNLT, evpartner e-Vision, IGLU Kallik, Voltant AMPHAWK, and ANS/Honors brands (there might be others).

## Dynamic Configuration

### valid models

| Model | min_current | max_current | phases |
| --- | --- | --- | --- |
| 22 kW, three phases | 6 | 32 | 3 |
| 16 kW, three phases | 6 | 25 | 3 |
| 11 kW, three phases | 6 | 16 | 3 |
| 7 kW, single phase | 6 | 32 | 1 |
| 3.5 kW, single phase | 6 | 16 | 1 |

<!-- mm-info:aefa_evse.yaml start -->
L2 entities are created when the selected model has at least two phases. L3 entities are created for three-phase models.

Holding-register writes use function code 16. Function code 6 times out on this hardware.

The GS22ECO answers slowly. Timeout and message wait need about twice the usual values ([discussion #158](https://github.com/TCzerny/ha-modbus-manager/discussions/158)).
<!-- mm-info:aefa_evse.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EVSE State | evse_state | 0 | holding | uint16 |  |  |  |
| Cable State | cable_state | 2 | holding | uint16 |  |  |  |
| Error Code | error_code | 4 | holding | uint16 |  |  |  |
| Charge Current L1 | charge_current_l1 | 6 | holding | uint16 | A | 0.1 |  |
| Charge Current L2 | charge_current_l2 | 8 | holding | uint16 | A | 0.1 | phases >= 2 |
| Charge Current L3 | charge_current_l3 | 10 | holding | uint16 | A | 0.1 | phases >= 3 |
| Active Power | active_power | 12 | holding | uint32 | W |  |  |
| Active Power L1 | active_power_l1 | 16 | holding | uint32 | W | 10 |  |
| Active Power L2 | active_power_l2 | 20 | holding | uint32 | W | 10 | phases >= 2 |
| Active Power L3 | active_power_l3 | 24 | holding | uint32 | W | 10 | phases >= 3 |
| Total Energy | total_energy | 28 | holding | uint32 | kWh | 0.1 |  |
| EVSE Max Current | evse_max_current | 32 | holding | uint16 | A | 0.1 |  |
| EVSE Min Current | evse_min_current | 34 | holding | uint16 | A | 0.1 |  |
| Cable Max Current | cable_max_current | 36 | holding | uint16 | A | 0.1 |  |
| Serial number | serial_number | 38 | holding | string |  |  |  |
| Charging Energy | charging_energy | 72 | holding | uint16 | kWh | 0.1 |  |
| Charging Duration | charging_duration | 78 | holding | uint32 | s |  |  |
| Voltage L1 | voltage_l1 | 109 | holding | uint16 | V | 0.1 |  |
| Voltage L2 | voltage_l2 | 111 | holding | uint16 | V | 0.1 | phases >= 2 |
| Voltage L3 | voltage_l3 | 113 | holding | uint16 | V | 0.1 | phases >= 3 |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Modbus Current Limit | modbus_current_limit | number | 91 | holding | uint16 | A | 0.1 |  |
| Fallback Current | fallback_current | number | 87 | holding | uint16 | A | 0.1 |  |
| Comm Timeout | comm_timeout | number | 89 | holding | uint16 | s |  |  |
| Plug & charge | plug_n_charge | switch | 93 | holding | uint16 |  |  |  |
| Start charging | start_charge | button | 95 | holding | uint16 |  |  |  |
| Stop charging | stop_charge | button | 95 | holding | uint16 |  |  |  |
| Number of Phases | number_of_phases | number | 200 | holding | uint16 |  |  |  |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Vehicle Connected | vehicle_connected | binary_sensor |  |
| Charging Active | charging_active | binary_sensor |  |
| Fault | fault_active | binary_sensor |  |

## Additional information

<!-- mm-kept start -->
Field-tested on Greenlight EVB07, EVE03, and GS22ECO (AEFA/Honors hardware, sold in Hungary). Other faceplates that use this map are not validated. Setup on the GS22ECO worked with the template as shipped.

Register reference: [EM2GO Home Wallbox Modbus register map](https://wallboxcenter.de/wp-content/uploads/2024/06/EM2GO-Home-Wallbox-11kw-Modbus-Register.pdf).
<!-- mm-kept end -->
