# KOSTAL Smart Energy Meter (KSEM, read-only)

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: KOSTAL Smart Energy Meter
- **Manufacturer**: KOSTAL
- **Model**: Smart Energy Meter
- **Type**: energy_meter
- **Default prefix**: ksem
- **Default slave ID**: 1
- **Template version**: 0.1.0
- **Description**: Read-only template for the KOSTAL Smart Energy Meter G1/G2: grid power, per-phase values, energy counters and the KOSTAL energy flow block.

## Dynamic Configuration

<!-- mm-info:kostal_smart_energy_meter.yaml start -->
This template has no options. It only reads. Use Modbus TCP port 502 and unit id 1. Turn the Modbus TCP slave on in the meter web UI. With TLS the meter listens on port 802.
<!-- mm-info:kostal_smart_energy_meter.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Product | product_id | 8193 | holding | uint16 |  |  |  |
| Vendor Name | vendor_name | 8196 | holding | string |  |  |  |
| Product Name | product_name | 8212 | holding | string |  |  |  |
| Serial Number | serial_number | 8228 | holding | string |  |  |  |
| Measuring Interval | measuring_interval | 8244 | holding | uint16 | ms |  |  |
| Firmware Version | meter_firmware_info | 40044 | holding | string |  |  |  |
| Active Power Import | active_power_import | 0 | holding | uint32 | W | 0.1 |  |
| Active Power Export | active_power_export | 2 | holding | uint32 | W | 0.1 |  |
| Reactive Power Import | reactive_power_import | 4 | holding | uint32 | var | 0.1 |  |
| Reactive Power Export | reactive_power_export | 6 | holding | uint32 | var | 0.1 |  |
| Apparent Power Import | apparent_power_import | 16 | holding | uint32 | VA | 0.1 |  |
| Apparent Power Export | apparent_power_export | 18 | holding | uint32 | VA | 0.1 |  |
| Power Factor | power_factor | 24 | holding | int32 |  | 0.001 |  |
| Grid Frequency | grid_frequency | 26 | holding | uint32 | Hz | 0.001 |  |
| L1 Active Power Import | l1_active_power_import | 40 | holding | uint32 | W | 0.1 |  |
| L1 Active Power Export | l1_active_power_export | 42 | holding | uint32 | W | 0.1 |  |
| L1 Reactive Power Import | l1_reactive_power_import | 44 | holding | uint32 | var | 0.1 |  |
| L1 Reactive Power Export | l1_reactive_power_export | 46 | holding | uint32 | var | 0.1 |  |
| L1 Apparent Power Import | l1_apparent_power_import | 56 | holding | uint32 | VA | 0.1 |  |
| L1 Apparent Power Export | l1_apparent_power_export | 58 | holding | uint32 | VA | 0.1 |  |
| L1 Current | l1_current | 60 | holding | uint32 | A | 0.001 |  |
| L1 Voltage | l1_voltage | 62 | holding | uint32 | V | 0.001 |  |
| L1 Power Factor | l1_power_factor | 64 | holding | int32 |  | 0.001 |  |
| L2 Active Power Import | l2_active_power_import | 80 | holding | uint32 | W | 0.1 |  |
| L2 Active Power Export | l2_active_power_export | 82 | holding | uint32 | W | 0.1 |  |
| L2 Reactive Power Import | l2_reactive_power_import | 84 | holding | uint32 | var | 0.1 |  |
| L2 Reactive Power Export | l2_reactive_power_export | 86 | holding | uint32 | var | 0.1 |  |
| L2 Apparent Power Import | l2_apparent_power_import | 96 | holding | uint32 | VA | 0.1 |  |
| L2 Apparent Power Export | l2_apparent_power_export | 98 | holding | uint32 | VA | 0.1 |  |
| L2 Current | l2_current | 100 | holding | uint32 | A | 0.001 |  |
| L2 Voltage | l2_voltage | 102 | holding | uint32 | V | 0.001 |  |
| L2 Power Factor | l2_power_factor | 104 | holding | int32 |  | 0.001 |  |
| L3 Active Power Import | l3_active_power_import | 120 | holding | uint32 | W | 0.1 |  |
| L3 Active Power Export | l3_active_power_export | 122 | holding | uint32 | W | 0.1 |  |
| L3 Reactive Power Import | l3_reactive_power_import | 124 | holding | uint32 | var | 0.1 |  |
| L3 Reactive Power Export | l3_reactive_power_export | 126 | holding | uint32 | var | 0.1 |  |
| L3 Apparent Power Import | l3_apparent_power_import | 136 | holding | uint32 | VA | 0.1 |  |
| L3 Apparent Power Export | l3_apparent_power_export | 138 | holding | uint32 | VA | 0.1 |  |
| L3 Current | l3_current | 140 | holding | uint32 | A | 0.001 |  |
| L3 Voltage | l3_voltage | 142 | holding | uint32 | V | 0.001 |  |
| L3 Power Factor | l3_power_factor | 144 | holding | int32 |  | 0.001 |  |
| Active Energy Import | active_energy_import | 514 | holding | uint32 | Wh | 0.1 |  |
| Active Energy Export | active_energy_export | 518 | holding | uint32 | Wh | 0.1 |  |
| Reactive Energy Import | reactive_energy_import | 522 | holding | uint32 | varh | 0.1 |  |
| Reactive Energy Export | reactive_energy_export | 526 | holding | uint32 | varh | 0.1 |  |
| Apparent Energy Import | apparent_energy_import | 546 | holding | uint32 | VAh | 0.1 |  |
| Apparent Energy Export | apparent_energy_export | 550 | holding | uint32 | VAh | 0.1 |  |
| L1 Active Energy Import | l1_active_energy_import | 594 | holding | uint32 | Wh | 0.1 |  |
| L1 Active Energy Export | l1_active_energy_export | 598 | holding | uint32 | Wh | 0.1 |  |
| L2 Active Energy Import | l2_active_energy_import | 674 | holding | uint32 | Wh | 0.1 |  |
| L2 Active Energy Export | l2_active_energy_export | 678 | holding | uint32 | Wh | 0.1 |  |
| L3 Active Energy Import | l3_active_energy_import | 754 | holding | uint32 | Wh | 0.1 |  |
| L3 Active Energy Export | l3_active_energy_export | 758 | holding | uint32 | Wh | 0.1 |  |
| Energy Flow Block Type | energy_flow_block_type | 40960 | holding | string |  |  |  |
| Grid Power | grid_power | 40972 | holding | int32 | W |  |  |
| Inverter AC Power | inverter_ac_power | 40974 | holding | int32 | W |  |  |
| PV DC Power | pv_dc_power | 40976 | holding | int32 | W |  |  |
| Home Consumption | home_consumption | 40982 | holding | int32 | W |  |  |
| Battery Power | battery_power | 40984 | holding | int32 | W |  |  |
| System SoC | system_soc | 40986 | holding | uint16 | % |  |  |
| Home Consumption from PV | home_consumption_pv | 40988 | holding | uint32 | W |  |  |
| Home Consumption from Battery | home_consumption_battery | 40990 | holding | uint32 | W |  |  |
| Home Consumption from Grid | home_consumption_grid | 40992 | holding | uint32 | W |  |  |
| Wallbox Charge Mode | wallbox_charge_mode | 40994 | holding | uint16 |  |  |  |
| Wallbox Charge Power | wallbox_charge_power | 40996 | holding | uint32 | W |  |  |
| Wallbox Charge Power from PV | wallbox_charge_power_pv | 40998 | holding | uint32 | W |  |  |
| Wallbox Charge Power from Battery | wallbox_charge_power_battery | 41000 | holding | uint32 | W |  |  |
| Wallbox Charge Power from Grid | wallbox_charge_power_grid | 41002 | holding | uint32 | W |  |  |
| Inverter Control Values | inverter_control_values | 41010 | holding | uint32 | W |  |  |
| Curtailment Active | curtailment_active | 41012 | holding | uint16 |  |  |  |

