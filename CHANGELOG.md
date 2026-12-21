# Changelog

All notable changes to the HA-Modbus-Manager project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.5.1] - 2026-12-21

### 🔧 Improved

- **Pack search** ([#167](https://github.com/TCzerny/ha-modbus-manager/issues/167)): The config flow finds the SBR/SBH pack on the unit that answers. A saved slave changes only after confirmation.
- **WiNet path** ([#167](https://github.com/TCzerny/ha-modbus-manager/issues/167)): A refused register 6100 is treated as WiNet. If LAN is chosen, the config flow asks before storing WiNet.
- **SHx setup**: Models without an inverter LAN port hide LAN. Register 5600 and, where the model has it, 13199 pre-fill the meter type. A decided path or meter stays off first setup.
- **Setup probes**: Path and meter probes run only when the selected template declares them. Other inverters keep their own connection type.

### 🐛 Fixed

- **Hub setup** ([#167](https://github.com/TCzerny/ha-modbus-manager/issues/167)): One silent device no longer stops the hub. Setup still waits when no device answers.
- **Repairs** ([#167](https://github.com/TCzerny/ha-modbus-manager/issues/167)): `always_poll` ranges no longer raise a repeated no-response repair.
- **Keepalive names**: The switch and status sensor of a keepalive group show their own name and icon again instead of only the device name. In 1.5.0 the translation key contained the device prefix and matched no translation. Groups of custom templates use the `name` from the template.

## [1.5.0] - 2026-12-19

### ✨ Added

- **Keepalive: `clamp_floor`**: A user-set floor (configuration number, restored after a restart, 0 = off unless the template sets a higher minimum) that the max clamp does not go below. On the KOSTAL PLENTICORE G3 it is *Battery Minimum SoC Floor* (5–100 %, default 5, the register minimum): the minimum SoC follows the SoC down only to the floor and holds it there. See [cyclic writes](docs/KEEPALIVE.md).
- **Repairs**: A register range that fails several reads in a row raises a repair. It names the scan group and its seconds and points at Configure. The repair clears when a later read succeeds.
- **Stale devices**: The device page can delete a registry device that is no longer on the hub. A configured device is still removed with Configure → Remove device.
- **Diagnostics**: The config entry and the device page can download diagnostics. Host, serial, and similar identity values are redacted. Power and energy states stay.

### 🔧 Improved

- **Add device**: Adding a device to a loaded hub creates the device and its entities without reloading the config entry. Connection changes, template reload, device edit, and generic register edits still reload.
- **Entity names**: Combined Device and keepalive entities use the translated name. KOSTAL PLENTICORE G3 keepalive group `battery_control` is Battery Control, with a status sensor.
- **Exception translations**: Form errors, abort reasons, and setup or action failures use translated messages in English, German, Spanish, and Italian.
- **Icons**: Static entity icons come from `icons.json`. AEFA EVSE 1.0.1, Sungrow AC011E 1.1.8, Heidelberg Energy Control 1.0.3, and Victron EV Charging Station 0.2.1 share one icon per translation key. Sungrow SHx 1.2.36 and Sungrow SG 1.3.5 set a default icon on calculated status sensors.
- **Device class**: Binary sensors use the template device class. Solvis SC3 1.0.6 sets voltage on analog inputs 33042–33044, temperature on the °C controls, and running/opening/heat on A1–A14. Sungrow SHx 1.2.35 sets battery on SoC/SoH 13024 and power, energy, or current on the export, battery, and wallbox limits. Sungrow SG 1.3.4 sets power and current on 5011–5013 and power on Exporting power. Sungrow AC011E 1.1.7 sets energy on charging energy 21309. Growatt 1.0.3 sets battery on stop SOC 3037 and 3048. KOSTAL PLENTICORE G3 0.2.1 sets battery on SoC 1042/1044 and SoH 40428. KOSTAL Smart Energy Meter 0.1.1 sets reactive energy on 522 and 526. Heidelberg Energy Control 1.0.2 sets apparent power on charging power 14. Pichler LG ES2020 1.4.1 sets volume flow rate on the m³/h rows and running on External Level 3 Active.

### 🐛 Fixed

- **Icons**: Setup loads `icons.json` off the event loop before entities are created.
- **Coordinator**: After a poll, entity updates yield the event loop between listeners.
- **Battery modules**: A hub with a selected SBR module count now keeps only the registers for those modules.
- **Battery options**: A battery template that does not load as a mapping no longer stops the battery form.
- **Setup read**: Hub setup reads the template register again. A missing template stops setup.
- **Performance summary**: Global operation counts include completed reads and writes.
- **Template extends**: A custom template that extends a base template loads its registers again.

### 📚 Documentation

- **Data updates**: The README says the coordinator polls Fast, Medium, and Slow, with defaults 10, 30, and 600 seconds. A dropped link retries on the next read.
- **Examples**: The README has one automation a user can paste. It notifies when daily PV generation reaches 10 kWh.
- **Known limitations**: The README lists the integration limits, including one TCP session per host, WiNet, Generic Device, Combined Device, the Home Assistant minimum, and recorder history.
- **Troubleshooting**: The README walks through unavailable entities, a missed identify, a used host and port, TLS port 516, a serial port conflict, and the log filter.
- **Examples and troubleshooting**: The long YAML and the troubleshooting paths live in `docs/EXAMPLES.md` and `docs/TROUBLESHOOTING.md`. The README keeps a short summary and the links.
- **Use cases**: The README says how to read a device, change a template limit, combine two hubs, and map an unlisted device.
- **Setup and options**: The full setup and options field lists live in `docs/SETUP.md` and `docs/OPTIONS.md`. The README keeps a short summary and the links.
- **Sungrow SHx**: The device page follows the template. Connection type, protocol version, meter, wallbox, and battery choices stay explained, including the mkaiser entity-id exception.
- **Sungrow SG**: The device page follows the template. Phase, MPPT, and string counts come from the selected model. WiNet hides registers the dongle does not forward.
- **Sungrow SBR/SBH**: The device page follows the template. WiNet uses the forwarded unit id. Cell diagnostics from 10756 stay off that path.
- **KOSTAL Smart Energy Meter**: The device page follows the template. Energy counters use the lower 32 bits. The energy-flow block is the KOSTAL system as the meter sees it.
- **Pichler LG ES2020**: The device page follows the template. Optional heating and cooling equipment is selected by hand. Hardware checks stay on an LG350.
- **SMA Sunny Tripower/Boy**: The device page follows the template. Phase and MPPT counts come from the selected model. Sunny Boy addresses stay preliminary.
- **SolaX**: The device page follows the template. Battery entities follow the battery configuration option. Addresses stay typical of GEN4 and GEN5.
- **Solvis SC2/SC3**: The device page follows the template. Heating-circuit, solar, heat-pump, PV2Heat, and heat-meter blocks are separate options. The live heating-curve slope is not the PDF address.
- **Victron EV Charging Station**: The device page follows the template. Three-phase power sensors and the screen controls follow the two options. Maximum installation current stays read-only.
- **KOSTAL PLENTICORE G3**: The device page follows the template. Battery controls stay off until external Modbus battery management is selected. The page keeps the byte-order notes and the cyclic-write limits.
- **KEBA KeContact P30 / P40**: The device page follows both templates. Both stay read-only. P40 energy scale follows the selected firmware profile. RFID, the socket lock, and P40 phase registers stay off until enabled.
- **inepro PRO380-Mod**: The device page follows the template. There are no options. Power factor stays in two read groups because one combined read timed out on the tested meter.
- **Heidelberg Energy Control**: The device page follows the template. The wallbox needs Modbus RTU over TCP. Energy since Installation needs firmware 1.0.7. The model choice does not hide entities.
- **Growatt MIN/MOD/MAX**: The device page follows the template. Phase count comes from the selected model. Battery entities follow the battery configuration option. MAX rows still use the MIN/MOD register map.
- **Fronius GEN24**: The device page follows the template. Phase and MPPT counts come from the selected model. Battery sensors follow the battery configuration option. SunSpec addresses in the table are fallbacks.
- **AEFA EVSE**: The device page follows the template. Field checks stay on Greenlight EVB07, EVE03, and GS22ECO. The GS22ECO needs about twice the usual timeout and message wait ([discussion #158](https://github.com/TCzerny/ha-modbus-manager/discussions/158)).
- **Compleo eBox Professional**: The device page follows the template. Phase voltages and the energy meter need firmware 2.0.35. Stored phase, connector, and connection choices do not hide entities. If a phase current write does not copy to the other phases, mirror it with an automation.
- **BYD Battery Box**: The device page follows the template. Selectable models are the HVS and HVM sizes. Connection is Modbus RTU over TCP, port 8080. The page keeps the browser reachability check and the official download link.
- **Sungrow AC011E**: The device page follows the template. Connection paths stay on [Sungrow AC wallbox connection topologies](docs/README_sungrow_wallbox_connection.md). Inverter LAN is not this map ([#127](https://github.com/TCzerny/ha-modbus-manager/issues/127)).

## [1.4.5] - 2026-12-18

### 🐛 Fixed

- **Admin services**: Performance monitor, performance reset, add entity prefix, reload templates, read device identification, and export generic device require an admin user. A call with no user, such as an automation, still runs.
- **Combined source**: A combined value with `required_sources: any` still updates when only the second source has data. The missing first source is no longer read.
- **Sensor registry**: A sensor is attached to this config entry only when it already belongs to Modbus Manager. Entities from other integrations stay where they are. Calculated sensors use the same entity-registry update.
- **Growatt identity (template v1.0.2)**: Firmware (address 9), control firmware (address 12), and serial number (address 3001) are sensors. They no longer write a typed value into those holding registers. Reload the device or hub. The previous text entities stay in the registry without a new value.
- **Button press ([#164](https://github.com/TCzerny/ha-modbus-manager/issues/164))**: A button writes `button_press_value`, including 0. Without that key it writes 1. `write_value` stays on switches. AEFA start and stop (address 95) send 1 and 2. Sungrow AC011E start still sends 0.
- **Combined daily meters ([#163](https://github.com/TCzerny/ha-modbus-manager/issues/163))**: A drop of 10% or less in iHomeManager `grid_import_energy` or `grid_export_energy` does not add to the daily import or export. The previous higher total stays the baseline. A larger drop is a new meter cycle and the new total is added, the same rule as Home Assistant `total_increasing`.

## [1.4.4] - 2026-12-16

### 🐛 Fixed

- **`increasing_time` calculated sensors ([#154](https://github.com/TCzerny/ha-modbus-manager/issues/154))**: The clock is the source register's own decode time, in whatever scan group that register uses. A repeated kWh value moves the clock and adds nothing, so a night of `0.0` is not added on the first morning rise. `unique_id` unchanged. Reload the device or hub to refresh `pv_generation_hours_today`.
- **SMA DC voltage (address 30771)**: Scale is 0.01 V, matching the manual. Template v1.0.2.

### ✨ Added

- **SMA Sunny Tripower/Boy (template v1.0.2)**: Daily yield (30535). DC input 2 current, voltage, and power (30957, 30959, 30961) when the model has two MPPTs. AC line voltages (30783–30793), line currents (30795–30801), frequency (30803), and reactive power (30805–30811).

### 🔄 Changed

- **Translations**: Worked on entity translations.

### 📚 Documentation

- **AEFA EVSE**: Listed as supported after field checks on Greenlight EVB07, EVE03, and GS22ECO (Honors hardware, Hungary). The GS22ECO answers slowly, so timeout and message wait need to be about twice the usual values ([discussion #158](https://github.com/TCzerny/ha-modbus-manager/discussions/158)). Other faceplates on the same map are not validated.

## [1.4.3] - 2026-12-15

### 🐛 Fixed

- **Hub options ([#161](https://github.com/TCzerny/ha-modbus-manager/issues/161))**: Device, battery, template reload, generic registers, and remove-device steps keep stored options when the flow finishes. Connection timing saved earlier stays after another options step. `unique_id` unchanged.
- **Calculated binary sensors ([#160](https://github.com/TCzerny/ha-modbus-manager/issues/160))**: `importing_power` and `exporting_power` render from coordinator data when a source such as `export_power_raw` is disabled, the same way calculated sensors do. `unique_id` unchanged.

### 🔄 Changed

- **`increasing_time` calculated sensors ([#154](https://github.com/TCzerny/ha-modbus-manager/issues/154))**: On each coordinator read, a rise of the source value adds the elapsed time since the previous read (same cadence as the source `scan_group`). Removed the per-rise cap at one scan interval. `unique_id` unchanged. SHx template stays v1.2.34. Reload the device or hub to refresh `pv_generation_hours_today`.
- **New hub setup ([#162](https://github.com/TCzerny/ha-modbus-manager/pull/162))**: After a successful register read, setup can keep that connection for the first poll on Home Assistant 2026.9+ (for gateways that reject a second session) or wait 0–600 seconds before reconnecting. Both default to off. The form keeps the entered values when the read fails. The two choices are not stored on the hub.
- **Coordinator**: Planning and decoding a poll of 24 registers or more runs off the event loop. The loop only stores the result.
- **Development**: Devcontainer Python is 3.14. Home Assistant 2026.9+ (`requirements_dev.txt`) requires Python 3.14.2 or newer, so `scripts/setup` cannot install that pin on Python 3.13.

## [1.4.2] - 2026-12-11

### 🐛 Fixed

- **Hub options — Connection ([#161](https://github.com/TCzerny/ha-modbus-manager/issues/161))**: Saving timeout, delay, message wait, and post-write settle in the options flow no longer drops those values; only the scan group intervals were kept.
- **Calculated sensors after restart ([#160](https://github.com/TCzerny/ha-modbus-manager/issues/160))**: When a Jinja source is a disabled `always_poll` raw register, calculated entities resolve the coordinator during entry setup again so coordinator injection and listeners attach after a restart.

## [1.4.1] - 2026-12-04

### 🐛 Fixed

- **Hub setup read ([#159](https://github.com/TCzerny/ha-modbus-manager/issues/159))**: The template register probe at hub load uses each device’s configured `slave_id`, then the template `default_slave_id` (e.g. Sungrow iHomeManager on unit 247), not only the hub-level `slave_id`. Multi-device hubs run one probe per device.

## [1.4.0] - 2026-12-03

### 🐛 Fixed

- **Probe and setup read**: Identify and connection tests use one temporary Modbus unit per slave on Home Assistant 2026.9+. After a successful detect, saving the hub skips a repeat connection test until host, port, or Modbus settings change. Setup reads one register from the selected template (type code when available, otherwise the first sensor, binary sensor, or control; generic device uses its first register), not address 0.
- **Performance notification**: Lists each device when metrics exist instead of failing.
- **Number**: A non-numeric dynamic limit no longer clears the entity on every update.
- **Reconfigure**: Hub reconfigure saves and closes correctly.

### 🔄 Changed

- **Sungrow SHx — PV generation hours today ([#154](https://github.com/TCzerny/ha-modbus-manager/issues/154))**: `pv_generation_hours_today` uses calculated `mode: increasing_time` on the slow scan group. Each rise of `daily_pv_generation` adds up to one slow interval; a counter drop starts the day at 0.0 h. Replaces the Jinja ratio (daily kWh / live DC kW) and the 50 W floor. Older ratio statistics on the same `unique_id` are not restored. Template v1.2.34.
- **Config flow**: Field help in English, German, Spanish, and Italian.
- **New hub**: Stored only after one register read succeeds.
- **Setup**: Offline hub → retry later; missing template → setup error.
- **Controls**: Invalid input and failed writes report clear errors.
- **Development**: VS Code devcontainer follows [integration_blueprint](https://github.com/ludeeus/integration_blueprint) (`scripts/setup`, `scripts/develop`) instead of the Home Assistant Docker dev service ([#136](https://github.com/TCzerny/ha-modbus-manager/issues/136)).
- **Tests**: The `tests/` tree is tracked in git; `tests/test_template_translations.py` enforces the same blocking rules as `scripts/check_template_translations.py` (missing keys in YAML still allowed).
- **Translations (T040)**: Shared bare `translation_key` values for matching SG/SHx and cross-vendor entities (e.g. `import_power`, `grid_frequency`); one name row per key in all locale files. `unique_id` unchanged.

### 📚 Documentation

- **README**: Removing a device, a hub, or the HACS install; reference tables for options and setup fields (defaults and what blank keeps).
- **Development**: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for contributors.

## [1.3.16] - 2026-11-27

### 🐛 Fixed

- **Sungrow SHx — PV generation hours today ([#154](https://github.com/TCzerny/ha-modbus-manager/issues/154))**: `pv_generation_hours_today` is 0.0 while DC power is below 50 W, so 1–6 W at dusk no longer turns the daily yield into thousands of hours. Above that floor the value is still daily kWh divided by live DC kW. `unique_id` stays. Template v1.2.32.
- **Sungrow SHx — battery start power sentinel ([#153](https://github.com/TCzerny/ha-modbus-manager/issues/153))**: Battery charging start power (address 33148, register 33149) and battery discharging start power (address 33149, register 33150) set `nan_value: 0xFFFF`. Raw 65535 becomes unavailable before the scale of 10, instead of 655350 W. `unique_id` stays. Template v1.2.33.
- **Combined Device — control platforms ([#155](https://github.com/TCzerny/ha-modbus-manager/issues/155))**: A combined entry loads sensor and binary_sensor only. Number, select, switch, button, and text no longer call the hub register collector on the combined coordinator, which raised `AttributeError: _collect_all_registers` at setup. Controls stay on the source hubs. No new entities.

## [1.3.15] - 2026-11-18

### ✨ Added

- **SHx inverter fault words**: Appendix 4 input addresses 13049–13063: inverter alarm, grid-side, system, DC, permanent, and BDC faults are diagnostic entities, disabled by default. Battery and BMS fault words were already present. BMS fault 2 stays out; its bits are reserved.
- **KOSTAL PLENTICORE G3: optional external battery control ([#145](https://github.com/TCzerny/ha-modbus-manager/issues/145))**: Number controls for the charge limit (1038), discharge limit (1040) and minimum SoC (1042) in the keepalive group *Battery control* (15 s interval against the default 30 s timeout). Disabled by default, available only with external battery management via Modbus (register 1080 = 2). The minimum SoC is clamped to the current SoC on every write; a higher target is stored and followed as the SoC rises. The BMS maximum charge/discharge power sensors (1076/1078), which set the limits' maximum, are now enabled by default (existing installs keep them disabled), and the battery management mode is polled in the medium scan group. See [KOSTAL PLENTICORE G3](docs/README_kostal_plenticore_g3.md).
- **Keepalive: `mismatch_direction`**: `above` or `below` limits the read-back check to one side, for registers that read back a capped effective value. With `above`, the number entity's first-write verify accepts a lower read-back too.

### 🐛 Fixed

- **Keepalive entities kept in the entity registry**: The stale-entity cleanup at setup removed the keepalive group switch and status sensor every time, because they have no register entry; they were re-created, but entity_id changes or a disabled state could be lost.
- **Keepalive clamps on the first write**: `clamp_max_to_register` / `clamp_min_to_register` now also limit the write a number entity sends when the user sets it; before, only the cyclic writes were clamped. A stale clamp source, or a clamped value below `min_value`, refuses the write.

## [1.3.14] - 2026-11-12

### ✨ Added

- **Italian translation**: `translations/it.json` ([#148](https://github.com/TCzerny/ha-modbus-manager/pull/148)).
- **Cyclic writes (`keepalive`) for controls with a device-side timeout ([#145](https://github.com/TCzerny/ha-modbus-manager/issues/145))**: Opt-in per control with a `keepalive` block and `keepalive_groups` in the template. Each group has a switch (starts off, nothing restored after restart) and a status sensor. While on, user-set values are rewritten every `interval` seconds through the normal write path, without the number read-back verify; read-back mismatches are counted, repeated failures, a stale clamp source, a dropped link or unload stop the group without a final write. Optional `clamp_max_to_register` / `clamp_min_to_register` and `release: write`. Templates without `keepalive` stay write-once. See [docs/KEEPALIVE.md](docs/KEEPALIVE.md).

### 🔄 Changed

- **Setup category labels**: Device category dropdowns in setup and add-device use `selector.device_category` in the translation files, including Italian. The stored category key is unchanged.

### 🐛 Fixed

- **Sungrow SHx — invalid power sentinels**: `load_power`, `export_power_raw`, and the meter power raw registers set Core `nan_value: 0x7FFFFFFF`. A decoded match, or its negation, becomes `unknown` before scale and offset, so the sample is not written to statistics. Calculated sensors that read those values no longer substitute `0` while the source is `unknown`. Template v1.2.30.

## [1.3.13] - 2026-11-09

### ✨ Added

- **Energy meter firmware on the device page**: A live register whose `unique_id` contains `meter_firmware_info` now updates `sw_version` of `energy_meter` devices, like `inverter_firmware_info` and `battery_firmware_info` already do for inverters and batteries. Without it, meter devices showed the `1.0.0` placeholder.
- **KOSTAL PLENTICORE G3 (read-only)**: New template `kostal_plenticore_g3.yaml` for the Modbus TCP map (port 1502, unit 71): device info, inverter state, PV inputs, AC side, battery, power meter and energy counters, 137 sensors (71 enabled by default), including the battery bank state, events and cell voltages from SunSpec model 802 and the cabinet/heat sink/transformer temperatures and inverter events from SunSpec model 113. Float32 CDAB; U32 values from 0x200 on are high word first. Validated on a PLENTICORE G3 M, FW 3.07.03.27599, with Modbus Manager 1.3.12. No controls: external battery management needs cyclic writes. See [KOSTAL PLENTICORE G3](docs/README_kostal_plenticore_g3.md).
- **KOSTAL Smart Energy Meter (read-only)**: New template `kostal_smart_energy_meter.yaml` for the KSEM G1/G2 Modbus TCP interface (port 502, unit 1): device info, total and per-phase values, import/export energy and the KOSTAL energy flow block, 70 sensors (31 enabled by default). Big-endian, fixed scaling from the internal registers; the uint64 energy counters are read as their lower 32 bits. Validated on a KSEM G2, FW 2.7.2, with Modbus Manager 1.3.12. See [KOSTAL Smart Energy Meter](docs/README_kostal_smart_energy_meter.md).

## [1.3.12] - 2026-11-05

### ✨ Added

- **Sungrow SHx — Import Power Limit (holding reg 32998, U16, 0.01 kW)**: Undocumented site import cap for **RS, RT, and T** (not MG*RL or SH*RL). Range 0.01–50.00 kW. Read/write and actual import limiting verified on **SH10RS**. Template v1.2.27.

### 🐛 Fixed

- **Sungrow SHx — SH15T battery capacity**: Register 5638 (`battery_capacity`) now includes **SH15T**. Without it, `battery_charge`, `battery_charge_nom`, and `battery_charge_health_rated` stay unavailable. Live read on an SH15T was 20.27 kWh. Template v1.2.28.
- **Sungrow SHx — running-state bits**: `pv_generating`, `battery_charging`, `battery_discharging`, `exporting_power`, `importing_power`, `positive_load_power`, and `negative_load_power` read the bitmask from `running_state` `raw_value`. The flags state is text, so `is_number` on the state never matched and the power workaround always ran. The workaround remains when `raw_value` is not a number. Template v1.2.29.

## [1.3.11] - 2026-11-05

### 🐛 Fixed

- **Template stem lookup on the event loop**: `async_setup` scans template names once in the executor. `resolve_template_key` then reads that cache only. Loading a template registers its file stem again. Generic YAML download path checks also run in the executor (HACS default review).

## [1.3.10] - 2026-10-29

### 🐛 Fixed

- **SBR pack vs inverter options**: Adding a pack sets the inverter `battery_config`. While the pack exists, inverter options do not show or overwrite it. Removing the pack clears the inverter flag.

- **Sungrow SHx — battery power on device protocol V1.0.7 ([#131](https://github.com/TCzerny/ha-modbus-manager/pull/131))**: `protocol_version` follows the device sensor (4952–4953), not PDF V1.1.15. **1.0.7** uses 13021/13022; **1.0.11** (default) keeps 5214/5631. Same `unique_id`. Template v1.2.26.

## [1.3.9] - 2026-10-26

### ✨ Added

- **Sungrow SHx — meter phase U/I on the SH5.0–10RT family ([Discussion #133](https://github.com/TCzerny/ha-modbus-manager/discussions/133))**: Undocumented meter phase voltage/current (5740–5745) for **SH5.0RT–SH10RT** including **-20**, **V112**, and **V122**, still gated to DTSU666 / DTSU666-20 and **LAN|RS485**. Live reads: SH10RT, SH10RT-20 ([#120](https://github.com/TCzerny/ha-modbus-manager/issues/120)), SH10RT-V112. Not T / RS / MG / RL. `unique_id` unchanged. Template v1.2.25.

### 🐛 Fixed

- **[#134](https://github.com/TCzerny/ha-modbus-manager/issues/134) — base template directory**: Startup no longer creates `device_templates/base_templates`. That folder is not part of the package; parallel hub setup could hit `File exists` on `makedirs`. A missing directory means no base templates. Device YAML is unchanged.

## [1.3.8] - 2026-10-25

### 🐛 Fixed

- **Template load on the event loop**: `load_base_templates` and the other async template loaders no longer call `os.path.exists` / `os.makedirs` / `os.path.isdir` / `os.path.getmtime` on the Home Assistant loop. Directory checks, creation, listings, and mtime cache use the executor (HACS default review).

## [1.3.7] - 2026-10-23

### ✨ Added

- **Sungrow wallbox LAN TLS**: Home Assistant **2026.9** now offers Core `ModbusTlsParams`, so a hub can enable **TLS** against the charger Ethernet IP (port **516**, unit **248**, AC011E template). The option is shown only on 2026.9+. Not for iHomeManager (it already holds `:516`). `unique_id` unchanged.

### 📚 Documentation

- **[#127](https://github.com/TCzerny/ha-modbus-manager/issues/127) — Sungrow wallbox reachability**: Inverter built-in LAN is not a TCP-to-RTU bridge. SHx there is slave **1** plus proxy **`33540–33549`**. Full AC011E `21xxx` needs **WiNet-S** (forwarding ID from the dongle list, often **2** or **3**) or charger **LAN TLS 516 / 248**. Template note v1.1.5.

## [1.3.6] - 2026-10-23

### ✨ Added

- **[#109](https://github.com/TCzerny/ha-modbus-manager/issues/109) — config-flow option labels**: `dynamic_config` field names (including Pichler preheater / coil type) and dropdown texts follow the HA UI language. Stored option keys and `unique_id` are unchanged. Select/map **entity** states are still English.
- **Setup — category step copy**: Manual “choose a template” no longer talks about a failed probe or a previous address. Same step still follows detect-miss.

### 🐛 Fixed

- **SHx monthly/yearly “current” sensors**: Jinja used locale `%B` (`Oktober` vs unique_id `october`) and hardcoded `sensor.{PREFIX}_…` ids, so the calculated entities stayed unavailable on German HA. They now index the month/year source sensors via `[[mm:…]]`. `unique_id` unchanged.

### 🧹 Changed

- **SHx/SG default-disabled clutter**: New installs create monthly/yearly calendar buckets and debug/`*_raw` mirrors **disabled** (`enabled_by_default: false`). Daily/total energy, live power, SoC, EMS/wallbox **selects**, and the four SHx *current* calculated sensors stay enabled. Existing registry rows are unchanged. Sources that calculated sensors still need use `always_poll` so #107 does not drop the Modbus read. Recreating a hub with the same prefix restores previous `disabled_by` from HA `deleted_entities` — YAML default-disable does not override that.

## [1.3.5] - 2026-10-23

### ✨ Added

- **HACS / HA brand icon**: Square icon in `custom_components/modbus_manager/brand/` (`icon.png`, `icon@2x.png`) for HA 2026.3+ local brands and the HACS default-catalog brands check.
- **CI — hassfest and HACS Action**: `.github/workflows/validate.yml` on push/PR, weekly schedule, and manual run. No `ignore` flags (required before a `hacs/default` PR). Root translation `title`. Checkout action v7. Subentry flow has no deprecated `config_subentries.*.title`.
- **Release on tag**: `.github/workflows/release.yml` — a `v*` tag must match `manifest.json` and a `CHANGELOG.md` `## [x.y.z]` section, then GitHub publishes the release (HACS needs a release, not only a tag). The workflow does not bump versions.
- **SHx / SG entity names**: `translation_key` on Sungrow hybrid and string templates; English and German **names** only. Maps and `unique_id` unchanged.

### 🐛 Fixed

- **Hassfest / HACS validation**: `http` in `after_dependencies`; config-entry-only `CONFIG_SCHEMA`; `hacs.json` drops the obsolete `domains` key; `config_subentries` strings sit under the `device` subentry type; KEBA map/calculated states use slug keys so entity translations validate. `unique_id` unchanged.

### 🧹 Changed

- **HACS store text**: Drop unused `info.md` and both `brand.json` copies. Version lives in `manifest.json` only. `hacs.json` sets `render_readme` so the store shows `README.md`.

## [1.3.4] - 2026-10-22

### ✨ Added

- **KEBA KeContact P30 / P40 ([#128](https://github.com/TCzerny/ha-modbus-manager/pull/128))**: Read-only Modbus TCP templates (needs testing). Per-register read groups, P40 energy scale as a manual firmware profile, English/German entity translations. Thanks to [@7weazel7](https://github.com/7weazel7).
- **AEFA EVSE ([#130](https://github.com/TCzerny/ha-modbus-manager/pull/130))**: Modbus TCP template for AEFA hardware sold as EM2GO / Greenlight / evpartner / Kallik / AMPHAWK / ANS (needs testing). Field checks on Greenlight EVB07 and EVE03. Thanks to [@hostcc](https://github.com/hostcc).

### 🐛 Fixed

- **Device registry — `config_entries_subentries` ([#126](https://github.com/TCzerny/ha-modbus-manager/issues/126))**: HA 2026.8+ uses `DeviceEntry.config_entry_id` / `config_subentry_id` so the deprecated map is not read (warning gone, removed in 2027.10). Cores before that keep `config_entries_subentries`. `unique_id` unchanged.
- **Options — battery device save ([#129](https://github.com/TCzerny/ha-modbus-manager/issues/129))**: Configure on an existing battery device no longer fails with `_normalize_device_record` missing on the options flow. Same helper as setup; `unique_id` unchanged. Removing a hub device uses `config_entry_id` on HA 2026.8+ instead of deprecated `DeviceEntry.config_entries`.
- **Calculated entities — log label**: Translated calculated sensors/binary sensors no longer use missing `_attr_name` in logs. Empty `valid_models` rows are accepted instead of a false "model not found" warning.

## [1.3.3] - 2026-10-14

### ✨ Added

- **Setup — two-step template picker ([Discussion #118](https://github.com/TCzerny/ha-modbus-manager/discussions/118))**: Hub setup and Add device first ask for a device category (mapped from YAML `type`), then a short **Manufacturer — model** list. Combined Device stays on the first setup menu; Generic stays the first Add-device category. Template identity and `unique_id` are unchanged. A later manufacturer-only step can use the same catalog when more templates per vendor land.
- **Poll — skip HA-disabled entities ([Discussion #107](https://github.com/TCzerny/ha-modbus-manager/discussions/107))**: After setup, disabling an entity in Home Assistant drops it from the next Modbus read (optimizer splits the block). Registry row and `unique_id` stay; re-enable resumes the same history. No hub reload. Another enabled entity on the same address is still read.

## [1.3.2] - 2026-10-14

### ✨ Added

- **Hub poll groups Fast / Medium / Slow ([#124](https://github.com/TCzerny/ha-modbus-manager/issues/124))**: Templates use `scan_group` instead of a fixed `scan_interval`. Seconds are stored on the hub (`scan_group_fast` / `_medium` / `_slow`, defaults 10 / 30 / 600) in Config Flow and Options → Connection, and survive reload and updates. The coordinator and register optimizer run **per group** so Fast frames are never padded with Slow registers. The next poll is scheduled from the **start** of the cycle so Modbus I/O is not added on top of Fast/Medium/Slow. Legacy YAML `scan_interval` still maps (≤15 Fast, ≤60 Medium, else Slow). `unique_id` unchanged. SHx template v1.2.24.

### 🐛 Fixed

- **Entity icons ([#125](https://github.com/TCzerny/ha-modbus-manager/pull/125))**: Switches, buttons, text entities, binary sensors, and calculated binary sensors now use the template `icon`. An explicit icon overrides the `device_class` icon. `unique_id` unchanged.

## [1.3.1] - 2026-10-12

### ✨ Added

- **Hub — remove a device ([#110](https://github.com/TCzerny/ha-modbus-manager/issues/110))**: Options → **Remove device** drops one `devices[]` row after confirm. The last device cannot be removed (delete the hub). Pack hub keys follow **None**; a lone wallbox clears `wallbox_connected`. The registry device is deleted; remaining devices and Combined Device entries stay. `unique_id` formula unchanged.
- **Sungrow SHx — meter phase U/I on SH10RT-20 ([#120](https://github.com/TCzerny/ha-modbus-manager/issues/120))**: Undocumented meter phase voltage/current (5740–5745) also when `selected_model` is **SH10RT-20** (same DTSU666 / LAN|RS485 gate as SH10RT). Reporter confirmed live values. `unique_id` unchanged. Template v1.2.23.

### 🐛 Fixed

- **Battery options — changing template dropped the pack ([#119](https://github.com/TCzerny/ha-modbus-manager/issues/119))**: WiNet clamp treated the YAML template name as invalid and set `battery_config` to `none`, then deleted `devices[]` and the registry device. Pack template names are kept; hub `battery_template` / `battery_prefix` / `battery_slave_id` / `battery_enabled` sync from the pack row (including **Add device**). Registry purge only when the user picks **None**. `unique_id` unchanged.
- **Setup — WiNet connection type ([#115](https://github.com/TCzerny/ha-modbus-manager/issues/115))**: Detect confirm and the setup dynamic-config form always offer LAN / WiNet-S / RS485 (probe is the default). Previously a probed `connection_type` hid the field, so a LAN guess created WiNet-absent entities until Options. Existing entries are not rewritten.
- **Hub — TCP vs RTU over TCP ([#112](https://github.com/TCzerny/ha-modbus-manager/issues/112))**: Options → Connection and hub Reconfigure show the stored transport and allow switching Modbus TCP ↔ RTU over TCP. Host, port, and `devices[]` stay. Serial RTU is display-only on these screens. Not LAN/WiNet (`connection_type`). `unique_id` unchanged.

## [1.3.0] - 2026-10-03

### ✨ Added

- **Generic Device (PoC, [Discussion #100](https://github.com/TCzerny/ha-modbus-manager/discussions/100))**: UI register map on a hub (**Create a generic device** or **Add device**). Same coordinator as YAML. Holding/input; sensor / binary_sensor / number / switch / select / text / button. Options: add / edit / remove (`unique_id` locked on edit), **Device options**, YAML export with a signed 1-hour download. Select **options**, sensor **map** and **flags** are comma-separated lines; form `address` matches YAML. See [Generic Device](docs/README_generic_device.md).
- **Templates — `translation_key`**: Optional per entity. HA uses `entity.<platform>.<translation_key>.name` in `translations/en.json` / `de.json`. YAML `name` is the English label when no key is set. `unique_id` unchanged. Select/map state localization is later.
- **Templates — `enabled_by_default`**: Optional bool (alias `enable_default`). Default **true**. `false` creates the entity disabled. Only applies to **new** registry rows.
- **Generic Device UI language**: Radio and select labels on every Generic screen (add/edit/remove/save, entity type, register type, category, byte order, confirm) follow Home Assistant language (`de`/`en`). `vol.In` uses those dict values; JSON already translated field titles.

### 🐛 Fixed

- **`dynamic_config` — binary_sensors**: `condition` / `valid_models` / `connection_type` apply to `binary_sensors` the same way as sensors.

## [1.2.2] - 2026-10-02

### ✨ Added

- **String sensors — hex encoding ([#101](https://github.com/TCzerny/ha-modbus-manager/pull/101))**: `data_type: string` with `encoding: hex` publishes the register bytes as lowercase hex (`123456789012` for bytes `\x12\x34\x56\x78\x90\x12`). Hex is read-only; a control that uses it raises an error.

### 🐛 Fixed

- **Sungrow SHx — PV generation hours today ([#102](https://github.com/TCzerny/ha-modbus-manager/issues/102))**: Divide daily kWh by DC power in **kW** (`total_dc_power` / 1000). Night/zero branch returns **0.0** so the recorder does not flip `0` / `0.0`. The metric is still “energy at current power”, not true hours today — documented as under review. `unique_id` unchanged. Template v1.2.22.

## [1.2.1] - 2026-09-30

### ✨ Added

- **Name and area at setup end**: Registry devices for each hub `devices[]` row (and Combined Device) are created before platforms load, so the config-flow finish screen can name them and assign an area. Existing names, areas, and identifiers stay.
- **Sungrow SHx — Global MPP scan**: Select `global_mpp_scan_manual` writes holding **30229** (reg **30230**): **0xAA** Start / **0x55** Off. Pairs with the existing raw sensor. Template v1.2.21.

### 🔧 Changed

- **Sungrow SHx — scan intervals**: Only **10** (live), **30** (settings/diagnostics), **600** (totals/identity). Raw and control on the same holding match. SoC/temperature **60→10**. `wb_charging_quantity` **0→30**. Template v1.2.21.

### 🐛 Fixed

- **Device registry deprecations (HA 2026.8+)**: Iterate via `async_entries_for_config_entry` instead of `devices.values()`. `async_get_or_create` uses `name` / `manufacturer` / `model` and `via_device_id` (older cores keep `via_device`). User-renamed devices still use `name_by_user`.
- **Core unit writes (FC16) ([#99](https://github.com/TCzerny/ha-modbus-manager/pull/99))**: The `async_get_unit` adapter honours `write_registers` / `write_coils` for a single uint16/coil. Templates already support `write_function_code`; a scalar payload previously always used FC06, so devices that only accept FC16 (e.g. EM2GO / AEFA) timed out. Thanks to [@hostcc](https://github.com/hostcc).

## [1.2.0] - 2026-09-14

### ✨ Added

- **Identify on a known host**: Setup menu (detect / template / Combined Device). Detect reads the type-code entity, then after an inverter hit probes SBR (`200`/`2`) and AC011E (`3`/`2`/`4`/`5`). iHM extras stay on unit **247**. Confirm pre-fills; existing entries are not overwritten. Solvis has no type-code (manual picker).
- **Dual Modbus I/O**: Home Assistant **2026.9+** uses Core `async_get_unit` / `async_get_temporary_unit`. Older cores keep the `ModbusHub` fallback until **HA 2026.12**. `unique_id` / `entity_id` unchanged.
- **Hub presentation**: New hubs title from the inverter model. Battery/wallbox nest under the inverter (`via_device`). Options are a menu; no hub subentry rows. Existing titles and identifiers stay.

### 🔧 Changed

- **Dynamic config**: Setup and options share one `process_dynamic_config` path. Firmware profile stays on the inverter form.
- **Detect templates**: Dropped YAML `identify:` (SHx v1.2.19, iHomeManager v1.0.17, Solvis v1.0.5). SBR/AC011E declare `detect_slave_ids`.
- **Docs**: iHomeManager listed as **supported**.

### 🐛 Fixed

- **Number writes ([#98](https://github.com/TCzerny/ha-modbus-manager/issues/98))**: Failed or ignored `number.set_value` now raises. A mismatched or missed read-back marks the number unavailable instead of last-good.
- **Add device (+)**: Integrations button and multi-hub picker use **Add device**. Combined Device entries cannot start that flow.
- **SBR/SBH on WiNet-S ([#77](https://github.com/TCzerny/ha-modbus-manager/issues/77))**: Pack template offered on WINET; use the forwarded Modbus ID (often **2**). Cell diagnostics **10756+** stay hidden. Template v1.2.2.

## [1.1.6] - 2026-09-07

### ✨ Added

- **Solvis SC3 — energy, power, PWM, HKR3**: Analog Out O1–O6 (**33294–33299**), energy/power **33536–33553**, WP bivalence **838/839**, Vorlaufart **2819/3075/3331**, HKR3 controls. Dynamic config gates for HKR2/HKR3, solar, heat pump, PV2Heat, heat meter. Template v1.0.2.

### 🐛 Fixed

- **Device registry lookup ([#97](https://github.com/TCzerny/ha-modbus-manager/issues/97))**: Use `async_get_device_by_identifier` with the config entry id on Home Assistant 2026.8+, with a fallback to `async_get_device` on older cores (HACS minimum 2025.4.0). Avoids the deprecation that becomes a hard break in 2027.8.

### 🔧 Improved

- **Sungrow iHomeManager — feed-in ratio 8031 ([#94](https://github.com/TCzerny/ha-modbus-manager/issues/94))**: Ratio from **V1.0.1** as **S32**, **V1.0.2** **S16**. Undocumented kW **value** (8029–8030 U32) also from V1.0.1; `depends_on` enable **8028** when that entity exists (V1.0.2). Enable select stays V1.0.2. Template v1.0.15.
- **Solvis SC3 — heating-curve slope**: Live SC3 showed raw **3** on PDF addresses **2832/3088** while the controller showed **1.2 / 0.8**. Map **2826/3082/3338** with **scale 0.01** (0.20–2.50). Template v1.0.3.

## [1.1.5] - 2026-08-21

### ✨ Added

- **Sungrow SHx — SH\*RL / extra MG\*RL models**: Protocol V1.1.16 `valid_models` for SH3/3.6/4/5/6/8/10RL (single-phase) and MG7.5RL / MG12RL. Firmware, meter channel 2, and feed-in/active-power limit registers **13088–13090** gated off for those families. Template v1.2.15. SH50–125CX (MPPT 5–10) not mapped yet.
- **Sungrow SHx — `inverter_status_display`**: Rated power from `{MAX_AC_OUTPUT_POWER}` (`valid_models`) instead of hardcoded device-type string matching. Template v1.2.16.

### 🐛 Fixed

- **Sungrow iHomeManager — charging/discharging power U32**: Register **8026** (address **8025**) restored to **uint32** + `swap: word` per protocol V1.0.1/V1.0.2. uint16 reads looked correct when the high word was 0, but writes used FC06 and were ignored. Field-confirmed ([#85](https://github.com/TCzerny/ha-modbus-manager/issues/85#issuecomment-5368489492)). Template v1.0.14.

## [1.1.4] - 2026-08-21

### ✨ Added

- **Sungrow iHomeManager — Eco-only grid power draw**: `charger_grid_power_draw` (reg **8050**) is unavailable unless charging mode is Eco (EU **161**, AU **165**/**166**), matching the protocol. Template v1.0.13.

### 📚 Documentation

- **Grafana PV example**: `Dashboard-Examples/Grafana/pv_monitoring.json` with InfluxQL `prefix` variable and [Grafana/README.md](Dashboard-Examples/Grafana/README.md).
- **Sungrow SHx — RS485 gateway example ([#82](https://github.com/TCzerny/ha-modbus-manager/issues/82))**: WaveShare TCP adapter on inverter **A1/B1**, port 502, slave 1 / SBR 200; link to the field-tested setup photos.
- **Sungrow AC wallbox topologies**: [connection with/without iHomeManager](docs/README_sungrow_wallbox_connection.md) — with iHM, use the **iHM** template (`charger_enabled`). Charger `:516` TLS is **not planned** in MM while iHM holds that port (one Modbus client). iHM charger map vs protocol PDF and [#86](https://github.com/TCzerny/ha-modbus-manager/issues/86). `info.md` / [SHx README](docs/README_sungrow_shx_dynamic.md): leave `wallbox_connected` off when iHM is EMS (`33540` frozen).

## [1.1.3] - 2026-08-20

### ✨ Added

- **Sungrow — RS485 connection type ([#82](https://github.com/TCzerny/ha-modbus-manager/issues/82), [#87](https://github.com/TCzerny/ha-modbus-manager/pull/87))**: Setup offers **LAN / WINET / RS485**. `requires_connection_type` accepts a string or list so SBR is offered on LAN and RS485. SHx template v1.2.14 (extended stats on RS485; SOH scale 1 on RS485; MPPT4 hidden on RS485 for SH8.0RS/SH10RS; daily import/export omitted for SH10RS+WINET). SBR v1.2.1. SG dropdown v1.3.3. Existing hubs stay on **LAN** until reconfigured. Thanks to [@Jam3s97](https://github.com/Jam3s97).

### 🐛 Fixed

- **Sungrow iHomeManager — protocol map vs live controls ([#91](https://github.com/TCzerny/ha-modbus-manager/issues/91))**: Dynamic config `protocol_version` (V1.0.0 / V1.0.1 / V1.0.2) gates registers (feed-in from V1.0.2; channel 2 / app version / active power limit from V1.0.1) and switches feed-in ratio 8031 **S32→S16**. Feed-in value/ratio and active power limit ratio stay unavailable unless the matching enable control is On. Template v1.0.12.
- **Sungrow iHomeManager — Output Type always “Single” ([#90](https://github.com/TCzerny/ha-modbus-manager/issues/90))**: Removed `scale: 0.1` and unit `V` from `output_type_raw` so enum values 1/2 (`3P4L` / `3P3L`) are not truncated to `Single`. Template v1.0.11. Thanks to [@AurimasNav](https://github.com/AurimasNav).
- **Sungrow SHx — duplicate `mm_group` on device type code ([#88](https://github.com/TCzerny/ha-modbus-manager/pull/88))**: Removed a duplicated `mm_group: "PV_device_info"` key on `Sungrow device type code` in `sungrow_shx_dynamic.yaml` (invalid YAML map). Thanks to [@Jam3s97](https://github.com/Jam3s97).

## [1.1.2] - 2026-08-17

### ✨ Added

- **Sungrow iHomeManager — EV charger active power ([#86](https://github.com/TCzerny/ha-modbus-manager/issues/86))**: Undocumented input registers 8593–8599 expose live charger power (total + per phase) when the wallbox is managed via iHM. New sensors `charger_active_power`, `charger_phase_*_active_power`, calculated `charger_total_phase_power`. Template v1.0.10.
- **Sungrow iHomeManager — `charger_phases` dynamic config**: Select 1- or 3-phase EV charger setup; phase B/C power sensors hidden when single-phase.

### 🐛 Fixed

- **Sungrow iHomeManager — feed-in limitation enable ([#85](https://github.com/TCzerny/ha-modbus-manager/issues/85))**: `feed_in_power_limitation` select options corrected to `0x55` / `0xAA` (Off/On) instead of `0` / `1`; matches device firmware and fixes `unknown` state plus blocked ratio/value writes. Template v1.0.9.
- **Flags sensors — uint32 decode**: BMS alarm/fault flag registers decoded from uint32 register lists; sensors show readable active flag labels (or “No active flags” when clear) instead of `unknown`, with `numeric_value` kept for automations.

### 📚 Documentation

- **README / HACS info**: Device support status aligned (SBR/SBH field-tested, AC011E supported, iHomeManager beta clarified).
- **Dashboard examples**: Replaced invalid MDI icons (`battery-backup`, `battery-discharging`) with `mdi:battery-lock` and `mdi:battery-arrow-down` in Sungrow PV analysis YAML examples.

## [1.1.1] - 2026-08-07

### 🐛 Fixed

- **Modbus TCP — duplicate connection on hub startup**: Wait on `ModbusHub.event_connected` from `async_setup()` instead of calling `async_pb_connect()` again, which opened a second socket per hub.
- **Modbus TCP — leak on template reload**: Reuse the existing global hub for `host:port` during `reload_templates` instead of creating a new `ModbusHub` while the first TCP session stays open.
- **Modbus TCP — coordinator reconnect after offline**: Use `client.connected` for live socket checks and `async_restart()` when the hub is stale, instead of waiting on a latched `event_connected` flag.

### 🔧 Changed

- **Hub unload**: Removed unused hub reference-count logic; one config entry owns one TCP hub (close on unload unless a template reload keeps the connection alive).

## [1.1.0] - 2026-08-05

### 🐛 Fixed

- **Device registry — one subentry per device ([#76](https://github.com/TCzerny/ha-modbus-manager/issues/76))**: Device registry identifiers now use stable **`device_entry_id`** keys (`{prefix}_{slave_id}_{template_key}`) instead of Modbus **`slave_id` only**, so inverter + battery subentries no longer collide on the same registry device when they share a connection slave ID. Aligns with Home Assistant core requirement that each device registry entry is linked to at most one config subentry ([#175785](https://github.com/home-assistant/core/pull/175785)).
- **Device registry — migration & relink on upgrade**: Config entry migration **v6/v7** adds `template_key` and `device_entry_id`, remaps subentry `unique_id`s, and updates existing registry identifiers from legacy `_slave_{id}` (or display-name) keys. Setup relinks devices via `config_entries_subentries` on current Home Assistant APIs.

## [1.0.22] - 2026-08-04

### 🐛 Fixed

- **iHomeManager — battery entities missing ([#79](https://github.com/TCzerny/ha-modbus-manager/issues/79))**: Use unified `battery_config` setup (`none` / `battery`) instead of `battery_enabled`; show `battery_config` in the dynamic config step for non-inverter templates; legacy `battery_enabled: true` migrates to `battery_config: battery`. `charging_discharging_power` register corrected to `uint16`.
- **Combined device — iHM daily grid energy ([#78](https://github.com/TCzerny/ha-modbus-manager/issues/78))**: `combined_ihm_grid_import_daily` and `combined_ihm_grid_export_daily` use `state_class: total_increasing` (midnight reset) instead of `total`.
- **Sungrow — battery firmware version on device page ([#80](https://github.com/TCzerny/ha-modbus-manager/issues/80))**: Live `battery_firmware_info` register updates the battery device (not only inverter); string registers decoded as null-terminated; removed doubled `Firmware:` prefix in `sw_version`.
- **Combined device — PV hybrid inverter sources ([#83](https://github.com/TCzerny/ha-modbus-manager/issues/83))**: `pv_inverter` / `pv_hybrid_inverter` template types resolve to the `inverter` pairing role so SHx/SG hubs (with battery) appear as eligible combined-device sources.
- **SBR/SBH battery — serial & BCU firmware ([#77](https://github.com/TCzerny/ha-modbus-manager/issues/77))**: Added `battery_1_serial_number` (10710) and `battery_1_bcu_firmware` (10720) string sensors; documentation updated for WiNet-S forwarded Modbus unit ID vs internal address 200.
- **SBR/SBH battery — diagnostic register filtering ([#77](https://github.com/TCzerny/ha-modbus-manager/issues/77))**: Cell/module diagnostics (10756+) and related calculated sensors are template-filtered when **`connection_type` is WiNet-S**; direct LAN keeps the full SBR diagnostic set.

## [1.0.21] - 2026-07-10

### 🐛 Fixed

- **Modbus total sensors — spurious zero reads ([#75](https://github.com/TCzerny/ha-modbus-manager/issues/75))**: Register-based sensors with `state_class: total` report `unavailable` when a new read is `0` but the previous value was `> 0`, preventing Energy Dashboard statistics corruption from failed Modbus reads. Lifetime counters remain `state_class: total` per Home Assistant semantics.
- **Compleo eBox — Voltage Imbalance calculated sensor**: Stricter availability (plausible phase voltages, exclude `unknown`) and suppress outliers above 50% so bad Modbus reads no longer produce 100%+ spikes in history (template v3.4).

## [1.0.20] - 2026-07-06

### 🐛 Fixed

- **FC43 serial probe — hub cleanup ([#56](https://github.com/TCzerny/ha-modbus-manager/discussions/56))**: Failed FC43 probe connections now call `async_close()` immediately, so Home Assistant no longer keeps retrying `fc43_probe_…` every 60 seconds until restart.
- **Sungrow SHx — SH*RS register 13016 ([#73](https://github.com/TCzerny/ha-modbus-manager/pull/73))**: **`forced_startup_under_low_soc_standby`** select excluded for **SH*RS** models — register returns invalid/NaN values on tested RS inverters (e.g. SH6.0RS, SH10RS), which caused `unknown` select state.

### ✨ Added

- **`read_device_identification` — `message_wait_milliseconds`**: Optional inter-frame delay (10–1000 ms, default 100) for serial RTU / slow devices.

### 📖 Documentation

- **[docs/SERVICES.md](docs/SERVICES.md)** — FC43 `message_wait_milliseconds`, serial port conflict notes, and 60-second retry troubleshooting.
- Thanks to [@Jam3s97](https://github.com/Jam3s97) for **SH*RS register 13016** exclusion ([#73](https://github.com/TCzerny/ha-modbus-manager/pull/73)).

## [1.0.19] - 2026-07-03

### ✨ Added

- **`modbus_manager.read_device_identification` — RTU support ([#56](https://github.com/TCzerny/ha-modbus-manager/discussions/56))**: Standalone FC43 probe now supports **`connection_type: serial`** (RS485 RTU via `/dev/ttyUSB0` etc.) and **`rtuovertcp`**, in addition to TCP. Serial fields: `serial_port`, `baudrate`, `parity`, `data_bits`, `stop_bits`.

### 📖 Documentation

- **[docs/SERVICES.md](docs/SERVICES.md)** — FC43 service: serial RTU and RTU-over-TCP examples, updated parameter reference and troubleshooting.

## [1.0.18] - 2026-06-28

### ✨ Added

- **`modbus_manager.read_device_identification` service**: Standalone diagnostic — connect to any Modbus **TCP** host/port, read **FC43** (0x2B) vendor/product/version strings, return text in log + optional persistent notification. No config entry required ([#56](https://github.com/TCzerny/ha-modbus-manager/discussions/56)).
- **Sungrow SHx — MPPT3/MPPT4 sensors ([#71](https://github.com/TCzerny/ha-modbus-manager/pull/71))**: **`mppt3_voltage`** / **`mppt3_current`** (3+ MPPT models); **`mppt4_voltage`** / **`mppt4_current`** for **SH8.0RS** and **SH10RS** (4 MPPT per protocol V1.1.11).
- **Dashboard examples — MPPT3/MPPT4 in 30-day PV graphs ([#71](https://github.com/TCzerny/ha-modbus-manager/pull/71))**: **`Dashboard-Examples/sungrow_pv_analysis_mushroom.yaml`** and **`sungrow_pv_analysis_standard.yaml`** include the new MPPT channels.

### 🐛 Fixed

- **Sungrow SHx — SH10RS power limits ([#69](https://github.com/TCzerny/ha-modbus-manager/pull/69))**: Model metadata **`max_charge_power`**, **`max_discharge_power`**, and **`max_ac_output_power`** set to **10600 W** (was **10000 W**), matching register readout and writable range on tested hardware.

### 📖 Documentation

- **[docs/SERVICES.md](docs/SERVICES.md)** — FC43 diagnostic service usage and examples (incl. beginner UI walkthrough).
- **mkaiser migration ([#70](https://github.com/TCzerny/ha-modbus-manager/issues/70)):** Documented battery max charge/discharge `entity_id` rename (`…charging…` / `…discharging…`) and **W → kW** in [ENTITY_ID_STRATEGY.md](docs/ENTITY_ID_STRATEGY.md) and [README_sungrow_shx_dynamic.md](docs/README_sungrow_shx_dynamic.md).
- Thanks to [@Jam3s97](https://github.com/Jam3s97) for **SH10RS** limit correction ([#69](https://github.com/TCzerny/ha-modbus-manager/pull/69)) and **MPPT3/MPPT4** sensors ([#71](https://github.com/TCzerny/ha-modbus-manager/pull/71)).

## [1.0.17] - 2026-06-19

### 🔧 Changed

- **Modbus writes — post-write settle ([#67](https://github.com/TCzerny/ha-modbus-manager/issues/67))**: Control writes use a shared hub IO lock, a post-write settle delay (0.5 s LAN / 1.0 s WiNet-S), an immediate read-back of the written register, then entity listener updates — reduces brief `unavailable` oscillation and long UI lag after holding-register writes on WiNet-S.
- **Modbus writes — configurable settle delay ([#67](https://github.com/TCzerny/ha-modbus-manager/issues/67))**: Hub option **`post_write_settle_milliseconds`** (default **500**, **0** = off, max **5000**) in initial setup, hub reconfigure, and options. Existing entries without the setting keep automatic LAN/WiNet-S delays; use **1000+** on WiNet-S if writes still race with polling.

### ✨ Added

- **Sungrow SHx — WiNet-S battery support ([#67](https://github.com/TCzerny/ha-modbus-manager/issues/67))**: Initial setup with **WiNet-S** now offers **`standard_battery`** (inverter slave 1 registers and controls) when a battery is present; **SBR / slave 200** remains **LAN-only**.

### 🐛 Fixed

- **Sungrow SHx — `connection_type` persistence ([#67](https://github.com/TCzerny/ha-modbus-manager/issues/67))**: **`connection_type`** is stored on the device record and included in dynamic filtering; **Reconfigure Device** falls back to hub-level values so **WiNet-S** is no longer shown as **LAN** after setup.
- **Sungrow SHx — WiNet-S battery config**: **Reconfigure** and options flow restrict **`battery_config`** to **`none`** / **`standard_battery`** on WiNet-S ( **`sbr_battery`** clamped).

### 📖 Documentation

- **[docs/README_sungrow_shx_dynamic.md](docs/README_sungrow_shx_dynamic.md)** — WiNet-S setup, hub communication tuning, control timing, and connection filtering notes.

## [1.0.16] - 2026-06-18

### ✨ Added

- **Sungrow SG — Energy Dashboard grid power**: **`grid_power_signed`** calculated sensor (inverted `export_power_raw` sign for HA Energy Dashboard convention).
- **Sungrow iHomeManager — feed-in limit (kW)**: **`feed_in_power_limit_value`** control at register **8028** (reg 8029), max from `total_nominal_active_power`.
- **Sungrow iHomeManager — PROD.CT Ch2 voltages**: Phase A/B/C voltage sensors at **8564–8566** when `channel_2_enabled`.
- **Sungrow iHomeManager — EMS modes**: **AI Mode (0)** and **Time plan (2)** added to **EMS Mode Selection**.
- **Sungrow iHomeManager — regional EV charger modes**: Setup option **`charger_region`** (`EU` / `AU`); separate **Charger Charging Modes** selects for EU (160–163) and AU (164–167) on register 8047.

### 🐛 Fixed

- **Sungrow SG — meter raw registers ([#63](https://github.com/TCzerny/ha-modbus-manager/issues/63))**: **`export_power_raw`** and **`meter_power_raw`** corrected to **int16** at **5215** / **5217** (reg 5216 / 5218); previous int32 @ 5216/5218 was incorrect.
- **Sungrow SG — RS load & energy ([#63](https://github.com/TCzerny/ha-modbus-manager/issues/63))**: RS models use calculated **`load_power`** from **`meter_power_raw`** (reg 5091–5092 unavailable); **`meter_active_power_raw`**, **`total_imported_energy`**, and **`total_exported_energy`** enabled for RS; **`total_imported_energy`** scale set to **0.1** kWh.
- **Sungrow SG — calculated sensors**: Fixed **`meter_power_raw`** entity references (was **`power_meter_raw`**) in Solar-to-Grid Efficiency, Power Balance, and Meter Active Power fallback.
- **Sungrow iHomeManager — README / control naming**: Documentation aligned with template (`feed_in_power_limitation`, **`active_power_limitation`**, not legacy `charger_power_limitation_*` names).

### 📖 Documentation

- **[docs/README_sungrow_sg_dynamic.md](docs/README_sungrow_sg_dynamic.md)** — Updated raw register addresses, RS notes, **`grid_power_signed`**.
- **[docs/README_iHomeManager.md](docs/README_iHomeManager.md)** — Full register table sync (v1.0.7 template), calculated sensors, feed-in vs active power limit notes.

## [1.0.15] - 2026-06-18

### 🐛 Fixed

- **Sungrow SH*RS — active power limits**: **Active Power Limitation** and **Active Power Limit Ratio** use model-specific holding registers on RS inverters (**31203** / **31204**) instead of **13088** / **13089** (tested SH10RS, SH6.0RS). Controls are filtered via `selected_model` conditions ([#68](https://github.com/TCzerny/ha-modbus-manager/pull/68)).
- **Sungrow SH*RS — unsupported controls hidden**: **Export Power Limit Ratio**, **Battery Charging Start Power**, and **Battery Discharging Start Power** are excluded on SH*RS models where the registers are non-functional at the RT/T addresses ([#68](https://github.com/TCzerny/ha-modbus-manager/pull/68)).

### 📖 Documentation

- Thanks to [@Jam3s97](https://github.com/Jam3s97) for contributing **Sungrow SH*RS** register mapping fixes ([#68](https://github.com/TCzerny/ha-modbus-manager/pull/68)).

## [1.0.14] - 2026-06-18

### ✨ Added

- **Config flow — dedicated model selection step**: Initial integration setup for templates with `valid_models` (e.g. Sungrow SH Series) now uses a separate **Select device model** step before connection/options, so long model lists are no longer scrolled off-screen ([#67](https://github.com/TCzerny/ha-modbus-manager/issues/67)).

### 🐛 Fixed

- **Subentry reconfigure — connection type**: `connection_type` (LAN / WiNet-S) is persisted on per-device records during setup; migration **v5** backfills legacy hub-level values so **Reconfigure Device** shows the correct connection type ([#67](https://github.com/TCzerny/ha-modbus-manager/issues/67)).

### 🔧 Changed

- **Config flow `VERSION` 5**: Backfills missing per-device dynamic fields (`connection_type`, `meter_type`, etc.) from legacy top-level `entry.data` on upgrade.

## [1.0.13] - 2026-06-03

### ✨ Added

- **Hub options — change IP and port**: Update Modbus TCP **host** and **port** on an existing hub via **Configure** (options flow), without deleting and recreating the integration ([#64](https://github.com/TCzerny/ha-modbus-manager/discussions/64)).
- **Device registry migration** when the endpoint changes (`modbus_manager_{host}_{port}_slave_*` identifiers updated in place).
- **Dependent Combined Device reload**: Combined entries that reference the changed hub reload automatically after save (brief `unavailable` possible).

### 📖 Documentation

- **[docs/README_Combined_Device.md](docs/README_Combined_Device.md)** — How to change source hub IP/port and impact on combined entries.

## [1.0.12] - 2026-05-29

### 🐛 Fixed

- **Combined Device config flow**: Hub entries with an additional **battery** device (or other ancillary types) no longer fail `invalid_pair` for **Inverter + iHomeManager** or **two inverters** ([#50](https://github.com/TCzerny/ha-modbus-manager/issues/50)).

### 📖 Documentation

- **[docs/README_Combined_Device.md](docs/README_Combined_Device.md)** — Troubleshooting for `invalid_pair` when a battery device is on the inverter hub.

## [1.0.11] - 2026-05-28

### ✨ Added

- **Cross-hub Combined Device** (opt-in config entry): Aggregates two existing Modbus Manager hubs **without extra Modbus I/O** — **Inverter + Inverter** or **Inverter + iHomeManager** (see [docs/README_Combined_Device.md](docs/README_Combined_Device.md)).
- **`inverter_ihm` metrics**: Passthrough sensors from WR and iHM (GRID.CT grid power/energy), **`combined_daily_consumed_energy`** / **`combined_total_consumed_energy`** using the house-balance formula from [#50](https://github.com/TCzerny/ha-modbus-manager/issues/50) (PV/battery from inverter; grid from iHM totals / persistent daily meters).
- **Persistent iHM daily grid counters**: Internal daily import/export from `grid_import_energy` / `grid_export_energy` (`.storage/modbus_manager.combined_daily_meters`) — no HA `utility_meter` helper required.
- **`inverter_inverter` aggregates**: Summed/max/avg metrics across two inverter hubs (power, PV, import/export energy, temperature, frequency).
- **Config flow**: Template **Combined Device (cross-hub)**; diagnostic availability sensors; **`combination_type`** auto-corrected from source hub device roles.

### 🐛 Fixed

- **iHomeManager device role**: Dynamic-config setup no longer forces `type: inverter` for all templates; **`sungrow_ihomemanager`** is recognized as **`energy_manager`** (including existing entries via template name).
- **Combined `combination_type`**: SG + iHM pairs resolve to **`inverter_ihm`** at setup and runtime (fixes wrong **Inverter + Inverter** label and wrong sensor set).
- **iHM dynamic config UI**: Translations for `battery_enabled`, `channel_2_enabled`, `charger_enabled` in the dynamic configuration step.
- **`combined_pv_generating_any`**: Reads template binary `pv_generating` from the HA entity registry (not Modbus cache).

### 🔧 Changed

- **Combined entity registry**: `unique_id` uses prefixed style (`{combined_prefix}_{metric}`) via `generate_unique_id()`; **`entity_id`** is HA-generated (`ha_generated` behaviour). See [ENTITY_ID_STRATEGY.md](docs/ENTITY_ID_STRATEGY.md).

### 📖 Documentation

- **[docs/README_Combined_Device.md](docs/README_Combined_Device.md)** — Setup, metrics, daily meters, entity naming, troubleshooting.
- **[docs/README_iHomeManager.md](docs/README_iHomeManager.md)** — Link to Combined Device and consumed-energy context ([#50](https://github.com/TCzerny/ha-modbus-manager/issues/50)).
- **README.md** — Combined Device listed under features and documentation.

## [1.0.10] - 2026-05-27

### ✨ Added

- **`entity_id_strategy`** (per device): Replaces the old `entity_ids_without_prefix` boolean with one of `ha_generated`, `legacy_prefixed`, or `legacy_unprefixed`. **`ha_generated`** lets Home Assistant assign `entity_id` (better fit for 2025.6+ “recreate entity IDs” / device rename flows; see [#52](https://github.com/TCzerny/ha-modbus-manager/issues/52)). Legacy values map from existing config on load.
- **Template markers `[[mm:<domain>:{PREFIX}_<suffix>]]`**: Calculated and template **binary_sensor** resolve cross-entity references via the entity registry (`unique_id` → `entity_id`), so templates work when `entity_id` is not forced. Applied across built-in device templates; coordinator runs Step A (`{PREFIX}` etc.), entities run Step B (registry).
- **Config flow** `VERSION` **4**: Normalizes devices with `ensure_entity_id_strategy_on_device`.
- **Documentation:** [docs/ENTITY_ID_STRATEGY.md](docs/ENTITY_ID_STRATEGY.md) explains strategies, `[[mm:…]]`, **history preservation**, strategy changes on existing installs, and the [mkaiser migration](https://github.com/TCzerny/ha-modbus-manager/wiki/Migration-from-mkaiser) checklist.

### 🐛 Fixed

- **Flag sensors (255-character state limit)**: Sensors with template `flags` now always publish the numeric bitmask as state; human-readable flag labels are in the `formatted_value` attribute (truncated when needed). Fixes Home Assistant core errors for registers such as BMS alarm/protection/fault raw ([#58](https://github.com/TCzerny/ha-modbus-manager/issues/58)).
- **Registry `unique_id` compatibility (v0.1.9)** ([Discussion #54](https://github.com/TCzerny/ha-modbus-manager/discussions/54)): Restored **legacy** `unique_id` rules — non-empty device prefix uses **configured casing** (e.g. `SG_…` not `sg_…`); empty prefix uses `_suffix` (not `unknown_…`). Stops upgrade duplicates / `entity_id` `*_2` when `entity_id` is lowercased from the same logical id. `replace_template_placeholders` now supports **`for_registry_unique_id`** (raw prefix for registry and `[[mm:…]]`) while Jinja/entity text keeps **lowercased** `{PREFIX}` by default. **`entity_id_strategy`** and related features unchanged.

### 🔧 Changed

- **`generate_unique_id` / placeholders**: v0.1.9–compatible `unique_id` strings; see [docs/ENTITY_ID_STRATEGY.md](docs/ENTITY_ID_STRATEGY.md).
- **`device_utils`**: `resolve_mm_registry_markers` / `replace_template_placeholders` aligned with `EntityIdStrategy`; missing registry keys logged at DEBUG at most once until resolved.
- **Calculated / binary calculated:** `icon_template` and registry marker freeze when all `[[mm:…]]` resolve; reduced repeated registry I/O.
- **`DEFAULT_MAX_REGISTER_READ`**: Increased from 8 to 64 (Modbus max 125); register merge width uses consistent per-field width (e.g. uint32).
- **`add_entity_prefix` service**: Resolves devices via `entity_id_strategy` / `legacy_unprefixed` (same intent as `entity_ids_without_prefix: yes`).

### 📖 Documentation

- **`entity_id_strategy` / history:** Documented that recorder history follows **`entity_id`**. Upgrades and mkaiser-style migration aim for **minimal `entity_id` churn** when `unique_id` and names stay stable. Changing strategy on an **existing** install does **not** automatically rewrite registry `entity_id` values (match is via `unique_id`; restart alone does not help). Controlled unprefixed → prefixed migration: **`add_entity_prefix`** (HA migrates history on rename). See [ENTITY_ID_STRATEGY.md](docs/ENTITY_ID_STRATEGY.md).

## [1.0.9] - 2026-04-24

### 🐛 Fixed

- **Home Assistant 2027.2 compatibility**: Renamed the template attribute `group` to `mm_group` so it no longer conflicts with the reserved `Entity.group` base property. Calculated entities no longer override `group`; `get_entity_mm_group()` keeps a legacy fallback for older saved configs. Sensor group assignment lookup was corrected ([#53](https://github.com/TCzerny/ha-modbus-manager/issues/53)).

#### Device templates

- **`sungrow_sg_dynamic.yaml`**: **SG10RT** added to model conditions for meter phase power, PV load power, and related import/export/consumption energy sensors (via [PR #48](https://github.com/TCzerny/ha-modbus-manager/pull/48)). **Meter Phase B / C power** `unique_id` values corrected to `meter_phase_b_power` and `meter_phase_c_power` (were incorrectly `meter_phase_a_power`).

### 🔧 Changed

#### Dashboard examples

- Placeholders split into **`{PREFIX_INVERTER}`** and **`{PREFIX_BATTERY}`** (replacing a single `{PREFIX}`) so multi-device setups are easier to adapt; `Dashboard-Examples/README.md` updated (via [PR #49](https://github.com/TCzerny/ha-modbus-manager/pull/49)).

## [1.0.8] - 2026-04-02

### 🐛 Fixed

#### Dashboard examples

- **SBR battery dashboards** (`sungrow_sbr_battery_analysis*.yaml`): Entity IDs for module deviation and cell voltage range now use `sensor.{PREFIX}_battery_1_module_N_*` to match template `unique_id` naming ([#47](https://github.com/TCzerny/ha-modbus-manager/issues/47)).

#### Device templates

- **`solvis_sc3.yaml`**: Heating control number entities use **`box`** mode instead of **`slider`** for clearer temperature and curve entry.

## [1.0.7] - 2026-04-01

### ✨ Added

- **`display_name` in YAML**: `template_loader` now copies non-empty `display_name` into the loaded template dict (was ignored before). Lets templates keep a stable **`name`** (config / `get_template_by_name` key) while showing a different label in the UI.

### 🔧 Changed

- **Config flow**: Initial hub **template** selection and **add-device** template step use `vol.In({ name → display_name })` so the dropdown shows `display_name` when set; the value stored remains **`name`**.
- **Battery template selection** (setup + options): Resolve labels with `(display_name or "").strip() or template_name` so empty strings fall back safely.

#### Device templates

- **`sungrow_sbr_battery.yaml`**: `name` / `model` restored to **`Sungrow SBR Battery`** / **`SBR Battery`** for compatibility with existing entries; **`display_name`**: `Sungrow SBR / SBH Battery` so users still see both product lines (template **1.1.7**).
- **All other built-in templates**: Added **`display_name`** (same as `name` where no separate label is needed); patch **version** bumps on edited files (SHx, SG, Victron, Fronius, SMA, SolaX, Growatt, Compleo, iHomeManager, Heidelberg, AC011E wallbox, Solvis SC3, BYD).

## [1.0.6] - 2026-03-30

### 🐛 Fixed

#### Sungrow SBR/SBH battery template (`sungrow_sbr_battery.yaml`, template **1.1.3**)
- **Invalid device name**: Replaced **`/`** in template **`name`** and **`model`** (e.g. `SBR/SBH`) with a safe separator (**`SBR_SBH`**) so Home Assistant entity/device naming no longer receives a forbidden character.

## [1.0.5] - 2026-03-30

### ✨ Added

- **Model config in templates**: Calculated and binary sensor `state` / `availability` strings can use placeholders `{KEY_UPPER}` from the selected `valid_models` entry (e.g. `{MAX_AC_OUTPUT_POWER}`). Values are substituted when entities are built; `{MAX_AC_OUTPUT_POWER}`, `{MAX_CHARGE_POWER}`, and `{MAX_DISCHARGE_POWER}` fall back to `0` if absent (`device_utils.replace_template_placeholders`, `coordinator`).

### 🔧 Changed

#### Sungrow SHx (`sungrow_shx_dynamic.yaml`, template **1.2.11**)
- **PV capacity factor**: Denominator prefers **BDC rated power** (register 5628) when above 100 W; otherwise **`max_ac_output_power`** from the configured model. Removes the previous device-type string ladder.
- **DC to AC efficiency**: Minimum DC power gate and **0–100 %** clamp to avoid unrealistic spikes (e.g. from async samples or reconstruction edge cases).
- **Binary sensors using `running_state`**: Use numeric bitmask without requiring `running_state > 0`; drop EMS forced-charge fallback for battery charge/discharge (fallback uses battery power sign only); align export/import/load power binaries; simplify related availability.

#### Sungrow SBR/SBH battery (`sungrow_sbr_battery.yaml`, template **1.1.2**)
- **Max/min voltage cell info**: Position register decoded as **module** (high byte) and **cell** (low byte).
- Naming and translations updated to **SBR/SBH** where applicable (`de.json`, `en.json`).

### 📚 Documentation

- Repository vs [GitHub Wiki](https://github.com/TCzerny/ha-modbus-manager/wiki) documentation split; CONTRIBUTING and SERVICES notes updated.
- Removed in-repo mkaiser migration Markdown; canonical migration content is on the Wiki (**Migration from mkaiser**, **Migration mkaiser unique_id comparison**).

## [1.0.4] - 2026-03-27

### ✨ Added

#### Victron EV Charging Station template
- New device template **`victron_ev_charging_station.yaml`** for **Victron EV Charging Station** (LCD) and **EV Charging Station NS** (no screen), Modbus TCP, based on Victron register list **v3.8** (firmware **v2.05** tested, single-phase).
- Sensors: device info, status, energy, **Power Phase 1/2/3** only when **Number of phases** is set to **3** (single-phase UI hides those three), total **Power**, controls (current setpoint, enable, mode, display options when applicable), calculated firmware string, binary sensors for connection/error.

### 🙏 Thanks

- **[Sean Lano](https://github.com/seanlano)** ([@seanlano](https://github.com/seanlano)) for contributing this template in [PR #45](https://github.com/TCzerny/ha-modbus-manager/pull/45).

### 📚 Documentation

- Added `docs/README_victron_ev_charging_station.md`.
- README: Victron EV chargers listed under supported devices; future Victron line updated.

### 🔧 Changed

- **`victron_ev_charging_station.yaml`** (post-merge after [PR #45](https://github.com/TCzerny/ha-modbus-manager/pull/45)):
  - Comment clarifying Victron TCP **FC3 / `input_type: holding`** vs read-only cells in the spreadsheet.
  - **`dynamic_config.display`**: `default` set to string **`"No"`** (was incorrectly a list).
  - **`unique_id`** spelling fix for light ring brightness entity: `light_ring_brightness`.

## [1.0.3] - 2026-03-25

### 🐛 Fixed

#### Dynamic configuration form (all templates with `dynamic_config`)
- **Template cache mutation**: `_process_dynamic_config` no longer mutates the shared cached `dynamic_config` from the template loader. Previously, option metadata (e.g. meter type, wallbox) was overwritten with user values, so later config flows could show only firmware and connection type. Forms now consistently list all dynamic fields after setup or reconfigure.

## [1.0.2] - 2026-03-18

### ✨ Added

#### mkaiser migration support
- **entity_ids_without_prefix**: Optional device config to create entities without prefix for history retention when migrating from mkaiser or similar integrations.
- **add_entity_prefix service**: Service to add prefix to entity_ids after migration; Home Assistant migrates history when entities are renamed.
- **Migration guides**: `docs/MIGRATION_mkaiser_to_modbus_manager.md` and `docs/MIGRATION_mkaiser_unique_id_comparison.md` for step-by-step migration from mkaiser Sungrow Modbus.

#### Entity categorization
- Added `entity_category` for all entity types (config, diagnostic) for better organization in Home Assistant.

### 🔧 Changed

#### Sungrow SBR Battery template
- **Entity ID consistency**: Added `battery_1_` prefix to calculated sensor unique_ids (module deviation, cell voltage range) for consistency with register sensors.
- Dashboard examples updated to new entity IDs.

#### Sungrow SHx template
- **Meter phase sensors**: Restricted meter phase voltage/current to tested setups (SH10RT + LAN). Prevents errors on configurations where these registers are not available (e.g. WiNet-S, meter_type "None").

### ♻️ Refactored

- **asyncio**: Replaced deprecated `asyncio.get_event_loop()` with `asyncio.get_running_loop()` in coordinator and template_loader.

### 📚 Documentation

- Migration guides for mkaiser → Modbus Manager with entity_id handling and history retention options.
- Updated `docs/README_sungrow_shx_dynamic.md` with meter restriction notes.

## [1.0.1] - 2026-03-06

### 🐛 Fixed

#### Connection parameter persistence and application
- Fixed dynamic template connection flow key mismatch (`request_delay` vs `message_wait_milliseconds`) so "wait between requests" is saved correctly.
- Fixed coordinator hub setup to pass `message_wait_milliseconds` to Modbus hub configuration.

#### Subentry add/reconfigure stability (Issue #30)
- Fixed race condition when re-adding deleted device subentries (stale orphaned `devices[]` entries could trigger false `already_configured` or missing entities).
- Fixed subentry reconfigure completion path to use valid `reconfigure` flow semantics (prevents `ValueError: Source is reconfigure, expected user`).
- Hardened subentry translation lookup by adding type-scoped keys under `config_subentries.device` (step/abort), including `reconfigure_successful`.

#### Protocol version formatting
- Fixed Sungrow protocol version display for SH/SG/iHomeManager templates by decoding BCD bytes correctly (for example `0x01001100` -> `V1.0.11`).

### 🚀 Performance

- Reduced polling frequency of low-change SH template registers to improve batching efficiency and reduce unnecessary reads.
- Removed blocking wait for coordinator initial refresh during setup (refresh now continues in background, entities load sooner).

### 🔧 Changed

#### Subentry add UX
- Hub `+` device flow now uses explicit 2-step UX: template selection first, then template-based configuration.
- Second step now includes dynamic template fields (for example `selected_model` from `valid_models`) when adding devices such as SBR.

## [1.0.0] - 2026-03-04

### ✨ Added

#### UI-first Subentry device management
- Devices on the same hub can now be managed individually via Home Assistant Config Subentries.
- Per-device add / reconfigure / delete is available directly in UI without recreating the full hub.
- Dynamic device fields (for example `selected_model`, `connection_type`, `meter_type`, `battery_config`) are editable per device in subentry reconfigure flow.

### 🔧 Changed

#### Major architecture update
- Subentry-aware device model is now the primary management path for multi-device hubs.
- Coordinator consumption hardened to prefer per-device values with fallback compatibility for legacy top-level keys.
- `remove_device` service removed; device removal is now done via subentry delete in UI.
- Minimum supported Home Assistant version raised to `2025.4.0` for stable Config Subentry support.
- Project status promoted from beta to stable for `v1.0.0`.

### 🐛 Fixed

#### Persistence and cleanup correctness
- Deleting a device subentry now persists across restarts.
- Setup sync now prunes removed subentries from `devices[]` so deleted devices are not recreated.
- Stale entity cleanup uses strict normalized `unique_id` matching.
- Subentry and entry-level cleanup paths use consistent matching behavior.
- Dynamic processing in subentry cleanup now uses deep-copied template data to avoid mutating cached template metadata.

#### Dynamic config and translations
- Fixed missing translation labels for reconfigure fields in subentry/device flows.
- Fixed mixed/placeholder abort reason display (`invalid_config`) by adding missing translation keys.

#### Byte order and register write handling
- Fixed `byte_order` handling and unified register write encoding behavior for controls.
- Improved compatibility for float/string and swapped-word register writes.

### ♻️ Migration

- Existing configurations are automatically migrated to the subentry-ready `devices[]` model.
- Existing device records are backfilled with stable `device_entry_id`.
- Migration preserves device order and dynamic values for backward compatibility.

### 📚 Documentation
- Updated `docs/SERVICES.md` to document subentry-based device removal and mark `remove_device` as removed.
- Added release notes for Subentry architecture, migration, and cleanup hardening.

## [0.2.6] - 2026-02-24

### 🐛 Fixed

#### Number entity – float32/float64 register writes
- Number controls with `data_type: "float32"` or `"float64"` now write correct IEEE 754 format to Modbus registers (was sending integer, causing write failure on devices like Compleo eBox)
- Supports `swap: "word"` for devices with different byte order

### 📚 Documentation
- README: Added Sungrow AC011E Wallbox to supported devices
- info.md: Added AC011E Wallbox and Heidelberg Energy Control (needs testing)

## [0.2.5] - 2026-02-24

### ✨ Added

#### SBR Battery – WiNet-S compatibility filter
- SBR Battery template: `requires_connection_type: "LAN"` – SBR works only via LAN, not WiNet-S
- Config flow: Battery template selection filters out SBR when inverter connection_type is WINET
- `config_flow_note` on SBR: "Requires LAN connection. WiNet-S is not supported."

#### Sungrow SHx – Meter type "None"
- `meter_type` option "None" for inverters without smart meter connected
- Meter registers filtered out when meter_type is "None"
- Conditions updated: `meter_type in ['DTSU666', 'DTSU666-20']` for meter-related sensors/controls

#### Sungrow AC011E Wallbox Template
- New template for Sungrow EV wallboxes (AC007-00, AC011E-01, AC22E-01)
- Typically connected via RS485 to SHRT inverter; Modbus Manager uses inverter's slave_id
- Sensors: device type, power phases, charging status, phase voltages/currents, energy, charging times
- Controls: Output Current (model-dependent 6–16 A or 6–32 A), Phase Mode, Charger Enable, Mileage per kWh, Working Mode
- Buttons: Start/Stop Charging (remote control via register 21211)
- Calculated: charging start/end time (formatted), duration, charged range
- Dynamic config: valid_models for model-specific Output Current limits from datasheet
- Docs: `docs/README_sungrow_ac011e_wallbox.md`

#### remove_device Service
- New service `modbus_manager.remove_device` to remove a device from a hub without deleting the entire hub
- Use case: Remove test entries or non-responding devices (e.g. wallbox not connected)
- Parameters: entry_id (required), prefix, slave_id, or template (at least one for device identification)
- Cleans device registry and reloads integration
- Docs: entry_id lookup via Template `config_entry_id()` or diagnostics download

#### Heidelberg Energy Control Wallbox Template
- New template for Amperfied Heidelberg Energy Control EV charger (Modbus RTU)
- Supports Energy Control, Energy Control PLUS 11kW, Energy Control Climate
- Sensors: status (IEC 61851), current/voltage phases, charging power, energy counters, PCB temperature, lock state
- Controls: max current (0–16 A), failsafe current, remote lock, standby, watchdog timeout
- Dynamic config: connection_type (RTU over TCP), valid_models, firmware_version (1.0.7, 1.0.8)
- Step-by-step setup guide with Modbus Proxy configuration (docs/README_heidelberg_energy_control.md)

## [0.2.4] - 2026-02-19

### 🐛 Fixed

#### Template availability – unknown state handling
- **SG template**: Meter Active Power calculated sensor – use `int(0)` in Jinja templates when state may be `unknown` to avoid `ValueError: int got invalid input 'unknown'`
- **SHx template**: Meter Active Power, Meter Phase A/B/C Active Power, Meter Channel 2 Total/Phase A/B/C – same fix for 8 calculated sensors

### ✨ Added

#### Sungrow iHomeManager Template
- **Protocol Number** (8001–8002): `data_type: string`, UTF8 per documentation (e.g. "AW0")
- **Protocol Version**: Calculated sensor from raw U32 (8003–8004), formatted as Vx.y.z (e.g. V1.0.2)
- **Protocol Version Raw**: New diagnostic sensor for raw register value

## [0.2.3] - 2026-02-18

### ✨ Added

#### Number Entity – Dynamic Limit from Register
- **max_value_from_register** / **min_value_from_register** – Number controls can use another register's value as dynamic min/max limit
  - Format: `"{PREFIX}_unique_id"` (string) or `{register_unique_id: "...", fallback: 100}` (object)
  - Coordinator replaces `{PREFIX}` placeholder for cross-device references
  - Case-insensitive register matching; uses fallback when referenced register unavailable
  - Example: Charging Power max from `battery_charge_discharge_limit` with 3.7 kW fallback

#### Sungrow iHomeManager Template V1.0.2
- Aligned with Communication Protocol TI_20260121 V1.0.2
- **Feed-in limitation** (8028) as switch, **Feed-in ratio** (8031) S16
- **Application Software Version** sensor (8318–8332 UTF-8)
- Fix Import/Export Power logic (positive = import, negative = export)
- **Charging Power** uses `max_value_from_register` with 3.7 kW fallback (1-phase 16A)
- Protocol PDF: `docs/Communication Protocol of iHomeManager_V1.0.2.pdf`

#### Sungrow SHx Template – Self-Consumption & Autarky
- **Self-Consumption Rate (Today)** (`self_consumption_rate_today`) – Standard formula: (Direct + PV→Battery) / PV generation × 100
- **Autarky Rate (Today)** (`autarky_rate_today`) – Standard formula: (Direct + Battery discharge) / Total consumption × 100

### 🔧 Changed

#### Sungrow SHx Template – MPPT Performance Sensors
- **Removed** `mppt_utilization` – DC power always comes from MPPTs; ratio provided no useful information
- **Added** `mppt_balance` – 100% when strings are balanced; lower when one string underperforms
- **Added** `active_mppt_count` – Number of MPPT channels with power > 10 W (useful for 4-MPPT inverters)
- Dashboard examples updated accordingly

#### Sungrow SBR Battery Template – Calculated Sensor unique_ids
- **Added** `battery_1_` prefix to all calculated sensor unique_ids for consistency with register sensors
  - `battery_voltage_spread` → `battery_1_voltage_spread`
  - `max_module_deviation` → `battery_1_max_module_deviation`
  - `voltage_imbalance_percentage` → `battery_1_voltage_imbalance_percentage`
  - `module_X_deviation` → `battery_1_module_X_deviation`, etc.
  - Entity IDs: `sensor.{PREFIX}_battery_1_*` (e.g. `sensor.sbr_battery_1_voltage_spread`)
- SBR battery dashboard examples updated to new entity IDs
- **Note**: Existing entities keep old IDs until removed; new entities use new IDs after integration reload



## [0.2.2] - 2026-02-13

### ✨ Added

#### Sungrow SH Template - Master/Slave Mode Registers
- **Master Slave Mode** (Holding 33499): Sensor - 0xAA=Enabled, 0x55=Disabled
- **Master Slave Role** (Holding 33500): Sensor - 0xA0=Master, 0xA1-0xA4=Slave 1-4
- **Slave Count** (Holding 33501): Sensor
- Undocumented registers for multi-inverter cascade; values may vary by model/firmware on single-inverter setups

### 🔧 Improved

#### Register Read Error Debug Logging
- **Entity identification**: Failed register reads now log affected entity unique_ids/names (e.g. `[running_state, meter_active_power_raw]`)
- **Register context**: All error/warning logs now include `slave_id`, register type (input/holding), and address range
- **Error classification**: Distinguishes timeout (no response), connection error, and Modbus errors for faster troubleshooting
- **Clarified messages**:
  - "no/invalid response" when read returns empty/None (device may not support register, firmware mismatch)
  - Exception path: shows classified error type (timeout, connection, Modbus) instead of raw exception only
- **DEBUG logs**: Additional debug entries with possible causes and full exception details when errors occur
- Helps identify which registers cause issues on specific models/firmware during production use

## [0.2.1] - 2026-02-13

### 🐛 Fixed

#### Unexpected Register Values Handling
- **HA-Compliant Unknown State**: Select and Switch entities now correctly show 'unknown' state when register returns unexpected values (e.g., 0 instead of expected 170/85)
  - Select entities: Return `None` when value not found in options/map/flags (instead of original value)
  - Switch entities: Changed warning to debug level for unexpected values (None is valid HA unknown state)
  - Both entities now properly handle `None` without converting to string 'None'
  - Fixes issue where registers returning 0 (uninitialized) caused warnings/log errors

#### Register Read Error Handling
- **Error Tracking**: Added error tracking for register read failures to reduce log spam
  - Register errors now logged only once per hour (instead of every update cycle)
  - Optional registers can be marked with `optional: true` flag
  - Errors for optional registers logged at debug level
  - Improves handling of registers that don't exist on all devices

### ✨ Added

#### Register Dependency Support
- **Conditional Entity Availability**: Added `depends_on_register` field for number entities
  - Entities can now depend on values from other registers for availability
  - Power Factor Setting (5018) only available when Reactive power adjustment mode (5035) is set to 0xA1
  - Supports hex values (0xA1) and handles mapped select values correctly
  - Entity marked as unavailable when dependency condition not met
  - Runtime dependency checking based on actual register values

### 🔧 Changed

#### Sungrow SG Template
- **Power Factor Register**: Updated Register 5035 to "Power factor" (S16, 0.001 scale)
  - >0 means leading, <0 means lagging
  - Replaces previous "Reactive power adjustment mode" at this address

#### Sungrow SG Template – Protocol Alignment (V1.1.53)
- **Version/Protocol Registers**: Added Protocol num (4949), Protocol version raw (4951), Certification version of ARM/DSP Software (4953, 4968)
  - Aligned naming and structure with SH template: `protocol_version_raw`, `certification_version_arm_software`, `certification_version_dsp_software`
  - `entity_category: diagnostic`, `icon: mdi:certificate` for ARM/DSP
  - Calculated sensor: **Protocol Version** (formatted, e.g. V1.1.53)
- **Running State (reg 5081–5082)**: Switched from `map` to `flags` per Appendix 2
  - Uses bit positions 1–18 (Stop, Standby, Fault, Run, etc.)
  - `data_type: uint32`, `swap: word`
  - Condition: `selected_model != SG5.5RS-JP`
- **Data Types (per PDF)**: Load power (S32), Daily imported energy (U32), Daily direct energy consumption (U32)
  - Corrected to 2 registers each with `swap: word`
- **Fault Alarm Code 1** (5044): Added as commented sensor (valid when work state = Fault/Alarm)
  - See Appendix 3 for fault code definitions

### 📚 Documentation

#### README Register Tables
- **README_sungrow_sg_dynamic.md**: Added Protocol num, Protocol version, ARM/DSP certification, Fault alarm code; marked commented registers; added Protocol Version to calculated sensors; link to SG_template_missing_registers.md
- **README_sungrow_shx_dynamic.md**: Added commented-out registers (Grid frequency 0.1 Hz, fault/alarm raw, DRM State, BMS, External EMS heartbeat, System clock, DO Configuration, Load timing, Charge Cutoff Voltage, Forced Charging, Load Rated Power); link to SH_template_missing_registers.md

## [0.2.0] - 2026-02-05

### ✨ Added

#### Nested Condition Support
- **Recursive Condition Evaluation**: Added support for nested AND/OR conditions with parentheses
  - Supports complex conditions like `(meter_type == 'DTSU666' or meter_type == 'DTSU666-20') and phases > 1`
  - Proper operator precedence: OR has lower precedence than AND
  - Recursive evaluation handles parentheses correctly
  - Works in template_loader, coordinator, and config_flow

#### Comparison Operator Enhancement
- **Greater Than Operator**: Added support for `>` operator in conditions
  - Previously only `>=` was supported
  - Now supports: `phases > 1`, `mppt_count > 2`, etc.
  - Works alongside existing `>=`, `==`, `!=` operators

### 🔧 Changed

#### Sungrow SHx Template - Phase Filtering
- **Phase A/B/C Meter Sensors**: Phase-specific meter sensors now only shown for 3-phase systems
  - `meter_phase_a_active_power_raw` - Only shown when `phases > 1`
  - `meter_phase_b_active_power_raw` - Only shown when `phases > 1`
  - `meter_phase_c_active_power_raw` - Only shown when `phases > 1`
  - `meter_phase_a_active_power` (calculated) - Only shown when `phases > 1`
  - `meter_phase_b_active_power` (calculated) - Only shown when `phases > 1`
  - `meter_phase_c_active_power` (calculated) - Only shown when `phases > 1`
  - Updated condition: `(meter_type == 'DTSU666' or meter_type == 'DTSU666-20') and phases > 1`
  - Prevents showing phase-specific sensors on single-phase inverters

### 🚀 Performance Improvements

#### Structured Entity Collection
- **Performance Optimization**: Refactored entity collection to use structured dictionary instead of flat list
  - Template processing: Reduced from **2x to 1x** per device (50% reduction)
  - Entity access: Changed from **O(n) filtering** to **O(1) direct access**
  - Memory: Single structured cache instead of duplicate lists
  - Code quality: Clearer structure with separated entity categories (sensors, controls, calculated, binary_sensors)

#### Centralized Caching
- **Unified Cache Structure**: Replaced separate `_cached_registers` and `_cached_calculated` with single `_cached_entities` dict
  - All entity types cached together: sensors, controls, calculated, binary_sensors
  - Cache initialized once at startup, reused until invalidated
  - Eliminates duplicate template processing during entity setup

#### Legacy Configuration Handling
- **Automatic Legacy Conversion**: Legacy configurations automatically converted to devices array format
  - New `_convert_legacy_to_devices_array()` function converts old configs on-the-fly
  - Legacy configs use same processing logic as new configs
  - No performance penalty for legacy users

### 🧹 Code Cleanup

- Removed several unused functions:
- Reduces code complexity and maintenance burden
- No functional impact - all functions were completely unused
- Reduced log spam by converting many info-level logs to debug level:
- **Important info logs preserved**:
  - Modbus connection status (connected/disconnected)
  - Template reload events
  - Configuration migrations
  - Setup completion
  - Error messages
- Significantly reduces log noise while maintaining visibility of important events


#### Centralized unique_id Generation (if not provided)
- **Code Deduplication**: `_process_entities_with_prefix()` now uses centralized `generate_unique_id()` function
  - Removed duplicate unique_id generation logic
  - Consistent unique_id format across all platforms
  - Single source of truth for unique_id generation

#### Calculated Sensors Simplification
- **Removed Redundant Processing**: Calculated sensors no longer process templates twice
  - Removed `_process_template_with_prefix()` from calculated.py
  - Templates already processed by coordinator (PREFIX already replaced)
  - Cleaner code, no duplicate processing

### 🔧 Changed

#### Prefix Replacement
- **Lowercase Prefix in Templates**: `{PREFIX}` placeholder now replaced with lowercase prefix
  - Consistent with entity_id format (eBox → ebox, SG → sg)
  - Matches Home Assistant entity naming conventions

#### Placeholder Replacement Enhancement
  - Fixes issue where placeholders like `{{max_current}}` in template were not replaced

---

## [0.1.9] - 2026-02-04

### ✨ Added

#### New device templates (BETA – need testing)
These templates were added for additional manufacturers. They have **not been tested on real hardware**. Feedback and issue reports are welcome so we can fix register maps and behaviour.

- **BYD Battery Box** – Battery template for BYD Battery-Box HVS/HVM/HVL/LVS series
  - Modbus RTU over TCP (port 8080), default IP 192.168.16.254
  - Sensors: SOC, SOH, voltage, current, temperature, charge/discharge cycles
  - Cell monitoring, error bitmask, calculated power
  - Docs: `docs/README_byd_battery_box.md`
- **Fronius GEN24 Series** – Dynamic template for Fronius GEN24 inverters
  - SunSpec support (Models 103, 160, 124), PV/grid/inverter sensors
  - Docs: `docs/README_fronius_dynamic.md`
- **Growatt MIN/MOD/MAX Series** – Dynamic template for Growatt MIN/MOD/MAX inverters
  - valid_models, PV/battery/grid sensors and controls
  - Docs: `docs/README_growatt_min_mod_max_dynamic.md`
- **SMA Sunny Tripower/Boy Series** – Dynamic template for SMA inverters
  - valid_models, production and DC/AC sensors
  - Docs: `docs/README_sma_dynamic.md`
- **SolaX Inverter Series** – Dynamic template for SolaX GEN2–GEN6
  - valid_models (X1/X3, AC/HYBRID/PV/MIC/MAX), PV/grid/inverter/battery
  - Docs: `docs/README_solax_dynamic.md`

### 🔧 Changed
- **Sungrow SBR Battery template**: Added **SBH series** (SBH100–SBH400) to `valid_models`
  - SBH is SH-T compatible only; uses same Modbus map via inverter (slave 200) as SBR
  - Models: SBH100 (2 mod), SBH150 (3), SBH200 (4), SBH250 (5), SBH300 (6), SBH350 (7), SBH400 (8)
  - ⚠️ **Needs testing**: SBH support is based on protocol documentation; not verified on real SBH hardware. Please report if registers or behaviour differ.
- **BYD template**: Use value_processor bit operations (bitmask, bit_range) for Module/BMS count; calculated entities use `state` with `{PREFIX}` placeholder

### 📚 Documentation
- **info.md / README.md**: New templates section and note that new templates need testing; request for feedback
- **README_sungrow_sbr_battery.md**: SBR vs SBH section, SBH model list, and note that SBH needs testing

---

## [0.1.8] - 2026-02-04

### ✨ Added
- **SG iHomeManager Support**: Added `meter_type` selection for SG templates
  - iHomeManager-specific meter registers, device info, and EMS controls
- **Battery Flow**: Dedicated battery selection flow with template/other options
- **Template Docs**: Added docs for iHomeManager, SBR Battery, and Solvis SC3

### 🧹 Changed
- **SG Template**: Excluded battery-only iHomeManager registers for PV-only inverters
- **Model Selection**: `selected_model` is now required when `valid_models` exist
- **Battery Config**: `battery_config` stores `none`, `other`, or template name
- **iHomeManager Template**: Register names standardized to title case
- **iHomeManager IDs**: Removed `ihm_` prefix from unique_ids (prefix handled by template)
- **README**: Available templates list moved to the wiki; new docs links added
- **Git Ignore**: `TASK.md` is now ignored by git

### 🐛 Fixed
- **Number Controls**: Coerce `min_value`/`max_value` to numeric values
- **Legacy Config**: Preserve and fallback `selected_model` for single-device entries

### 📚 Documentation
- **README_Template.md**: Documented battery flow semantics and model requirements
- **Wiki**: Creating Templates updated with battery flow and unique_id guidance

---

## [0.1.7] - 2026-01-29

### ✨ Added
- **Condition Filtering**: Added `in` / `not in` list support for `condition` statements
  - Enables model-specific inclusion like `selected_model in [SG33CX, SG40CX]`
  - Works across config flow, options flow, and coordinator filtering

### 🐛 Fixed
- **Offline Setup**: Prevent setup from hanging when Modbus host is unreachable
  - Coordinator setup now proceeds in offline mode if connect fails or times out
  - Coordinator reconnect attempts now honor the configured timeout
- **Calculated Sensors**: Avoid template errors when source entities are unavailable
  - Added availability guards and `float(0)` conversions for SG calculated status sensors
- **HA Standard Offline Handling**: Mark entities unavailable on connection loss
  - Coordinator now raises `UpdateFailed` when hub is offline

### 📚 Documentation
- **Template Docs**: Documented condition syntax and model list usage in `docs/README_Template.md`
- **README**: Added note about offline entity availability and retry behavior

---

## [0.1.6] - 2026-01-15

### ✨ Added

#### iHomeManager EMS Support
- ⚠️ **BETA**: iHomeManager support is in beta testing and requires end-user testing. Please report any issues you encounter.
- **Meter Type Selection**: Added `meter_type` dynamic configuration option for Sungrow SHx template
  - Options: `DTSU666` (standard), `DTSU666-20` (dual-channel), `iHomeManager` (EMS)
  - Default: `DTSU666`
  - Conditional register loading ensures only compatible registers are loaded based on selected meter type

- **iHomeManager Input Registers**: Added comprehensive iHomeManager-specific input registers
  - **Device Information**: Device type code, protocol number/version, total devices connected, devices in fault
  - **System Capacity**: Total nominal active power, total battery rated capacity
  - **Battery Limits**: Charge/discharge limits, min/max charge/discharge power
  - **Real-Time Power**: Total active power, load power, battery power
  - **Battery State**: Battery level (SoC)
  - **Energy Totals**: Grid import/export energy
  - **Grid Meter Channel 1**: Output type, phase voltages (A/B/C), frequency, phase active power (A/B/C)
  - **Grid Meter Channel 2**: Phase voltages (A/B/C), frequency, phase active power (A/B/C)
  - **Charger Status**: Charger status raw value

- **iHomeManager Holding Registers (Controls)**: Added iHomeManager-specific controls
  - **EMS Mode Selection**: Select control for energy management mode (Self-consumption, Time-of-use, Fixed charge/discharge, External EMS, VPP)
  - **Battery Forced Charge/Discharge**: Select control (Auto, Charge, Discharge, Standby) and power setting (0-100 kW)
  - **Export Power Limit**: Export power limit mode (Disabled, Absolute, Percentage) and limit value (0-100 kW)
  - **Export Power Limit Ratio**: Percentage-based export limit (0-1000%)

- **Conditional Loading Enhancement**: Enhanced template_loader.py to support `AND` and `!=` operators in condition statements
  - Enables more complex filtering logic (e.g., `meter_type != 'iHomeManager'`, `meter_type == 'DTSU666' or meter_type == 'DTSU666-20'`)

- **Standardized Naming**: Standardized `unique_id` and `name` fields for functionally equivalent registers across meter types
  - Same `unique_id` used for equivalent registers (e.g., `meter_active_power_raw` for both DTSU666 and iHomeManager)
  - Filtering based on `meter_type` condition ensures correct register is loaded

### 🔧 Changed

#### Sungrow SHx Dynamic Template v1.2.6
- **Template Version**: Updated from v1.2.5 to v1.2.6
- **Meter Type Configuration**: Added `meter_type` to dynamic configuration with three options
- **Register Addresses**: iHomeManager uses different addresses than DTSU666:
  - Total power: 8156 (scale: 10) vs 5600 (scale: 1)
  - Phase power: 8558-8562 (scale: 1) vs 5602-5606 (scale: 1)
  - All iHomeManager power values use scale 10 (0.1W units)
- **Entity ID Handling**: Added `default_entity_id` support to enforce deterministic entity IDs
  - Default: `default_entity_id` is set from `unique_id` (with prefix)
  - If provided in the template, the entity is created with the exact `entity_id`

### 🐛 Fixed

#### Bug Fixes & Code Cleanup
- **Solvis SC3 Template**: Fixed Warmwasser Nachheizung register address (changed from 2328 to 2322)
- **Solvis SC3 Template**: Changed default prefix from "solvis" to "SC3" for consistency
- **Meter Type Handling**: Fixed `meter_type` handling and improved dynamic config processing
- **Entity Implementation**: Code cleanup and improvements to follow Home Assistant Entity guidelines:
  - Set `has_entity_name = True` in all entity classes (mandatory for new integrations)
  - Fixed `unique_id` bug in binary_sensor.py (removed incorrect `generate_entity_id` wrapper)
  - Added `EntityCategory.CONFIG` for switches, numbers, selects, buttons, text (configuration entities)
  - Added `EntityCategory.DIAGNOSTIC` for binary_sensors and diagnostic sensors
  - Reduced `extra_state_attributes` to minimize database size (removed frequently changing attributes)
  - Added `async_added_to_hass()` lifecycle hooks to sensor, number, select entities
  - Fixed device membership for proper `friendly_name` generation

### 📚 Documentation

- **README.md**: Updated with iHomeManager support information
- **Wiki**: Updated Sungrow SHx Dynamic documentation with complete iHomeManager register tables
- **CHANGELOG.md**: Added comprehensive changelog entry for iHomeManager support

## [0.1.5] - 2026-01-08

### ✨ Added
- **Template Placeholders for Model-Specific Values**: Added support for placeholders in control `max_value` fields
  - Use `{{max_charge_power}}`, `{{max_discharge_power}}`, `{{max_ac_output_power}}` in templates
  - Supports calculations: `{{max_charge_power * 0.5}}` for 50% limits, `{{max(max_charge_power, max_discharge_power)}}` for maximum values
  - Supports built-in functions: `max()`, `min()`, `abs()`, `round()`, `int()`, `float()`
  - Automatically converts W to kW when control unit is "kW"
  - Placeholders are replaced at runtime based on `selected_model` from `dynamic_config.valid_models`
  - Example: `max_value: "{{max_charge_power}}"` → `10.6` for SH10RT (10600 W / 1000)
  - Applied to: Battery Max Charging/Discharging Power, Export Power Limit, Battery Start Power, Battery Forced Charge Discharge Power

### 🔧 Fixed
- **Generic Model Config Extraction**: Fixed `_extract_config_from_model` to automatically extract ALL fields from model configuration
  - Now properly includes `max_charge_power`, `max_discharge_power`, `max_ac_output_power` in `dynamic_config`
  - Future-proof: Any new fields added to template `valid_models` will be automatically extracted
  - Makes template extensions work without requiring coordinator code changes

- **Template Reload with Model-Specific Limits**: Fixed config/options flow to apply model-specific power limits during template reload
  - Added global helper function `_adjust_control_limits_for_model()` for consistent limit adjustment
  - Config flow and options flow now both adjust control max/min values based on `selected_model`
  - Template reload now correctly updates power limits without requiring device deletion/re-adding
  - Added automatic migration: Legacy config format is automatically converted to devices array format on template reload
  - Preserves `selected_model` during migration to ensure power limits work correctly after upgrade

## [0.1.4] - 2026-01-07

### ✨ Added

#### Home Assistant Energy Dashboard Compatible Sensors
- **New Calculated Sensors for HA Energy Dashboard**: Added signed power sensors following HA Energy Dashboard convention
  - `battery_charging_power_signed` - Positive when charging (for display purposes)
  - `battery_discharging_power_signed` - Positive when discharging (matches HA convention)
  - `grid_power_signed` - Negative when exporting (generation), positive when importing (consumption)
  - `grid_export_power_signed` - Only export power as negative values
  - `grid_import_power_signed` - Only import power as positive values
  - Convention: Positive = consumption/discharging/import, Negative = generation/charging/export

#### PV Analysis & Performance Metrics
- **New Calculated Sensors for PV Inverter Analysis**:
  - `self_consumption_rate` - Percentage of PV generation consumed directly (not exported to grid)
  - `autarky_rate` - Percentage of load supplied by PV/Battery (self-sufficiency)
  - `grid_dependency` - Percentage of load that depends on grid (inverse of autarky)
  - `dc_to_ac_efficiency` - Inverter efficiency (AC output / DC input)
  - `pv_capacity_factor` - Current PV power as percentage of inverter rated capacity
  - `pv_generation_hours_today` - Equivalent generation hours at current power level

#### Energy Flow Analysis Sensors
- **New Energy Flow Breakdown Sensors**:
  - `pv_to_load_direct` - PV power going directly to load (without battery)
  - `pv_to_battery` - PV power charging battery
  - `battery_to_load` - Battery power going to load (discharging)
  - `grid_to_load` - Grid power going to load (importing)
  - `net_consumption` - Net consumption after PV and battery supply

#### MPPT Performance Analysis
- **New MPPT Analysis Sensors**:
  - `mppt_power_deviation` - Maximum deviation from average MPPT power (imbalance indicator)
  - `mppt_utilization` - Percentage of DC power from MPPT trackers (should be close to 100%)
  - `mppt4_power` - Power calculation for MPPT4 tracker

#### Battery Temperature Module Info Sensors
- **New Human-Readable Temperature Sensors** (Sungrow SBR Battery):
  - `Battery 1 Max Temperature Module Info` - Shows "Module Position X (YY.Y °C)"
  - `Battery 1 Min Temperature Module Info` - Shows "Module Position X (YY.Y °C)"
  - Similar format to existing voltage cell info sensors

#### Dashboard Examples
- **New PV Analysis Dashboards**:
  - `sungrow_pv_analysis_standard.yaml` - Standard HA cards with new Sections layout
  - `sungrow_pv_analysis_mushroom.yaml` - Mushroom cards with new Sections layout
  - `sungrow_pv_analysis_simple.yaml` - Simplified version with built-in HA cards only
  - All dashboards include new calculated sensors for PV analysis
  - Use new Home Assistant Sections layout (replaces HStack/VStack)

#### Dual-Channel Meter Support
- **New Dynamic Config Option**: `dual_channel_meter` for Sungrow SHx template
  - Allows users to enable/disable Meter Channel 2 sensors
  - Default: `false` (disabled)
  - Only registers Meter Channel 2 sensors when explicitly enabled
  - Prevents errors for users without dual-channel meters (e.g., DTSU666-20)

#### Condition Processing Enhancement
- **Extended Condition Support**: Added `==` operator support for conditions
  - Supports boolean comparisons (`dual_channel_meter == true`)
  - Supports integer comparisons (`phases == 3`)
  - Supports string comparisons
  - Works alongside existing `>=` operator

#### Firmware Version Filtering
- **Config Flow Filtering**: Added `firmware_min_version` filtering to `config_flow.py`
  - Sensors with `firmware_min_version` are now filtered during setup
  - Prevents registration of sensors that require newer firmware
  - Works in both initial setup and options flow

### 🔧 Changed

#### Sungrow SHx Dynamic Template v1.2.0
- **Battery Power Register Update**: Changed to recommended register (Protocol V1.1.11)
  - Old: Address 13021 (reg 13022, int16)
  - New: Address 5213 (reg 5214-5215, int32, swap: word)
  - More accurate battery power readings

- **Battery Current Register Update**: Updated to recommended register
  - Old: Address 13020 (reg 13021)
  - New: Address 5630 (reg 5631)

- **New Firmware Information Sensors**:
  - Inverter Firmware Info (Address 13250, String, 15 registers)
  - Communication Module Firmware Info (Address 13265, String, 15 registers)
  - Battery Firmware Info (Address 13280, String, 15 registers)

- **New Battery Capacity High Precision Sensor**:
  - Address 5638 (reg 5639, U16, 0.01 kWh)
  - More accurate battery capacity readings

- **Meter Channel 2 Data Sensors** (Conditional):
  - Total Active Power (Address 13199, int32)
  - Phase A/B/C Active Power (Addresses 13201/13203/13205, int32)
  - Only registered when `dual_channel_meter` is enabled

- **Dynamic Power Limits**:
  - Battery Max Charge/Discharge Power: Dynamically adjusted based on selected model
  - Export Power Limit: Dynamically adjusted based on `max_ac_output_power`
  - Battery Charging/Discharging Start Power: Set to 50% of respective max power
  - Limits based on inverter datasheet specifications

- **Safety Improvements**:
  - Runtime validation for battery power limits (0.5C/1C rate)
  - Warnings added to battery power controls
  - Max values set to lowest safe defaults

- **Register Updates for SHxRT Models**:
  - Updated various register addresses for improved compatibility with SHxRT series
  - Enhanced register mapping accuracy

#### Device Firmware Display
- **Firmware Priority**: Device firmware now shows register value if available, otherwise config value
  - Reads firmware from `inverter_firmware_info` register (13250)
  - Updates device registry automatically
  - Falls back to firmware version from config flow

### 🐛 Fixed

- **Calculated Sensors with String Values**: Fixed `ValueError` for calculated sensors returning string values
  - Removed `suggested_display_precision` automatically for string sensor values
  - Prevents validation errors when sensors return formatted strings (e.g., "Cell Position 520 (3.3500 V)")
  - System now dynamically removes precision attribute for non-numeric values
  - Fixes issue where sensors with `state_class: measurement` and string values caused errors

- **Cell Info Sensor Template Logic**: Fixed template logic for Cell Info sensors to handle sensor states correctly
  - Improved handling of `unknown` and `unavailable` states
  - Better fallback logic for missing values

- **Firmware Version Filtering**: Fixed missing firmware version filtering in config flow
  - Sensors with `firmware_min_version` are now properly excluded during setup
  - Prevents errors when reading registers that don't exist on older firmware

- **Calculated Sensor Availability**: Fixed calculated sensors not appearing in Home Assistant Helper UI
  - Added `should_poll = True` to `ModbusCalculatedSensor`
  - Sensors now available for Riemann Integral and other helpers

- **Battery Power Values**: Fixed incorrect battery power readings
  - Corrected Modbus address (5213 instead of 5214)
  - Proper handling of int32 with word swap

### 📚 Documentation

- **Updated Template Documentation**:
  - Updated `README_sungrow_shx_dynamic.md` with all new calculated sensors
  - Added sections for PV Analysis, Energy Flow Analysis, and HA Energy Dashboard compatibility
  - Updated `README_Template.md` with notes on string value handling and precision control
  - Added documentation for new dashboard examples

- **Dashboard Examples**:
  - Updated `Dashboard-Examples/README.md` with PV analysis dashboard documentation
  - Added comprehensive documentation for all dashboard examples (battery and PV)
  - Documented new HA Sections layout usage

- **General Documentation**:
  - Updated CHANGELOG.md with all changes since v0.1.3
  - Added documentation for dual-channel meter configuration
  - Updated Sungrow template documentation with new registers
  - Added `BATTERY_CELL_POSITION.md` documentation for battery cell position sensors

---

## [0.1.3] - 2025-11-24

### 🐛 Fixed

#### Critical Bug Fixes
- **Issue #3 - Config Flow Self Reference**: Fixed `AttributeError` when updating templates from options flow
  - Added missing `_process_dynamic_config` and helper methods to `ModbusManagerOptionsFlow`
  - Template updates now work correctly from device options menu
  - Fixes crash when trying to update template version from options

- **Issue #2 - Modbus Write Operations**: Fixed incorrect use of `CALL_TYPE_REGISTER_HOLDING` for write operations
  - Changed to `CALL_TYPE_WRITE_REGISTERS` in `select.py`, `number.py`, and `switch.py`
  - Write operations now use correct Modbus call type constant
  - Improves compatibility with Modbus protocol standards

- **Number Entity Scaling**: Fixed incorrect scaling when writing number values to Modbus registers
  - Now uses `scale` from config if available, falls back to `multiplier`, defaults to 1.0
  - Fixes issue where setting SOC Min to 7.0 resulted in 0.7 in inverter
  - Added debug logging for write operations to track scaling calculations

### 🔧 Changed

#### Logging Improvements
- **Reduced Log Noise**: Changed unnecessary info-level logs to debug level
  - "Successfully set" logs now at debug level (number, select entities)
  - "Created X entities" logs now at debug level (all entity types)
  - Setup-related logs moved to debug level
  - Only errors and important warnings remain at info/warning level
  - Reduces log noise during normal operation

### 📚 Documentation

- Updated changelog with all fixes and improvements since v0.1.2

---

## [0.1.2] - 2025-11-07

### 🔧 Changed

#### Compleo eBox Professional Template v3.0.0
- **Firmware Version Filtering**: Voltage sensors and energy meter reading now require firmware version 2.0.34 or higher
  - Voltage Phase 1, 2, 3 sensors: Only available with firmware 2.0.34+
  - Energy Meter Reading sensor: Only available with firmware 2.0.35+
  - Average Voltage calculated sensor: Only available with firmware 2.0.34+
  - Voltage Imbalance calculated sensor: Only available with firmware 2.0.35+
  - Sensors are automatically filtered based on selected firmware version during setup
  - Prevents errors when using older firmware versions that don't support these registers

- **Energy Meter Reading Sensor Correction**:
  - Corrected sensor name: "Current Meter Reading" → "Energy Meter Reading"
  - Corrected unit: "A" → "kWh"
  - Corrected device_class: "current" → "energy"
  - Corrected state_class: "measurement" → "total_increasing"
  - Added scale: 1 (register value is already in kWh)

- **Voltage Imbalance Calculated Sensor Fix**:
  - Removed incorrect device_class: "voltage" (unit is "%", not "V")
  - Corrected firmware_min_version: "2.0.35"

#### Config Flow Improvements
- **Dynamic Config Defaults**: Default values are now properly displayed in dynamic configuration form
  - All fields with `options` now use `vol.Optional()` with `default` parameter
  - Connection type and firmware version defaults are correctly set
  - Fixes issue where only firmware_version was pre-selected in dynamic config dialog

- **Device Addition Fix**: When adding a device to existing hub, all required fields are now properly saved
  - `firmware_version`, `template_version`, `selected_model`, and `type` are now included in device dict
  - Ensures firmware filtering works correctly for newly added devices

#### Coordinator Improvements
- **Unloading Handling**: Coordinator now properly stops updates when being unloaded
  - Added `_is_unloading` flag to prevent register reads during unload
  - Suppresses warnings for failed register reads during reload/unload operations
  - Cache is invalidated before unloading to prevent stale data

#### Template Structure Improvements
- **Firmware Version Configuration**: All templates now use `firmware_version` in `dynamic_config` with `options`
  - Removed dependency on `available_firmware_versions` at template level
  - Consistent structure across all templates (SHx, SG, eBox, SBR)
  - Firmware version selection works correctly in dynamic config dialog

### 📚 Documentation

- Updated `README_compleo_ebox_professional.md` with firmware version requirements
- Added firmware version selection information and entity reference tables
- Clarified which sensors require which firmware versions
- Updated GitHub Wiki documentation for Compleo eBox Professional template
- Corrected Energy Meter Reading documentation (kWh instead of A)

---

## [0.1.1] - 2025-11-07

### ✨ Added

#### Switch Controls Enhancement
- **Enhanced Switch State Interpretation**: Switches now support `on_value` and `off_value` for custom state interpretation
  - Allows switches to correctly interpret non-standard ON/OFF values (e.g., 0xAA/0x55)
  - Automatic fallback: If `on_value`/`off_value` not specified, uses `write_value`/`write_value_off` as defaults
  - Supports devices that use custom values instead of standard 0/1 or 1/0

#### Sungrow SHx Dynamic Template v1.1.0
- **New Control**: "Forced Startup Under Low SoC Standby" (Address 13016)
  - Resolves issue with SH10RT inverters not entering standby mode after firmware update (mkaiser issue #444)
  - Allows forced startup when battery is in low SoC standby mode
  - Values: 0xAA (Enabled) / 0x55 (Disabled)
  - Implemented as Select control for reliable state interpretation

- **New Sensor**: "Forced Startup Under Low SoC Standby raw" (Address 13016)
  - Read-only sensor for monitoring the current state of the forced startup setting
  - Useful for automation and status monitoring

### 🔧 Changed

- **Switch Implementation**: Improved switch state interpretation logic
  - Better handling of custom ON/OFF values
  - Automatic value mapping from write values to read values
  - Warning logging for unexpected register values

### 📚 Documentation

- Updated `README_sungrow_shx_dynamic.md` with new control and sensor documentation
- Enhanced `README_Template.md` with detailed Switch control configuration examples
- Added examples for custom value switches (0xAA/0x55 pattern)

---

## [0.1.0] - 2025-10-29

### 🎉 Initial Release

#### ✨ Core Features

- **Template-Based Configuration System**
  - YAML-based device templates for easy setup
  - Support for multiple device templates
  - Template versioning and validation
  - Dynamic template configuration support

- **Multi-Step Configuration Flow**
  - Intuitive UI-driven setup process
  - Connection parameters configuration
  - Dynamic device parameter configuration
  - Firmware version selection
  - Device prefix customization

- **Modbus Coordinator**
  - Central coordinator for all Modbus data updates
  - Intelligent register grouping and batch reading
  - Individual scan intervals per register
  - Automatic register optimization
  - Connection pooling and error recovery

#### 📊 Entity Types

- **Sensors**
  - Full data type support: uint16, int16, uint32, int32, float32, float64, string, boolean
  - IEEE 754 32-bit and 64-bit floating-point conversion
  - Configurable scan intervals
  - Home Assistant device classes and state classes
  - Material Design Icons support

- **Binary Sensors**
  - Template-based binary sensors via Jinja2
  - Availability templates
  - Device class support

- **Controls (Read/Write Entities)**
  - **Number**: Numeric input with min/max/step validation
  - **Select**: Dropdown selection with predefined options
  - **Switch**: On/off control with custom on/off values
  - **Button**: Action triggers for device control
  - **Text**: String input/output entities

- **Calculated Sensors**
  - Jinja2 template-based calculations
  - Derive values from other entities
  - Support for complex mathematical operations
  - Conditional expressions
  - Template placeholder support (`{PREFIX}`)

#### 🔧 Advanced Data Processing

- **Value Processing**
  - **Map**: Direct 1:1 value-to-text mapping
  - **Flags**: Bit-based evaluation with multiple active flags
  - **Options**: Dropdown options for select controls
  - Processing priority: Map → Flags → Options

- **Bit Operations**
  - Bit masking (`bitmask`)
  - Single bit extraction (`bit_position`)
  - Bit range extraction (`bit_range`)
  - Bit shifting (`bit_shift`)
  - Bit rotation (`bit_rotate`)

- **Mathematical Operations**
  - Scale multiplier
  - Offset addition
  - Precision control
  - Sum with scaling (`sum_scale`)

- **Byte Order Support**
  - Big-endian (default) and little-endian
  - Byte swapping for 32/64-bit values
  - String encoding support (UTF-8, ASCII, Latin1)

#### 🏭 Device Templates

- **Sungrow SHx Dynamic Inverter**
  - Complete support for all 36 SHx models
  - Dynamic configuration: phases, MPPT count, battery options, firmware, strings, connection type
  - Multi-step setup: Connection → Dynamic configuration
  - Battery management: SOC, charging/discharging, temperature monitoring
  - MPPT tracking: 1-3 MPPT trackers with power calculations
  - String tracking: 0-4 strings with individual monitoring
  - Grid interaction: Import/export, phase monitoring, frequency
  - Calculated sensors: Efficiency, power balance, signed battery power
  - Firmware compatibility: Automatic sensor parameter adjustment
  - Connection types: LAN and WINET support with register filtering

- **Sungrow SG Dynamic Inverter**
  - 2-step configuration: Connection → Model selection
  - Model selection: Automatic configuration based on selected model
  - Supported models: SG3.0RS, SG4.0RS, SG5.0RS, SG6.0RS, SG8.0RS, SG10RS, SG3.0RT, SG4.0RT, SG5.0RT, SG6.0RT
  - Automatic filtering: Phases, MPPT, Strings configured automatically
  - Firmware support: SAPPHIRE-H firmware compatibility
  - MPPT tracking: 2-3 MPPT trackers based on model
  - Phase support: 1-phase (RS) and 3-phase (RT) models

- **Compleo eBox Professional EV Charger**
  - Complete EV charger template
  - 3-phase charging control
  - Current and power monitoring per phase
  - Cable status and charging status sensors
  - Calculated sensors: Total current, charging power, efficiency
  - Binary sensors: Charging active, cable connected
  - Dynamic configuration: Phases, max current, connectors, connection type

- **Sungrow SBR Battery**
  - Battery system template for Sungrow SBR batteries
  - SOC and capacity monitoring
  - Charging/discharging status
  - Temperature monitoring

#### 🔄 Dynamic Configuration

- **Parameter Selection**
  - User-selectable options during setup
  - Default values support
  - Description text for each parameter

- **Automatic Sensor Filtering**
  - Filter sensors based on device configuration
  - Phase-based filtering (1/3 phases)
  - MPPT-based filtering
  - Battery-based filtering
  - Firmware version compatibility
  - Connection type filtering (LAN/WINET)

- **Firmware Compatibility**
  - Sensor replacements based on firmware version
  - Automatic parameter adjustment
  - Multiple firmware version support

#### 📈 Performance & Monitoring

- **Performance Monitor**
  - Track operation times and success rates
  - Device-specific metrics
  - Global performance metrics
  - Operation history tracking
  - Throughput calculations

- **Register Optimizer**
  - Intelligent grouping of consecutive registers
  - Batch reading for efficiency
  - Minimal Modbus calls
  - Statistics and analysis

#### 🛠️ Services

- **Template Management**
  - `modbus_manager.reload_templates`: Reload device templates without restart
  - Update templates while preserving configuration

- **Performance Monitoring**
  - `modbus_manager.get_performance`: Get performance metrics for device or globally
  - `modbus_manager.reset_performance`: Reset performance metrics

- **Register Optimization**
  - `modbus_manager.optimize_registers`: Get register optimization statistics

- **Device Information**
  - `modbus_manager.get_devices`: Get all configured devices

#### 📚 Documentation

- **Comprehensive Template Documentation** (`docs/README_Template.md`)
  - Complete template structure guide
  - All configuration options explained
  - Examples for all entity types
  - Value processing documentation
  - Best practices

- **Device-Specific Documentation**
  - Sungrow SHx Dynamic template documentation
  - Compleo eBox Professional template documentation

- **Project Documentation**
  - PROJECT_OVERVIEW.md: Architecture and features overview
  - README.md: User installation and usage guide
  - CONTRIBUTING.md: Template creation guidelines

#### 🧹 Code Quality

- **Clean Architecture**
  - Removed legacy SunSpec template support
  - Removed aggregates functionality
  - Removed EMS and Panel functionality
  - Removed diagnostics module
  - Removed unused error_handling module

- **Core Modules**
  - `coordinator.py`: Central data coordinator
  - `template_loader.py`: Template loading and validation
  - `config_flow.py`: UI configuration flow
  - `sensor.py`: Sensor entity implementation
  - `calculated.py`: Calculated sensors with Jinja2
  - `binary_sensor.py`: Binary sensor implementation
  - `number.py`, `select.py`, `switch.py`, `button.py`, `text.py`: Control entities
  - `register_optimizer.py`: Register grouping and optimization
  - `performance_monitor.py`: Performance tracking
  - `value_processor.py`: Central value processing
  - `logger.py`: Custom logging system

#### 🌐 Internationalization

- **Translations**
  - English (en.json)
  - German (de.json)

#### 🏗️ Technical Details

- **Home Assistant Integration**
  - Config flow with dynamic steps
  - Options flow support
  - Device registry integration
  - Entity registry support
  - Service registry

- **Modbus Support**
  - Full Modbus TCP support
  - Input and holding registers
  - Configurable slave IDs
  - Connection timeout and delay settings
  - Message wait time configuration

- **Requirements**
  - pymodbus >= 3.5.2
  - Home Assistant 2025.1.0+
  - Python 3.11+

---

## Future Releases

Future versions will follow semantic versioning:
- **MAJOR** version for breaking changes
- **MINOR** version for new features (backward compatible)
- **PATCH** version for bug fixes (backward compatible)

---

## Contributing

When contributing to this project, please update this changelog with a new entry describing your changes.
