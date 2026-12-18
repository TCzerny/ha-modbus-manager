# Sungrow SG Series Inverter

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Sungrow SG Series Inverter
- **Manufacturer**: Sungrow
- **Model**: SG Series
- **Type**: PV_Inverter
- **Default prefix**: SG
- **Default slave ID**: 1
- **Firmware**: SAPPHIRE-H_xxxx
- **Template version**: 1.3.4
- **Description**: Dynamic template for Sungrow SG series residential and commercial PV grid-connected inverters. Based on Communication Protocol V1.1.53. (RS, RT, HX, KTL, KTL-MT, HV/BF, CX Series)

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| firmware_version | Modbus register profile; names differ from the inverter UI — pick by behavior, not by exact string match | SAPPHIRE-H_xxxx (Default profile — recommended if unsure) | SAPPHIRE-H_xxxx |
| connection_type | Physical Modbus path (LAN, WiNet-S, or RS485 gateway); affects which registers are available | LAN (Dedicated inverter Ethernet port (RJ45 on the inverter)), WINET (WiNet-S module — Wi-Fi or cable to the dongle (use this if you connect via the dongle, including its LAN port)), RS485 (Modbus TCP gateway on the inverter RS485 port (A1/B1), e.g. WaveShare — not native serial RTU in this integration) | LAN |

### valid models

| Model | phases | mppt_count | string_count | type_code | max_ac_output_power | max_current |
| --- | --- | --- | --- | --- | --- | --- |
| SG3.0RS | 1 | 2 | 1 | 0x2603 | 3000 | 14 |
| SG3.6RS | 1 | 2 | 1 | 0x2604 | 3680 | 16 |
| SG4.0RS | 1 | 2 | 1 | 0x2605 | 4000 | 18 |
| SG5.0RS | 1 | 2 | 1 | 0x2606 | 5000 | 23 |
| SG6.0RS | 1 | 2 | 1 | 0x2607 | 6000 | 27 |
| SG8.0RS | 1 | 3 | 1 | 0x2608 | 8000 | 36 |
| SG10RS | 1 | 3 | 1 | 0x2609 | 10000 | 45 |
| SG3.0RT | 3 | 2 | 1 | 0x243D | 3000 | 5 |
| SG4.0RT | 3 | 2 | 1 | 0x243E | 4000 | 6 |
| SG5.0RT | 3 | 2 | 1 | 0x2430 | 5000 | 8 |
| SG6.0RT | 3 | 2 | 1 | 0x2431 | 6000 | 10 |
| SG7.0RT | 3 | 2 | 3 | 0x243C | 7000 | 12 |
| SG8.0RT | 3 | 2 | 3 | 0x2432 | 8000 | 13 |
| SG10RT | 3 | 2 | 3 | 0x2433 | 10000 | 17 |
| SG12RT | 3 | 2 | 3 | 0x2434 | 12000 | 20 |
| SG15RT | 3 | 2 | 2 | 0x2435 | 15000 | 25 |
| SG20RT | 3 | 2 | 2 | 0x2437 | 20000 | 32 |
| SG30KTL | 3 | 2 | 4 | 0x27 | 30000 | 45 |
| SG36KTL | 3 | 2 | 5 | 0x2D | 36000 | 55 |
| SG40KTL | 3 | 2 | 4 | 0x2F | 40000 | 61 |
| SG60KTL | 3 | 1 | 14 | 0x010F | 60000 | 91 |
| SG80KTL | 3 | 1 | 18 | 0x0138 | 80000 | 121 |
| SG30KTL-M | 3 | 3 | 3 | 0x0141 | 30000 | 45 |
| SG40KTL-M | 3 | 3 | 3 | 0x0135 | 40000 | 61 |
| SG50KTL-M | 3 | 4 | 3 | 0x011B | 50000 | 76 |
| SG60KTL-M | 3 | 4 | 4 | 0x0131 | 60000 | 91 |
| SG30CX | 3 | 3 | 2 | 0x2C10 | 30000 | 45 |
| SG33CX | 3 | 3 | 2 | 0x2C00 | 33000 | 55 |
| SG40CX | 3 | 4 | 2 | 0x2C01 | 40000 | 67 |
| SG50CX | 3 | 5 | 2 | 0x2C02 | 50000 | 84 |
| SG75CX | 3 | 9 | 2 | 0x2C22 | 75000 | 114 |
| SG100CX | 3 | 12 | 2 | 0x2C12 | 100000 | 152 |
| SG110CX | 3 | 9 | 2 | 0x2C06 | 110000 | 159 |
| SG250HX | 3 | 12 | 2 | 0x2C0C | 250000 | 379 |
| SG320HX | 3 | 12 | 2 | 0x2C26 | 320000 | 485 |
| SG350HX | 3 | 12 | 2 | 0x2C27 | 350000 | 530 |
| SG10KTL | 3 | 2 | 3 | 0x26 | 10000 | 15 |
| SG12KTL | 3 | 2 | 3 | 0x29 | 12000 | 18 |
| SG15KTL | 3 | 2 | 3 | 0x28 | 15000 | 23 |
| SG20KTL | 3 | 2 | 3 | 0x2A | 20000 | 30 |

