# KEBA KeContact P30 / KEBA KeContact P40 / P40 Pro

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## KEBA KeContact P30

### Template Overview

- **Name**: KEBA KeContact P30
- **Manufacturer**: KEBA
- **Model**: KeContact P30
- **Type**: ev_charger
- **Default prefix**: keba_p30
- **Default slave ID**: 255
- **Template version**: 1.0.0
- **Description**: Read-only KeContact P30 c-series/x-series monitoring (Modbus TCP guide V1.03).

### Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| connector_type | Connector hardware (locking status applies to sockets only) | cable (Attached cable), socket (Socket) | cable |
| rfid | RFID hardware installed and reading permitted | unavailable (Do not read RFID information), enabled (Read RFID information (sensitive data)) | unavailable |

#### valid models

| Model |
| --- |
| KeContact P30 c-series |
| KeContact P30 x-series |

TCP port 502, Unit ID 255. Set message wait to at least 500 ms. Do not use UDP simultaneously. See KEBA template documentation before enabling RFID or firmware diagnostics.

<!-- mm-info:keba_kecontact_p30.yaml start -->
The c-series and x-series rows share this map. The model choice does not hide entities. The guide covers c-series firmware 3.10.16 or newer, or x-series software 1.11 or newer.

`connector_type` `socket` creates Plug Locked. An attached cable does not. `rfid` stays off until you enable it. The value is the first four bytes of the card UID.

Firmware Version (raw) at address 1018 is off by default. The guide also mentions address 1013 for Modbus TCP version 1.11. That address overlaps 1012 and 1014, so the template does not move the sensor.
<!-- mm-info:keba_kecontact_p30.yaml end -->

### Registers

Address is the protocol address stored in the template.

#### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Charging State (raw) | charging_state_raw | 1000 | holding | uint32 |  |  |  |
| Cable State (raw) | cable_state_raw | 1004 | holding | uint32 |  |  |  |
| Error Code | error_code | 1006 | holding | uint32 |  |  |  |
| Current L1 | current_l1 | 1008 | holding | uint32 | A | 0.001 |  |
| Current L2 | current_l2 | 1010 | holding | uint32 | A | 0.001 |  |
| Current L3 | current_l3 | 1012 | holding | uint32 | A | 0.001 |  |
| Serial Number | serial_number | 1014 | holding | uint32 |  |  |  |
| Product Type and Features | product_type_and_features | 1016 | holding | uint32 |  |  |  |
| Firmware Version (raw) | firmware_version_raw | 1018 | holding | uint32 |  |  |  |
| Active Power | active_power | 1020 | holding | uint32 | W | 0.001 |  |
| Total Energy | total_energy | 1036 | holding | uint32 | kWh | 0.001 |  |
| Voltage L1 | voltage_l1 | 1040 | holding | uint32 | V |  |  |
| Voltage L2 | voltage_l2 | 1042 | holding | uint32 | V |  |  |
| Voltage L3 | voltage_l3 | 1044 | holding | uint32 | V |  |  |
| Power Factor | power_factor | 1046 | holding | uint32 | % | 0.1 |  |
| Maximum Charging Current | maximum_charging_current | 1100 | holding | uint32 | A | 0.001 |  |
| Supported Charging Current | supported_charging_current | 1110 | holding | uint32 | A | 0.001 |  |
| RFID Card (raw) | rfid_card_raw | 1500 | holding | uint32 |  |  | rfid == 'enabled' |
| Session Energy | session_energy | 1502 | holding | uint32 | kWh | 0.001 |  |

#### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Vehicle Connected | vehicle_connected | binary_sensor |  |
| Charging Active | charging_active | binary_sensor |  |
| Error Present | error_present | binary_sensor |  |
| Plug Locked | plug_locked | binary_sensor | connector_type == 'socket' |

#### Calculated sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Charging State | charging_state | sensor |  |
| Cable State | cable_state | sensor |  |
| RFID UID Prefix | rfid_uid_prefix | sensor | rfid == 'enabled' |

## KEBA KeContact P40 / P40 Pro

### Template Overview

