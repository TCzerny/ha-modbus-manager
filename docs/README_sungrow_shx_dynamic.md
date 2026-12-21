# Sungrow SH Series Inverter

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Sungrow SH Series Inverter
- **Manufacturer**: Sungrow
- **Model**: SH Series
- **Type**: PV_Hybrid_Inverter
- **Default prefix**: SG
- **Default slave ID**: 1
- **Firmware**: 03011.95.01
- **Template version**: 1.2.36
- **Description**: Dynamic template for Sungrow SHx inverters: RS, RT, T, MG*RL, SH*RL. SH50–125CX not included yet.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| firmware_version | Modbus register profile; names differ from the inverter UI — pick by behavior, not by exact string match | 03011.95.01 (Default profile — recommended if unsure), 03011.95.10 (Data type changes (03011.95.10)) | 03011.95.01 |
| protocol_version | Device Protocol version sensor (reg 4952-4953), not the PDF booklet title and not app firmware. Current register map is PDF V1.1.15. Unset counts as V1.0.11. | 1.0.7 (V1.0.7 — 5214-5215 / 5631 not answered; battery current/power from 13021/13022), 1.0.11 (V1.0.11 or newer — battery power/current from 5214-5215 / 5631 (default; PDF V1.1.15 recommended addresses)) | 1.0.11 |
| connection_type | Physical Modbus path (LAN, WiNet-S, or RS485 gateway); affects which registers and scales apply | LAN (Dedicated inverter Ethernet port (RJ45 on the inverter)), WINET (WiNet-S module — Wi-Fi or cable to the dongle (use this if you connect via the dongle, including its LAN port)), RS485 (Modbus TCP gateway on the inverter RS485 port (A1/B1), e.g. WaveShare — not native serial RTU in this integration) | LAN |
| meter_type | Meter type connected to the inverter | None, DTSU666, DTSU666-20 | DTSU666 |
| wallbox_connected | Wallbox connected to inverter | no, yes | no |
| entity_id_strategy | How Home Assistant builds entity_id for this device (unique_id always includes the device prefix) | legacy_prefixed (Prefixed entity_id (default, e.g. sensor.sg_export_power)), legacy_unprefixed (Unprefixed entity_id (keep existing unprefixed names; use add_entity_prefix when done)), ha_generated (Let Home Assistant assign entity_id (use [[mm:domain:unique_id]] in templates for cross-refs)) | legacy_prefixed |
| battery_config | Battery configuration | none, standard_battery, sbr_battery | none |

### valid models

| Model | phases | mppt_count | string_count | type_code | max_charge_power | max_discharge_power | max_ac_output_power | inverter_lan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SH3.0RS | 1 | 2 | 1 | 0xD17 | 6600 | 6600 | 3000 | false |
| SH3.6RS | 1 | 2 | 1 | 0xD0D | 6600 | 6600 | 3680 | false |
| SH4.0RS | 1 | 2 | 1 | 0xD18 | 6600 | 6600 | 4000 | false |
| SH5.0RS | 1 | 2 | 1 | 0xD0F | 6600 | 6600 | 5000 | false |
| SH6.0RS | 1 | 2 | 1 | 0xD10 | 6600 | 6600 | 6000 | false |
| SH8.0RS | 1 | 4 | 1 | 0xD1A | 10000 | 10000 | 8000 | false |
| SH10RS | 1 | 4 | 1 | 0xD1B | 10600 | 10600 | 10600 | false |
| SH5.0RT | 3 | 2 | 2 | 0xE00 | 7500 | 6000 | 5000 |  |
| SH6.0RT | 3 | 2 | 2 | 0xE01 | 9000 | 7200 | 6000 |  |
| SH8.0RT | 3 | 2 | 2 | 0xE02 | 10600 | 10600 | 8000 |  |
| SH10RT | 3 | 2 | 3 | 0xE03 | 10600 | 10600 | 10000 |  |
| SH5.0RT-20 | 3 | 2 | 2 | 0xE10 | 7500 | 6000 | 5000 |  |
| SH6.0RT-20 | 3 | 2 | 2 | 0xE11 | 9000 | 7200 | 6000 |  |
| SH8.0RT-20 | 3 | 2 | 2 | 0xE12 | 10600 | 10600 | 8000 |  |
| SH10RT-20 | 3 | 2 | 3 | 0xE13 | 10600 | 10600 | 10000 |  |
| SH5.0RT-V112 | 3 | 2 | 2 | 0xE0C | 7500 | 6000 | 5000 |  |
| SH6.0RT-V112 | 3 | 2 | 2 | 0xE0D | 9000 | 7200 | 6000 |  |
| SH8.0RT-V112 | 3 | 2 | 2 | 0xE0E | 10600 | 10600 | 8000 |  |
| SH10RT-V112 | 3 | 2 | 3 | 0xE0F | 10600 | 10600 | 10000 |  |
| SH5.0RT-V122 | 3 | 2 | 2 | 0xE08 | 7500 | 6000 | 5000 |  |
| SH6.0RT-V122 | 3 | 2 | 2 | 0xE09 | 9000 | 7200 | 6000 |  |
| SH8.0RT-V122 | 3 | 2 | 2 | 0xE0A | 10600 | 10600 | 8000 |  |
| SH10RT-V122 | 3 | 2 | 3 | 0xE0B | 10600 | 10600 | 10000 |  |
| SH5T | 3 | 2 | 1 | 0xE20 | 7500 | 6000 | 5000 | false |
| SH6T | 3 | 2 | 1 | 0xE21 | 9000 | 7200 | 6000 | false |
| SH8T | 3 | 2 | 1 | 0xE22 | 10600 | 10600 | 8000 | false |
| SH10T | 3 | 2 | 2 | 0xE23 | 10600 | 10600 | 10000 | false |
| SH12T | 3 | 2 | 2 | 0xE24 | 12000 | 12000 | 12000 | false |
| SH15T | 3 | 3 | 2 | 0xE25 | 15000 | 15000 | 15000 | false |
| SH20T | 3 | 3 | 2 | 0xE26 | 20000 | 20000 | 20000 | false |
| SH25T | 3 | 3 | 2 | 0xE28 | 25000 | 25000 | 25000 | false |
| MG5RL | 3 | 2 | 1 | 0xD27 | 7500 | 6000 | 5000 | false |
| MG6RL | 3 | 2 | 1 | 0xD28 | 9000 | 7200 | 6000 | false |
| MG7.5RL | 3 | 3 | 1 | 0xD31 | 10600 | 10600 | 7500 | false |
| MG8RL | 3 | 3 | 1 | 0xD29 | 10600 | 10600 | 8000 | false |
| MG10RL | 3 | 3 | 1 | 0xD2A | 10600 | 10600 | 10000 | false |
| MG12RL | 3 | 3 | 1 | 0xD2F | 12000 | 12000 | 12000 | false |
| SH3RL | 1 | 2 | 1 | 0xD41 | 3000 | 3000 | 3000 | false |
| SH3.6RL | 1 | 2 | 1 | 0xD42 | 3680 | 3680 | 3680 | false |
| SH4RL | 1 | 2 | 1 | 0xD43 | 4000 | 4000 | 4000 | false |
| SH5RL | 1 | 2 | 1 | 0xD2B | 5000 | 5000 | 5000 | false |
| SH6RL | 1 | 2 | 1 | 0xD2C | 6000 | 6000 | 6000 | false |
| SH8RL | 1 | 3 | 1 | 0xD2D | 8000 | 8000 | 8000 | false |
| SH10RL | 1 | 3 | 1 | 0xD2E | 10000 | 10000 | 10000 | false |

