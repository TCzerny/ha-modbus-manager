# KOSTAL PLENTICORE G3

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: KOSTAL PLENTICORE G3
- **Manufacturer**: KOSTAL
- **Model**: PLENTICORE G3
- **Type**: PV_Hybrid_Inverter
- **Default prefix**: kostal
- **Default slave ID**: 71
- **Template version**: 0.2.1
- **Description**: Template for KOSTAL PLENTICORE G3 hybrid inverters: PV, AC, battery, power meter and energy counters, plus optional external battery control (charge/discharge limit, minimum SoC) with cyclic writes.

## Dynamic Configuration

### Keepalive groups

| Group | Name | Interval |
| --- | --- | --- |
| battery_control | Battery control | 15 |

<!-- mm-info:kostal_plenticore_g3.yaml start -->
This template has no model options. Use Modbus TCP port 1502 and unit id 71. Turn Modbus on in the inverter web UI under Settings, then Modbus/SunSpec (TCP).

The three battery controls are off by default. They write only while Battery Management Mode at register 1080 is 2, external control via Modbus. Keep that sensor and Battery SoC enabled. Without the SoC sensor every minimum-SoC write is refused.
<!-- mm-info:kostal_plenticore_g3.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Modbus Byte Order | modbus_byte_order | 5 | holding | uint16 |  |  |  |
| Modbus Unit ID | modbus_unit_id | 4 | holding | uint16 |  |  |  |
| Article Number | article_number | 6 | holding | string |  |  |  |
| Serial Number | serial_number | 14 | holding | string |  |  |  |
| Bidirectional Converters | bidirectional_converters | 30 | holding | uint16 |  |  |  |
| AC Phases | ac_phases | 32 | holding | uint16 |  |  |  |
| PV Strings | pv_strings | 34 | holding | uint16 |  |  |  |
| Hardware Version | hardware_version | 36 | holding | uint32 |  |  |  |
| Software Version MC | software_version_mc | 38 | holding | string |  |  |  |
| Software Version IOC | software_version_ioc | 46 | holding | string |  |  |  |
| Software Version | inverter_firmware_info | 58 | holding | string |  |  |  |
| Inverter State | inverter_state | 56 | holding | uint32 |  |  |  |
| Controller Temperature | controller_temperature | 98 | holding | float32 | °C |  |  |
| Total DC Power | total_dc_power | 100 | holding | float32 | W |  |  |
| Energy Manager State | energy_manager_state | 104 | holding | uint32 |  |  |  |
| Home Consumption from Battery | home_consumption_battery | 106 | holding | float32 | W |  |  |
| Home Consumption from Grid | home_consumption_grid | 108 | holding | float32 | W |  |  |
| Total Home Consumption from Battery | total_home_consumption_battery | 110 | holding | float32 | Wh |  |  |
| Total Home Consumption from Grid | total_home_consumption_grid | 112 | holding | float32 | Wh |  |  |
| Total Home Consumption from PV | total_home_consumption_pv | 114 | holding | float32 | Wh |  |  |
| Home Consumption from PV | home_consumption_pv | 116 | holding | float32 | W |  |  |
| Total Home Consumption | total_home_consumption | 118 | holding | float32 | Wh |  |  |
| Isolation Resistance | isolation_resistance | 120 | holding | float32 | Ω |  |  |
| Power Limit from EVU | power_limit_evu | 122 | holding | float32 | % |  |  |
| Home Consumption Rate | home_consumption_rate | 124 | holding | float32 | % |  |  |
| Worktime | worktime | 144 | holding | float32 | s |  |  |
| Cos Phi | cos_phi | 150 | holding | float32 |  |  |  |
| Grid Frequency | grid_frequency | 152 | holding | float32 | Hz |  |  |
| Phase 1 Current | phase1_current | 154 | holding | float32 | A |  |  |
| Phase 1 Active Power | phase1_active_power | 156 | holding | float32 | W |  |  |
| Phase 1 Voltage | phase1_voltage | 158 | holding | float32 | V |  |  |
| Phase 2 Current | phase2_current | 160 | holding | float32 | A |  |  |
| Phase 2 Active Power | phase2_active_power | 162 | holding | float32 | W |  |  |
| Phase 2 Voltage | phase2_voltage | 164 | holding | float32 | V |  |  |
| Phase 3 Current | phase3_current | 166 | holding | float32 | A |  |  |
| Phase 3 Active Power | phase3_active_power | 168 | holding | float32 | W |  |  |
| Phase 3 Voltage | phase3_voltage | 170 | holding | float32 | V |  |  |
| Total AC Active Power | total_ac_active_power | 172 | holding | float32 | W |  |  |
| Total AC Reactive Power | total_ac_reactive_power | 174 | holding | float32 | var |  |  |
| Total AC Apparent Power | total_ac_apparent_power | 178 | holding | float32 | VA |  |  |
| Battery Charge Current Limit | battery_charge_current | 190 | holding | float32 | A |  |  |
| Battery Cycles | battery_cycles | 194 | holding | float32 |  |  |  |
| Battery Current | battery_current | 200 | holding | float32 | A |  |  |
| PSSB Fuse State | pssb_fuse_state | 202 | holding | float32 |  |  |  |
| Battery Ready Flag | battery_ready_flag | 208 | holding | float32 |  |  |  |
| Battery SoC | battery_soc | 210 | holding | float32 | % |  |  |
| Battery Temperature | battery_temperature | 214 | holding | float32 | °C |  |  |
| Battery Voltage | battery_voltage | 216 | holding | float32 | V |  |  |
| Meter Cos Phi | meter_cos_phi | 218 | holding | float32 |  |  |  |
| Meter Frequency | meter_frequency | 220 | holding | float32 | Hz |  |  |
| Meter Phase 1 Current | meter_phase1_current | 222 | holding | float32 | A |  |  |
| Meter Phase 1 Active Power | meter_phase1_active_power | 224 | holding | float32 | W |  |  |
| Meter Phase 1 Reactive Power | meter_phase1_reactive_power | 226 | holding | float32 | var |  |  |
| Meter Phase 1 Apparent Power | meter_phase1_apparent_power | 228 | holding | float32 | VA |  |  |
| Meter Phase 1 Voltage | meter_phase1_voltage | 230 | holding | float32 | V |  |  |
| Meter Phase 2 Current | meter_phase2_current | 232 | holding | float32 | A |  |  |
| Meter Phase 2 Active Power | meter_phase2_active_power | 234 | holding | float32 | W |  |  |
| Meter Phase 2 Reactive Power | meter_phase2_reactive_power | 236 | holding | float32 | var |  |  |
| Meter Phase 2 Apparent Power | meter_phase2_apparent_power | 238 | holding | float32 | VA |  |  |
| Meter Phase 2 Voltage | meter_phase2_voltage | 240 | holding | float32 | V |  |  |
| Meter Phase 3 Current | meter_phase3_current | 242 | holding | float32 | A |  |  |
| Meter Phase 3 Active Power | meter_phase3_active_power | 244 | holding | float32 | W |  |  |
| Meter Phase 3 Reactive Power | meter_phase3_reactive_power | 246 | holding | float32 | var |  |  |
| Meter Phase 3 Apparent Power | meter_phase3_apparent_power | 248 | holding | float32 | VA |  |  |
| Meter Phase 3 Voltage | meter_phase3_voltage | 250 | holding | float32 | V |  |  |
| Meter Total Active Power | meter_total_active_power | 252 | holding | float32 | W |  |  |
| Meter Total Reactive Power | meter_total_reactive_power | 254 | holding | float32 | var |  |  |
| Meter Total Apparent Power | meter_total_apparent_power | 256 | holding | float32 | VA |  |  |
| DC1 Current | dc1_current | 258 | holding | float32 | A |  |  |
| DC1 Power | dc1_power | 260 | holding | float32 | W |  |  |
| DC1 Voltage | dc1_voltage | 266 | holding | float32 | V |  |  |
| DC2 Current | dc2_current | 268 | holding | float32 | A |  |  |
| DC2 Power | dc2_power | 270 | holding | float32 | W |  |  |
| DC2 Voltage | dc2_voltage | 276 | holding | float32 | V |  |  |
| DC3 Current | dc3_current | 278 | holding | float32 | A |  |  |
| DC3 Power | dc3_power | 280 | holding | float32 | W |  |  |
| DC3 Voltage | dc3_voltage | 286 | holding | float32 | V |  |  |
| Total Yield | total_yield | 320 | holding | float32 | Wh |  |  |
| Daily Yield | daily_yield | 322 | holding | float32 | Wh |  |  |
| Yearly Yield | yearly_yield | 324 | holding | float32 | Wh |  |  |
| Monthly Yield | monthly_yield | 326 | holding | float32 | Wh |  |  |
| Inverter Network Name | network_name | 384 | holding | string |  |  |  |
| Battery Gross Capacity | battery_gross_capacity | 512 | holding | uint32 | Ah |  |  |
| Battery Actual SoC | battery_actual_soc | 514 | holding | uint16 | % |  |  |
| Battery Manufacturer | battery_manufacturer | 517 | holding | string |  |  |  |
| Battery Serial Number | battery_serial_number | 527 | holding | uint32 |  |  |  |
| Battery Work Capacity | battery_work_capacity | 529 | holding | uint32 | Wh |  |  |
| Inverter Max Power | inverter_max_power | 531 | holding | uint16 | W |  |  |
| Active Power Setpoint | active_power_setpoint | 533 | holding | uint16 | % |  |  |
| Inverter Generation Power | inverter_generation_power | 575 | holding | int16 | W |  |  |
| Generation Energy | generation_energy | 577 | holding | uint32 | Wh |  |  |
| Battery Power | battery_power | 582 | holding | int16 | W |  |  |
| Battery Firmware | battery_firmware | 586 | holding | uint32 |  |  |  |
| Battery Type | battery_type | 588 | holding | uint16 |  |  |  |
| Product Name | product_name | 768 | holding | string |  |  |  |
| Power Class | power_class | 800 | holding | string |  |  |  |
| Cabinet Temperature | cabinet_temperature | 40162 | holding | float32 | °C |  |  |
| Heat Sink Temperature | heat_sink_temperature | 40164 | holding | float32 | °C |  |  |
| Transformer Temperature | transformer_temperature | 40166 | holding | float32 | °C |  |  |
| Inverter Events | inverter_events | 40172 | holding | uint32 |  |  |  |
| Inverter Vendor Events | inverter_vendor_events | 40176 | holding | uint32 |  |  |  |
| Battery Bank State | battery_bank_state | 40437 | holding | uint16 |  |  |  |
| Battery Bank Vendor State | battery_bank_vendor_state | 40438 | holding | uint16 |  |  |  |
| Battery Bank Events | battery_bank_events | 40441 | holding | uint32 |  |  |  |
| Battery Bank Vendor Events | battery_bank_vendor_events | 40445 | holding | uint32 |  |  |  |
| Battery Cell Voltage Max | battery_cell_voltage_max | 40452 | holding | uint16 | V | 0.001 |  |
| Battery Cell Voltage Min | battery_cell_voltage_min | 40455 | holding | uint16 | V | 0.001 |  |
| Battery Inverter State Request | battery_inverter_state_request | 40463 | holding | uint16 |  |  |  |
| Battery Set Operation | battery_set_operation | 40465 | holding | uint16 |  |  |  |
| Battery DC Setpoint | battery_dc_setpoint | 1034 | holding | float32 | W |  |  |
| Battery Max Charge Power Limit | battery_max_charge_limit | 1038 | holding | float32 | W |  |  |
| Battery Max Discharge Power Limit | battery_max_discharge_limit | 1040 | holding | float32 | W |  |  |
| Battery Minimum SoC | battery_min_soc | 1042 | holding | float32 | % |  |  |
| Battery Maximum SoC | battery_max_soc | 1044 | holding | float32 | % |  |  |
| Total DC Charge Energy | total_dc_charge_energy | 1046 | holding | float32 | Wh |  |  |
| Total DC Discharge Energy | total_dc_discharge_energy | 1048 | holding | float32 | Wh |  |  |
| Total AC Charge Energy | total_ac_charge_energy | 1050 | holding | float32 | Wh |  |  |
| Total AC Discharge Energy to Grid | total_ac_discharge_energy_grid | 1052 | holding | float32 | Wh |  |  |
| Total AC Charge Energy from Grid | total_ac_charge_energy_grid | 1054 | holding | float32 | Wh |  |  |
| Total DC PV Energy | total_dc_pv_energy | 1056 | holding | float32 | Wh |  |  |
| Total DC Energy PV1 | total_dc_energy_pv1 | 1058 | holding | float32 | Wh |  |  |
| Total DC Energy PV2 | total_dc_energy_pv2 | 1060 | holding | float32 | Wh |  |  |
| Total DC Energy PV3 | total_dc_energy_pv3 | 1062 | holding | float32 | Wh |  |  |
| Total AC Energy to Grid | total_ac_energy_grid | 1064 | holding | float32 | Wh |  |  |
| Battery Work Capacity (BM) | battery_work_capacity_bm | 1068 | holding | float32 | Wh |  |  |
| Battery Max Charge Power (BMS) | battery_max_charge_power_bms | 1076 | holding | float32 | W |  |  |
| Battery Max Discharge Power (BMS) | battery_max_discharge_power_bms | 1078 | holding | float32 | W |  |  |
| Battery Management Mode | battery_management_mode | 1080 | holding | uint16 |  |  |  |
| Installed Sensor Type | installed_sensor_type | 1082 | holding | uint16 |  |  |  |
| Battery Limit Max Charge Power | battery_limit_max_charge | 1280 | holding | float32 | W |  |  |
| Battery Limit Max Discharge Power | battery_limit_max_discharge | 1282 | holding | float32 | W |  |  |
| Battery Limit Fallback Charge Power | battery_limit_fallback_charge | 1284 | holding | float32 | W |  |  |
| Battery Limit Fallback Discharge Power | battery_limit_fallback_discharge | 1286 | holding | float32 | W |  |  |
| Battery Limit Fallback Time | battery_limit_fallback_time | 1288 | holding | uint32 | s |  |  |
| Total Energy Exported | total_energy_exported | 40346 | holding | uint32 | Wh |  |  |
| Total Energy Imported | total_energy_imported | 40354 | holding | uint32 | Wh |  |  |
| Battery SoH | battery_soh | 40428 | holding | uint16 | % |  |  |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Battery Charge Limit | battery_charge_limit_control | number | 1038 | holding | float32 | W |  |  |
| Battery Discharge Limit | battery_discharge_limit_control | number | 1040 | holding | float32 | W |  |  |
| Battery Minimum SoC | battery_min_soc_control | number | 1042 | holding | float32 | % |  |  |

