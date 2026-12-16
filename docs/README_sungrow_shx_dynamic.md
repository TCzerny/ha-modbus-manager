# Sungrow SHx Dynamic Template

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

> **Migrating from mkaiser?** See [Migration from mkaiser](https://github.com/TCzerny/ha-modbus-manager/wiki/Migration-from-mkaiser) and [unique_id comparison](https://github.com/TCzerny/ha-modbus-manager/wiki/Migration-mkaiser-unique-id-comparison). Use **`entity_id_strategy: legacy_unprefixed`** on add device to keep unprefixed `entity_id` values and recorder history. Details: [Entity ID strategy](ENTITY_ID_STRATEGY.md) (history preservation, safe checklist). The [mkaiser YAML-based integration](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant) is the usual source install.
>
> **Exception — battery max power numbers:** Even with unprefixed ids, update automations for **`battery_max_charging_power`** / **`battery_max_discharging_power`** (not `…charge…` / `…discharge…`) and **kW** instead of **W** ([#70](https://github.com/TCzerny/ha-modbus-manager/issues/70)).

## Migrating from mkaiser

Most Modbus sensor `entity_id` values can match mkaiser when you use **`legacy_unprefixed`**, but a few controls differ by design.

### Battery max charging / discharging power (registers 33046 / 33047)

| | mkaiser (typical) | Modbus Manager |
|---|-------------------|----------------|
| Control `entity_id` (unprefixed) | `number.battery_max_**charge**_power` | `number.battery_max_**charging**_power` |
| | `number.battery_max_**discharge**_power` | `number.battery_max_**discharging**_power` |
| With prefix `sg` | `number.sg_battery_max_charge_power` | `number.sg_battery_max_charging_power` |
| Unit | **W** (whole watts) | **kW** (e.g. `10.6` for 10600 W) |
| Template `unique_id` | `sg_battery_max_charge_power` (mkaiser registry) | `battery_max_charging_power` |

After migration, review automations and dashboards that set or read these limits — update **entity id** and **numeric scale** ([#70](https://github.com/TCzerny/ha-modbus-manager/issues/70)). Full checklist: [Entity ID strategy — known mkaiser exceptions](ENTITY_ID_STRATEGY.md#known-mkaiser-exceptions-issue-70).

## 📋 Overview

The **Sungrow SHx Dynamic Template** is a complete, dynamically configurable template for all Sungrow SHx inverter models. Based on the mkaiser implementation, it contains all available registers and supports automatic filtering based on device configuration.

## 🏭 Supported Inverter Models

The template supports Sungrow SHx hybrid models (RS, RT, T, MG\*RL, SH\*RL). **SH50–125CX** (MPPT 5–10) is not mapped yet.

### 🔋 Hybrid-Inverters (with Battery Support)
- **SH5.0RT, SH6.0RT, SH8.0RT, SH10RT** - Standard Hybrid Models
- **SH5.0RT-20, SH6.0RT-20, SH8.0RT-20, SH10RT-20** - 20kW Hybrid Models
- **SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112, SH10RT-V112** - V112 Versions
- **SH5.0RT-V122, SH6.0RT-V122, SH8.0RT-V122, SH10RT-V122** - V122 Versions

### ⚡ String-Inverters (without Battery)
- **SH3K6, SH4K6, SH5K-20, SH5K-V13** - Standard String Models
- **SH3K6-30, SH4K6-30, SH5K-30** - 30kW String Models
- **SH3.0RS, SH3.6RS, SH4.0RS, SH5.0RS, SH6.0RS, SH8.0RS, SH10RS** - RS Series

### 🏠 Residential Models
- **SH5T, SH6T, SH8T, SH10T, SH12T, SH15T, SH20T, SH25T** - T Series

### 🏢 Commercial / RL Models
- **MG5RL, MG6RL, MG7.5RL, MG8RL, MG10RL, MG12RL** - Three-phase MG RL
- **SH3RL, SH3.6RL, SH4RL, SH5RL, SH6RL, SH8RL, SH10RL** - Single-phase SH RL (Protocol V1.1.16)

## ⚙️ Dynamic Configuration

### 📊 Configurable Parameters

| Parameter | Options | Default | Description |
|-----------|----------|---------|-------------|
| **Model** | See list above | Required | Inverter model selection |
| **Phases** | 1, 3 | Auto | Number of phases (auto-detected from model) |
| **MPPT** | 1, 2, 3 | Auto | Number of MPPT trackers (auto-detected from model) |
| **Battery** | none, standard_battery, sbr_battery | none | Battery configuration |
| **Meter Type** | DTSU666, DTSU666-20 | DTSU666 | Meter type connected to inverter (not iHomeManager) |
| **Wallbox connected** | no, yes | no | Inverter proxy registers `33540–33549` (RS485 charger on SH-RT). Leave **no** when iHomeManager is the EMS — those addresses stay frozen. |
| **Firmware** | String | "03011.95.01" | Firmware version (e.g. "03011.95.01") |
| **Strings** | 1-24 | Auto | Number of PV strings (auto-detected from model) |
| **Connection** | LAN, WINET, RS485 | LAN | Physical Modbus path |
| **Modbus protocol version** | 1.0.7, 1.0.11 | 1.0.11 | **Device** *Protocol version* sensor (reg 4952–4953, `Vmajor.minor.patch`), **not** the PDF booklet title and not app firmware. See [Device protocol vs PDF](#device-protocol-version-vs-pdf). Unset counts as **1.0.11**. |

### Device protocol version vs PDF

The SHx template is coded against Sungrow **PDF V1.1.15** (*Communication Protocol of Residential Hybrid Inverter*, 2026-05-28). Older V1.1.11 and later V1.1.16 (RL / small industrial) are other **document** revisions. That PDF number is **not** stored on the device.

`protocol_version` is the inverter’s **Protocol version** sensor (input 4952–4953). The PDF example for that register is still `0x01010700` = V1.1.7; the documents do **not** name device V1.0.7 or V1.0.11. Do not treat PDF V1.1.15 as sensor V1.1.15.

| Device sensor | Battery current / power |
| --- | --- |
| **V1.0.7** (SH20T, [#131](https://github.com/TCzerny/ha-modbus-manager/pull/131)) | 5214–5215 / 5631 not answered. Current from **13021**, unsigned power from **13022**, calculated `battery_power` (negative = charging) from `running_state` bits 1/2, else current sign. |
| **V1.0.11** (default) | **5631** / **5214–5215** — the addresses PDF V1.1.15 *recommends*, gated by the **sensor**. |
| **V1.1.x** on the sensor | Same rows as 1.0.11 until another map is proven. Probe pre-fills **1.0.11**. |
| Unset (existing installs) | Same as 1.0.11. |

V1.0.8–1.0.10 is untested; probe would pre-fill **1.0.7** until someone measures 5214 there.

### 🔄 Automatic Filtering

#### **Phase Filtering**
- **1-phase:** Only Phase A registers are loaded
- **3-phase:** All Phase A, B, C registers are loaded

#### **MPPT Filtering**
- **MPPT 1:** Only MPPT1 registers
- **MPPT 2:** MPPT1 + MPPT2 registers
- **MPPT 3:** All MPPT1, MPPT2, MPPT3 registers

#### **Battery Filtering**
- **Battery none:** Battery-dependent entities are filtered out
- **Battery standard_battery:** Inverter battery registers only (slave **1**) — available on **LAN, RS485, and WiNet-S**
- **Battery sbr_battery:** Inverter battery registers + separate **SBR/SBH** template on the **battery Modbus unit** (registers **10710+**, default unit ID **200** on direct **LAN or RS485** — often a **forwarded ID** such as **2** on WiNet-S; see [SBR/SBH battery doc](README_sungrow_sbr_battery.md) and [#77](https://github.com/TCzerny/ha-modbus-manager/issues/77))

#### **Meter Type Filtering**
- **DTSU666:** Standard single-channel meter (registers 5600-5606)
- **DTSU666-20:** Dual-channel meter with Channel 2 support (registers 5600-5606 + 13199-13205)
- **Note:** iHomeManager is a separate template (`sungrow_ihomemanager.yaml`) and must not be selected as meter type here.

#### **Sungrow AC wallbox (`wallbox_connected`)**

Leave **Wallbox connected = no** unless the charger is on the **inverter RS485 bus** (typical SH-RT). That option only loads inverter proxy registers **`33540–33549`** (`wb_*`) on **slave 1**. The inverter LAN port does **not** forward the charger’s `21xxx` map ([#127](https://github.com/TCzerny/ha-modbus-manager/issues/127)). For the full AC011E template, use **WiNet-S** (forwarding Modbus ID from the dongle device list, often **2** or **3**) or charger **LAN TLS** (slave **248**). Details: [wallbox topologies](README_sungrow_wallbox_connection.md).

**With iHomeManager:** do **not** enable `wallbox_connected` and do **not** use the AC011E template on the inverter. Sungrow does not support charger↔inverter RS485 in that topology; `33540–33549` stay frozen. EMS and charger entities belong on the [iHomeManager template](README_iHomeManager.md) (`charger_enabled`). Details: [Sungrow AC wallbox connection topologies](README_sungrow_wallbox_connection.md).

#### **Connection Filtering**
- **LAN:** Dedicated inverter Ethernet (RJ45). Extended statistics (monthly/yearly PV from **6226+** on slave **1**), full inverter-side map, SBR/SBH typically unit ID **200**. Battery SOH (13024) uses **scale 0.1**.
- **RS485:** Modbus TCP **gateway** on inverter **A1/B1** (e.g. WaveShare) — still TCP, not native RTU in this integration. Same extended statistics as LAN; SBR/SBH on unit **200** works. Battery SOH uses **scale 1** (raw 99 = 99%). **MPPT4** voltage/current on SH8.0RS/SH10RS are omitted (register returns `0xFFFF` on this path) ([#82](https://github.com/TCzerny/ha-modbus-manager/issues/82)). If you previously selected **LAN** for a WaveShare setup, **reconfigure** and set **RS485** so SOH scaling is correct.
- **WINET:** Monthly/yearly PV statistics on slave **1** are **not** exposed; inverter-side **`standard_battery`** summary still works. Separate SBR/SBH pack data (**10740+**) can work over WiNet-S when using the **forwarded Modbus unit ID** from the WiNet device list (often **2**, not **200**) — see [#77](https://github.com/TCzerny/ha-modbus-manager/issues/77). Detailed SBR cell diagnostics (**10756+** on the battery template) are generally **not** available on WiNet-S. On **SH10RS**, daily imported/exported energy (13036 / 13045) stays at 0 on WiNet-S and is not loaded for that combo.

**Do not confuse register ranges:** **6226+** / **130xx** yearly blocks = **inverter** PV energy statistics (this template, slave 1). **10756+** = **SBR/SBH battery** cell/module diagnostics (`sungrow_sbr_battery.yaml`, battery unit) — different device and map.

#### **Firmware Adaptation**
- Automatic sensor parameter adjustment based on firmware version
- Support for different data formats between firmware versions

### 📶 WiNet-S connection notes

Use **Connection: WINET** when Modbus TCP goes through the **WiNet-S** dongle (not a LAN/Modbus TCP gateway).

#### Initial setup (battery present)
- Select **WINET** as connection type during device options.
- If a battery is configured, initial setup offers **`standard_battery`** automatically (inverter slave **1** registers and controls).
- **Separate SBR/SBH device:** the config flow offers **`sbr_battery`** when the inverter connection is **LAN** or **RS485**; pack-level data over WiNet-S requires the **forwarded unit ID** from the WiNet web UI (commonly **2**) — see [SBR/SBH doc](README_sungrow_sbr_battery.md) ([#77](https://github.com/TCzerny/ha-modbus-manager/issues/77)).
- On **Reconfigure Device**, **`battery_config`** is limited to **`none`** or **`standard_battery`** on WiNet-S (`sbr_battery` is clamped on the inverter entry).

#### Expected entity count
- A hybrid such as **SH10RT** with **WiNet-S** and **`standard_battery`** typically creates about **165–180** entities (template sensors/controls + calculated/binary sensors).
- Monthly/yearly statistics are excluded when **`connection_type`** is **WINET** — a high count is **normal**, not a misconfiguration.

#### `connection_type` persistence
- **`connection_type`** is stored on the **device record** and used for entity filtering.
- **Reconfigure Device** falls back to the hub-level value when needed, so **WiNet-S** is not shown as **LAN** after setup.

#### Known WiNet-S log noise
- Sporadic Modbus **“extra data”** or similar transport warnings can appear on WiNet-S paths.
- These are a **known limitation of the WiNet TCP bridge**, not something the integration can fully suppress.
- If reads/writes still work, the messages can usually be ignored.
- Read-write parameter registers (Max SoC **13057**, Min SoC **13058**, Reserved SoC for backup **13099**) can answer with Modbus exception **0x04** in a few milliseconds when another master, such as an iHomeManager, holds the inverter bus. On one SH15T the share of failed reads stayed about one in five at medium intervals of 30 s, 120 s, and 500 s. A successful read of the same range takes on the order of 100 ms. Timeout, message wait, and the scan interval do not send the read again. The number keeps its last value. See [#157](https://github.com/TCzerny/ha-modbus-manager/issues/157).

### RS485 via Ethernet gateway (SH*RS)

Use **Connection: RS485** when Home Assistant talks **Modbus TCP** to a serial-to-Ethernet adapter on the inverter **RS485** port — not the inverter LAN jack and not WiNet-S. This integration does **not** open a native RTU serial port; the adapter must expose TCP (typically port **502**).

Field-tested example from [#82](https://github.com/TCzerny/ha-modbus-manager/issues/82) (thanks [@Jam3s97](https://github.com/Jam3s97)), **SH10RS** + [WaveShare RS485 TO POE ETH (B)](https://www.waveshare.com/wiki/RS485_TO_POE_ETH_(B)):

| Item | Setting |
|------|---------|
| Modbus Manager hub | TCP host = gateway IP, **port 502** |
| Inverter device | **slave ID 1**, connection type **RS485** |
| Wiring | Gateway RS485 **A/B** to inverter **A1 / B1** (COM terminals on SH*RS — see the inverter install diagram: RS485 column, not Meter A2/B2) |
| SBR/SBH (optional second device) | Same hub, **slave ID 200** — works on this path |

On that setup, monthly/yearly PV statistics and the SBR template on slave **200** worked. Battery SOH uses the RS485 scale (see connection filtering above). Photos of the WaveShare TCP/RTU page and the SH10RS COM plug are in [@Jam3s97’s #82 comment](https://github.com/TCzerny/ha-modbus-manager/issues/82#issuecomment-5315594952) (section **5. RS485 setup**).

Always match **A to A** and **B to B**, keep RS485 cable short/twisted pair, and set the gateway to **Modbus TCP server** with the same baud as the inverter COM port (Sungrow RS485 is commonly **9600 8N1** — confirm in the inverter manual).

### 🔧 Hub communication (LAN, RS485 gateway, and WiNet-S)

These settings apply to the **Modbus hub** (initial connection step, **Hub Options**, or hub **Reconfigure**). They affect all devices on that hub, including SHx.

| Setting | Default | Range | Purpose |
|---------|---------|-------|---------|
| **Wait between Requests** (`message_wait_milliseconds`) | 100 ms | 10–1000 ms | Pause between Modbus read/write requests on the bus |
| **Delay after Control Writes** (`post_write_settle_milliseconds`) | 500 ms | 0–5000 ms (`0` = off) | Pause after a control write before the next Modbus IO |

**WiNet-S tuning tips:**
- Start with defaults; increase **`post_write_settle_milliseconds`** to **1000** or higher if controls briefly flicker **`unavailable`** or reads race with writes.
- Existing hubs **without** `post_write_settle_milliseconds` keep automatic settle (**500 ms** LAN/RS485 / **1000 ms** WiNet-S) until you set the option explicitly.
- Very low **`message_wait_milliseconds`** on WiNet-S can increase errors when many entities poll — **100 ms** is a sensible starting point.

### ⏱️ Control response timing (writes)

After you change a **select**, **number**, **switch**, or similar control:

1. The integration **writes** the holding register (serialized with other Modbus IO).
2. A **post-write settle** delay runs (hub setting or automatic LAN/WiNet default).
3. The **written register is read back immediately** (does not wait for its normal poll group).
4. Entities listening on that register update via coordinator listeners.

**Typical UI update:** about **1–2 seconds** after a successful write.

### Polling (`scan_group`)

SHx uses three YAML groups. Hub seconds are set in Config Flow / Options → Connection (survive reload and updates; defaults below):

| `scan_group` | Default seconds | Typical entities |
|--------------|-----------------|------------------|
| **fast** | **10** | Power, voltage, current, SoC, temperature, running state |
| **medium** | **30** | EMS, limits, MPP scan, master/slave, wallbox setpoints |
| **slow** | **600** | Energy counters, serial, firmware, protocol |

The optimizer builds frames **inside** each group only. Raw and writable entities that share a holding register use the **same** group. A write still read-backs immediately (see above).

**If it takes longer:** the inverter may not yet reflect the new value in the register (device-side delay). The state history shows when Home Assistant **read back** the new value, not necessarily the exact moment you clicked.

Examples: **EMS Mode Selection** (register 13049), export limits, battery forced charge/discharge controls.

## 📡 Available Sensors

### 🔧 Basic Inverter Data
- **Inverter Serial** - Serial number
- **Device Type Code** - Automatic model detection
- **Inverter Temperature** - Inverter temperature
- **System State** - System status with flags

### 🔗 Master/Slave Mode (Multi-Inverter / Cascade)
Undocumented holding registers for Master/Slave cascade configuration. Available as **sensors** (read) and **controls** (read/write). Values may vary by model/firmware.

| Register | Address | Type | Description | Mapped Values |
|----------|---------|------|-------------|---------------|
| **Master Slave Mode** | 33499 | U16 | Master/Slave mode enabled/disabled | 0xAA (170) = Enabled, 0x55 (85) = Disabled |
| **Master Slave Role** | 33500 | U16 | Role in cascade (Master or Slave 1-4) | 0xA0=Master, 0xA1=Slave 1, 0xA2=Slave 2, 0xA3=Slave 3, 0xA4=Slave 4 |
| **Slave Count** | 33501 | U16 | Number of slaves in cascade | 0-4 valid; 65535 (0xFFFF) = Invalid/Not supported |

- **Note:** On single-inverter setups (e.g. SH10RT + SBR battery), Slave Count may return 65535 (not implemented). Master/Slave registers are primarily for multi-inverter cascade systems.

### ⚡ MPPT Data (1-3 Trackers)
- **MPPT Voltage/Current** - Voltage and current per tracker
- **MPPT Power** - Calculated power per tracker
- **Total DC Power** - Total DC power

### 🔌 Phase Data (1 or 3 Phases)
- **Phase Voltage/Current** - Voltage and current per phase
- **Phase Power** - Calculated power per phase
- **Total Active Power** - Total AC power

### 🔋 Battery Data (only with Battery Support)
- **Battery Voltage/Current** - Battery voltage and current
- **Battery Power** - Battery power (charging/discharging)
- **Battery Level** - Battery state of charge (SoC)
- **Battery Temperature** - Battery temperature
- **Battery State of Health** - Battery health
- **Backup Power** - Backup power per phase

### 📊 Energy Data
- **Daily/Total PV Generation** - Daily/Total PV generation
- **Daily/Total Export** - Daily/Total export
- **Daily/Total Import** - Daily/Total import
- **Daily/Total Battery Charge/Discharge** - Battery charge cycles

### 🎛️ Meter Data (Grid Monitoring)
- **Meter Active Power** - Grid active power (DTSU666/DTSU666-20)
- **Meter Phase Power** - Phase-specific power (DTSU666/DTSU666-20; some entities are additionally phase-filtered)
- **Meter Voltage/Current** - Grid voltage and current
- **Grid Frequency** - Grid frequency
- **Meter Channel 2** - Channel 2 power data (DTSU666-20 dual-channel meter only)
  - **Note:** iHomeManager meter support is now provided by the separate `sungrow_ihomemanager.yaml` template

### 📈 Statistical Data (LAN and RS485)
- **Monthly PV Generation** - Monthly PV generation (12 months)
- **Yearly PV Generation** - Yearly PV generation (2019-2029)
- **Monthly Export** - Monthly export (12 months)
- **Yearly Export** - Yearly export (2019-2029)

## 🎛️ Controls (Write Access)

### 🔧 System Modes
- **EMS Mode Selection** - Energy management mode
- **Load Adjustment Mode** - Load adjustment mode
- **Backup Mode** - Enable/disable backup mode

### ⚡ Power Control
- **Export Power Limit** - Export power limitation
- **Export Power Limit Mode** - Enable/disable export limitation

### 🔋 Battery Control
- **Max SoC** - Maximum battery state of charge
- **Min SoC** - Minimum battery state of charge
- **Reserved SoC for Backup** - Reserved SoC for backup
- **Battery Max Charge Power** - Maximum battery charge power
- **Battery Max Discharge Power** - Maximum battery discharge power
- **Battery Charging Start Power** - Power threshold to start battery charging
- **Battery Discharging Start Power** - Power threshold to start battery discharging

### 🔄 System Control
- **Global MPP scan manual** - Start one global MPPT scan (shadow / multi-peak). Holding **30229** (register **30230**): **0xAA** Start / **0x55** Off. Only runs while the inverter is in normal operation; a second Start during an active scan is ignored.
- **Forced Startup Under Low SoC Standby** - Enable/disable forced startup when battery is in low SoC standby mode
  - **Address:** 13016 (register 13017)
  - **Values:** 0xAA (Enabled) / 0x55 (Disabled)
  - **Purpose:** Allows the inverter to start even when battery is in low SoC standby mode
  - **Note:** This control addresses issue #444 from mkaiser's implementation (SH10RT no standby mode after latest firmware update)

### 🔗 Master/Slave Mode (Multi-Inverter / Cascade)
Holding registers for Master/Slave cascade configuration. Available as sensors.

| Control | Address | Type | Options / Range |
|---------|---------|------|-----------------|
| **Master Slave Mode** | 33499 | Sensor | 0xAA (Enabled), 0x55 (Disabled) |
| **Master Slave Role** | 33500 | Sensor | 0xA0 (Master), 0xA1 (Slave 1), 0xA2 (Slave 2), 0xA3 (Slave 3), 0xA4 (Slave 4) |
| **Slave Count** | 33501 | Sensor | 0-4 |

## 🧮 Calculated Sensors

### ⚡ Power Calculations
- **MPPT Power** - Calculated power per MPPT (MPPT1-4)
- **Total MPPT Power** - Total MPPT power (sum of all MPPT trackers)
- **Phase Power** - Calculated power per phase (A, B, C)
- **Total Meter Phase Power** - Sum of meter phase powers

### 🔄 Grid Power Calculations
- **Grid Import Power** - Grid import (positive)
- **Grid Export Power** - Grid export (negative)
- **Net Grid Power** - Net grid power

### 🔋 Battery Power Calculations
- **Battery Charging Power** - Battery charging power
- **Battery Discharging Power** - Battery discharging power
- **Signed Battery Power** - Signed battery power

### 📊 Efficiency Calculations
- **Solar to Grid Efficiency** - PV to grid efficiency
- **Battery to Load Efficiency** - Share of current load supplied by battery discharge (`battery_discharging_power / load_power`, clamped to 0..100%)
- **DC to AC Efficiency** - Inverter efficiency (AC output / DC input)
- **Power Balance** - System power balance

### 🛡️ Meter Power Handling
- **Meter Active Power** - Raw `0x7FFFFFFF` is `nan_value` (`unknown`, not a statistic)
- **Meter Phase Power** - Phase raw registers use the same `nan_value`

### 🏠 Home Assistant Energy Dashboard Compatible Sensors
These sensors follow the HA Energy Dashboard convention: **positive values for consumption/discharging/import, negative values for generation/charging/export**.

- **Battery Charging Power Signed** - Positive when charging (for display purposes)
- **Battery Discharging Power Signed** - Positive when discharging (matches HA convention)
- **Grid Power Signed** - Negative when exporting (generation), positive when importing (consumption)
- **Grid Export Power Signed** - Only export power as negative values
- **Grid Import Power Signed** - Only import power as positive values

**Usage:** Use `sensor.{PREFIX}_battery_power` directly for HA Energy Dashboard battery sensor (already has correct sign). Use `sensor.{PREFIX}_grid_power_signed` for grid power in Energy Dashboard.

### 📈 PV Analysis & Performance Metrics

#### Self-Consumption & Autarky
Formulas follow standard definitions: daily-basis for short-term PV efficiency analysis.

**Current (real-time)** – power-based, instant snapshot:
- **Self-Consumption Rate** – % of PV power consumed directly (not exported)
- **Autarky Rate** – % of load supplied by PV/Battery
- **Grid Dependency** – % of load from grid (inverse of autarky)

**Today (daily)** – energy-based, standard formulas:
- **Self-Consumption Rate (Today)** – (Direct + PV→Battery) / PV Generation × 100
  *"Which share of generated solar is used directly or stored?"*
- **Autarky Rate (Today)** – (Direct + Battery discharge) / Total consumption × 100
  *"Which share of consumed power comes from own production (incl. storage)?"*
- **self_consumption_of_today** – inverter register (13029), may differ from calculated value

#### Energy Flow Analysis
Priority logic reflects physical inverter behavior: Grid supplies load first (AC path); only remainder charges battery (AC→DC). PV (DC) charges battery before grid when both available.

- **PV to Load Direct** - PV power going directly to load (without battery)
- **PV to Battery** - PV (DC) charging battery; grid charges only after load supplied
- **Grid to Battery** - Grid power charging battery; only after load deficit covered (AC→DC)
- **Battery to Load** - Battery power to load (excludes battery export)
- **PV to Grid** - PV excess exported to grid (excludes battery export)
- **Battery to Grid** - Battery power exported to grid (e.g. VPP, feed-in)
- **Grid to Load** - Grid power to load (priority when importing)
- **Net Consumption** - Net consumption after PV and battery supply

#### MPPT Performance Analysis
- **MPPT Deviation from Average** - Maximum deviation (W) from average MPPT power; indicates string imbalance. 0 W when balanced.
- **MPPT Balance** - 100% when all strings are balanced; lower when one string underperforms.
- **Active MPPT Count** - Number of MPPT channels with power > 10 W (useful for 4-MPPT inverters with fewer strings).

#### PV System Performance
- **PV Capacity Factor** - Current PV power as percentage of inverter rated capacity
- **PV Generation Hours Today** - Daily kWh divided by **current** DC power (kW). Below 0.05 kW (50 W) the value is 0.0, so a few watts at dusk do not spike the history. This is still **not** operating hours or peak-sun hours: low afternoon power can still inflate the ratio. Under review. Template v1.2.32.

## 📋 Complete Entity Reference

This section contains all entities that will be created by this template, including Modbus register addresses and unique IDs. Entities are automatically filtered based on your device configuration (phases, MPPT count, battery enabled, connection type).

### Sensors (Read-only)

| Address | Name | Unique ID |
|---------|------|-----------|
| 5035 | Grid frequency 0.1 Hz *(commented out)* | grid_frequency_alt |
| 4951 | Protocol version raw | protocol_version_raw |
| 4953 | Certification version of ARM Software | certification_version_arm_software |
| 4968 | Certification version of DSP Software | certification_version_dsp_software |
| 4989 | Sungrow inverter serial | inverter_serial |
| 4999 | Sungrow device type code | sungrow_device_type_code |
| 5000 | Nominal output power | nominal_output_power |
| 5001 | Output type | output_type |
| 5002 | Daily PV generation & battery discharge | daily_pv_gen_battery_discharge |
| 5003 | Total PV generation & battery discharge | total_pv_gen_battery_discharge |
| 5007 | Inverter temperature | inverter_temperature |
| 5010 | MPPT1 voltage | mppt1_voltage |
| 5011 | MPPT1 current | mppt1_current |
| 5012 | MPPT2 voltage | mppt2_voltage |
| 5013 | MPPT2 current | mppt2_current |
| 5014 | MPPT3 voltage | mppt3_voltage |
| 5015 | MPPT3 current | mppt3_current |
| 5016 | Total DC power | total_dc_power |
| 5018 | Phase A voltage | phase_a_voltage |
| 5019 | Phase B voltage | phase_b_voltage |
| 5020 | Phase C voltage | phase_c_voltage |
| 5032 | Reactive power | reactive_power |
| 5034 | Power factor | power_factor |
| 5213 | Battery power | battery_power |
| 5241 | Grid frequency | grid_frequency |
| 5600 | Meter active power raw | meter_active_power_raw |
| 5602 | Meter phase A active power raw | meter_phase_a_active_power_raw |
| 5604 | Meter phase B active power raw | meter_phase_b_active_power_raw |
| 5606 | Meter phase C active power raw | meter_phase_c_active_power_raw |
| 5621 | Min Export Power Limit Value | min_export_power_limit_value |
| 5622 | Max Export Power Limit Value | max_export_power_limit_value |
| 5627 | BDC rated power | bdc_rated_power |
| 5630 | Battery current | battery_current |
| 5634 | BMS max. charging current | bms_max_charging_current |
| 5635 | BMS max. discharging current | bms_max_discharging_current |
| 5638 | Battery capacity | battery_capacity |
| 5722 | Backup phase A power | backup_phase_a_power |
| 5723 | Backup phase B power | backup_phase_b_power |
| 5724 | Backup phase C power | backup_phase_c_power |
| 5725 | Total backup power | total_backup_power |
| 5740 | Meter phase A voltage | meter_phase_a_voltage |
| 5741 | Meter phase B voltage | meter_phase_b_voltage |
| 5742 | Meter phase C voltage | meter_phase_c_voltage |
| 5743 | Meter phase A current | meter_phase_a_current |
| 5744 | Meter phase B current | meter_phase_b_current |
| 5745 | Meter phase C current | meter_phase_c_current |
| 6226 | Monthly PV generation (01 January) | monthly_pv_generation_01_january |
| 6227 | Monthly PV generation (02 February) | monthly_pv_generation_02_february |
| 6228 | Monthly PV generation (03 March) | monthly_pv_generation_03_march |
| 6229 | Monthly PV generation (04 April) | monthly_pv_generation_04_april |
| 6230 | Monthly PV generation (05 May) | monthly_pv_generation_05_may |
| 6231 | Monthly PV generation (06 June) | monthly_pv_generation_06_june |
| 6232 | Monthly PV generation (07 July) | monthly_pv_generation_07_july |
| 6233 | Monthly PV generation (08 August) | monthly_pv_generation_08_august |
| 6234 | Monthly PV generation (09 September) | monthly_pv_generation_09_september |
| 6235 | Monthly PV generation (10 October) | monthly_pv_generation_10_october |
| 6236 | Monthly PV generation (11 November) | monthly_pv_generation_11_november |
| 6237 | Monthly PV generation (12 December) | monthly_pv_generation_12_december |
| 6257 | Yearly PV generation (2019) | yearly_pv_generation_2019 |
| 6259 | Yearly PV generation (2020) | yearly_pv_generation_2020 |
| 6261 | Yearly PV generation (2021) | yearly_pv_generation_2021 |
| 6263 | Yearly PV generation (2022) | yearly_pv_generation_2022 |
| 6265 | Yearly PV generation (2023) | yearly_pv_generation_2023 |
| 6267 | Yearly PV generation (2024) | yearly_pv_generation_2024 |
| 6269 | Yearly PV generation (2025) | yearly_pv_generation_2025 |
| 6271 | Yearly PV generation (2026) | yearly_pv_generation_2026 |
| 6273 | Yearly PV generation (2027) | yearly_pv_generation_2027 |
| 6275 | Yearly PV generation (2028) | yearly_pv_generation_2028 |
| 6277 | Yearly PV generation (2029) | yearly_pv_generation_2029e |
| 6595 | Monthly export (01 January) | monthly_export_01_january |
| 6596 | Monthly export (02 February) | monthly_export_02_february |
| 6597 | Monthly export (03 March) | monthly_export_03_march |
| 6598 | Monthly export (04 April) | monthly_export_04_april |
| 6599 | Monthly export (05 May) | monthly_export_05_may |
| 6600 | Monthly export (06 June) | monthly_export_06_june |
| 6601 | Monthly export (07 July) | monthly_export_07_july |
| 6602 | Monthly export (08 August) | monthly_export_08_august |
| 6603 | Monthly export (09 September) | monthly_export_09_september |
| 6604 | Monthly export (10 October) | monthly_export_10_october |
| 6605 | Monthly export (11 November) | monthly_export_11_november |
| 6606 | Monthly export (12 December) | monthly_export_12_december |
| 6615 | Yearly Export (2019) | yearly_export_2019 |
| 6617 | Yearly Export (2020) | yearly_export_2020 |
| 6619 | Yearly Export (2021) | yearly_export_2021 |
| 6621 | Yearly Export (2022) | yearly_export_2022 |
| 6623 | Yearly Export (2023) | yearly_export_2023 |
| 6625 | Yearly Export (2024) | yearly_export_2024 |
| 6627 | Yearly Export (2025) | yearly_export_2025 |
| 6629 | Yearly Export (2026) | yearly_export_2026 |
| 6631 | Yearly Export (2027) | yearly_export_2027 |
| 6633 | Yearly Export (2028) | yearly_export_2028 |
| 12999 | System state | system_state |
| 13000 | Running state | running_state |
| 13001 | Load Adjustment Mode Raw | load_adjustment_mode_selection_raw |
| 13001 | Daily PV generation | daily_pv_generation |
| 13002 | Total PV generation | total_pv_generation |
| 13004 | Daily exported energy from PV | daily_exported_energy_from_PV |
| 13005 | Total exported energy from PV | total_exported_energy_from_pv |
| 13007 | Load power | load_power |
| 13009 | Export power raw | export_power_raw |
| 13010 | Load Adjustment Mode ON/OFF Selection raw | load_adjustment_mode_on_off_selection_raw |
| 13011 | Daily battery charge from PV | daily_battery_charge_from_pv |
| 13012 | Total battery charge from PV | total_battery_charge_from_pv |
| 13016 | Daily direct energy consumption | daily_direct_energy_consumption |
| 13016 | Forced Startup Under Low SoC Standby raw | forced_startup_under_low_soc_standby_raw |
| 13017 | Total direct energy consumption | total_direct_energy_consumption |
| 13019 | Battery voltage | battery_voltage |
| 13020 | Battery current *(5630 by default; used with device protocol **1.0.7**)* | battery_current |
| 13021 | Battery power, unsigned *(5213 by default; used with device protocol **1.0.7**)* | battery_power_unsigned_raw |
| 13022 | Battery level | battery_level |
| 13023 | Battery state of health | battery_state_of_health |
| 13024 | Battery temperature | battery_temperature |
| 13025 | Daily battery discharge | daily_battery_discharge |
| 13026 | Total battery discharge | total_battery_discharge |
| 13030 | Phase A current | phase_a_current |
| 13031 | Phase B current | phase_b_current |
| 13032 | Phase C current | phase_c_current |
| 13033 | Total active power | total_active_power |
| 13035 | Daily imported energy | daily_imported_energy |
| 13036 | Total imported energy | total_imported_energy |
| 13039 | Daily battery charge | daily_battery_charge |
| 13040 | Total battery charge | total_battery_charge |
| 13044 | Daily exported energy | daily_exported_energy |
| 13045 | Total exported energy | total_exported_energy |
| 13049 | Inverter alarm (diagnostic, off by default) | inverter_alarm_raw |
| 13051 | Grid-side fault (diagnostic, off by default) | grid_side_fault_raw |
| 13053 | System fault 1 (diagnostic, off by default) | system_fault_1_raw |
| 13055 | System fault 2 (diagnostic, off by default) | system_fault_2_raw |
| 13057 | DC-side fault (diagnostic, off by default) | dc_side_fault_raw |
| 13059 | Permanent fault (diagnostic, off by default) | permanent_fault_raw |
| 13061 | BDC-side fault (diagnostic, off by default) | bdc_side_fault_raw |
| 13063 | BDC-side permanent fault (diagnostic, off by default) | bdc_side_permanent_fault_raw |
| 13065 | Battery fault (diagnostic, off by default) | battery_fault_raw |
| 13067 | Battery alarm (diagnostic, off by default) | battery_alarm_raw |
| 13069 | BMS alarm (diagnostic, off by default) | bms_alarm_raw |
| 13071 | BMS protection (diagnostic, off by default) | bms_protection_raw |
| 13073 | BMS fault 1 (diagnostic, off by default) | bms_fault_1_raw |
| 13199 | Meter Channel 2 Total Active Power raw (DTSU666-20 only) | meter_channel_2_total_active_power_raw |
| 13201 | Meter Channel 2 Phase A Active Power raw (DTSU666-20 only) | meter_channel_2_phase_a_active_power_raw |
| 13203 | Meter Channel 2 Phase B Active Power raw (DTSU666-20 only) | meter_channel_2_phase_b_active_power_raw |
| 13205 | Meter Channel 2 Phase C Active Power raw (DTSU666-20 only) | meter_channel_2_phase_c_active_power_raw |
| 13249 | Inverter Firmware Information (RT/T/K6 only) | inverter_firmware_info |
| 13264 | Communication Module Firmware Information (RT/T/K6 only) | communication_module_firmware_info |
| 13279 | Battery Firmware Information (RT/T/K6 only) | battery_firmware_info |
| 30229 | Global mpp scan manual raw | global_mpp_scan_manual_raw |
| 13042 | DRM State *(commented out)* | drm_state |
| 13075 | BMS fault 2 *(commented out, bits reserved)* | bms_fault_2_raw |
| 13077 | BMS alarm 2 *(commented out)* | bms_alarm_2_raw |
| 13079 | External EMS heartbeat raw *(commented out)* | external_ems_heartbeat_raw |

**Note:**
- **Grid frequency 0.1 Hz (5035)** is commented out: template uses reg 5242 (address 5241) for higher precision 0.01 Hz
- **Fault/alarm registers** (addresses 13049–13073, Sungrow registers 13050–13074): diagnostic, disabled by default. BMS fault 2 (address 13075) stays commented; its bits are reserved.
- **DRM State (13042)**, **BMS alarm 2 (13078)**, **External EMS heartbeat (13080)** are commented out
- **Battery current (5630)** and **Battery power (5213)** are PDF V1.1.15 recommended addresses, used when the **device** protocol sensor is **1.0.11** or newer (or unset). Device **V1.0.7** does not answer them: set **Modbus protocol version** to **1.0.7** so `battery_power` is calculated from 13022 (unsigned) with the same sign (negative = charging). See [Device protocol vs PDF](#device-protocol-version-vs-pdf).
- **Firmware Information** (13249, 13264, 13279) and **Protocol version raw** (4951) are only available on RT/T/K6 models, not on RS/MG models
- Monthly and yearly statistical sensors are available with **LAN** or **RS485** (not WiNet-S)
- Battery SOH (13024): **scale 0.1** on LAN/WiNet-S, **scale 1** on RS485 ([#82](https://github.com/TCzerny/ha-modbus-manager/issues/82))
- MPPT4 voltage/current (SH8.0RS / SH10RS) are not loaded on **RS485** (`0xFFFF` on that path)
- Daily imported/exported energy is not loaded for **SH10RS + WINET** (register stays 0 on WiNet-S)
- Battery-related sensors are only available when battery is enabled
- Meter Channel 2 sensors (13199-13205) are only available when meter_type is set to "DTSU666-20"
- Meter phase voltage/current sensors (5740-5745) are only available for meter types `DTSU666` and `DTSU666-20`, connection **LAN** or **RS485**, and the **SH5.0–10RT** family (including **-20**, **V112**, **V122**). Live: SH10RT, SH10RT-20 ([#120](https://github.com/TCzerny/ha-modbus-manager/issues/120)), SH10RT-V112 ([Discussion #133](https://github.com/TCzerny/ha-modbus-manager/discussions/133)). Not T / RS / MG / RL.
- **Import Power Limit** (address 32997, Sungrow reg 32998) is an undocumented U16 in 0.01 kW, range 0.01–50.00. iSolarCloud calls the same setting "Site import power limit". Exposed on **RS, RT, and T** only (not MG*RL or SH*RL). Import limiting was verified on SH10RS; a readback on SH10RT-V112 does not by itself prove the inverter honors the cap during forced charge.
- `Load power` (13007), `Export power raw` (13009), `Daily/Total import` (13035/13036), and `Daily/Total export` (13044/13045) are no longer meter-type-filtered
- Battery control/diagnostic entities around 13050/13051, 33046/33047, and 33148/33149 are available when `battery_enabled == true` (independent of `meter_type`)
- **Battery Charging/Discharging Start Power** (addresses 33148 and 33149, registers 33149 and 33150): raw `0xFFFF` is `nan_value`. The number is unavailable instead of 655350 W. Seen when iHomeManager owns battery control ([#153](https://github.com/TCzerny/ha-modbus-manager/issues/153)). Template v1.2.33.
- **iHomeManager is a separate template** (`sungrow_ihomemanager.yaml`) — do not use meter_type "iHomeManager" with this template
- **Wallbox `33540–33549`:** only when `wallbox_connected == yes` (RS485 to inverter). Frozen / unused if iHomeManager is the EMS — use `charger_enabled` on the iHM hub instead ([wallbox topologies](README_sungrow_wallbox_connection.md))

### Controls (Read/Write)

| Address | Name | Unique ID |
|---------|------|-----------|
| 13001 | Load Adjustment Mode | load_adjustment_mode_selection |
| 13010 | Load Adjustment Mode ON/OFF | load_adjustment_mode_on_off_selection |
| 13016 | Forced Startup Under Low SoC Standby | forced_startup_under_low_soc_standby |
| 13049 | EMS Mode Selection | ems_mode_selection |
| 13050 | Battery forced charge discharge cmd raw | battery_forced_charge_discharge_cmd_raw |
| 13051 | Battery forced charge discharge power | battery_forced_charge_discharge_power |
| 13057 | Max SoC | max_soc |
| 13058 | Min SoC | min_soc |
| 13073 | Export Power Limit | export_power_limit |
| 13074 | Backup Mode | backup_mode |
| 13086 | Export Power Limit Mode | export_power_limit_mode |
| 13087 | Export Power Limit Ratio | export_power_limit_ratio |
| 13088 | Active Power Limitation (SHT only) | active_power_limitation |
| 13089 | Active Power Limit Ratio | active_power_limit_ratio |
| 13099 | Reserved SoC for Backup | reserved_soc_for_backup |
| 30229 | Global MPP scan manual | global_mpp_scan_manual |
| 31221 | Export Power Limit Value Wide Range | export_power_limit_value_wide_range |
| 32997 | Import Power Limit | import_power_limit |
| 33046 | Battery Max Charging Power | battery_max_charging_power | kW (scale 0.01; was W in many mkaiser setups |
| 33047 | Battery Max Discharging Power | battery_max_discharging_power | kW (scale 0.01; mkaiser used `battery_max_discharge_power` in W) |
| 33148 | Battery Charging Start Power | battery_charging_start_power | W (scale 10). Raw `0xFFFF` is unavailable |
| 33149 | Battery Discharging Start Power | battery_discharging_start_power | W (scale 10). Raw `0xFFFF` is unavailable |
| 13017 | PV Power Limitation (SHT only) | pv_power_limitation |
| 4999 | System clock: Year *(commented out)* | system_clock_year |
| 5000 | System clock: Month *(commented out)* | system_clock_month |
| 5001 | System clock: Day *(commented out)* | system_clock_day |
| 5002 | System clock: Hour *(commented out)* | system_clock_hour |
| 5003 | System clock: Minute *(commented out)* | system_clock_minute |
| 5004 | System clock: Second *(commented out)* | system_clock_second |
| 13000 | DO Configuration raw *(commented out)* | do_configuration_raw |
| 13002 | Load timing period 1 start hour *(commented out)* | load_timing_period_1_start_hour |
| 13015 | Optimized power of load *(commented out)* | optimized_power_of_load |
| 33041 | Charge Cutoff Voltage raw *(commented out)* | charge_cutoff_voltage_raw |
| 33207 | Forced Charging raw *(commented out)* | forced_charging_raw |
| 33273 | Load Rated Power raw *(commented out)* | load_rated_power_raw |

**Note (Controls):**
- **Active Power Limitation** (13088) and **PV Power Limitation** (13017) are only available on SHT models (SH5T–SH25T), not on RT/RS models
- **System clock (4999–5004)**, **DO Configuration (13000)**, **Load timing (13002–13015)**, **Charge Cutoff Voltage (33041)**, **Forced Charging (33207–33218)**, **Load Rated Power (33273)** are commented out in template; uncomment to enable

### Calculated Sensors

#### Power Calculations
| Address | Name | Unique ID |
|---------|------|-----------|
| - | MPPT1 Power | mppt1_power |
| - | MPPT2 Power | mppt2_power |
| - | MPPT3 Power | mppt3_power |
| - | MPPT4 Power | mppt4_power |
| - | Total MPPT Power | total_mppt_power |
| - | Phase A Power | phase_a_power |
| - | Phase B Power | phase_b_power |
| - | Phase C Power | phase_c_power |
| - | Total Meter Phase Power | total_meter_phase_power |

#### Grid Power Calculations
| Address | Name | Unique ID |
|---------|------|-----------|
| - | Net Grid Power | net_grid_power |
| - | Import Power | import_power |
| - | Export Power | export_power |
| - | Total Load Power | total_load_power |
| - | Meter Active Power | meter_active_power |
| - | Meter Phase A Active Power | meter_phase_a_active_power |
| - | Meter Phase B Active Power | meter_phase_b_active_power |
| - | Meter Phase C Active Power | meter_phase_c_active_power |
| - | Meter Channel 2 Total Active Power (DTSU666-20 only) | meter_channel_2_total_active_power |
| - | Meter Channel 2 Phase A Active Power (DTSU666-20 only) | meter_channel_2_phase_a_active_power |
| - | Meter Channel 2 Phase B Active Power (DTSU666-20 only) | meter_channel_2_phase_b_active_power |
| - | Meter Channel 2 Phase C Active Power (DTSU666-20 only) | meter_channel_2_phase_c_active_power |

#### Battery Power Calculations
| Address | Name | Unique ID |
|---------|------|-----------|
| - | Signed battery power | signed_battery_power |
| - | Battery charging power | battery_charging_power |
| - | Battery discharging power | battery_discharging_power |
| - | Battery level (nominal) | battery_level_nom |
| - | Battery charge (nominal) | battery_charge_nom |
| - | Battery charge | battery_charge |
| - | Battery charge (health-rated) | battery_charge_health_rated |

#### Home Assistant Energy Dashboard Compatible
| Address | Name | Unique ID | Description |
|---------|------|-----------|-------------|
| - | Battery charging power signed | battery_charging_power_signed | Positive when charging (display) |
| - | Battery discharging power signed | battery_discharging_power_signed | Positive when discharging (HA convention) |
| - | Grid power signed | grid_power_signed | Negative=export, Positive=import (HA convention) |
| - | Grid export power signed | grid_export_power_signed | Only export as negative values |
| - | Grid import power signed | grid_import_power_signed | Only import as positive values |

#### PV Analysis & Performance Metrics
| Address | Name | Unique ID | Description |
|---------|------|-----------|-------------|
| - | Self-Consumption Rate | self_consumption_rate | % of PV consumed directly (real-time) |
| - | Self-Consumption Rate (Today) | self_consumption_rate_today | (Direct + PV→Battery) / PV generation × 100 |
| - | Autarky Rate | autarky_rate | % of load supplied by PV/Battery (real-time) |
| - | Autarky Rate (Today) | autarky_rate_today | (Direct + Battery discharge) / Total consumption × 100 |
| - | Grid Dependency | grid_dependency | % of load depending on grid |
| - | DC to AC Efficiency | dc_to_ac_efficiency | Inverter efficiency (%) |
| - | PV Capacity Factor | pv_capacity_factor | Current power as % of rated capacity |
| - | PV Generation Hours Today | pv_generation_hours_today | `increasing_time`: adds the time between two decodes of daily PV kWh when that value rises; a repeated value only moves the clock; a drop resets the day |

#### Energy Flow Analysis
| Address | Name | Unique ID | Description |
|---------|------|-----------|-------------|
| - | PV to Load Direct | pv_to_load_direct | PV power directly to load |
| - | PV to Battery | pv_to_battery | PV power charging battery |
| - | Battery to Load | battery_to_load | Battery power to load |
| - | Grid to Load | grid_to_load | Grid power to load |
| - | Net Consumption | net_consumption | Net consumption after PV/Battery |

#### MPPT Performance Analysis
| Address | Name | Unique ID | Description |
|---------|------|-----------|-------------|
| - | MPPT Deviation from Average | mppt_power_deviation | Max deviation (W) from average; imbalance indicator |
| - | MPPT Balance | mppt_balance | 100% = balanced strings; lower = imbalance |
| - | Active MPPT Count | active_mppt_count | Number of MPPT channels with power > 10 W |

#### Efficiency Calculations
| Address | Name | Unique ID |
|---------|------|-----------|
| - | Solar to Grid Efficiency | solar_to_grid_efficiency |
| - | Battery to Load Efficiency | battery_to_load_efficiency |
| - | Power Balance | power_balance |

#### Energy Statistics
| Address | Name | Unique ID |
|---------|------|-----------|
| - | Daily consumed energy | daily_consumed_energy |
| - | Total consumed energy | total_consumed_energy |
| - | Monthly PV generation (current) | monthly_pv_generation_current |
| - | Yearly PV generation (current) | yearly_pv_generation_current |
| - | Monthly export (current) | monthly_export_current |
| - | Yearly export (current) | yearly_export_current |

> **With iHomeManager:** `daily_consumed_energy` and `total_consumed_energy` use **this inverter’s** registers only. For house-level balance with iHM GRID.CT, use the [Cross-hub Combined Device](README_Combined_Device.md) (1.0.11+) or the manual approach in [#50](https://github.com/TCzerny/ha-modbus-manager/issues/50). EV charger control is on the iHM hub (`charger_enabled`), not inverter `33540`.

#### Device Information
| Address | Name | Unique ID | Description |
|---------|------|-----------|-------------|
| - | Protocol Version | protocol_version | Formatted from protocol_version_raw (e.g. V1.1.11) |

#### Status Displays
| Address | Name | Unique ID |
|---------|------|-----------|
| - | Inverter Status Display | inverter_status_display |
| - | Grid Status | grid_status |
| - | Battery Status Indicator | battery_status_indicator |
| - | Battery Health Status | battery_health_status |

### Binary Sensors

| Address | Name | Unique ID |
|---------|------|-----------|
| - | PV generating | pv_generating |
| - | PV generating (delay) | pv_generating_delay |
| - | Battery charging | battery_charging |
| - | Battery charging (delay) | battery_charging_delay |
| - | Battery discharging | battery_discharging |
| - | Battery discharging (delay) | battery_discharging_delay |
| - | Exporting power | exporting_power |
| - | Exporting power (delay) | exporting_power_delay |
| - | Importing power | importing_power |
| - | Importing power (delay) | importing_power_delay |
| - | Positive load power | positive_load_power |
| - | Negative load power | negative_load_power |

**Note:** Address "-" indicates that the entity is calculated or derived from other entities and does not have a direct Modbus register address.

## 🚀 Example Configurations

### 🔋 3-phase Hybrid Inverter (SH10RT)
```yaml
phases: 3
mppt_count: 2
battery_enabled: true
firmware_version: "SAPPHIRE-H_03011.95.01"
string_count: 8
connection_type: "LAN"
```

### ⚡ 1-phase String Inverter (SH5K-20)
```yaml
phases: 1
mppt_count: 1
battery_enabled: false
firmware_version: "SAPPHIRE-H_03011.95.01"
string_count: 4
connection_type: "LAN"
```

### 🏠 Residential Inverter (SH6T)
```yaml
phases: 1
mppt_count: 3
battery_enabled: false
firmware_version: "SAPPHIRE-H_03011.95.01"
string_count: 6
connection_type: "WINET"
```

### 🔋 Hybrid Inverter over WiNet-S (SH10RT + standard battery)
```yaml
phases: 3
mppt_count: 2
battery_config: standard_battery
battery_enabled: true
firmware_version: "SAPPHIRE-H_03011.95.01"
string_count: 8
connection_type: "WINET"
# Hub (connection step / Hub Options): post_write_settle_milliseconds: 1000  # optional WiNet tuning
```

## 🔗 Based on

- **mkaiser Implementation:** https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant
- **100% Register Compatibility:** All registers exactly taken over
- **Extended Functionality:** Dynamic configuration added

## 🙏 Acknowledgments

### 🏆 mkaiser - The Original Pioneer
This template is built upon the **outstanding work of mkaiser** and their comprehensive Sungrow SHx Modbus implementation. Their dedication to reverse-engineering and documenting the Sungrow Modbus protocol has made this integration possible.

**Key Contributions:**
- **Complete Register Mapping:** All 36 Sungrow SHx models documented
- **Reverse Engineering:** Extensive work to understand undocumented registers
- **Community Support:** Ongoing maintenance and support for the Home Assistant community
- **Documentation:** Detailed comments and explanations for each register

### 🌟 Community Contributions
Special thanks to the **photovoltaikforum.com** and **forum.iobroker.net** communities for their collaborative reverse-engineering efforts, particularly for:
- **Undocumented Sensors:** Battery charging/discharging start power registers
- **Firmware Compatibility:** Understanding differences between firmware versions
- **Error Handling:** meter, load, and export power raw registers use `nan_value: 0x7FFFFFFF` (state `unknown`)
- **Real-world Testing:** Validation across different inverter models

### 🔗 Original Repository
- **GitHub:** https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant
- **License:** Please check the original repository for licensing information
- **Support:** For issues specific to the original implementation, please refer to mkaiser's repository
