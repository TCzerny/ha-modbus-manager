# SolaX Inverter Series

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: SolaX Inverter Series
- **Manufacturer**: SolaX
- **Model**: SolaX Series Dynamic
- **Type**: PV_Hybrid_Inverter
- **Default prefix**: SolaX
- **Default slave ID**: 1
- **Firmware**: 1.0.0
- **Template version**: 1.0.1
- **Description**: Dynamic template for SolaX inverters (GEN2-GEN6). Supports AC, HYBRID, PV, MIC, and MAX types with battery support.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| battery_config | Battery configuration | none, solax_battery | none |
| firmware_version | Modbus register profile; names differ from the inverter UI — pick by behavior, not by exact string match | 1.0.0 (Default profile — recommended if unsure) | 1.0.0 |

### valid models

| Model | phases | mppt_count | string_count | battery_enabled | inverter_type | max_ac_output_power |
| --- | --- | --- | --- | --- | --- | --- |
| GEN2-X1-3.0 | 1 | 2 | 2 | false | AC | 3000 |
| GEN2-X1-4.0 | 1 | 2 | 2 | false | AC | 4000 |
| GEN2-X1-5.0 | 1 | 2 | 2 | false | AC | 5000 |
| GEN2-X1-Hybrid-3.0 | 1 | 2 | 2 | true | HYBRID | 3000 |
| GEN2-X1-Hybrid-4.0 | 1 | 2 | 2 | true | HYBRID | 4000 |
| GEN2-X1-Hybrid-5.0 | 1 | 2 | 2 | true | HYBRID | 5000 |
| GEN3-X1-3.0 | 1 | 2 | 2 | false | AC | 3000 |
| GEN3-X1-4.0 | 1 | 2 | 2 | false | AC | 4000 |
| GEN3-X1-5.0 | 1 | 2 | 2 | false | AC | 5000 |
| GEN3-X1-Hybrid-3.0 | 1 | 2 | 2 | true | HYBRID | 3000 |
| GEN3-X1-Hybrid-4.0 | 1 | 2 | 2 | true | HYBRID | 4000 |
| GEN3-X1-Hybrid-5.0 | 1 | 2 | 2 | true | HYBRID | 5000 |
| GEN4-X1-3.0 | 1 | 2 | 2 | false | AC | 3000 |
| GEN4-X1-4.0 | 1 | 2 | 2 | false | AC | 4000 |
| GEN4-X1-5.0 | 1 | 2 | 2 | false | AC | 5000 |
| GEN4-X1-Hybrid-3.0 | 1 | 2 | 2 | true | HYBRID | 3000 |
| GEN4-X1-Hybrid-4.0 | 1 | 2 | 2 | true | HYBRID | 4000 |
| GEN4-X1-Hybrid-5.0 | 1 | 2 | 2 | true | HYBRID | 5000 |
| GEN4-X3-8.0 | 3 | 2 | 2 | false | AC | 8000 |
| GEN4-X3-10.0 | 3 | 2 | 2 | false | AC | 10000 |
| GEN4-X3-Hybrid-8.0 | 3 | 2 | 2 | true | HYBRID | 8000 |
| GEN4-X3-Hybrid-10.0 | 3 | 2 | 2 | true | HYBRID | 10000 |
| GEN5-X1-3.0 | 1 | 2 | 2 | false | AC | 3000 |
| GEN5-X1-4.0 | 1 | 2 | 2 | false | AC | 4000 |
| GEN5-X1-5.0 | 1 | 2 | 2 | false | AC | 5000 |
| GEN5-X1-Hybrid-3.0 | 1 | 2 | 2 | true | HYBRID | 3000 |
| GEN5-X1-Hybrid-4.0 | 1 | 2 | 2 | true | HYBRID | 4000 |
| GEN5-X1-Hybrid-5.0 | 1 | 2 | 2 | true | HYBRID | 5000 |
| GEN5-X3-8.0 | 3 | 2 | 2 | false | AC | 8000 |
| GEN5-X3-10.0 | 3 | 2 | 2 | false | AC | 10000 |
| GEN5-X3-Hybrid-8.0 | 3 | 2 | 2 | true | HYBRID | 8000 |
| GEN5-X3-Hybrid-10.0 | 3 | 2 | 2 | true | HYBRID | 10000 |
| GEN6-X1-3.0 | 1 | 2 | 2 | false | AC | 3000 |
| GEN6-X1-4.0 | 1 | 2 | 2 | false | AC | 4000 |
| GEN6-X1-5.0 | 1 | 2 | 2 | false | AC | 5000 |
| GEN6-X1-Hybrid-3.0 | 1 | 2 | 2 | true | HYBRID | 3000 |
| GEN6-X1-Hybrid-4.0 | 1 | 2 | 2 | true | HYBRID | 4000 |
| GEN6-X1-Hybrid-5.0 | 1 | 2 | 2 | true | HYBRID | 5000 |
| GEN6-X3-8.0 | 3 | 2 | 2 | false | AC | 8000 |
| GEN6-X3-10.0 | 3 | 2 | 2 | false | AC | 10000 |
| GEN6-X3-Hybrid-8.0 | 3 | 2 | 2 | true | HYBRID | 8000 |
| GEN6-X3-Hybrid-10.0 | 3 | 2 | 2 | true | HYBRID | 10000 |

