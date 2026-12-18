# Sungrow SBR / SBH Battery

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Sungrow SBR Battery
- **Manufacturer**: Sungrow
- **Model**: SBR/SBH Battery
- **Type**: battery
- **Default prefix**: SBR
- **Default slave ID**: 200
- **Firmware**: 22011.01.19
- **Template version**: 1.2.3
- **Detect slave IDs**: [200, 2]
- **Description**: Template for Sungrow SBR/SBH battery systems (Modbus via inverter). Contains all battery sensors, controls, and diagnostics.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| battery_config | Battery configuration | sbr_battery | sbr_battery |
| firmware_version | Firmware version | 22011.01.19 | 22011.01.19 |

### valid models

| Model | modules | max_power |
| --- | --- | --- |
| SBR064 | 2 | 3240 |
| SBR096 | 3 | 4860 |
| SBR128 | 4 | 6480 |
| SBR160 | 5 | 8100 |
| SBR192 | 6 | 9720 |
| SBR224 | 7 | 11340 |
| SBR256 | 8 | 12960 |
| SBH100 | 2 | 5940 |
| SBH150 | 3 | 8910 |
| SBH200 | 4 | 11880 |
| SBH250 | 5 | 14850 |
| SBH300 | 6 | 17820 |
| SBH350 | 7 | 20790 |
| SBH400 | 8 | 23760 |

LAN/RS485: slave ID 200. WiNet-S: use the forwarded Modbus ID from the WiNet device list (often 2, not 200). Cell diagnostics (10756+) are not available through WiNet-S.

<!-- mm-info:sungrow_sbr_battery.yaml start -->
Module count comes from the selected model. SBR rows are the 30 A packs. SBH rows are the packs up to 50 A, about 3.52 kWh per module. Both series use this map on the battery unit, registers 10710 and up, not on inverter slave 1.

`firmware_version` is the register-map baseline, this release or higher. A new choice is added only when Sungrow changes registers between releases.