<!-- mm-info:sungrow_shx_dynamic.yaml start -->
Phase count, MPPT count, and string count come from the selected model. SH50–125CX is not in this map.

`battery_config` `none` hides the battery rows. `standard_battery` reads the inverter battery registers on slave 1, on LAN, RS485, and WiNet. `sbr_battery` also expects a separate [SBR/SBH device](README_sungrow_sbr_battery.md). On a WiNet reconfigure the inverter entry is limited to `none` or `standard_battery`.

`meter_type` `None` hides the meter rows. `DTSU666` is one channel, 5600–5606. `DTSU666-20` adds channel 2, 13199–13205. First setup pre-fills the meter from the template probe rows 5600, and from 13199 where the model has Channel 2. A timeout leaves the choice to the user. A template without that probe leaves the choice to the user. iHomeManager is its own template.

`wallbox_connected` `yes` only loads the inverter proxy registers 33540–33549 on slave 1, for a charger on the inverter RS485 bus. Leave it `no` when iHomeManager is the energy manager. Those addresses stay frozen, and the full 21xxx map is the [AC011E template](README_sungrow_ac011e_wallbox.md). Wiring: [wallbox topologies](README_sungrow_wallbox_connection.md).

`protocol_version` is the Protocol version sensor at 4952–4953, not the PDF title and not the app firmware. The template is written against PDF V1.1.15. `1.0.7` reads battery current and power from 13021 and 13022, because 5214–5215 and 5631 do not answer ([#131](https://github.com/TCzerny/ha-modbus-manager/pull/131)). `1.0.11` is the default and uses 5631 and 5214–5215. A sensor value of 1.1.x uses the same rows. An unset existing install counts as 1.0.11. Device versions 1.0.8–1.0.10 are untested. The probe pre-fills 1.0.7 until 5214 is measured there.

`connection_type` LAN is the inverter Ethernet port. SH-T, SH-RS, SH-RL, and MG-RL have no inverter LAN terminal, so first setup hides LAN and treats an answering register 6100 as RS485. Monthly and yearly PV statistics from 6226 are included, and battery state of health uses scale 0.1. RS485 is a Modbus TCP gateway on A1/B1, same statistics, state of health scale 1 (raw 99 means 99 percent). On SH8.0RS and SH10RS, MPPT 4 is omitted on RS485 because the register returns 0xFFFF ([#82](https://github.com/TCzerny/ha-modbus-manager/issues/82)). WiNet does not expose the monthly and yearly statistics. On SH10RS the daily import and export energies stay 0 on WiNet and are not loaded. Inverter battery summary still works. Pack cell data does not. See the [SBR page](README_sungrow_sbr_battery.md).

`entity_id_strategy` `legacy_unprefixed` keeps unprefixed entity ids when you move from mkaiser. The other two choices are a prefixed id, or an id Home Assistant assigns.
<!-- mm-info:sungrow_shx_dynamic.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Master Slave Mode | master_slave_mode | 33499 | holding | uint16 |  |  |  |
| Master Slave Role | master_slave_role | 33500 | holding | uint16 |  |  |  |
| Slave Count | slave_count | 33501 | holding | uint16 |  |  |  |
| Inverter Serial | inverter_serial | 4989 | input | string |  |  |  |
| Sungrow device type code | sungrow_device_type_code | 4999 | input | uint16 |  |  |  |
| Protocol version raw | protocol_version_raw | 4951 | input | uint32 |  |  |  |
| Certification version of ARM Software | certification_version_arm_software | 4953 | input | string |  |  |  |
| Certification version of DSP Software | certification_version_dsp_software | 4968 | input | string |  |  |  |
| Nominal output power | nominal_output_power | 5000 | input | uint16 | kW | 0.1 |  |
| Output type | output_type | 5001 | input | uint16 |  |  |  |
| Inverter Firmware Info | inverter_firmware_info | 13249 | input | string |  |  | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Communication Module Firmware Info | communication_module_firmware_info | 13264 | input | string |  |  | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Battery Firmware Info | battery_firmware_info | 13279 | input | string |  |  | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Daily PV generation & battery discharge | daily_pv_gen_battery_discharge | 5002 | input | uint16 | kWh | 0.1 |  |
| Total PV generation & battery discharge | total_pv_gen_battery_discharge | 5003 | input | uint32 | kWh | 0.1 |  |
| Inverter temperature | inverter_temperature | 5007 | input | int16 | °C | 0.1 |  |
| MPPT1 voltage | mppt1_voltage | 5010 | input | uint16 | V | 0.1 |  |
| MPPT1 current | mppt1_current | 5011 | input | uint16 | A | 0.1 |  |
| MPPT2 voltage | mppt2_voltage | 5012 | input | uint16 | V | 0.1 |  |
| MPPT2 current | mppt2_current | 5013 | input | uint16 | A | 0.1 |  |
| MPPT3 voltage | mppt3_voltage | 5014 | input | uint16 | V | 0.1 | mppt_count >= 3 |
| MPPT3 current | mppt3_current | 5015 | input | uint16 | A | 0.1 | mppt_count >= 3 |
| MPPT4 voltage | mppt4_voltage | 5114 | input | uint16 | V | 0.1 | selected_model in [SH8.0RS, SH10RS] and connection_type != 'RS485' |
| MPPT4 current | mppt4_current | 5115 | input | uint16 | A | 0.1 | selected_model in [SH8.0RS, SH10RS] and connection_type != 'RS485' |
| Total DC power | total_dc_power | 5016 | input | uint32 | W | 1 |  |
| Phase A voltage | phase_a_voltage | 5018 | input | uint16 | V | 0.1 |  |
| Phase B voltage | phase_b_voltage | 5019 | input | uint16 | V | 0.1 |  |
| Phase C voltage | phase_c_voltage | 5020 | input | uint16 | V | 0.1 |  |
| Reactive power | reactive_power | 5032 | input | int32 | W | 1 |  |
| Power factor | power_factor | 5034 | input | int16 | % | 0.001 |  |
| Grid frequency | grid_frequency | 5241 | input | uint16 | Hz | 0.01 | meter_type in ['DTSU666', 'DTSU666-20'] |
| Meter active power raw | meter_active_power_raw | 5600 | input | int32 | W | 1 | meter_type == 'DTSU666' or meter_type == 'DTSU666-20' |
| Meter phase A active power raw | meter_phase_a_active_power_raw | 5602 | input | int32 | W | 1 | (meter_type == 'DTSU666' or meter_type == 'DTSU666-20') |
| Meter phase B active power raw | meter_phase_b_active_power_raw | 5604 | input | int32 | W | 1 | (meter_type == 'DTSU666' or meter_type == 'DTSU666-20') and phases > 1 |
| Meter phase C active power raw | meter_phase_c_active_power_raw | 5606 | input | int32 | W | 1 | (meter_type == 'DTSU666' or meter_type == 'DTSU666-20') and phases > 1 |
| Meter Channel 2 Total Active Power raw | meter_channel_2_total_active_power_raw | 13199 | input | int32 | W | 1 | meter_type == 'DTSU666-20' and selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Meter Channel 2 Phase A Active Power raw | meter_channel_2_phase_a_active_power_raw | 13201 | input | int32 | W | 1 | meter_type == 'DTSU666-20' and selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Meter Channel 2 Phase B Active Power raw | meter_channel_2_phase_b_active_power_raw | 13203 | input | int32 | W | 1 | meter_type == 'DTSU666-20' and selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Meter Channel 2 Phase C Active Power raw | meter_channel_2_phase_c_active_power_raw | 13205 | input | int32 | W | 1 | meter_type == 'DTSU666-20' and selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| BDC rated power | bdc_rated_power | 5627 | input | uint16 | W | 100 |  |
| BMS max. charging current | bms_max_charging_current | 5634 | input | uint16 | A | 1 |  |
| BMS max. discharging current | bms_max_discharging_current | 5635 | input | uint16 | A | 1 |  |
| Battery capacity | battery_capacity | 5638 | input | uint16 | kWh | 0.01 | selected_model in [SH20T, SH15T, SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122] |
| Min Export Power Limit Value | min_export_power_limit_value | 5621 | input | uint16 | kW | 0.01 |  |
| Max Export Power Limit Value | max_export_power_limit_value | 5622 | input | uint16 | kW | 0.01 |  |
| Backup phase A power | backup_phase_a_power | 5722 | input | int16 | W | 1 |  |
| Backup phase B power | backup_phase_b_power | 5723 | input | int16 | W | 1 |  |
| Backup phase C power | backup_phase_c_power | 5724 | input | int16 | W | 1 |  |
| Total backup power | total_backup_power | 5725 | input | int32 | W | 1 |  |
| Backup phase A current | backup_phase_a_current | 5719 | input | int16 | A | 0.1 |  |
| Backup phase B current | backup_phase_b_current | 5720 | input | int16 | A | 0.1 |  |
| Backup phase C current | backup_phase_c_current | 5721 | input | int16 | A | 0.1 |  |
| Backup phase A voltage | backup_phase_a_voltage | 5730 | input | uint16 | V | 0.1 |  |
| Backup phase B voltage | backup_phase_b_voltage | 5731 | input | uint16 | V | 0.1 |  |
| Backup phase C voltage | backup_phase_c_voltage | 5732 | input | uint16 | V | 0.1 |  |
| Backup frequency | backup_frequency | 5733 | input | uint16 | Hz | 0.01 |  |
| Meter phase A voltage | meter_phase_a_voltage | 5740 | input | int16 | V | 0.1 | meter_type in ['DTSU666', 'DTSU666-20'] and connection_type in ['LAN', 'RS485'] and selected_model in [SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122] |
| Meter phase B voltage | meter_phase_b_voltage | 5741 | input | int16 | V | 0.1 | meter_type in ['DTSU666', 'DTSU666-20'] and connection_type in ['LAN', 'RS485'] and selected_model in [SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122] |
| Meter phase C voltage | meter_phase_c_voltage | 5742 | input | int16 | V | 0.1 | meter_type in ['DTSU666', 'DTSU666-20'] and connection_type in ['LAN', 'RS485'] and selected_model in [SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122] |
| Meter phase A current | meter_phase_a_current | 5743 | input | uint16 | A | 0.01 | meter_type in ['DTSU666', 'DTSU666-20'] and connection_type in ['LAN', 'RS485'] and selected_model in [SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122] |
| Meter phase B current | meter_phase_b_current | 5744 | input | uint16 | A | 0.01 | meter_type in ['DTSU666', 'DTSU666-20'] and connection_type in ['LAN', 'RS485'] and selected_model in [SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122] |
| Meter phase C current | meter_phase_c_current | 5745 | input | uint16 | A | 0.01 | meter_type in ['DTSU666', 'DTSU666-20'] and connection_type in ['LAN', 'RS485'] and selected_model in [SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122] |
| Monthly PV generation (01 January) | monthly_pv_generation_01_january | 6226 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (02 February) | monthly_pv_generation_02_february | 6227 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (03 March) | monthly_pv_generation_03_march | 6228 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (04 April) | monthly_pv_generation_04_april | 6229 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (05 May) | monthly_pv_generation_05_may | 6230 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (06 June) | monthly_pv_generation_06_june | 6231 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (07 July) | monthly_pv_generation_07_july | 6232 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (08 August) | monthly_pv_generation_08_august | 6233 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (09 September) | monthly_pv_generation_09_september | 6234 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (10 October) | monthly_pv_generation_10_october | 6235 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (11 November) | monthly_pv_generation_11_november | 6236 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly PV generation (12 December) | monthly_pv_generation_12_december | 6237 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2019) | yearly_pv_generation_2019 | 6257 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2020) | yearly_pv_generation_2020 | 6259 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2021) | yearly_pv_generation_2021 | 6261 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2022) | yearly_pv_generation_2022 | 6263 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2023) | yearly_pv_generation_2023 | 6265 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2024) | yearly_pv_generation_2024 | 6267 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2025) | yearly_pv_generation_2025 | 6269 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2026) | yearly_pv_generation_2026 | 6271 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2027) | yearly_pv_generation_2027 | 6273 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2028) | yearly_pv_generation_2028 | 6275 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (2029) | yearly_pv_generation_2029e | 6277 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (01 January) | monthly_export_01_january | 6595 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (02 February) | monthly_export_02_february | 6596 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (03 March) | monthly_export_03_march | 6597 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (04 April) | monthly_export_04_april | 6598 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (05 May) | monthly_export_05_may | 6599 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (06 June) | monthly_export_06_june | 6600 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (07 July) | monthly_export_07_july | 6601 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (08 August) | monthly_export_08_august | 6602 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (09 September) | monthly_export_09_september | 6603 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (10 October) | monthly_export_10_october | 6604 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (11 November) | monthly_export_11_november | 6605 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Monthly export (12 December) | monthly_export_12_december | 6606 | input | uint16 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2019) | yearly_export_2019 | 6615 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2020) | yearly_export_2020 | 6617 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2021) | yearly_export_2021 | 6619 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2022) | yearly_export_2022 | 6621 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2023) | yearly_export_2023 | 6623 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2024) | yearly_export_2024 | 6625 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2025) | yearly_export_2025 | 6627 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2026) | yearly_export_2026 | 6629 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2027) | yearly_export_2027 | 6631 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| Yearly Export (2028) | yearly_export_2028 | 6633 | input | uint32 | kWh | 0.1 | connection_type in ['LAN', 'RS485'] |
| System state | system_state | 12999 | input | uint16 |  |  |  |
| Running state | running_state | 13000 | input | uint16 |  | 1 |  |
| Load Adjustment Mode Raw | load_adjustment_mode_selection_raw | 13001 | holding | uint16 |  |  |  |
| Daily PV generation | daily_pv_generation | 13001 | input | uint16 | kWh | 0.1 |  |
| Total PV generation | total_pv_generation | 13002 | input | uint32 | kWh | 0.1 |  |
| Daily exported energy from PV | daily_exported_energy_from_PV | 13004 | input | uint16 | kWh | 0.1 |  |
| Total exported energy from PV | total_exported_energy_from_pv | 13005 | input | uint32 | kWh | 0.1 |  |
| Load power | load_power | 13007 | input | int32 | W | 1 |  |
| Export power raw | export_power_raw | 13009 | input | int32 | W | 1 |  |
| Load Adjustment Mode ON/OFF Selection raw | load_adjustment_mode_on_off_selection_raw | 13010 | holding | uint16 |  |  |  |
| Daily battery charge from PV | daily_battery_charge_from_pv | 13011 | input | uint16 | kWh | 0.1 |  |
| Total battery charge from PV | total_battery_charge_from_pv | 13012 | input | uint32 | kWh | 0.1 |  |
| Daily direct energy consumption | daily_direct_energy_consumption | 13016 | input | uint16 | kWh | 0.1 |  |
| Total direct energy consumption | total_direct_energy_consumption | 13017 | input | uint32 | kWh | 0.1 |  |
| Battery voltage | battery_voltage | 13019 | input | uint16 | V | 0.1 | battery_enabled == true |
| Battery current | battery_current | 5630 | input | int16 | A | 0.1 | battery_enabled == true |
| Battery current | battery_current | 13020 | input | int16 | A | 0.1 | battery_enabled == true and protocol_version == '1.0.7' |
| Battery power | battery_power | 5213 | input | int32 | W | 1 | battery_enabled == true |
| Battery power (unsigned) | battery_power_unsigned_raw | 13021 | input | uint16 | W | 1 | battery_enabled == true and protocol_version == '1.0.7' |
| Battery level | battery_level | 13022 | input | uint16 | % | 0.1 | battery_enabled == true |
| Battery state of health | battery_state_of_health | 13023 | input | uint16 | % | 0.1 | battery_enabled == true and connection_type in ['LAN', 'WINET'] |
| Battery state of health | battery_state_of_health | 13023 | input | uint16 | % | 1 | battery_enabled == true and connection_type == 'RS485' |
| Battery temperature | battery_temperature | 13024 | input | int16 | °C | 0.1 | battery_enabled == true |
| Daily battery discharge | daily_battery_discharge | 13025 | input | uint16 | kWh | 0.1 | battery_enabled == true |
| Total battery discharge | total_battery_discharge | 13026 | input | uint32 | kWh | 0.1 | battery_enabled == true |
| Self-consumption of today | self_consumption_of_today | 13028 | input | uint16 | % | 0.1 |  |
| Phase A current | phase_a_current | 13030 | input | int16 | A | 0.1 |  |
| Phase B current | phase_b_current | 13031 | input | int16 | A | 0.1 | phases > 1 |
| Phase C current | phase_c_current | 13032 | input | int16 | A | 0.1 | phases > 1 |
| Total active power | total_active_power | 13033 | input | int32 | W | 1 |  |
| Daily imported energy | daily_imported_energy | 13035 | input | uint16 | kWh | 0.1 | selected_model not in ['SH10RS'] or connection_type not in ['WINET'] |
| Total imported energy | total_imported_energy | 13036 | input | uint32 | kWh | 0.1 |  |
| Daily battery charge | daily_battery_charge | 13039 | input | uint16 | kWh | 0.1 | battery_enabled == true |
| Total battery charge | total_battery_charge | 13040 | input | uint32 | kWh | 0.1 | battery_enabled == true |
| Daily exported energy | daily_exported_energy | 13044 | input | uint16 | kWh | 0.1 | selected_model not in ['SH10RS'] or connection_type not in ['WINET'] |
| Total exported energy | total_exported_energy | 13045 | input | uint32 | kWh | 0.1 |  |
| Inverter alarm | inverter_alarm_raw | 13049 | input | uint32 |  |  |  |
| Grid-side fault | grid_side_fault_raw | 13051 | input | uint32 |  |  |  |
| System fault 1 | system_fault_1_raw | 13053 | input | uint32 |  |  |  |
| System fault 2 | system_fault_2_raw | 13055 | input | uint32 |  |  |  |
| DC-side fault | dc_side_fault_raw | 13057 | input | uint32 |  |  |  |
| Permanent fault | permanent_fault_raw | 13059 | input | uint32 |  |  |  |
| BDC-side fault | bdc_side_fault_raw | 13061 | input | uint32 |  |  |  |
| BDC-side permanent fault | bdc_side_permanent_fault_raw | 13063 | input | uint32 |  |  |  |
| Battery fault | battery_fault_raw | 13065 | input | uint32 |  |  | battery_enabled == true |
| Battery alarm | battery_alarm_raw | 13067 | input | uint32 |  |  | battery_enabled == true |
| BMS alarm | bms_alarm_raw | 13069 | input | uint32 |  |  | battery_enabled == true |
| BMS protection | bms_protection_raw | 13071 | input | uint32 |  |  | battery_enabled == true |
| BMS fault 1 | bms_fault_1_raw | 13073 | input | uint32 |  |  | battery_enabled == true |
| EMS Mode | ems_mode_selection_raw | 13049 | holding | uint16 |  |  |  |
| Battery forced charge discharge cmd raw | battery_forced_charge_discharge_cmd_raw | 13050 | holding | uint16 |  |  | battery_enabled == true |
| Battery forced charge discharge power raw | battery_forced_charge_discharge_power_raw | 13051 | holding | uint16 | W |  | battery_enabled == true |
| Global mpp scan manual raw | global_mpp_scan_manual_raw | 30229 | holding | uint16 |  |  |  |
| Forced Startup Under Low SoC Standby raw | forced_startup_under_low_soc_standby_raw | 13016 | holding | uint16 |  |  | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS] |
| WB Charging Mode Raw | wb_charging_mode_raw | 33540 | holding | uint16 |  |  | wallbox_connected == 'yes' |
| WB Charging Quantity Raw | wb_charging_quantity_raw | 33541 | holding | uint16 | kWh | 0.1 | wallbox_connected == 'yes' |
| WB Charging Duration Raw | wb_charging_duration_raw | 33542 | holding | uint32 |  |  | wallbox_connected == 'yes' |
| WB User Defined Charging Current Raw | wb_user_defined_charging_current_raw | 33544 | holding | uint16 | A | 0.1 | wallbox_connected == 'yes' |
| WB User Defined Charge Start Time Raw | wb_user_defined_charge_start_time_raw | 33545 | holding | uint32 |  |  | wallbox_connected == 'yes' |
| WB User Defined Charge End Time Raw | wb_user_defined_charge_end_time_raw | 33547 | holding | uint32 |  |  | wallbox_connected == 'yes' |
| WB Surplus Power From Grid Raw | wb_surplus_power_from_grid_raw | 33549 | holding | uint16 |  |  | wallbox_connected == 'yes' |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Inverter Run Mode | inverter_run_mode | select | 12999 | holding | uint16 |  |  |  |
| Global MPP scan manual | global_mpp_scan_manual | select | 30229 | holding | uint16 |  |  |  |
| EMS Mode Selection | ems_mode_selection | select | 13049 | holding | uint16 |  |  |  |
| Battery forced charge discharge cmd | battery_forced_charge_discharge_cmd | select | 13050 | holding | uint16 |  |  | battery_enabled == true |
| Battery forced charge discharge power | battery_forced_charge_discharge_power | number | 13051 | holding | uint16 | W |  | battery_enabled == true |
| Load Adjustment Mode | load_adjustment_mode_selection | select | 13001 | holding | uint16 |  |  |  |
| Max SoC | max_soc | number | 13057 | holding | uint16 | % | 0.1 | battery_enabled == true |
| Min SoC | min_soc | number | 13058 | holding | uint16 | % | 0.1 | battery_enabled == true |
| Backup Mode | backup_mode | select | 13074 | holding | uint16 |  |  | battery_enabled == true |
| Export Power Limit | export_power_limit | number | 13073 | holding | uint16 | W | 1 |  |
| Export Power Limit Mode | export_power_limit_mode | select | 13086 | holding | uint16 |  |  |  |
| Export Power Limit Ratio | export_power_limit_ratio | number | 13087 | holding | uint16 | % | 0.1 | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Active Power Limitation | active_power_limitation | select | 13088 | holding | uint16 |  |  | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Active Power Limitation | active_power_limitation | select | 31203 | holding | uint16 |  |  | selected_model in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS] |
| Active Power Limit Ratio | active_power_limit_ratio | number | 13089 | holding | uint16 | % | 0.1 | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL, SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL] |
| Active Power Limit Ratio | active_power_limit_ratio | number | 31204 | holding | uint16 | % | 0.1 | selected_model in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS] |
| Reserved SoC for Backup | reserved_soc_for_backup | number | 13099 | holding | uint16 | % |  | battery_enabled == true |
| Load Adjustment Mode ON/OFF | load_adjustment_mode_on_off_selection | select | 13010 | holding | uint16 |  |  |  |
| Battery Max Charging Power | battery_max_charging_power | number | 33046 | holding | uint16 | kW | 0.01 | battery_enabled == true |
| Battery Max Discharging Power | battery_max_discharging_power | number | 33047 | holding | uint16 | kW | 0.01 | battery_enabled == true |
| Export Power Limit Value Wide Range | export_power_limit_value_wide_range | number | 31221 | holding | uint16 | kW | 0.01 |  |
| Import Power Limit | import_power_limit | number | 32997 | holding | uint16 | kW | 0.01 | selected_model in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS, SH5.0RT, SH6.0RT, SH8.0RT, SH10RT, SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112, SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122, SH5T, SH6T, SH8T, SH10T, SH12T, SH15T, SH20T, SH25T] |
| Battery Charging Start Power | battery_charging_start_power | number | 33148 | holding | uint16 | W | 10 | battery_enabled == true and selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS] |
| Battery Discharging Start Power | battery_discharging_start_power | number | 33149 | holding | uint16 | W | 10 | battery_enabled == true and selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS] |
| Forced Startup Under Low SoC Standby | forced_startup_under_low_soc_standby | select | 13016 | holding | uint16 |  |  | selected_model not in [SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS] |
| PV Power Limitation | pv_power_limitation | select | 13017 | holding | uint16 |  |  | selected_model in [SH5T, SH6T, SH8T, SH10T, SH12T, SH15T, SH20T, SH25T] |
| WB charging mode | wb_charging_mode | select | 33540 | holding | uint16 |  |  | wallbox_connected == 'yes' |
| WB Charging Quantity | wb_charging_quantity | number | 33541 | holding | uint16 | kWh | 0.1 | wallbox_connected == 'yes' |
| WB User Defined Charging Current | wb_user_defined_charging_current | number | 33544 | holding | uint16 | A | 0.1 | wallbox_connected == 'yes' |
| WB surplus power from grid | wb_surplus_power_from_grid | select | 33549 | holding | uint16 |  |  | wallbox_connected == 'yes' |

### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| PV generating | pv_generating | binary_sensor |  |
| PV generating (delay) | pv_generating_delay | binary_sensor |  |
| Battery charging | battery_charging | binary_sensor | battery_enabled == true |
| Battery charging (delay) | battery_charging_delay | binary_sensor | battery_enabled == true |
| Battery discharging | battery_discharging | binary_sensor | battery_enabled == true |
| Battery discharging (delay) | battery_discharging_delay | binary_sensor | battery_enabled == true |
| Exporting power | exporting_power | binary_sensor |  |
| Exporting power (delay) | exporting_power_delay | binary_sensor |  |
| Importing power | importing_power | binary_sensor |  |
| Importing power (delay) | importing_power_delay | binary_sensor |  |
| Positive load power | positive_load_power | binary_sensor |  |
| Negative load power | negative_load_power | binary_sensor |  |

### Calculated sensors

| Name | Unique ID | Type | Unit | Condition |
| --- | --- | --- | --- | --- |
| Battery power | battery_power | sensor | W | battery_enabled == true and protocol_version == '1.0.7' |
| Net Grid Power | net_grid_power | sensor | W | meter_type == 'DTSU666' or meter_type == 'DTSU666-20' |
| Import Power | import_power | sensor | W |  |
| Export Power | export_power | sensor | W |  |
| Total Load Power | total_load_power | sensor | W |  |
| Real Load Power | real_load_power | sensor | W |  |
| Solar to Grid Efficiency | solar_to_grid_efficiency | sensor | % | meter_type == 'DTSU666' or meter_type == 'DTSU666-20' |
| Battery to Load Efficiency | battery_to_load_efficiency | sensor | % | battery_enabled == true |
| Power Balance | power_balance | sensor | W | meter_type == 'DTSU666' or meter_type == 'DTSU666-20' |
| Total Meter Phase Power | total_meter_phase_power | sensor | W | meter_type == 'DTSU666' or meter_type == 'DTSU666-20' |
| Phase A Power | phase_a_power | sensor | W |  |
| Phase B Power | phase_b_power | sensor | W | phases > 1 |
| Phase C Power | phase_c_power | sensor | W | phases > 1 |
| Meter Active Power | meter_active_power | sensor | W | meter_type == 'DTSU666' or meter_type == 'DTSU666-20' |
| Meter Phase A Active Power | meter_phase_a_active_power | sensor | W | (meter_type == 'DTSU666' or meter_type == 'DTSU666-20') and phases > 1 |
| Meter Phase B Active Power | meter_phase_b_active_power | sensor | W | (meter_type == 'DTSU666' or meter_type == 'DTSU666-20') and phases > 1 |
| Meter Phase C Active Power | meter_phase_c_active_power | sensor | W | (meter_type == 'DTSU666' or meter_type == 'DTSU666-20') and phases > 1 |
| Meter Channel 2 Total Active Power | meter_channel_2_total_active_power | sensor | W | meter_type == 'DTSU666-20' |
| Meter Channel 2 Phase A Active Power | meter_channel_2_phase_a_active_power | sensor | W | meter_type == 'DTSU666-20' |
| Meter Channel 2 Phase B Active Power | meter_channel_2_phase_b_active_power | sensor | W | meter_type == 'DTSU666-20' |
| Meter Channel 2 Phase C Active Power | meter_channel_2_phase_c_active_power | sensor | W | meter_type == 'DTSU666-20' |
| Monthly PV generation (current) | monthly_pv_generation_current | sensor | kWh | connection_type in ['LAN', 'RS485'] |
| Yearly PV generation (current) | yearly_pv_generation_current | sensor | kWh | connection_type in ['LAN', 'RS485'] |
| Monthly export (current) | monthly_export_current | sensor | kWh | connection_type in ['LAN', 'RS485'] |
| Yearly export (current) | yearly_export_current | sensor | kWh | connection_type in ['LAN', 'RS485'] |
| Battery level (nominal) | battery_level_nom | sensor | % | battery_enabled == true |
| Battery charge (nominal) | battery_charge_nom | sensor | kWh | battery_enabled == true |
| Battery charge | battery_charge | sensor | kWh | battery_enabled == true |
| Battery charge (health-rated) | battery_charge_health_rated | sensor | kWh | battery_enabled == true |
| Daily consumed energy | daily_consumed_energy | sensor | kWh |  |
| Total consumed energy | total_consumed_energy | sensor | kWh |  |
| Signed battery power | signed_battery_power | sensor | W |  |
| Battery charging power | battery_charging_power | sensor | W | battery_enabled == true |
| Battery discharging power | battery_discharging_power | sensor | W | battery_enabled == true |
| Battery charging power signed | battery_charging_power_signed | sensor | W | battery_enabled == true |
| Battery discharging power signed | battery_discharging_power_signed | sensor | W | battery_enabled == true |
| Grid power signed | grid_power_signed | sensor | W |  |
| Grid export power signed | grid_export_power_signed | sensor | W |  |
| Grid import power signed | grid_import_power_signed | sensor | W |  |
| Self-Consumption Rate | self_consumption_rate | sensor | % |  |
| Autarky Rate | autarky_rate | sensor | % |  |
| Self-Consumption Rate (Today) | self_consumption_rate_today | sensor | % |  |
| Autarky Rate (Today) | autarky_rate_today | sensor | % |  |
| DC to AC Efficiency | dc_to_ac_efficiency |  | % |  |
| MPPT1 Power | mppt1_power | sensor | W |  |
| MPPT2 Power | mppt2_power | sensor | W | mppt_count >= 2 |
| MPPT3 Power | mppt3_power | sensor | W | mppt_count >= 3 |
| MPPT4 Power | mppt4_power | sensor | W | mppt_count >= 4 |
| Total MPPT Power | total_mppt_power | sensor | W | mppt_count == 2 |
| Total MPPT Power | total_mppt_power | sensor | W | mppt_count == 3 |
| Total MPPT Power | total_mppt_power | sensor | W | mppt_count >= 4 |
| PV to Load Direct | pv_to_load_direct | sensor | W |  |
| PV to Battery | pv_to_battery | sensor | W |  |
| Grid to Battery | grid_to_battery | sensor | W |  |
| Battery to Load | battery_to_load | sensor | W |  |
| PV to Grid | pv_to_grid | sensor | W |  |
| Battery to Grid | battery_to_grid | sensor | W |  |
| Grid to Load | grid_to_load | sensor | W |  |
| Net Consumption | net_consumption | sensor | W |  |
| Grid Dependency | grid_dependency | sensor | % |  |
| MPPT Deviation from Average | mppt_power_deviation | sensor | W | mppt_count == 2 |
| MPPT Deviation from Average | mppt_power_deviation | sensor | W | mppt_count == 3 |
| MPPT Deviation from Average | mppt_power_deviation | sensor | W | mppt_count >= 4 |
| MPPT Balance | mppt_balance | sensor | % |  |
| Active MPPT Count | active_mppt_count | sensor |  | mppt_count == 2 |
| Active MPPT Count | active_mppt_count | sensor |  | mppt_count == 3 |
| Active MPPT Count | active_mppt_count | sensor |  | mppt_count >= 4 |
| PV Capacity Factor | pv_capacity_factor | sensor | % |  |
| PV Generation Hours Today | pv_generation_hours_today | sensor | h |  |
| Protocol Version | protocol_version | sensor |  |  |
| Inverter Status Display | inverter_status_display | sensor |  |  |
| Grid Status | grid_status | sensor |  |  |
| Battery Status Indicator | battery_status_indicator | sensor |  | battery_enabled == true |
| Battery Health Status | battery_health_status | sensor |  | battery_enabled == true |