<!-- mm-info:sungrow_sg_dynamic.yaml start -->
Phase count, MPPT count, and string count come from the selected model. They are not separate options.

`connection_type` LAN is the inverter Ethernet port. RS485 is a Modbus TCP gateway on the inverter RS485 port, not a native serial hub, and it uses the same map as LAN. WiNet hides the registers the dongle does not forward. The Condition column shows which rows exist only on RT, CX, HX, or KTL.
<!-- mm-info:sungrow_sg_dynamic.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Protocol num | protocol_num | 4949 | input | uint32 |  |  |  |
| Protocol version raw | protocol_version_raw | 4951 | input | uint32 |  |  |  |
| Certification version of ARM Software | certification_version_arm_software | 4953 | input | string |  |  |  |
| Certification version of DSP Software | certification_version_dsp_software | 4968 | input | string |  |  |  |
| Sungrow inverter serial | inverter_serial | 4989 | input | string |  |  |  |
| Sungrow device type code | sungrow_device_type_code | 4999 | input | uint16 |  |  |  |
| Output type | output_type | 5001 | input | uint16 |  |  |  |
| Daily PV generation | daily_pv_generation | 5002 | input | uint16 | kWh | 0.1 |  |
| Total PV generation | total_pv_generation | 5003 | input | uint32 | kWh |  |  |
| Total running time | total_running_time | 5005 | input | uint32 | h |  |  |
| Inverter temperature | inverter_temperature | 5007 | input | int16 | °C | 0.1 |  |
| Total apparent power | total_apparent_power | 5008 | input | uint32 | VA |  | selected_model in [SG3.0RT, SG4.0RT, SG5.0RT, SG6.0RT, SG7.0RT, SG8.0RT, SG10RT, SG12RT, SG15RT, SG20RT, SG10KTL, SG12KTL, SG15KTL, SG20KTL, SG30KTL, SG36KTL, SG40KTL, SG60KTL, SG80KTL, SG30KTL-M, SG40KTL-M, SG50KTL-M, SG60KTL-M, SG30CX, SG33CX, SG40CX, SG50CX, SG75CX, SG100CX, SG110CX, SG250HX, SG320HX, SG350HX] |
| MPPT1 voltage | mppt1_voltage | 5010 | input | uint16 | V | 0.1 |  |
| MPPT1 current | mppt1_current | 5011 | input | uint16 | A | 0.1 |  |
| MPPT2 voltage | mppt2_voltage | 5012 | input | uint16 | V | 0.1 | mppt_count >= 2 |
| MPPT2 current | mppt2_current | 5013 | input | uint16 | A | 0.1 | mppt_count >= 2 |
| MPPT3 voltage | mppt3_voltage | 5014 | input | uint16 | V | 0.1 | mppt_count >= 3 |
| MPPT3 current | mppt3_current | 5015 | input | uint16 | A | 0.1 | mppt_count >= 3 |
| Total DC power | total_dc_power | 5016 | input | uint32 | W | 1 |  |
| Phase A voltage | phase_a_voltage | 5018 | input | uint16 | V | 0.1 |  |
| Phase B voltage | phase_b_voltage | 5019 | input | uint16 | V | 0.1 | phases >= 2 |
| Phase C voltage | phase_c_voltage | 5020 | input | uint16 | V | 0.1 | phases >= 2 |
| Phase A current | phase_a_current | 5021 | input | uint16 | A | 0.1 |  |
| Phase B current | phase_b_current | 5022 | input | uint16 | A | 0.1 | phases >= 2 |
| Phase C current | phase_c_current | 5023 | input | uint16 | A | 0.1 | phases >= 2 |
| Total active power | total_active_power | 5030 | input | uint32 | W | 1 |  |
| Reactive power | reactive_power | 5032 | input | int32 | W | 1 |  |
| Power Factor raw | power_factor_raw | 5034 | input | int16 | % | 0.001 |  |
| Grid frequency | grid_frequency | 5035 | input | uint16 | Hz | 0.1 |  |
| Work state | work_state | 5037 | input | uint16 |  |  |  |
| Running State | running_state | 5080 | input | uint32 |  |  | selected_model != SG5.5RS-JP |
| Meter active power raw | meter_active_power_raw | 5082 | input | int32 | W | 1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT, SG3.0RS, SG3.6RS, SG4.0RS, SG5.0RS, SG6.0RS, SG8.0RS, SG10RS] |
| Meter Phase A power | meter_phase_a_power | 5084 | input | int32 | W | 1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Meter Phase B power | meter_phase_b_power | 5086 | input | int32 | W | 1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Meter Phase C power | meter_phase_c_power | 5088 | input | int32 | W | 1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Load Power | load_power | 5090 | input | int32 | W | 1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Daily exported energy | daily_exported_energy | 5092 | input | uint32 | kWh | 0.1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Total exported energy | total_exported_energy | 5094 | input | uint32 | kWh | 0.1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT, SG3.0RS, SG3.6RS, SG4.0RS, SG5.0RS, SG6.0RS, SG8.0RS, SG10RS] |
| Daily Imported Energy | daily_imported_energy | 5096 | input | uint32 | kWh | 0.1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Total Imported Energy | total_imported_energy | 5098 | input | uint32 | kWh | 0.1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT, SG3.0RS, SG3.6RS, SG4.0RS, SG5.0RS, SG6.0RS, SG8.0RS, SG10RS] |
| Daily Direct Energy Consumption | daily_direct_energy_consumption | 5100 | input | uint32 | kWh | 0.1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Total Direct Energy Consumption | total_direct_energy_consumption | 5102 | input | uint32 | kWh | 1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M, SG10RT] |
| Daily running time | daily_running_time | 5112 | input | uint16 | min | 1 |  |
| MPPT4 voltage | mppt4_voltage | 5114 | input | uint16 | V | 0.1 | mppt_count >= 4 |
| MPPT4 current | mppt4_current | 5115 | input | uint16 | A | 0.1 | mppt_count >= 4 |
| MPPT5 voltage | mppt5_voltage | 5116 | input | uint16 | V | 0.1 | mppt_count >= 5 |
| MPPT5 current | mppt5_current | 5117 | input | uint16 | A | 0.1 | mppt_count >= 5 |
| MPPT6 voltage | mppt6_voltage | 5118 | input | uint16 | V | 0.1 | mppt_count >= 6 |
| MPPT6 current | mppt6_current | 5119 | input | uint16 | A | 0.1 | mppt_count >= 6 |
| Monthly PV generation | monthly_pv_generation | 5127 | input | uint32 | kWh | 0.1 |  |
| MPPT7 voltage | mppt7_voltage | 5120 | input | uint16 | V | 0.1 | mppt_count >= 7 |
| MPPT7 current | mppt7_current | 5121 | input | uint16 | A | 0.1 | mppt_count >= 7 |
| MPPT8 voltage | mppt8_voltage | 5122 | input | uint16 | V | 0.1 | mppt_count >= 8 |
| MPPT8 current | mppt8_current | 5123 | input | uint16 | A | 0.1 | mppt_count >= 8 |
| MPPT9 voltage | mppt9_voltage | 5129 | input | uint16 | V | 0.1 | mppt_count >= 9 |
| MPPT9 current | mppt9_current | 5130 | input | uint16 | A | 0.1 | mppt_count >= 9 |
| MPPT10 voltage | mppt10_voltage | 5131 | input | uint16 | V | 0.1 | mppt_count >= 10 |
| MPPT10 current | mppt10_current | 5132 | input | uint16 | A | 0.1 | mppt_count >= 10 |
| MPPT11 voltage | mppt11_voltage | 5133 | input | uint16 | V | 0.1 | mppt_count >= 11 |
| MPPT11 current | mppt11_current | 5134 | input | uint16 | A | 0.1 | mppt_count >= 11 |
| MPPT12 voltage | mppt12_voltage | 5135 | input | uint16 | V | 0.1 | mppt_count >= 12 |
| MPPT12 current | mppt12_current | 5136 | input | uint16 | A | 0.1 | mppt_count >= 12 |
| Work status 1 | work_status_1 | 5139 | input | uint16 |  |  | selected_model in [SG3.0RT, SG4.0RT, SG5.0RT, SG6.0RT, SG7.0RT, SG8.0RT, SG10RT, SG12RT, SG15RT, SG20RT, SG30CX, SG33CX, SG40CX, SG50CX, SG75CX, SG100CX, SG110CX, SG250HX, SG320HX, SG350HX] |
| Work status 2 | work_status_2 | 5140 | input | uint16 |  |  | selected_model in [SG3.0RT, SG4.0RT, SG5.0RT, SG6.0RT, SG7.0RT, SG8.0RT, SG10RT, SG12RT, SG15RT, SG20RT, SG30CX, SG33CX, SG40CX, SG50CX, SG75CX, SG100CX, SG110CX, SG250HX, SG320HX, SG350HX] |
| Total PV Generation (high precision) | total_pv_generation_high_precision | 5143 | input | uint32 | kWh | 0.1 |  |
| Negative voltage to ground | negative_voltage_ground | 5145 | input | int16 | V | 0.1 |  |
| Bus voltage | bus_voltage | 5146 | input | uint16 | V | 0.1 |  |
| Grid frequency (high precision) | grid_frequency_hp | 5147 | input | uint16 | Hz | 0.01 |  |
| PID work state | pid_work_state | 5149 | input | uint16 |  |  |  |
| PID alarm code | pid_alarm_code | 5150 | input | uint16 |  |  |  |
| Export power raw | export_power_raw | 5215 | input | int16 | W | 1 |  |
| Meter Power raw | meter_power_raw | 5217 | input | int16 | W | 1 |  |
| String 1 current | string_1_current | 7012 | input | uint16 | A | 0.01 | string_count >= 1 |
| String 2 current | string_2_current | 7013 | input | uint16 | A | 0.01 | string_count >= 2 |
| String 3 current | string_3_current | 7014 | input | uint16 | A | 0.01 | string_count >= 3 |
| String 4 current | string_4_current | 7015 | input | uint16 | A | 0.01 | string_count >= 4 |
| String 5 current | string_5_current | 7016 | input | uint16 | A | 0.01 | string_count >= 5 |
| String 6 current | string_6_current | 7017 | input | uint16 | A | 0.01 | string_count >= 6 |
| String 7 current | string_7_current | 7018 | input | uint16 | A | 0.01 | string_count >= 7 |
| String 8 current | string_8_current | 7019 | input | uint16 | A | 0.01 | string_count >= 8 |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Start/Stop Control | start_stop_control | select | 5005 | holding | uint16 |  |  |  |
| Power Limitation Switch | power_limitation_switch | select | 5006 | holding | uint16 |  |  |  |
| Power Limitation Setting | power_limitation_setting | number | 5007 | holding | uint16 | % | 0.1 |  |
| Export Power Limitation | export_power_limitation | select | 5009 | holding | uint16 |  |  | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M] |
| Export Power Limitation Value | export_power_limitation_value | number | 5010 | holding | uint16 | W |  | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M] |
| Current Transformer Output Current | ct_output_current | number | 5011 | holding | uint16 | A |  | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M] |
| Current Transformer Range | ct_range | number | 5012 | holding | uint16 | A |  | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M] |
| Current Transformer Type | ct_type | select | 5013 | holding | uint16 |  |  | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M] |
| Export Power Limitation Percentage | export_power_limitation_percentage | number | 5014 | holding | uint16 | % | 0.1 | selected_model in [SG5KTL-MT, SG6KTL-MT, SG8KTL-M, SG10KTL, SG10KTL-M, SG10KTL-MT, SG12KTL, SG12KTL-M, SG15KTL, SG15KTL-M, SG17KTL-M, SG20KTL, SG20KTL-M, SG30KTL, SG36KTL, SG40KTL, SG50KTL-M, SG60KTL-M, SG30KTL-M] |
| Power Factor Setting | power_factor_setting | number | 5018 | holding | int16 |  | 0.001 |  |
| Night SVG Switch | night_svg_switch | select | 5034 | holding | uint16 |  |  | selected_model in [SG3.0RT, SG4.0RT, SG5.0RT, SG6.0RT, SG7.0RT, SG8.0RT, SG10RT, SG12RT, SG15RT, SG20RT, SG30CX, SG33CX, SG40CX, SG50CX, SG75CX, SG100CX, SG110CX, SG250HX, SG320HX, SG350HX] |
| Reactive power adjustment mode | reactive_power_adjustment_mode | select | 5035 | holding | uint16 |  |  |  |
| Reactive power percentage setting | reactive_power_percentage_setting | number | 5036 | holding | int16 | 0.1% |  |  |
| Power limitation adjustment | power_limitation_adjustment | number | 5038 | holding | uint16 | 0.1kW |  |  |
| Reactive power adjustment | reactive_power_adjustment | number | 5039 | holding | int16 | 0.1kVar |  |  |
| PID Recovery | pid_recovery | select | 5040 | holding | uint16 |  |  | selected_model in [SG3.0RT, SG4.0RT, SG5.0RT, SG6.0RT, SG7.0RT, SG8.0RT, SG10RT, SG12RT, SG15RT, SG20RT, SG30CX, SG33CX, SG40CX, SG50CX, SG75CX, SG100CX, SG110CX, SG250HX, SG320HX, SG350HX] |
| Anti-PID | anti_pid | select | 5041 | holding | uint16 |  |  | selected_model in [SG250HX, SG320HX, SG350HX] |
| Full-Day PID Suppression | full_day_pid_suppression | select | 5042 | holding | uint16 |  |  | selected_model in [SG250HX, SG320HX, SG350HX] |
| Quick grid dispatch mode | quick_grid_dispatch_mode | select | 32568 | holding | uint16 |  |  | selected_model in [SG320HX, SG350HX] |
| Swift grid dispatch mode | swift_grid_dispatch_mode | select | 32569 | holding | uint16 |  |  | selected_model in [SG320HX, SG350HX] |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| PV generating | pv_generating | binary_sensor |  |
| PV generating (delay) | pv_generating_delay | binary_sensor |  |
| Exporting power | exporting_power | binary_sensor |  |
| Exporting power (delay) | exporting_power_delay | binary_sensor |  |
| Importing power | importing_power | binary_sensor |  |
| Importing power (delay) | importing_power_delay | binary_sensor |  |
| Positive load power | positive_load_power | binary_sensor |  |
| Negative load power | negative_load_power | binary_sensor |  |