- **Name**: KEBA KeContact P40
- **Manufacturer**: KEBA
- **Model**: KeContact P40 / P40 Pro
- **Type**: ev_charger
- **Default prefix**: keba_p40
- **Default slave ID**: 255
- **Firmware**: 1.2.1
- **Template version**: 1.0.0
- **Description**: Read-only KeContact P40/P40 Pro monitoring with firmware-dependent energy scaling.

### Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| firmware_version | Energy encoding profile, not automatic firmware detection | 1.0.0 (Installed firmware below 1.2.1 (Wh)), 1.2.1 (Installed firmware 1.2.1 or newer (0.1 Wh)) | 1.2.1 |
| connector_type | Connector hardware (locking status applies to sockets only) | cable (Attached cable), socket (Socket) | cable |
| rfid | RFID hardware installed and Modbus RFID reading enabled in KEBA app | unavailable (Do not read RFID information), enabled (Read RFID information (sensitive data)) | unavailable |
| phase_switching_registers | Registers 1550/1552 verified on installed phase-switching hardware and firmware | unavailable (Not confirmed (do not read)), confirmed (Confirmed supported by this device) | unavailable |

#### valid models

| Model |
| --- |
| KeContact P40 |
| KeContact P40 Pro |

TCP port 502, Unit ID 255; enable Modbus in the KEBA app. Set message wait to at least 500 ms. Select the correct energy firmware profile before recording statistics. Phase registers require confirmed hardware/firmware support.

<!-- mm-info:keba_kecontact_p40.yaml start -->
P40 and P40 Pro share this map. The model choice does not hide entities.

`firmware_version` is the energy scale, not a detected firmware string. `1.0.0` means the installed firmware is below 1.2.1 and the counters are watt-hours (scale 0.001). `1.2.1` means 1.2.1 or newer and the counters are 0.1 watt-hours (scale 0.0001). Choose it before the Recorder starts. Any other stored value, including `1.2.0`, falls back to `1.2.1`.

`connector_type` `socket` creates Plug Locked. `rfid` stays off until you enable it, and the KEBA app must allow the RFID read. `phase_switching_registers` stays off until you confirm registers 1550 and 1552 on this hardware and firmware. A P40 Pro name or firmware 1.2.1 does not prove those registers exist.
<!-- mm-info:keba_kecontact_p40.yaml end -->

### Registers

Address is the protocol address stored in the template.

#### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Charging State (raw) | charging_state_raw | 1000 | holding | uint32 |  |  |  |
| Cable State (raw) | cable_state_raw | 1004 | holding | uint32 |  |  |  |
| Error Code | error_code | 1006 | holding | uint32 |  |  |  |
| Current L1 | current_l1 | 1008 | holding | uint32 | A | 0.001 |  |
| Current L2 | current_l2 | 1010 | holding | uint32 | A | 0.001 |  |
| Current L3 | current_l3 | 1012 | holding | uint32 | A | 0.001 |  |
| Serial Number | serial_number | 1014 | holding | uint32 |  |  |  |
| Product Type and Features | product_type_and_features | 1016 | holding | uint32 |  |  |  |
| Firmware Version (raw) | firmware_version_raw | 1018 | holding | uint32 |  |  |  |
| Active Power | active_power | 1020 | holding | uint32 | W | 0.001 |  |
| Total Energy | total_energy | 1036 | holding | uint32 | kWh | 0.0001 |  |
| Voltage L1 | voltage_l1 | 1040 | holding | uint32 | V |  |  |
| Voltage L2 | voltage_l2 | 1042 | holding | uint32 | V |  |  |
| Voltage L3 | voltage_l3 | 1044 | holding | uint32 | V |  |  |
| Power Factor | power_factor | 1046 | holding | uint32 | % | 0.1 |  |
| Maximum Charging Current | maximum_charging_current | 1100 | holding | uint32 | A | 0.001 |  |
| Supported Charging Current | supported_charging_current | 1110 | holding | uint32 | A | 0.001 |  |
| Fast Charging Status | fast_charging_status | 1200 | holding | uint32 |  |  |  |
| RFID Card (raw) | rfid_card_raw | 1500 | holding | uint32 |  |  | rfid == 'enabled' |
| Session Energy | session_energy | 1502 | holding | uint32 | kWh | 0.0001 |  |
| Phase Switching Source | phase_switching_source | 1550 | holding | uint32 |  |  | phase_switching_registers == 'confirmed' |
| Phase Switching State | phase_switching_state | 1552 | holding | uint32 |  |  | phase_switching_registers == 'confirmed' |
| Failsafe Current Setting | failsafe_current_setting | 1600 | holding | uint32 | A | 0.001 |  |
| Failsafe Timeout Setting | failsafe_timeout_setting | 1602 | holding | uint32 | s |  |  |
| Hardware Revision Device | hardware_revision_device | 1700 | holding | uint32 |  |  |  |
| Hardware Revision KC-MS10 | hardware_revision_ms10 | 1702 | holding | uint32 |  |  |  |

