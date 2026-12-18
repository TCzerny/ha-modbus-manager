# Fronius GEN24 Series Inverter

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Fronius GEN24 Series Inverter
- **Manufacturer**: Fronius
- **Model**: GEN24 Series Dynamic
- **Type**: PV_Hybrid_Inverter
- **Default prefix**: Fronius
- **Default slave ID**: 1
- **Firmware**: 1.19.7-1
- **Template version**: 1.0.1
- **Description**: Dynamic template for Fronius GEN24 series inverters with SunSpec protocol support. Supports PV, grid, and battery monitoring.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| battery_config | Battery configuration | none, fronius_battery | none |
| firmware_version | Modbus register profile; names differ from the inverter UI — pick by behavior, not by exact string match | 1.19.7-1 (Default profile — recommended if unsure) | 1.19.7-1 |
| sunspec_model_103_address | SunSpec Model 103 Start Address (Inverter Base Model - PV data for single MPPT) |  | 40070 |
| sunspec_model_160_address | SunSpec Model 160 Start Address (Multiple MPPT Extension - PV data for multiple MPPTs) |  | 40253 |
| sunspec_model_124_address | SunSpec Model 124 Start Address (Battery Storage Control - Battery data) |  | 40000 |

### valid models

| Model | phases | mppt_count | string_count | battery_enabled | max_ac_output_power |
| --- | --- | --- | --- | --- | --- |
| GEN24-6.0 | 1 | 1 | 1 | false | 6000 |
| GEN24-8.0 | 1 | 1 | 1 | false | 8000 |
| GEN24-10.0 | 1 | 1 | 1 | false | 10000 |
| GEN24-12.0 | 1 | 1 | 1 | false | 12000 |
| GEN24-6.0-Plus | 1 | 1 | 1 | true | 6000 |
| GEN24-8.0-Plus | 1 | 1 | 1 | true | 8000 |
| GEN24-10.0-Plus | 1 | 1 | 1 | true | 10000 |
| GEN24-12.0-Plus | 1 | 1 | 1 | true | 12000 |
| GEN24-10.0-3P | 3 | 2 | 2 | false | 10000 |
| GEN24-10.0-3P-Plus | 3 | 2 | 2 | true | 10000 |

<!-- mm-info:fronius_dynamic.yaml start -->
Phase count and MPPT count come from the selected model. L2 and L3 appear on a three-phase model. The single-MPPT PV sensors need one MPPT. MPPT 1 and MPPT 2 need two MPPTs, which is the 10.0-3P rows.

Battery sensors follow the battery configuration option. The model's battery column does not create them. The default `none` hides them. Choose `fronius_battery` to create them.