## Additional information

<!-- mm-kept start -->
This template is beta. Reads were checked on 8 November 2026 on a PLENTICORE G3 M, UI/firmware 3.07.03.27599, with a BYD Battery-Box Premium HVS and a KOSTAL Smart Energy Meter. The same inverter was then run in Modbus Manager 1.3.12 on Home Assistant 2026.11. Other G3 sizes, MP G3, BI, PLENTICORE plus G2, and PIKO are not checked.

The default byte order is little-endian (CDAB), register 5 = 0. Float32 values swap the words. The uint32 values at 36, 56, and 104 swap the words too. Uint32 values from address 512 on arrive high word first, including 512, 527, 529, 577, 586, 1288, 40346, and 40354. Strings are big-endian and padded with NUL. The battery manufacturer is padded with spaces. Register 588 is read as uint16. M-TEC (0x10000) does not appear.

A read that starts inside a field, or that covers 71–97, 300–319, or 592–607, returns exception 2. The optimizer only merges adjacent registers, so those gaps are not requested. Battery current and power are negative while charging. Meter values at the grid connection are positive for import and negative for feed-in. Per-phase currents, reactive and apparent power, and the battery-management read-backs are off by default.

SunSpec model 113 adds cabinet, heat-sink, and transformer temperature, plus the event fields. Those event words read 0 on the tested unit, so their word order is not confirmed. The raw value stays in the numeric_value attribute. SunSpec model 802 adds the battery bank state. On the tested unit that state was STANDBY while the BYD battery idled at its minimum SoC, and FAULT after a failed reconnect from sleep.

