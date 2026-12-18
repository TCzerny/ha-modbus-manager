# Growatt MIN/MOD/MAX Series Inverter

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Growatt MIN/MOD/MAX Series Inverter
- **Manufacturer**: Growatt
- **Model**: MIN/MOD/MAX Series Dynamic
- **Type**: PV_Hybrid_Inverter
- **Default prefix**: Growatt
- **Default slave ID**: 1
- **Firmware**: 1.0.0
- **Template version**: 1.0.3
- **Description**: Dynamic template for Growatt MIN, MOD, and MAX series hybrid inverters. Supports battery-enabled models with PV, grid, and battery monitoring.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| battery_config | Battery configuration | none, standard_battery | standard_battery |
| firmware_version | Modbus register profile; names differ from the inverter UI — pick by behavior, not by exact string match | 1.0.0 (Default profile — recommended if unsure) | 1.0.0 |

### valid models

| Model | phases | mppt_count | string_count | battery_enabled | max_ac_output_power |
| --- | --- | --- | --- | --- | --- |
| MIN-2500TL-X | 1 | 2 | 2 | true | 2500 |
| MIN-2500TL-XE | 1 | 2 | 2 | true | 2500 |
| MIN-3000TL-X | 1 | 2 | 2 | true | 3000 |
| MIN-5000TL-X | 1 | 2 | 2 | true | 5000 |
| MIN-5000TL-XH | 1 | 2 | 2 | true | 5000 |
| MIN-6000TL-X | 1 | 2 | 2 | true | 6000 |
| MIN-6000TL-XH | 1 | 2 | 2 | true | 6000 |
| MOD-3000TL3-X | 3 | 2 | 2 | true | 3000 |
| MOD-3000TL3-XH | 3 | 2 | 2 | true | 3000 |
| MOD-4000TL3-X | 3 | 2 | 2 | true | 4000 |
| MOD-4000TL3-XH | 3 | 2 | 2 | true | 4000 |
| MOD-5000TL3-X | 3 | 2 | 2 | true | 5000 |
| MOD-5000TL3-XH | 3 | 2 | 2 | true | 5000 |
| MOD-6000TL-X | 3 | 2 | 2 | true | 6000 |
| MOD-6000TL3-X | 3 | 2 | 2 | true | 6000 |
| MOD-6000TL3-XH | 3 | 2 | 2 | true | 6000 |
| MOD-7000TL3-X | 3 | 2 | 2 | true | 7000 |
| MOD-7000TL3-XH | 3 | 2 | 2 | true | 7000 |
| MOD-8000TL3-X | 3 | 2 | 2 | true | 8000 |
| MOD-8000TL3-XH | 3 | 2 | 2 | true | 8000 |
| MOD-9000TL3-X | 3 | 2 | 2 | true | 9000 |
| MOD-9000TL3-XH | 3 | 2 | 2 | true | 9000 |
| MOD-10KTL3-XH | 3 | 2 | 2 | true | 10000 |
| MAX-50KTL3-LV | 3 | 6 | 6 | true | 50000 |
| MAX-50KTL3-MV | 3 | 6 | 6 | true | 50000 |
| MAX-60KTL3-LV | 3 | 6 | 6 | true | 60000 |
| MAX-60KTL3-MV | 3 | 6 | 6 | true | 60000 |
| MAX-80KTL3-LV | 3 | 7 | 7 | true | 80000 |
| MAX-80KTL3-MV | 3 | 7 | 7 | true | 80000 |
| MAX-100KTL3-LV | 3 | 10 | 10 | true | 100000 |
| MAX-100KTL3-X | 3 | 10 | 10 | true | 100000 |
| MAX-125KTL3-X | 3 | 10 | 10 | true | 125000 |
| MAX-185KTL3-X | 3 | 9 | 9 | true | 185000 |
| MAX-200KTL3-X | 3 | 12 | 12 | true | 200000 |
| MAX-253KTL3-X | 3 | 15 | 15 | true | 253000 |

<!-- mm-info:growatt_min_mod_max_dynamic.yaml start -->
Phase count comes from the selected model. MIN is single phase. MOD and MAX are three phase, and those models create the phase 2 and phase 3 grid sensors. MPPT count on a MAX row does not add PV entities. This template reads two MPPTs.

Battery entities follow the battery configuration option. The model's battery column does not create them. The default `standard_battery` creates them. `none` hides them.