### Calculated sensors

| Name | Unique ID | Type | Unit | Condition |
| --- | --- | --- | --- | --- |
| Protocol Version | protocol_version | sensor |  |  |
| MPPT1 Power | mppt1_power | sensor | W |  |
| MPPT2 Power | mppt2_power | sensor | W | mppt_count >= 2 |
| MPPT3 Power | mppt3_power | sensor | W | mppt_count >= 3 |
| MPPT4 Power | mppt4_power | sensor | W | mppt_count >= 4 |
| MPPT5 Power | mppt5_power | sensor | W | mppt_count >= 5 |
| MPPT6 Power | mppt6_power | sensor | W | mppt_count >= 6 |
| Total MPPT Power | total_mppt_power | sensor | W |  |
| Load Power | load_power | sensor | W | selected_model in [SG3.0RS, SG3.6RS, SG4.0RS, SG5.0RS, SG6.0RS, SG8.0RS, SG10RS] |
| Import Power | import_power | sensor | W |  |
| Export Power | export_power | sensor | W |  |
| Grid power signed | grid_power_signed | sensor | W |  |
| Total Load Power | total_load_power | sensor | W |  |
| Solar to Grid Efficiency | solar_to_grid_efficiency | sensor | % |  |
| Battery to Load Efficiency | battery_to_load_efficiency | sensor | % |  |
| Power Balance | power_balance | sensor | W |  |
| Phase A Power | phase_a_power | sensor | W |  |
| Phase B Power | phase_b_power | sensor | W | phases >= 2 |
| Phase C Power | phase_c_power | sensor | W | phases >= 2 |
| Meter Active Power | meter_active_power | sensor | W |  |
| Daily consumed energy | daily_consumed_energy | sensor | kWh |  |
| Total consumed energy | total_consumed_energy | sensor | kWh |  |
| Inverter Status Display | inverter_status_display | sensor |  |  |
| Grid Status | grid_status | sensor |  |  |
| MPPT7 Power | mppt7_power | sensor | W | mppt_count >= 7 |
| MPPT8 Power | mppt8_power | sensor | W | mppt_count >= 8 |
| MPPT9 Power | mppt9_power | sensor | W | mppt_count >= 9 |
| MPPT10 Power | mppt10_power | sensor | W | mppt_count >= 10 |
| MPPT11 Power | mppt11_power | sensor | W | mppt_count >= 11 |
| MPPT12 Power | mppt12_power | sensor | W | mppt_count >= 12 |

## Additional information

<!-- mm-kept start -->
The map follows Sungrow communication protocol V1.1.53. For the Energy dashboard use `grid_power_signed`: positive is import, negative is export.
<!-- mm-kept end -->