## Additional information

<!-- mm-kept start -->
Checked on 8 November 2026 on a KSEM G2 (hardware v3), firmware 2.7.2, in Modbus Manager 1.3.12 on Home Assistant 2026.11. The energy counters matched an existing core Modbus configuration and the inverter's own meter registers. KSEM G1 is not checked.

Multi-register values are big-endian, high word first, with no word swap. Internal scales are fixed: 0.1 W, var, and VA; 0.001 A, V, and Hz; power factor 0.001; energy 0.1 Wh. Import and export are separate unsigned values. The SunSpec meter model from 40000 is not used, because its scale factors move.

The energy counters are uint64. The template reads the lower 32 bits at address plus 2. That is exact up to 429.4 MWh per counter. The static block at 40960 (software 2.6.0 or newer) is the KOSTAL system as this meter sees it: grid, inverter AC, PV DC, home consumption, battery (negative while charging), system state of charge, wallbox, and a curtailment flag. A generator outside that system is not in the block.

The firmware sensor unique id is `meter_firmware_info`. With the energy-meter device role it is copied to the device software version. Reactive power, apparent power, power factors, per-phase energy, and wallbox values are off by default.

Reference: KOSTAL KSEM G1/G2 Modbus interface description, 13 March 2025, valid for software 2.6.0.
<!-- mm-kept end -->