Change a SunSpec start address only when detection fails.
<!-- mm-info:fronius_dynamic.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Grid Voltage L1 | grid_voltage_l1 | 258 | holding | int32 | V | 0.1 |  |
| Grid Voltage L2 | grid_voltage_l2 | 260 | holding | int32 | V | 0.1 | phases >= 2 |
| Grid Voltage L3 | grid_voltage_l3 | 262 | holding | int32 | V | 0.1 | phases >= 3 |
| Grid Current L1 | grid_current_l1 | 264 | holding | int32 | A | 0.01 |  |
| Grid Current L2 | grid_current_l2 | 266 | holding | int32 | A | 0.01 | phases >= 2 |
| Grid Current L3 | grid_current_l3 | 268 | holding | int32 | A | 0.01 | phases >= 3 |
| Grid Power L1 | grid_power_l1 | 270 | holding | int32 | W | 1 |  |
| Grid Power L2 | grid_power_l2 | 272 | holding | int32 | W | 1 | phases >= 2 |
| Grid Power L3 | grid_power_l3 | 274 | holding | int32 | W | 1 | phases >= 3 |
| Grid Frequency | grid_frequency | 276 | holding | int32 | Hz | 0.01 |  |
| Phase A Voltage | phase_a_voltage | 286 | holding | int32 | V | 0.1 |  |
| Phase B Voltage | phase_b_voltage | 294 | holding | int32 | V | 0.1 | phases >= 2 |
| Phase C Voltage | phase_c_voltage | 302 | holding | int32 | V | 0.1 | phases >= 3 |
| Phase A Current | phase_a_current | 288 | holding | int32 | A | 0.01 |  |
| Phase B Current | phase_b_current | 296 | holding | int32 | A | 0.01 | phases >= 2 |
| Phase C Current | phase_c_current | 304 | holding | int32 | A | 0.01 | phases >= 3 |
| Phase A Power | phase_a_power | 290 | holding | int32 | W | 1 |  |
| Phase B Power | phase_b_power | 298 | holding | int32 | W | 1 | phases >= 2 |
| Phase C Power | phase_c_power | 306 | holding | int32 | W | 1 | phases >= 3 |
| Phase A Power Factor | phase_a_power_factor | 292 | holding | int32 |  | 0.001 |  |
| Phase B Power Factor | phase_b_power_factor | 300 | holding | int32 |  | 0.001 | phases >= 2 |
| Phase C Power Factor | phase_c_power_factor | 308 | holding | int32 |  | 0.001 | phases >= 3 |
| Energy Consumed Total | energy_consumed_total | 1024 | holding | int32 | kWh | 1 |  |
| Energy Produced Total | energy_produced_total | 1028 | holding | int32 | kWh | 1 |  |
| PV DC Voltage | pv_dc_voltage | 40097 | holding | uint16 | V | 1 | mppt_count == 1 |
| PV DC Current | pv_dc_current | 40098 | holding | int16 | A | 0.1 | mppt_count == 1 |
| PV DC Power | pv_dc_power | 40099 | holding | int32 | W | 1 | mppt_count == 1 |
| PV MPPT1 Voltage | pv_mppt1_voltage | 40255 | holding | uint16 | V | 1 | mppt_count >= 2 |
| PV MPPT1 Current | pv_mppt1_current | 40256 | holding | int16 | A | 0.1 | mppt_count >= 2 |
| PV MPPT1 Power | pv_mppt1_power | 40257 | holding | int32 | W | 1 | mppt_count >= 2 |
| PV MPPT2 Voltage | pv_mppt2_voltage | 40260 | holding | uint16 | V | 1 | mppt_count >= 2 |
| PV MPPT2 Current | pv_mppt2_current | 40261 | holding | int16 | A | 0.1 | mppt_count >= 2 |
| PV MPPT2 Power | pv_mppt2_power | 40262 | holding | int32 | W | 1 | mppt_count >= 2 |
| Battery Voltage | battery_voltage | 40002 | holding | uint16 | V | 0.1 | battery_enabled == true |
| Battery Current | battery_current | 40003 | holding | int16 | A | 0.1 | battery_enabled == true |
| Battery Power | battery_power | 40004 | holding | int32 | W | 1 | battery_enabled == true |
| Battery SOC | battery_soc | 40006 | holding | uint16 | % | 0.1 | battery_enabled == true |

### Binary sensors

| Name | Unique ID | Condition |
| --- | --- | --- |
| PV Generating | pv_generating | {PREFIX}_pv_power_total > 0 |
| Grid Importing | grid_importing | {PREFIX}_grid_power_total < 0 |
| Grid Exporting | grid_exporting | {PREFIX}_grid_power_total > 0 |

### Calculated sensors

| Name | Unique ID | Unit | Condition |
| --- | --- | --- | --- |
| PV Power Total | pv_power_total | W |  |
| Grid Power Total | grid_power_total | W | phases >= 3 |

## Additional information

<!-- mm-kept start -->
This template is beta. It was checked on a Fronius Symo GEN24 10.0 Plus running 1.19.7-1.

Native grid and energy registers are holding registers. An int32 value stores the low word at the lower address. Each energy total uses four registers, kilowatt-hours and watt-hours.

Detection reads the SunSpec model ID. The live address is the start address, plus 2, plus the offset inside the model. The Address column on the PV and battery rows is the fallback.

References: [FroniusModbusRtu](https://github.com/otti/FroniusModbusRtu), [Fronius manual](https://manuals.fronius.com/html/4204102649/en-US.html).
<!-- mm-kept end -->