<!-- mm-info:solax_dynamic.yaml start -->
Phase count and MPPT count come from the selected model. Battery entities follow `battery_config`. The default `none` hides them. Choose `solax_battery` to create them. The model's battery column does not create them.
<!-- mm-info:solax_dynamic.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PV Voltage 1 | pv_voltage_1 | 0 | input | uint16 | V | 0.1 |  |
| PV Current 1 | pv_current_1 | 1 | input | uint16 | A | 0.1 |  |
| PV Power 1 | pv_power_1 | 2 | input | uint16 | W | 1 |  |
| PV Voltage 2 | pv_voltage_2 | 3 | input | uint16 | V | 0.1 | mppt_count >= 2 |
| PV Current 2 | pv_current_2 | 4 | input | uint16 | A | 0.1 | mppt_count >= 2 |
| PV Power 2 | pv_power_2 | 5 | input | uint16 | W | 1 | mppt_count >= 2 |
| Grid Voltage | grid_voltage | 21 | input | uint16 | V | 0.1 |  |
| Grid Current | grid_current | 22 | input | int16 | A | 0.1 |  |
| Grid Power | grid_power | 23 | input | int16 | W | 1 |  |
| Grid Frequency | grid_frequency | 24 | input | uint16 | Hz | 0.01 |  |
| Inverter Power | inverter_power | 41 | input | uint16 | W | 1 |  |
| Inverter Temperature | inverter_temperature | 42 | input | int16 | °C | 0.1 |  |
| Battery Voltage | battery_voltage | 61 | input | uint16 | V | 0.1 | battery_enabled == true |
| Battery Current | battery_current | 62 | input | int16 | A | 0.1 | battery_enabled == true |
| Battery Power | battery_power | 63 | input | int16 | W | 1 | battery_enabled == true |
| Battery SOC | battery_soc | 64 | input | uint16 | % | 0.1 | battery_enabled == true |
| PV Energy Today | pv_energy_today | 81 | input | uint32 | kWh | 0.1 |  |
| PV Energy Total | pv_energy_total | 83 | input | uint32 | kWh | 0.1 |  |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Export Power Limit | export_power_limit | number | 0 | holding | uint16 | W | 1 |  |
| Battery Charge Power Limit | battery_charge_power_limit | number | 1 | holding | uint16 | W | 1 | battery_enabled == true |
| Battery Discharge Power Limit | battery_discharge_power_limit | number | 2 | holding | uint16 | W | 1 | battery_enabled == true |
| Battery SOC Min | battery_soc_min | number | 3 | holding | uint16 | % | 0.1 | battery_enabled == true |

### Binary sensors

| Name | Unique ID | Condition |
| --- | --- | --- |
| PV Generating | pv_generating | {PREFIX}_pv_power_total > 0 |
| Battery Charging | battery_charging | {PREFIX}_battery_power > 0 |
| Battery Discharging | battery_discharging | {PREFIX}_battery_power < 0 |

### Calculated sensors

| Name | Unique ID | Unit | Condition |
| --- | --- | --- | --- |
| PV Power Total | pv_power_total | W |  |
| Battery Power | battery_power_calc | W | battery_enabled == true |
| Inverter Power | inverter_power_calc | W |  |

## Additional information

<!-- mm-kept start -->
This template is beta. The addresses are typical of GEN4 and GEN5 and can differ on other generations. Per-pack battery entities, parallel mode, emergency power, a dry-contact box, and generator control are not in this template.

References: [homeassistant-solax-modbus](https://github.com/wills106/homeassistant-solax-modbus), [documentation](https://homeassistant-solax-modbus.readthedocs.io/).
<!-- mm-kept end -->
