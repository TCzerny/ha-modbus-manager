# inepro PRO380-Mod

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: inepro PRO380-Mod
- **Manufacturer**: inepro
- **Model**: PRO380-Mod
- **Type**: electricity_meter
- **Default prefix**: inepro_pro380
- **Default slave ID**: 1
- **Template version**: 1.0.0
- **Description**: Read-only three-phase electricity meter (Modbus RTU).

## Dynamic Configuration

<!-- mm-info:inepro_pro380_mod.yaml start -->
This template has no options. Every row is always created. It only reads.
<!-- mm-info:inepro_pro380_mod.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L1 Voltage | l1_voltage | 20482 | holding | float32 | V |  |  |
| L2 Voltage | l2_voltage | 20484 | holding | float32 | V |  |  |
| L3 Voltage | l3_voltage | 20486 | holding | float32 | V |  |  |
| Grid Frequency | grid_frequency | 20488 | holding | float32 | Hz |  |  |
| L1 Current | l1_current | 20492 | holding | float32 | A |  |  |
| L2 Current | l2_current | 20494 | holding | float32 | A |  |  |
| L3 Current | l3_current | 20496 | holding | float32 | A |  |  |
| Total Active Power | total_active_power | 20498 | holding | float32 | kW |  |  |
| L1 Active Power | l1_active_power | 20500 | holding | float32 | kW |  |  |
| L2 Active Power | l2_active_power | 20502 | holding | float32 | kW |  |  |
| L3 Active Power | l3_active_power | 20504 | holding | float32 | kW |  |  |
| Total Power Factor | total_power_factor | 20522 | holding | float32 |  |  |  |
| L1 Power Factor | l1_power_factor | 20524 | holding | float32 |  |  |  |
| L2 Power Factor | l2_power_factor | 20526 | holding | float32 |  |  |  |
| L3 Power Factor | l3_power_factor | 20528 | holding | float32 |  |  |  |
| Imported Energy | imported_energy | 24588 | holding | float32 | kWh |  |  |
| Exported Energy | exported_energy | 24600 | holding | float32 | kWh |  |  |

## Additional information

<!-- mm-kept start -->
Modbus RTU, function code 03, slave id 1. Addresses are the V1.18 hexadecimal protocol addresses converted to decimal, with no offset. Values are IEEE-754 float ABCD: big-endian bytes and words, and no word swap.

Checked on a Solar-Log branded PRO380-Mod that uses this register interface. That check covers these reads on that unit.

A function-code-03 read at hexadecimal 502A with count 8 timed out. Count 2 at 502A and count 6 at 502C succeeded. Total Power Factor stays in its own read group, every 300 seconds, so the optimizer does not merge it with the phase power factors, which are read every 60 seconds.

References: [PRO380-Mod product page](https://www.ineprometering.com/product/pro380-mod-electricity-meter), [PRO1-Mod and PRO380-Mod Modbus user manual V1.18](https://zeben.pt/download/ditSZmxWUDEwT2MrSno5WGVRd3B6RjRpcmxuM3d1QTR1SS8xeVlJSDVKSzNrWXpua0FJYko0YmphekRlM0Ria1F0WWJIQU5HdmpERmNBV3R5V2FQTldtTWZKZ3ViVkJKeG1CTWNjN1VmYmZXejArS2U2SytGRXAzdVAweUxmYXY%3D).
<!-- mm-kept end -->