## Additional information

<!-- mm-kept start -->
Moving from mkaiser: the wiki pages are [Migration from mkaiser](https://github.com/TCzerny/ha-modbus-manager/wiki/Migration-from-mkaiser) and [unique_id comparison](https://github.com/TCzerny/ha-modbus-manager/wiki/Migration-mkaiser-unique-id-comparison). Details of the entity-id choice: [Entity ID strategy](ENTITY_ID_STRATEGY.md). Even with unprefixed ids, battery max power uses `battery_max_charging_power` and `battery_max_discharging_power`, in kW, not the mkaiser charge/discharge names in W ([#70](https://github.com/TCzerny/ha-modbus-manager/issues/70)).

WiNet-S can log “extra data”. That comes from the dongle bridge. If reads and writes still work, the messages can be ignored. Max SoC 13057, Min SoC 13058, and reserved SoC 13099 can return exception 0x04 in a few milliseconds when another master, such as an iHomeManager, holds the bus. The number keeps its last value. Timeout and scan interval do not send the read again ([#157](https://github.com/TCzerny/ha-modbus-manager/issues/157)).

RS485 means Modbus TCP to a gateway, commonly port 502, inverter slave 1, A to A and B to B on A1/B1, often 9600 8N1. A tested SH10RS path is the WaveShare RS485 TO POE ETH (B) ([#82](https://github.com/TCzerny/ha-modbus-manager/issues/82)). An SBR on that path uses slave 200. This integration does not open a native serial port.

Hub wait between requests defaults to 100 ms. Delay after a control write defaults to 500 ms, and to 1000 ms on WiNet until you set it. Raise it if a control flickers unavailable. After a write the integration reads that register back. The interface usually updates in 1–2 seconds. Scan groups default to 10, 30, and 600 seconds. The optimizer stays inside one group. Meter, load, and export raw registers use 0x7FFFFFFF as not-a-number, which becomes `unknown`.

6226 and the 13000 yearly blocks are inverter PV statistics on slave 1. 10756 is the battery template. Source: [mkaiser Sungrow SHx](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant).
<!-- mm-kept end -->