Battery control uses the keepalive group, which writes every 15 seconds, one second apart. The group switch starts off after every restart. Turning it off stops the writes. The inverter returns to its own control after the timeout in the web UI. That timeout defaults to 30 seconds and is shared by registers 1024–1044. Any write to one of them resets it. Keep it at 30 seconds or more. See [cyclic writes](KEEPALIVE.md).

A discharge limit of 0 still lets the inverter's own consumption, about 260 W on the tested G3 M, come from the battery. The minimum SoC is written as at most the latest SoC. A minimum equal to the SoC holds the battery. A minimum above the current SoC disconnects the battery when sleep mode is on. On the test unit that was followed by a battery FAULT that needed an inverter restart. If the SoC reading is older than 30 seconds or unavailable, the write is refused and a cyclic round stops the whole group. A limit above the inverter's own limit reads back lower, which is accepted. Run only one writer for 1024–1044. Not in this template: AC setpoints 1024, 1026, and 1030, the DC setpoint 1034, maximum SoC 1044, and the section 3.5 limits 1280–1288.

Battery Minimum SoC Floor is a configuration number, 5 to 100 percent, default 5. It is kept across restarts. The minimum SoC follows the SoC down only to the floor and stays there while the SoC is lower. With a floor of 12 and a minimum SoC of 15, the inverter gets 15, then the SoC down to 12, then 12. The floor never lifts the minimum SoC above the value you set. Below the floor the minimum is above the SoC, so raise the floor above 5 only with sleep mode off. On the test unit that ran the 10-minute FeedIn/GridPreCheck cycle and the battery stayed connected. The floor is off by default together with the minimum SoC control. Changing it writes nothing and applies from the next write.

Reference: KOSTAL interface description Modbus (TCP) and SunSpec, revision 2.9 (17 July 2026), and the PLENTICORE G3 operating manual, chapter 15.
<!-- mm-kept end -->
