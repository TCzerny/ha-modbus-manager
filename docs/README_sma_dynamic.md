## SMA Dynamic Template

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

This document describes the Modbus registers for the SMA dynamic template: `sma_dynamic.yaml`.

### Template Overview

- **Name**: SMA Sunny Tripower/Boy Series Inverter
- **Type**: `PV_Inverter`
- **Default prefix**: `SMA`
- **Default slave ID**: `1`
- **Firmware**: `1.0.0`
- **Template version**: `1.0.2`
- **Protocol**: SMA Modbus TCP/UDP (not RTU)

### ⚠️ BETA STATUS

**This template is in BETA status - use at your own risk.**

The template has been created based on community documentation and may need verification with actual devices. Sunny Boy register addresses are preliminary and may need adjustment.

### Dynamic Configuration

- `valid_models`: Model list based on power rating
  - Sunny Tripower Series: STP-5000TL to STP-20000TL (5-20kW, three phase)
  - Sunny Boy Series: SB-2500 to SB-5000 (2.5-5kW, single phase) - Preliminary support
- `phases`: Options [1, 3] (default: 3)
- `mppt_count`: Options [1, 2] (default: 2)
- `firmware_version`: Options ["1.0.0", "Latest"] (default: "1.0.0")

### Key Features

- **Production Data**: Total yield and daily yield
- **DC Data**: Current, voltage, and power for input 1, and input 2 when the model has two MPPTs
- **AC Data**: Active, reactive, and apparent power, line-to-neutral and line-to-line voltage, line current, and power frequency
- **Calculated Sensors**: PV Power Total, AC Power Phase Total
- **Binary Sensors**: PV Generating, AC Power Active

### Register Notes

- Uses **Modbus TCP/UDP** (not RTU)
- All values are **32-bit unsigned integers** (2 registers combined)
- **Big Endian, Big Word Order**
- Invalid values: **0x7FFFFFFF (2147483647)** - should be treated as 0
- Modbus server TCP and UDP must be enabled on the inverter
- Register addresses from Domoticz plugin (plugin.py)
- Tested on Domoticz version 4.10717

### Sensor Registers

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
|---|---|---|---|---|---|---|---|
| Solar Production Total | solar_production_total | 30529 | input | uint32 | Wh | 1 | |
| Daily Yield | daily_yield | 30535 | input | uint32 | Wh | 1 | |
| DC Current | dc_current | 30769 | input | uint32 | A | 0.001 | |
| DC Voltage | dc_voltage | 30771 | input | uint32 | V | 0.01 | |
| DC Power | dc_power | 30773 | input | uint32 | W | 1 | |
| DC Current Input 2 | dc_current_input_2 | 30957 | input | uint32 | A | 0.001 | mppt_count >= 2 |
| DC Voltage Input 2 | dc_voltage_input_2 | 30959 | input | uint32 | V | 0.01 | mppt_count >= 2 |
| DC Power Input 2 | dc_power_input_2 | 30961 | input | uint32 | W | 1 | mppt_count >= 2 |
| AC Power Total | ac_power_total | 30775 | input | uint32 | W | 1 | |
| AC Power L1 | ac_power_l1 | 30777 | input | uint32 | W | 1 | phases >= 1 |
| AC Power L2 | ac_power_l2 | 30779 | input | uint32 | W | 1 | phases >= 2 |
| AC Power L3 | ac_power_l3 | 30781 | input | uint32 | W | 1 | phases >= 3 |
| Line Voltage L1 to N | voltage_l1_n | 30783 | input | uint32 | V | 0.01 | phases >= 1 |
| Line Voltage L2 to N | voltage_l2_n | 30785 | input | uint32 | V | 0.01 | phases >= 2 |
| Line Voltage L3 to N | voltage_l3_n | 30787 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Voltage L1 to L2 | voltage_l1_l2 | 30789 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Voltage L2 to L3 | voltage_l2_l3 | 30791 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Voltage L3 to L1 | voltage_l3_l1 | 30793 | input | uint32 | V | 0.01 | phases >= 3 |
| Line Current Total | line_current_total | 30795 | input | uint32 | A | 0.001 | |
| Line Current L1 | line_current_l1 | 30797 | input | uint32 | A | 0.001 | phases >= 1 |
| Line Current L2 | line_current_l2 | 30799 | input | uint32 | A | 0.001 | phases >= 2 |
| Line Current L3 | line_current_l3 | 30801 | input | uint32 | A | 0.001 | phases >= 3 |
| Power Frequency | power_frequency | 30803 | input | uint32 | Hz | 0.01 | |
| Reactive Power Total | reactive_power_total | 30805 | input | int32 | var | 1 | |
| Reactive Power L1 | reactive_power_l1 | 30807 | input | int32 | var | 1 | phases >= 1 |
| Reactive Power L2 | reactive_power_l2 | 30809 | input | int32 | var | 1 | phases >= 2 |
| Reactive Power L3 | reactive_power_l3 | 30811 | input | int32 | var | 1 | phases >= 3 |
| Apparent Power Total | apparent_power_total | 30813 | input | int32 | VA | 1 | |
| Apparent Power L1 | apparent_power_l1 | 30815 | input | int32 | VA | 1 | phases >= 1 |
| Apparent Power L2 | apparent_power_l2 | 30817 | input | int32 | VA | 1 | phases >= 2 |
| Apparent Power L3 | apparent_power_l3 | 30819 | input | int32 | VA | 1 | phases >= 3 |

**Note**: All registers use `byte_order: "big"` and `swap: "word"` for proper 32-bit value handling.

### Calculated Sensors

- **PV Power Total**: DC Power (same value)
- **AC Power Phase Total**: Sum of AC Power L1, L2, L3 (for three-phase models)

### Binary Sensors

- **PV Generating**: True when PV power > 0
- **AC Power Active**: True when AC power > 0

### Remaining Work

This template is a basic implementation. Future enhancements may include:

- System status registers
- Fault/warning registers
- Temperature sensors
- Control registers (power limits, system settings)
- Displacement power factor (register 30821)
- Verify Sunny Boy register addresses with actual devices

### References

- Repository: https://github.com/doopa75/SMA-Inverter-ModbusTCPIP
- SMA Documentation: https://www.sma-sunny.com/en/how-to-test-the-connection-to-your-sma-inverter/
- Tested on: Domoticz version 4.10717
