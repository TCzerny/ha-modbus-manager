# Pichler LG (ES2020)

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Pichler LG (ES2020)
- **Manufacturer**: Pichler
- **Model**: LG ES2020 (LG350/LG450/LG740/LG1000)
- **Type**: ventilation
- **Default prefix**: pichler_lg
- **Default slave ID**: 20
- **Template version**: 1.4.0
- **Description**: Shared ES2020 Modbus interface documented for Pichler LG350, LG450, LG740, and LG1000 ventilation units.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| preheater_type | Integrated preheater | none (No integrated preheater), electric (Integrated electric preheater) | none |
| post_heating_cooling_type | External post-heating/cooling equipment | none (No external water coil), external_chilled_water_cooling_coil (External Chilled-Water Cooling Coil), external_combined_heating_cooling_water_coil (External Combined Heating/Cooling Water Coil) | none |

<!-- mm-info:pichler_lg_es2020.yaml start -->
Choose optional equipment only when it is installed. The choices do not detect hardware. `preheater_type` `electric` adds the T5 sensor and its faults. The two post-heating choices add the chilled-water coil or the combined heating and cooling coil. They are independent. A separate hot-water post-heater is not an option.

The workbook covers LG350, LG450, LG740, and LG1000. Hardware was checked on an LG350 only. Do not assume the same accessories on the other sizes.
<!-- mm-info:pichler_lg_es2020.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Device Model | device_model | 25 | input | uint16 |  |  |  |
| Controller Firmware Version | controller_firmware_version | 23 | input | uint16 |  |  |  |
| Outdoor Air Temperature | outdoor_air_temperature | 30 | input | uint16 | °C | 0.1 |  |
| Exhaust Air Temperature | exhaust_air_temperature | 31 | input | uint16 | °C | 0.1 |  |
| Extract Air Temperature | extract_air_temperature | 32 | input | uint16 | °C | 0.1 |  |
| Supply Air Temperature | supply_air_temperature | 33 | input | uint16 | °C | 0.1 |  |
| External Supply Air Temperature | external_supply_air_temperature | 4 | input | uint16 | °C | 0.1 | post_heating_cooling_type == 'external_chilled_water_cooling_coil' or post_heating_cooling_type == 'external_combined_heating_cooling_water_coil' |
| Supply Airflow | supply_airflow | 46 | input | uint16 | m³/h |  |  |
| Extract Airflow | extract_airflow | 47 | input | uint16 | m³/h |  |  |
| Operating Status | operating_status | 48 | input | uint16 |  |  |  |
| Filter Remaining Time | filter_remaining_time | 50 | input | uint16 | h |  |  |
| Preheater Temperature | preheater_temperature | 34 | input | uint16 | °C | 0.1 | preheater_type == 'electric' |
| Supply Airflow Setpoint | supply_airflow_setpoint | 42 | input | uint16 | m³/h |  |  |
| Extract Airflow Setpoint | extract_airflow_setpoint | 43 | input | uint16 | m³/h |  |  |
| Current Ventilation Level | current_ventilation_level | 59 | input | uint16 |  |  |  |
| Combined Coil Mixer Control Signal | combined_coil_mixer_control_signal | 26 | input | uint16 | V | 0.01 | post_heating_cooling_type == 'external_combined_heating_cooling_water_coil' |
| Cooling Coil Mixer Control Signal | cooling_coil_mixer_control_signal | 12 | input | uint16 | V | 0.01 | post_heating_cooling_type == 'external_chilled_water_cooling_coil' |
| Calculated Supply Air Temperature Setpoint | calculated_supply_air_temperature_setpoint | 55 | input | uint16 | °C | 0.1 |  |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ventilation Level | ventilation_level | select | 2 | holding | uint16 |  |  |  |
| Level 1 Airflow Setpoint | level_1_airflow_setpoint | number | 9 | holding | uint16 | m³/h |  |  |
| Level 2 Airflow Setpoint | level_2_airflow_setpoint | number | 10 | holding | uint16 | m³/h |  |  |
| Level 3 Airflow Setpoint | level_3_airflow_setpoint | number | 11 | holding | uint16 | m³/h |  |  |
| Basic Ventilation Airflow Setpoint | basic_ventilation_airflow_setpoint | number | 12 | holding | uint16 | m³/h |  |  |

