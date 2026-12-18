# BYD Battery Box

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: BYD Battery Box
- **Manufacturer**: BYD
- **Model**: HVS / HVM
- **Type**: battery
- **Default prefix**: BYD
- **Default slave ID**: 1
- **Firmware**: 3.16
- **Template version**: 1.0.1
- **Description**: Template for BYD Battery-Box systems (HVS, HVM, HVL, LVS series). Supports Modbus RTU over TCP communication.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| firmware_version | BMU Firmware version | 3.16, 3.24 | 3.16 |

### valid models

| Model | modules | capacity_kwh | battery_type |
| --- | --- | --- | --- |
| HVS-5.1 | 1 | 5.1 | HVS |
| HVS-7.7 | 1 | 7.7 | HVS |
| HVS-10.2 | 1 | 10.2 | HVS |
| HVS-12.8 | 1 | 12.8 | HVS |
| HVM-8.3 | 1 | 8.3 | HVM |
| HVM-11.0 | 1 | 11.0 | HVM |
| HVM-13.8 | 1 | 13.8 | HVM |
| HVM-16.5 | 1 | 16.5 | HVM |
| HVM-19.3 | 1 | 19.3 | HVM |
| HVM-22.1 | 1 | 22.1 | HVM |

<!-- mm-info:byd_battery_box.yaml start -->
Modbus RTU over TCP, port 8080. The protocol default address is 192.168.16.254. Use a LAN cable. A wireless link disables after a timeout. Later firmware can use DHCP. Another application on the battery at the same time can disturb the reads.

The model picker is the HVS and HVM sizes in the table. HVL and the low-voltage series are named in the template description and are not selectable rows.
<!-- mm-info:byd_battery_box.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| State of Charge | battery_soc | 1280 | holding | uint16 | % | 1 |  |
| Max Cell Voltage | battery_max_cell_voltage | 1281 | holding | uint16 | V | 0.01 |  |
| Min Cell Voltage | battery_min_cell_voltage | 1282 | holding | uint16 | V | 0.01 |  |
| State of Health | battery_soh | 1283 | holding | uint16 | % | 1 |  |
| Battery Current | battery_current | 1284 | holding | int16 | A | 0.1 |  |
| Battery Voltage | battery_voltage | 1285 | holding | uint16 | V | 0.01 |  |
| Max Cell Temperature | battery_max_cell_temp | 1286 | holding | uint16 | °C | 1 |  |
| Min Cell Temperature | battery_min_cell_temp | 1287 | holding | uint16 | °C | 1 |  |
| BMU Temperature | battery_bmu_temp | 1288 | holding | uint16 | °C | 1 |  |
| Output Voltage | battery_output_voltage | 1296 | holding | uint16 | V | 0.01 |  |
| Charge Cycles | battery_charge_cycles | 1297 | holding | uint16 | cycles | 1 |  |
| Discharge Cycles | battery_discharge_cycles | 1299 | holding | uint16 | cycles | 1 |  |
| Module Count | battery_module_count | 16 | holding | uint16 |  | 1 |  |
| BMS Count | battery_bms_count | 16 | holding | uint16 |  | 1 |  |

### Binary sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Battery Error | battery_error | 1293 | holding | uint16 |  |  |  |

### Calculated sensors

| Name | Unique ID | Unit | Condition |
| --- | --- | --- | --- |
| Battery Power | battery_power | W |  |
| Battery Energy Capacity | battery_energy_capacity | kWh |  |

## Additional information

<!-- mm-kept start -->
This template is beta. The map comes from community protocol notes and may need changes for a firmware or a battery the table does not list.

Battery current is signed. Positive is charging, negative is discharging. Battery power is current times output voltage. Module count is the low 4 bits of address 16. BMS count is bits 4–7 of the same register. Battery Error is on when the bitmask at address 1293 is not zero. The named error and warning bits are not decoded.

Not in this template: per-cell BMS data from 0x0550, history from 0x05A0, and write controls. The inverter talks to the battery. This template only reads.

Open the battery IP in a browser. A login page means the device answers. The link is Modbus RTU over TCP. A normal Modbus TCP frame does not read this box.

References: [Read_Modbus.py](https://github.com/sarnau/BYD-Battery-Box-Infos/blob/main/Read_Modbus.py), [byd_battery_box](https://github.com/redpomodoro/byd_battery_box), [BYD downloads](https://www.bydbatterybox.com/downloads).
<!-- mm-kept end -->
