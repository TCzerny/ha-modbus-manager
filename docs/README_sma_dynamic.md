# SMA Sunny Tripower/Boy Series Inverter

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: SMA Sunny Tripower/Boy Series Inverter
- **Manufacturer**: SMA
- **Model**: Sunny Tripower/Boy Series Dynamic
- **Type**: PV_Inverter
- **Default prefix**: SMA
- **Default slave ID**: 1
- **Firmware**: 1.0.0
- **Template version**: 1.0.2
- **Description**: Dynamic template for SMA Sunny Tripower and Sunny Boy series inverters. Supports PV, grid monitoring.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| firmware_version | Modbus register profile; names differ from the inverter UI — pick by behavior, not by exact string match | 1.0.0 (Default profile — recommended if unsure) | 1.0.0 |

### valid models

| Model | phases | mppt_count | string_count | battery_enabled | max_ac_output_power |
| --- | --- | --- | --- | --- | --- |
| STP-5000TL | 3 | 2 | 2 | false | 5000 |
| STP-6000TL | 3 | 2 | 2 | false | 6000 |
| STP-7000TL | 3 | 2 | 2 | false | 7000 |
| STP-8000TL | 3 | 2 | 2 | false | 8000 |
| STP-10000TL | 3 | 2 | 2 | false | 10000 |
| STP-12000TL | 3 | 2 | 2 | false | 12000 |
| STP-15000TL | 3 | 2 | 2 | false | 15000 |
| STP-20000TL | 3 | 2 | 2 | false | 20000 |
| SB-2500 | 1 | 1 | 1 | false | 2500 |
| SB-3000 | 1 | 1 | 1 | false | 3000 |
| SB-4000 | 1 | 1 | 1 | false | 4000 |
| SB-5000 | 1 | 1 | 1 | false | 5000 |

<!-- mm-info:sma_dynamic.yaml start -->
Phase count and MPPT count come from the selected model. Sunny Tripower rows are three-phase with two MPPTs. Sunny Boy rows are single-phase with one MPPT. Sunny Boy addresses are preliminary.
<!-- mm-info:sma_dynamic.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Solar Production Total | solar_production_total | 30529 | input | uint32 | Wh | 1 |  |
| Daily Yield | daily_yield | 30535 | input | uint32 | Wh | 1 |  |
| DC Current | dc_current | 30769 | input | uint32 | A | 0.001 |  |
| DC Voltage | dc_voltage | 30771 | input | uint32 | V | 0.01 |  |
| DC Power | dc_power | 30773 | input | uint32 | W | 1 |  |
| DC Current Input 2 | dc_current_input_2 | 30957 | input | uint32 | A | 0.001 | mppt_count >= 2 |
| DC Voltage Input 2 | dc_voltage_input_2 | 30959 | input | uint32 | V | 0.01 | mppt_count >= 2 |
| DC Power Input 2 | dc_power_input_2 | 30961 | input | uint32 | W | 1 | mppt_count >= 2 |
| AC Power Total | ac_power_total | 30775 | input | uint32 | W | 1 |  |
| AC Power L1 | ac_power_l1 | 30777 | input | uint32 | W | 1 | phases >= 1 |
| AC Power L2 | ac_power_l2 | 30779 | input | uint32 | W | 1 | phases >= 2 |
| AC Power L3 | ac_power_l3 | 30781 | input | uint32 | W | 1 | phases >= 3 |
| Line Voltage L1 to N | voltage_l1_n | 30783 | input | uint32 | V | 0.01 | phases >= 1 |
| Line Voltage L2 to N | voltage_l2_n | 30785 | input | uint32 | V | 0.01 | phases >= 2 |
| Line Voltage L3 to N | voltage_l3_n | 30787 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Voltage L1 to L2 | voltage_l1_l2 | 30789 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Voltage L2 to L3 | voltage_l2_l3 | 30791 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Voltage L3 to L1 | voltage_l3_l1 | 30793 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Current Total | line_current_total | 30795 | input | uint32 | A | 0.001 |  |
| Line Current L1 | line_current_l1 | 30797 | input | uint32 | A | 0.001 | phases >= 1 |
| Line Current L2 | line_current_l2 | 30799 | input | uint32 | A | 0.001 | phases >= 2 |
| Line Current L3 | line_current_l3 | 30801 | input | uint32 | A | 0.001 | phases >= 3 |
| Power Frequency | power_frequency | 30803 | input | uint32 | Hz | 0.01 |  |
| Reactive Power Total | reactive_power_total | 30805 | input | int32 | var | 1 |  |
| Reactive Power L1 | reactive_power_l1 | 30807 | input | int32 | var | 1 | phases >= 1 |
| Reactive Power L2 | reactive_power_l2 | 30809 | input | int32 | var | 1 | phases >= 2 |
| Reactive Power L3 | reactive_power_l3 | 30811 | input | int32 | var | 1 | phases >= 3 |
| Apparent Power Total | apparent_power_total | 30813 | input | int32 | VA | 1 |  |
| Apparent Power L1 | apparent_power_l1 | 30815 | input | int32 | VA | 1 | phases >= 1 |
| Apparent Power L2 | apparent_power_l2 | 30817 | input | int32 | VA | 1 | phases >= 2 |
| Apparent Power L3 | apparent_power_l3 | 30819 | input | int32 | VA | 1 | phases >= 3 |

### Binary sensors

| Name | Unique ID | Condition |
| --- | --- | --- |
| PV Generating | pv_generating | {PREFIX}_pv_power_total > 0 |
| AC Power Active | ac_power_active | {PREFIX}_ac_power_total > 0 |

### Calculated sensors

| Name | Unique ID | Unit | Condition |
| --- | --- | --- | --- |
| PV Power Total | pv_power_total | W |  |
| AC Power Phase Total | ac_power_phase_total | W | phases >= 3 |

## Additional information

<!-- mm-kept start -->
This template is beta. It uses Modbus TCP or UDP, not RTU. Turn the Modbus TCP and UDP servers on in the inverter. Values are 32-bit, big-endian, with the words swapped. The value 2147483647 (0x7FFFFFFF) means invalid and should be treated as 0.

Source: [SMA-Inverter-ModbusTCPIP](https://github.com/doopa75/SMA-Inverter-ModbusTCPIP), checked against Domoticz 4.10717. Connection test notes: [SMA](https://www.sma-sunny.com/en/how-to-test-the-connection-to-your-sma-inverter/). Not in this template: status, faults, temperature, power-limit controls, and displacement power factor at 30821.
<!-- mm-kept end -->