Cell and module diagnostics from 10756, and module serials from 10821, are created only when the connection type is not WiNet. WiNet keeps the base pack data at 10710–10747.
<!-- mm-info:sungrow_sbr_battery.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Battery 1 Serial Number | battery_1_serial_number | 10710 | input | string |  |  |  |
| Battery 1 BCU Firmware | battery_1_bcu_firmware | 10720 | input | string |  |  |  |
| Battery 1 Voltage | battery_1_voltage | 10740 | input | uint16 | V | 0.1 |  |
| Battery 1 Current | battery_1_current | 10741 | input | int16 | A | 0.1 |  |
| Battery 1 Temperature | battery_1_temperature | 10742 | input | uint16 | °C | 0.1 |  |
| Battery 1 SOC | battery_1_soc | 10743 | input | uint16 | % | 0.1 |  |
| Battery 1 SOH | battery_1_soh | 10744 | input | uint16 | % | 1 |  |
| Battery 1 Total Battery Charge | battery_1_total_battery_charge | 10745 | input | uint32 | kWh | 0.1 |  |
| Battery 1 Total Battery Discharge | battery_1_total_battery_discharge | 10747 | input | uint32 | kWh | 0.1 |  |
| Battery 1 Max Voltage of Cell | battery_1_max_voltage_of_cell | 10756 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Position of Max Voltage Cell | battery_1_position_of_max_voltage_cell | 10757 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Min Voltage of Cell | battery_1_min_voltage_of_cell | 10758 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Position of Min Voltage Cell | battery_1_position_of_min_voltage_cell | 10759 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Max Temperature of Module | battery_1_max_temperature_of_module | 10760 | input | uint16 | °C | 0.1 | connection_type != 'WINET' |
| Battery 1 Position of Max Temperature of Module | battery_1_position_of_max_temperature_of_module | 10761 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Min Temperature of Module | battery_1_min_temperature_of_module | 10762 | input | uint16 | °C | 0.1 | connection_type != 'WINET' |
| Battery 1 Position of Min Temperature of Module | battery_1_position_of_min_temperature_of_module | 10763 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 1 | battery_1_max_cell_voltage_of_module_1 | 10764 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 2 | battery_1_max_cell_voltage_of_module_2 | 10765 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 3 | battery_1_max_cell_voltage_of_module_3 | 10766 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 4 | battery_1_max_cell_voltage_of_module_4 | 10767 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 5 | battery_1_max_cell_voltage_of_module_5 | 10768 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 6 | battery_1_max_cell_voltage_of_module_6 | 10769 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 7 | battery_1_max_cell_voltage_of_module_7 | 10770 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Max Cell Voltage of Module 8 | battery_1_max_cell_voltage_of_module_8 | 10771 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 1 | battery_1_min_cell_voltage_of_module_1 | 10772 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 2 | battery_1_min_cell_voltage_of_module_2 | 10773 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 3 | battery_1_min_cell_voltage_of_module_3 | 10774 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 4 | battery_1_min_cell_voltage_of_module_4 | 10775 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 5 | battery_1_min_cell_voltage_of_module_5 | 10776 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 6 | battery_1_min_cell_voltage_of_module_6 | 10777 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 7 | battery_1_min_cell_voltage_of_module_7 | 10778 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Min Cell Voltage of Module 8 | battery_1_min_cell_voltage_of_module_8 | 10779 | input | uint16 | V | 0.0001 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 1 | battery_1_cell_type_of_module_1 | 10780 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 2 | battery_1_cell_type_of_module_2 | 10781 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 3 | battery_1_cell_type_of_module_3 | 10782 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 4 | battery_1_cell_type_of_module_4 | 10783 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 5 | battery_1_cell_type_of_module_5 | 10784 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 6 | battery_1_cell_type_of_module_6 | 10785 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 7 | battery_1_cell_type_of_module_7 | 10786 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 Cell Type of Module 8 | battery_1_cell_type_of_module_8 | 10787 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 State of DC Switch | battery_1_state_of_dc_switch | 10788 | input | uint16 |  | 1 | connection_type != 'WINET' |
| Battery 1 module 1 serial number | battery_1_module_1_sn | 10821 | input | string |  |  | modules >= 1 and connection_type != 'WINET' |
| Battery 1 module 2 serial number | battery_1_module_2_sn | 10830 | input | string |  |  | modules >= 2 and connection_type != 'WINET' |
| Battery 1 module 3 serial number | battery_1_module_3_sn | 10839 | input | string |  |  | modules >= 3 and connection_type != 'WINET' |
| Battery 1 module 4 serial number | battery_1_module_4_sn | 10848 | input | string |  |  | connection_type != 'WINET' |
| Battery 1 module 5 serial number | battery_1_module_5_sn | 10857 | input | string |  |  | connection_type != 'WINET' |
| Battery 1 module 6 serial number | battery_1_module_6_sn | 10866 | input | string |  |  | connection_type != 'WINET' |
| Battery 1 module 7 serial number | battery_1_module_7_sn | 10875 | input | string |  |  | connection_type != 'WINET' |
| Battery 1 module 8 serial number | battery_1_module_8_sn | 10884 | input | string |  |  | connection_type != 'WINET' |

### Calculated sensors