MAX rows use the same MIN/MOD register map. The MAX protocol map (input 0–52, holding 0–42) is not in this template.
<!-- mm-info:growatt_min_mod_max_dynamic.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Inverter machine status | machine_status | 3000 | input | uint16 |  |  |  |
| Inverter run status | run_status | 3000 | input | uint16 |  |  |  |
| PV total power | pv_total_power | 3001 | input | uint32 | W | 0.1 |  |
| PV1 voltage | pv1_voltage | 3003 | input | uint16 | V | 0.1 |  |
| PV1 current | pv1_current | 3004 | input | uint16 | A | 0.1 |  |
| PV1 power | pv1_power | 3005 | input | uint32 | W | 0.1 |  |
| PV2 voltage | pv2_voltage | 3007 | input | uint16 | V | 0.1 |  |
| PV2 current | pv2_current | 3008 | input | uint16 | A | 0.1 |  |
| PV2 power | pv2_power | 3009 | input | uint32 | W | 0.1 |  |
| Output power | output_power | 3023 | input | uint32 | W | 0.1 |  |
| Grid frequency | grid_frequency | 3025 | input | uint16 | Hz | 0.01 |  |
| Grid voltage | grid_voltage | 3026 | input | uint16 | V | 0.1 |  |
| Grid output current | grid_output_current | 3027 | input | uint16 | A | 0.1 |  |
| Grid output apparent power | grid_output_apparent_power | 3028 | input | uint32 | VA | 0.1 |  |
| Three phase grid voltage (2) | grid_voltage_phase_2 | 3030 | input | uint16 | V | 0.1 | phases == 3 |
| Three phase grid output current (2) | grid_current_phase_2 | 3031 | input | uint16 | A | 0.1 | phases == 3 |
| Three phase grid output power (2) | grid_power_phase_2 | 3032 | input | uint32 | VA | 0.1 | phases == 3 |
| Three phase grid voltage (3) | grid_voltage_phase_3 | 3034 | input | uint16 | V | 0.1 | phases == 3 |
| Three phase grid output current (3) | grid_current_phase_3 | 3035 | input | uint16 | A | 0.1 | phases == 3 |
| Three phase grid output power (3) | grid_power_phase_3 | 3036 | input | uint32 | VA | 0.1 | phases == 3 |
| Three phase grid voltage RS | grid_voltage_rs | 3038 | input | uint16 | V | 0.1 | phases == 3 |
| Three phase grid voltage ST | grid_voltage_st | 3039 | input | uint16 | V | 0.1 | phases == 3 |
| Three phase grid voltage TR | grid_voltage_tr | 3040 | input | uint16 | V | 0.1 | phases == 3 |
| Total forward power | total_forward_power | 3041 | input | uint32 | W | 0.1 |  |
| Total reverse power | total_reverse_power | 3043 | input | uint32 | W | 0.1 |  |
| Total load power | total_load_power | 3045 | input | uint32 | W | 0.1 |  |
| Work time total | work_time_total | 3047 | input | uint32 | s | 0.5 |  |
| Today generate energy | daily_generation_energy | 3049 | input | uint32 | kWh | 0.1 |  |
| Total generate energy | total_generation_energy | 3051 | input | uint32 | kWh | 0.1 |  |
| PV Energy total | pv_energy_total | 3053 | input | uint32 | kWh | 0.1 |  |
| PV1 Energy today | pv1_energy_today | 3055 | input | uint32 | kWh | 0.1 |  |
| PV1 Energy total | pv1_energy_total | 3057 | input | uint32 | kWh | 0.1 |  |
| PV2 Energy today | pv2_energy_today | 3059 | input | uint32 | kWh | 0.1 |  |
| PV2 Energy total | pv2_energy_total | 3061 | input | uint32 | kWh | 0.1 |  |
| Today energy to user | daily_energy_to_user | 3067 | input | uint32 | kWh | 0.1 |  |
| Total energy to user | total_energy_to_user | 3069 | input | uint32 | kWh | 0.1 |  |
| Today energy to grid | daily_energy_to_grid | 3071 | input | uint32 | kWh | 0.1 |  |
| Total energy to grid | total_energy_to_grid | 3073 | input | uint32 | kWh | 0.1 |  |
| Today energy of user load | daily_energy_load | 3075 | input | uint32 | kWh | 0.1 |  |
| Total energy of user load | total_energy_load | 3077 | input | uint32 | kWh | 0.1 |  |
| Derating mode | derating_mode | 3086 | input | uint16 |  |  |  |
| Inverter temperature | inverter_temperature | 3093 | input | int16 | °C | 0.1 |  |
| IPM Inverter temperature | ipm_temperature | 3094 | input | int16 | °C | 0.1 |  |
| Boost temperature | boost_temperature | 3095 | input | int16 | °C | 0.1 |  |
| Communications board temperature | comm_board_temperature | 3097 | input | int16 | °C | 0.1 |  |
| P Bus inside voltage | p_bus_voltage | 3098 | input | uint16 | V | 0.1 |  |
| N Bus inside voltage | n_bus_voltage | 3099 | input | uint16 | V | 0.1 |  |
| Inverter output Power Factor | power_factor | 3100 | input | uint16 |  | 0.001 |  |
| Real output power percent | real_output_power_percent | 3101 | input | uint16 | % | 1 |  |
| Output Maxpower Limited | output_maxpower_limited | 3102 | input | uint32 | W | 0.1 |  |
| Inverter standby flag | standby_flag | 3104 | input | uint16 |  |  |  |
| Fault code | fault_code | 3105 | input | uint16 |  |  |  |
| Warning code | warning_code | 3106 | input | uint16 |  |  |  |
| Today discharge energy | daily_discharge_energy | 3125 | input | uint32 | kWh | 0.1 | battery_config != 'none' |
| Total discharge energy | total_discharge_energy | 3127 | input | uint32 | kWh | 0.1 | battery_config != 'none' |
| Today charge energy | daily_charge_energy | 3129 | input | uint32 | kWh | 0.1 | battery_config != 'none' |
| Total charge energy | total_charge_energy | 3131 | input | uint32 | kWh | 0.1 | battery_config != 'none' |
| Work mode | work_mode | 3144 | input | uint16 |  |  | battery_config != 'none' |
| Storage Fault code | storage_fault_code | 3167 | input | uint16 |  |  | battery_config != 'none' |
| Storage Warning code | storage_warning_code | 3168 | input | uint16 |  |  | battery_config != 'none' |
| Battery voltage | battery_voltage | 3169 | input | uint16 | V | 0.01 | battery_config != 'none' |
| Battery current | battery_current | 3170 | input | int16 | A | 0.1 | battery_config != 'none' |
| Battery SoC | battery_soc | 3171 | input | uint16 | % | 1 | battery_config != 'none' |
| Discharge power | discharge_power | 3178 | input | uint32 | W | 0.1 | battery_config != 'none' |
| Charge power | charge_power | 3180 | input | uint32 | W | 0.1 | battery_config != 'none' |
| Firmware version | firmware_version | 9 | holding | string |  |  |  |
| Control firmware version | control_firmware_version | 12 | holding | string |  |  |  |
| Serial number | serial_number | 3001 | holding | string |  |  |  |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Remote On/Off | remote_on_off | switch | 0 | holding | uint16 |  |  |  |
| Max output active power | max_output_active_power | number | 3 | holding | uint16 | % | 1 |  |
| Discharge Power Rate (Grid First) | grid_first_discharge_power_rate | number | 3036 | holding | uint16 |  |  | battery_config != 'none' |
| Stop Discharge SOC (Grid First) | grid_first_stop_soc | number | 3037 | holding | uint16 | % |  | battery_config != 'none' |
| Discharge Power Rate (Bat First) | bat_first_discharge_power_rate | number | 3047 | holding | uint16 |  |  | battery_config != 'none' |
| Stop Charge SOC (Bat First) | bat_first_stop_soc | number | 3048 | holding | uint16 | % |  | battery_config != 'none' |
| AC Charge Enable | ac_charge_enable | switch | 3049 | holding | uint16 |  |  | battery_config != 'none' |
| LCD language | lcd_language | select | 15 | holding | uint16 |  |  |  |
| Communicate address | com_address | number | 3085 | holding | uint16 |  |  |  |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| PV generating | pv_generating | binary_sensor |  |
| Battery charging | battery_charging | binary_sensor | battery_config != 'none' |
| Battery discharging | battery_discharging | binary_sensor | battery_config != 'none' |

### Calculated sensors

| Name | Unique ID | Type | Unit | Condition |
| --- | --- | --- | --- | --- |
| PV1 Power | pv1_power_calculated | sensor | W |  |
| PV2 Power | pv2_power_calculated | sensor | W |  |
| Total PV Power | total_pv_power_calculated | sensor | W |  |
| Battery Power | battery_power | sensor | W | battery_config != 'none' |

## Additional information

<!-- mm-kept start -->
This template is beta. MAX support is preliminary and has not been checked on a MAX inverter. MIN and MOD share one register map. The map was taken from community configs for MIN-6000TL-XH, MOD-6000TL-X, and MOD-10KTL3-XH.

MIN and MOD follow Growatt Modbus RTU protocol V1.05 (2018-04-19). The MAX document is V1.13 (2019-01-16). A 32-bit value swaps the two words. Positive battery current is charging. Negative battery current is discharging. Communicate address writes the Modbus unit id.

Reference: [modbus_local_gateway device configs](https://github.com/timlaing/modbus_local_gateway/tree/main/custom_components/modbus_local_gateway/device_configs).
<!-- mm-kept end -->