#### Binary sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Vehicle Connected | vehicle_connected | binary_sensor |  |
| Charging Active | charging_active | binary_sensor |  |
| Error Present | error_present | binary_sensor |  |
| Plug Locked | plug_locked | binary_sensor | connector_type == 'socket' |

#### Calculated sensors

| Name | Unique ID | Type | Condition |
| --- | --- | --- | --- |
| Charging State | charging_state | sensor |  |
| Cable State | cable_state | sensor |  |
| Firmware Version | firmware_version | sensor |  |
| RFID UID Prefix | rfid_uid_prefix | sensor | rfid == 'enabled' |

## Additional information

<!-- mm-kept start -->
Both templates only read. They follow the KEBA guides and have not been checked on a KEBA wallbox. Each value is its own function-code-03 read of exactly two words: uint32, big-endian, no word swap. The address is the zero-based protocol address. A holding register here is not a write.

Set the hub message wait to at least 500 ms. 600 ms matches the P30 guide of more than half a second between requests. A scan group does not space the reads inside one cycle. Each address has its own read group so the optimizer does not merge them. KEBA allows one 32-bit value per read.

On a P30, do not run the UDP interface and Modbus TCP at the same time. On a P40, turn Modbus on in the KEBA app or through OCPP. It is usually off. Modbus TCP has no login. Keep port 502 on a trusted network.

P30 energy at 1036 and 1502 is watt-hours in guide V1.03, scaled by 0.001 to kilowatt-hours. Another public map uses a scale ten times smaller. Compare the meter before you record statistics. P30 power factor: 928 means 92.8 percent. Charging state 0 is starting, 1 not ready, 2 ready, 3 charging, 4 error, 5 suspended. The P30 firmware sensor stays a raw number. The documented example 50990336 was described as 3.10.14, while the third byte is 13.

On a P40, pause the Recorder before you change the energy profile across 1.2.1, then reload and resume. A factor-of-ten jump can spoil lifetime statistics. Use total energy for the Energy dashboard. Session energy resets each charge. The formatted firmware sensor reads 10000 as 1.0.0 and 10201 as 1.2.1.

Registers from 5000 upward are write-only commands and are not in these templates. Polling them would send a function-code-03 read. On a P40, any Modbus request can refresh the failsafe timeout, so this read-only poll can keep an external energy-manager watchdog alive. The P30 failsafe headings say 5018 and 5020, while the tables repeat 5016. Those addresses are not implemented.

Sources: [Symcon KEBA overview](https://www.symcon.de/de/service/dokumentation/modulreferenz/geraete/keba/), [P30 guide V1.03](https://www.symcon.de/media/pages/service/dokumentation/modulreferenz/geraete/keba/dafc7da7e7-1791206400/keba-p30-wallbox-modbus.pdf), [P40 guide V1.02](https://www.symcon.de/media/pages/service/dokumentation/modulreferenz/geraete/keba/8ad234ed8e-1791206400/keba-p40-wallbox-modbus.pdf). The model guides take precedence over the [combined Symcon JSON](https://www.symcon.de/media/pages/service/dokumentation/modulreferenz/geraete/keba/95f894dbf9-1791206400/kebamodbus_v1.json).
<!-- mm-kept end -->