| Name | Unique ID | Unit | Condition |
| --- | --- | --- | --- |
| Battery 1 Voltage Spread | battery_1_voltage_spread | V | connection_type != 'WINET' |
| Battery 1 Module 1 Deviation | battery_1_module_1_deviation | V | modules >= 1 and connection_type != 'WINET' |
| Battery 1 Module 2 Deviation | battery_1_module_2_deviation | V | modules >= 2 and connection_type != 'WINET' |
| Battery 1 Module 3 Deviation | battery_1_module_3_deviation | V | modules >= 3 and connection_type != 'WINET' |
| Battery 1 Module 4 Deviation | battery_1_module_4_deviation | V | modules >= 4 and connection_type != 'WINET' |
| Battery 1 Module 5 Deviation | battery_1_module_5_deviation | V | modules >= 5 and connection_type != 'WINET' |
| Battery 1 Module 6 Deviation | battery_1_module_6_deviation | V | modules >= 6 and connection_type != 'WINET' |
| Battery 1 Module 7 Deviation | battery_1_module_7_deviation | V | modules >= 7 and connection_type != 'WINET' |
| Battery 1 Module 8 Deviation | battery_1_module_8_deviation | V | modules >= 8 and connection_type != 'WINET' |
| Battery 1 Temperature Spread | battery_1_temperature_spread | °C | connection_type != 'WINET' |
| Battery 1 Average Module Voltage | battery_1_average_module_voltage | V | connection_type != 'WINET' |
| Battery 1 Max Module Deviation | battery_1_max_module_deviation | V | connection_type != 'WINET' |
| Battery 1 Voltage Imbalance Percentage | battery_1_voltage_imbalance_percentage | % | connection_type != 'WINET' |
| Battery 1 Module 1 Cell Voltage Range | battery_1_module_1_cell_voltage_range | V | modules >= 1 and connection_type != 'WINET' |
| Battery 1 Module 2 Cell Voltage Range | battery_1_module_2_cell_voltage_range | V | modules >= 2 and connection_type != 'WINET' |
| Battery 1 Module 3 Cell Voltage Range | battery_1_module_3_cell_voltage_range | V | modules >= 3 and connection_type != 'WINET' |
| Battery 1 Module 4 Cell Voltage Range | battery_1_module_4_cell_voltage_range | V | modules >= 4 and connection_type != 'WINET' |
| Battery 1 Module 5 Cell Voltage Range | battery_1_module_5_cell_voltage_range | V | modules >= 5 and connection_type != 'WINET' |
| Battery 1 Module 6 Cell Voltage Range | battery_1_module_6_cell_voltage_range | V | modules >= 6 and connection_type != 'WINET' |
| Battery 1 Module 7 Cell Voltage Range | battery_1_module_7_cell_voltage_range | V | modules >= 7 and connection_type != 'WINET' |
| Battery 1 Module 8 Cell Voltage Range | battery_1_module_8_cell_voltage_range | V | modules >= 8 and connection_type != 'WINET' |
| Battery 1 Max Module Cell Voltage Range | battery_1_max_module_cell_voltage_range | V | connection_type != 'WINET' |
| Battery 1 Max Voltage Cell Info | battery_1_max_voltage_cell_info |  | connection_type != 'WINET' |
| Battery 1 Min Voltage Cell Info | battery_1_min_voltage_cell_info |  | connection_type != 'WINET' |
| Battery 1 Max Temperature Module Info | battery_1_max_temperature_module_info |  | connection_type != 'WINET' |
| Battery 1 Min Temperature Module Info | battery_1_min_temperature_module_info |  | connection_type != 'WINET' |

## Additional information

<!-- mm-kept start -->
On inverter LAN or an RS485 gateway the usual unit id is 200. On WiNet-S open Device maintenance, then Device list, and use the forwarded Modbus ID. That is often 2, not 200. Unit id 200 on WiNet-S usually times out. The config flow defaults the slave id to 2 on WiNet-S. The slave id is set at setup ([#77](https://github.com/TCzerny/ha-modbus-manager/issues/77)).

WiNet-S is not a copy of the internal battery bus. It polls slave 200 itself and exposes a filtered subset. On an SH20T with SBH150, 10710–10720 and 10740–10748 matched. From 10756 and from 10821 the external port was zero, unavailable, or exception 2. Address 10750 even differed from the internal log. Some SBH firmware still returns exception 2 on 10756 on a direct LAN ([#74](https://github.com/TCzerny/ha-modbus-manager/issues/74)).

Not in this template: 10735–10739, 10749, 10750, and 19938. Do not confuse 10756 with the inverter PV statistics at 6226 on slave 1. Those belong to the [SHx template](README_sungrow_shx_dynamic.md).

Three views: `standard_battery` on the inverter template is the summary on slave 1 and works on LAN and WiNet. This template is the pack on its own unit id. Inverter slave 1 alone has no cell detail.
<!-- mm-kept end -->