### Binary sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fans Running | fans_running | 19 | input | boolean |  |  |  |
| Bypass Damper Open | bypass_damper_open | 20 | input | boolean |  |  |  |
| Aggregate Fault | aggregate_fault | 29 | input | boolean |  |  |  |
| Filter Indication | filter_indication | 41 | input | boolean |  |  |  |
| Preheater Relay | preheater_relay | 16 | input | boolean |  |  |  |
| Heating Demand | heating_demand | 17 | input | boolean |  |  | post_heating_cooling_type == 'external_combined_heating_cooling_water_coil' |
| Cooling Demand | cooling_demand | 18 | input | boolean |  |  | post_heating_cooling_type == 'external_chilled_water_cooling_coil' or post_heating_cooling_type == 'external_combined_heating_cooling_water_coil' |
| Outdoor and Exhaust Dampers Open | outdoor_exhaust_dampers_open | 21 | input | boolean |  |  |  |
| Heating Pump Running | heating_pump_running | 27 | input | boolean |  |  |  |
| Combined/Cooling Coil Circulation Pump | cooling_pump_running | 28 | input | boolean |  |  | post_heating_cooling_type == 'external_chilled_water_cooling_coil' or post_heating_cooling_type == 'external_combined_heating_cooling_water_coil' |
| External Off or Fire Alarm | external_off_or_fire_alarm | 37 | input | boolean |  |  |  |
| External Level 3 Active | external_level_3_active | 38 | input | boolean |  |  |  |
| Geothermal Heat Exchanger Fault | geothermal_heat_exchanger_fault | 60 | input | boolean |  |  |  |
| Operating Panel Fault | operating_panel_fault | 61 | input | boolean |  |  |  |
| Reheater Frost Protection Fault | reheater_frost_protection_fault | 62 | input | boolean |  |  |  |
| Exhaust Air Fan Fault | exhaust_air_fan_fault | 63 | input | boolean |  |  |  |
| Supply Air Fan Fault | supply_air_fan_fault | 64 | input | boolean |  |  |  |
| Outdoor Air Temperature Sensor Fault | outdoor_air_temperature_sensor_fault | 65 | input | boolean |  |  |  |
| Exhaust Air Temperature Sensor Fault | exhaust_air_temperature_sensor_fault | 66 | input | boolean |  |  |  |
| Extract Air Temperature Sensor Fault | extract_air_temperature_sensor_fault | 67 | input | boolean |  |  |  |
| Supply Air Temperature Sensor Fault | supply_air_temperature_sensor_fault | 68 | input | boolean |  |  |  |
| Preheater Temperature Sensor Fault | preheater_temperature_sensor_fault | 69 | input | boolean |  |  | preheater_type == 'electric' |
| External Supply Air Temperature Sensor Fault | external_supply_air_temperature_sensor_fault | 70 | input | boolean |  |  | post_heating_cooling_type == 'external_chilled_water_cooling_coil' or post_heating_cooling_type == 'external_combined_heating_cooling_water_coil' |
| External Outdoor Air Temperature Sensor Fault | external_outdoor_air_temperature_sensor_fault | 71 | input | boolean |  |  |  |
| External Room Temperature Sensor Fault | external_room_temperature_sensor_fault | 72 | input | boolean |  |  |  |
| Fan Communication Fault | fan_communication_fault | 73 | input | boolean |  |  |  |
| Low Supply Air Temperature Fault | low_supply_air_temperature_fault | 74 | input | boolean |  |  |  |
| Filter Fault | filter_fault | 75 | input | boolean |  |  |  |
| Low Preheater Temperature Fault | low_preheater_temperature_fault | 76 | input | boolean |  |  | preheater_type == 'electric' |
| Reheater Frost Protection Active | reheater_frost_protection_active | 80 | input | boolean |  |  |  |
| Modbus Sensor Fault | modbus_sensor_fault | 88 | input | boolean |  |  |  |
| External Frost Protection Active | external_frost_protection_active | 108 | input | boolean |  |  |  |

## Additional information

<!-- mm-kept start -->
Ventilation Level and the four airflow setpoints write holding registers with function code 6. A write changes how the unit runs. The workbook does not say whether the value is kept, or which operating mode must be active.

Ao2 and Ao3 are read-only 0–10 V command signals, not valve position. H11 is the circulation pump for the cooling and combined-coil setups. H2 is not treated as a preheater signal, because Pichler also uses it for an earth-heat-exchanger pump or damper.

The diagnostic model register maps 0 to LG350, 1 to LG450, and 2 to LG740. The workbook has no LG1000 code, so the register does not pick the template model. Inputs 80 and 108 are not tied to equipment. Air quality and the earth-heat exchanger are not options.

Source: Pichler workbook `LIST_Modbus_ES2020_FW_LG350_LG450_LG740_LG1000_v2.1.0`, and the LG350/LG450 installation documentation.
<!-- mm-kept end -->
