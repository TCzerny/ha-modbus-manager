# Compleo eBox Professional

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Compleo eBox Professional
- **Manufacturer**: Compleo
- **Model**: eBox Professional
- **Type**: ev_charger
- **Default prefix**: eBox
- **Default slave ID**: 1
- **Firmware**: 1.3.38
- **Template version**: 3.4.1
- **Description**: Compleo eBox Professional EV Charger (Innogy eBox)

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| phases | Number of phases | 1, 3 | 3 |
| max_current | Maximum current per phase | 6, 10, 16, 20, 32 | 16 |
| connectors | Number of connectors | 1, 2 | 1 |
| connection_type | Connection type | LAN, WiFi | LAN |
| firmware_version | Firmware version | 1.3.38, 2.0.35 | 1.3.38 |

<!-- mm-info:compleo_ebox_professional.yaml start -->
Firmware 2.0.35 or newer adds the three phase voltages, the energy meter reading, average voltage, and voltage imbalance. Firmware 1.3.38 does not create those entities. The register table does not show this firmware gate.

`phases`, `connectors`, and `connection_type` are stored choices. They do not hide entities. `max_current` is the upper limit of the phase current numbers.
<!-- mm-info:compleo_ebox_professional.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ID | id | 0 | input | string |  |  |  |
| Serial Number | serial_number | 25 | input | string |  |  |  |
| Active Protocol | active_protocol | 50 | input | string |  |  |  |
| Manufacturer | manufacturer | 100 | input | string |  |  |  |
| Platform Type | platform_type | 125 | input | string |  |  |  |
| Product Type | product_type | 150 | input | string |  |  |  |
| Modbus Table Version | modbus_table_version | 175 | input | uint16 |  |  |  |
| Firmware | firmware | 200 | input | string |  |  |  |
| Number Of Sockets | number_of_sockets | 225 | input | uint16 |  |  |  |
| Ocpp State | ocpp_state | 250 | input | uint16 |  |  |  |
| Status | status | 275 | input | string |  |  |  |
| Cable Status | cable_status | 300 | input | uint16 |  |  |  |
| Voltage Phase 1 | voltage_phase_1 | 301 | input | float32 | V |  |  |
| Voltage Phase 2 | voltage_phase_2 | 303 | input | float32 | V |  |  |
| Voltage Phase 3 | voltage_phase_3 | 305 | input | float32 | V |  |  |
| Energy Meter Reading | energy_meter_reading | 307 | input | float32 | kWh | 1 |  |
| Actual Max Current Phase 1 | actual_max_current_phase_1 | 1000 | input | float32 | A |  |  |
| Actual Max Current Phase 2 | actual_max_current_phase_2 | 1002 | input | float32 | A |  |  |
| Actual Max Current Phase 3 | actual_max_current_phase_3 | 1004 | input | float32 | A |  |  |
| Current Phase 1 | current_phase_1 | 1006 | input | float32 | A |  |  |
| Current Phase 2 | current_phase_2 | 1008 | input | float32 | A |  |  |
| Current Phase 3 | current_phase_3 | 1010 | input | float32 | A |  |  |
| Max Current Phase 1 | max_current_phase_1 | 1012 | holding | float32 | A |  |  |
| Max Current Phase 2 | max_current_phase_2 | 1014 | holding | float32 | A |  |  |
| Max Current Phase 3 | max_current_phase_3 | 1016 | holding | float32 | A |  |  |
| Fallback Max Current Phase 1 | fallback_max_current_phase_1 | 1018 | holding | float32 | A |  |  |
| Fallback Max Current Phase 2 | fallback_max_current_phase_2 | 1020 | holding | float32 | A |  |  |
| Fallback Max Current Phase 3 | fallback_max_current_phase_3 | 1022 | holding | float32 | A |  |  |
| Remaining Time Before Fallback | remaining_time_before_fallback | 1024 | holding | uint16 | s | 1 |  |
| Station Phase Setup L1 | station_phase_setup_l1 | 1025 | holding | uint16 |  |  |  |
| Station Phase Setup L2 | station_phase_setup_l2 | 1026 | holding | uint16 |  |  |  |
| Station Phase Setup L3 | station_phase_setup_l3 | 1027 | holding | uint16 |  |  |  |
| Availability | availability | 1028 | holding | uint16 |  |  |  |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Max Current Phase 1 | max_current_phase_1 | number | 1012 | holding | float32 | A |  |  |
| Max Current Phase 2 | max_current_phase_2 | number | 1014 | holding | float32 | A |  |  |
| Max Current Phase 3 | max_current_phase_3 | number | 1016 | holding | float32 | A |  |  |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Charging Active | charging_active | binary_sensor |  |
| Cable Connected | cable_connected | binary_sensor |  |

### Calculated sensors

| Name | Unique ID | Type | Unit | Condition |
| --- | --- | --- | --- | --- |
| Total Current | total_current | sensor | A |  |
| Charging Power | charging_power | sensor | W |  |
| Max Total Current | max_total_current | sensor | A |  |
| Max Charging Power | max_charging_power | sensor | W |  |
| Charging Efficiency | charging_efficiency | sensor | % |  |
| Average Voltage | average_voltage | sensor | V |  |
| Voltage Imbalance | voltage_imbalance | sensor | % |  |

## Additional information

<!-- mm-kept start -->
Voltage imbalance stays unavailable when a phase voltage is outside 150–280 V, or when the spread between phases is above 50%. A bad read then does not enter history.

Phase current limits are float32 values.

Writing the max current on one phase can make the wallbox copy that value to the other phases. If the other limits stay unchanged, mirror Max Current Phase 1 to phase 2 and phase 3 with an automation (`number.set_value`).
<!-- mm-kept end -->
