# Home Assistant Modbus Manager

> **⚠️ Use at your own risk**
> This integration interacts with real devices and control registers. Please validate behavior in your environment before relying on it in production.

A modular, template-based Modbus Manager for Home Assistant with predefined device templates for popular energy devices.

## 📦 Installation

### Using HACS (Recommended)

1. **Install HACS** (if not already installed):
   - Go to [HACS](https://hacs.xyz/) and follow the installation instructions
   - Restart Home Assistant after installation

2. **Add this repository to HACS**:
   - Open HACS in your Home Assistant sidebar
   - Go to **Integrations**
   - Click the three dots menu (⋮) in the top right
   - Select **Custom repositories**
   - Add repository URL: `https://github.com/TCzerny/ha-modbus-manager`
   - Set category to **Integration**
   - Click **Add**

3. **Install the integration**:
   - Search for "Modbus Manager" in HACS Integrations
   - Click **Install**
   - Restart Home Assistant

4. **Add the integration**:
   - Go to **Settings** → **Devices & Services**
   - Click **Add Integration**
   - Search for "Modbus Manager"
   - Follow the configuration wizard (YAML template, **Generic Device**, or Combined Device)

### Manual Installation

1. **Download the latest release** from the [Releases page](https://github.com/TCzerny/ha-modbus-manager/releases)

2. **Copy the integration**:
   - Extract the downloaded file
   - Copy the `modbus_manager` folder to your `custom_components` directory
   - Your structure should look like: `config/custom_components/modbus_manager/`

3. **Restart Home Assistant**

4. **Add the integration**:
   - Go to **Settings** → **Devices & Services**
   - Click **Add Integration**
   - Search for "Modbus Manager"
   - Follow the configuration wizard (YAML template, **Generic Device**, or Combined Device)

## 🗑️ Removing the integration

Deleting the integration in Home Assistant is enough. Nothing on the Modbus device has to change.

To drop one device from a hub that has two or more, open the hub, choose **Configure**, then **Remove device**, pick the device, and confirm. The last device stays until you delete the hub. See [Services](docs/SERVICES.md).

To delete a hub or a Combined Device, open **Settings** → **Devices & Services**, select Modbus Manager, and delete that config entry. Deleting a Combined Device leaves its two source hubs in place.

Recorder history stays on the old `entity_id`. Deleting the entry does not delete that history by itself.

To remove the integration files, open HACS, go to **Integrations**, open Modbus Manager, choose **Uninstall**, and restart Home Assistant.

## 🚀 Features

- **Predefined Device Templates**: Ready-to-use templates for popular devices
- **Template-based Configuration**: Devices are defined via YAML templates
- **Multi-Step Configuration Flow**: Intuitive step-by-step device setup
- **Dynamic Template Configuration**: Automatic sensor filtering based on device parameters
- **Model Selection**: Automatic configuration based on device model selection
- **Calculated Sensors**: Template-based calculations with Jinja2
- **Options Flow**: Post-configuration via the UI
- **Template Reload**: Update templates without losing configuration
- **Modular Architecture**: Easily extensible for new device types
- **Home Assistant Integration**: Fully integrated into the HA UI
- **Entity ID strategy**: Per-device choice of HA–generated or legacy forced `entity_id`s; calculated templates can use **`[[mm:…]]`** registry references (see [Entity ID strategy & `[[mm:…]]`](docs/ENTITY_ID_STRATEGY.md))
- **Cross-hub Combined Device** (since **1.0.11**): Optional virtual entry linking two hubs (e.g. Sungrow inverter + iHomeManager) for aggregated metrics and house-level consumed energy — see [Combined Device](docs/README_Combined_Device.md)
- **Generic Device (PoC)**: Configure an unknown Modbus device in the UI (**Create a generic device** or **Add device**). Options: add / edit / remove registers, **map** / **flags** / select **options**, **translation_key**, **enabled_by_default**, YAML export. See [Generic Device](docs/README_generic_device.md).

## 🔌 Supported Devices

### ✅ Supported
- **[Sungrow SHx Series](docs/README_sungrow_shx_dynamic.md)** – All 36 SHx models, MPPT, strings, phases, battery, meters (DTSU666)
- **[Sungrow SG Series](docs/README_sungrow_sg_dynamic.md)** – SG3.0RS–SG10RS, SG3.0RT–SG6.0RT
- **[Sungrow SBR Battery](docs/README_sungrow_sbr_battery.md)** – SBR064–SBR256 (field tested)
- **[Sungrow SBH Battery](docs/README_sungrow_sbr_battery.md)** – SBH100–SBH400 base pack (10710–10747); community-tested on WiNet-S/LAN — cell diagnostics (10756+) depend on connection path; see docs
- **[Solvis SC2/SC3](docs/README_solvis_sc3.md)** – Heating controller, temperature sensors, pump controls
- **[Compleo eBox Professional](docs/README_compleo_ebox_professional.md)** – EV charger, 3-phase charging
- **[Victron EV Charging Station](docs/README_victron_ev_charging_station.md)** – EV Charging Station & EV Charging Station NS, Modbus TCP (register list v3.8)
- **[Sungrow AC011E Wallbox](docs/README_sungrow_ac011e_wallbox.md)** – EV wallbox (AC007-00, AC011E-01, AC22E-01); [connection with/without iHM](docs/README_sungrow_wallbox_connection.md)
- **[Sungrow iHomeManager EMS](docs/README_iHomeManager.md)** – Standalone EMS (unit **247**, TCP **502/503**); Combined Device with inverter; EV charger via **`charger_enabled`**
- **[Generic Modbus Device](docs/README_generic_device.md)** – UI register map for unsupported hardware (PoC); hub **Configure** options and YAML export

### ⚠️ Needs Testing
*Template and register map present; limited or no field validation on real hardware — please report issues.*

- **[Heidelberg Energy Control](docs/README_heidelberg_energy_control.md)** – EV charger (Modbus RTU via proxy)
- **[AEFA EVSE](docs/README_aefa_evse.md)** – EV charger (Modbus TCP). Tested with Greenlight EVB07 and EVE03
- **[KEBA KeContact P30 / P40](docs/README_keba_kecontact.md)** – Read-only Modbus TCP monitoring; P30 c-/x-series and P40/P40 Pro, firmware-dependent energy scaling
- **[BYD Battery Box](docs/README_byd_battery_box.md)** – HVS/HVM/HVL/LVS series
- **[Fronius GEN24](docs/README_fronius_dynamic.md)** – SunSpec-capable
- **[Growatt MIN/MOD/MAX](docs/README_growatt_min_mod_max_dynamic.md)** – Inverter template
- **[SMA Sunny Tripower/Boy](docs/README_sma_dynamic.md)** – SMA inverter template
- **[SolaX Inverter](docs/README_solax_dynamic.md)** – GEN2–GEN6 dynamic template
- **[KOSTAL PLENTICORE G3](docs/README_kostal_plenticore_g3.md)** – Modbus TCP monitoring (PV, AC, battery, meter, energy) plus optional external battery control with cyclic writes; validated on PLENTICORE G3 M FW 3.07.03
- **[KOSTAL Smart Energy Meter](docs/README_kostal_smart_energy_meter.md)** – KSEM G1/G2, read-only Modbus TCP (grid, phases, energy, KOSTAL energy flow); validated on KSEM G2 FW 2.7.2

### 🔮 Future Support
- **Kostal** (Piko, Plenticore plus G2; battery controls for PLENTICORE G3)
- **Victron** (other products, e.g. MultiPlus, Quattro — **EV Charging Station** is [supported](docs/README_victron_ev_charging_station.md) above)

## 🔧 Installation

1. **Clone Repository**:
   ```bash
   git clone https://github.com/TCzerny/ha-modbus-manager.git
   cd ha-modbus-manager
   ```

2. **Copy to Home Assistant**:
   ```bash
   cp -r custom_components/modbus_manager /path/to/homeassistant/config/custom_components/
   ```

3. **Restart Home Assistant**

4. **Add Integration**: Configuration → Integrations → Add "Modbus Manager"


## 🧪 Usage

### 1. Add Device Template

1. **Open Home Assistant** → Configuration → Integrations
2. **Click "Add Integration"** → "Modbus Manager"
3. **Select your device template** → Choose the device template you like to add
4. **Configure connection** (Step 1):
   - **Host**: Device IP address
   - **Port**: Modbus port (usually 502)
   - **Slave ID**: Modbus slave address
   - **Timeout**: Connection timeout (default: 5s)
   - **Delay**: Delay between operations (default: 0ms)
   - **Message Wait**: Wait time between requests (default: 100ms)
5. **Configure device parameters** (Step 2):
   - **Dynamic Templates**: Configure phases, MPPT, strings, battery, firmware, connection type
   - **Model Selection**: Select device model for automatic configuration
   - **Battery Configuration**: Choose battery type and slave ID if applicable

### 2. Configure Dashboard

Dashboard examples are available in the [Dashboard Examples](Dashboard-Examples/README.md) folder:

- **Battery Dashboards**: Comprehensive battery monitoring with balancing analysis, module details, and advanced metrics
- **PV Dashboards**: PV inverter monitoring with MPPT analysis, energy flow, and statistics

All examples are available in multiple versions:
- **Standard**: Uses built-in Home Assistant cards (no custom cards required)
- **Mushroom**: Enhanced UI with Mushroom Cards (requires HACS installation)
- **Simple**: Minimal version with only essential cards

See the [Dashboard Examples README](Dashboard-Examples/README.md) for installation instructions and customization options.

## 📊 Available Templates

**Device-specific** register and model documentation lives in [`docs/`](docs/) (linked from the [Wiki home](https://github.com/TCzerny/ha-modbus-manager/wiki) and below). **General** guides and the **template YAML reference** are on the [GitHub Wiki](https://github.com/TCzerny/ha-modbus-manager/wiki).

## 🚧 Known Issues

### Offline Devices
- If the Modbus host is unreachable, entities show as **unavailable** (standard HA behavior).
- Home Assistant’s Modbus hub retries the TCP connection every 60 seconds (Core behavior).

## 🤝 Contributing

Full workflow (fork, layout, documentation, PRs, testing): **[Contributing (GitHub Wiki)](https://github.com/TCzerny/ha-modbus-manager/wiki/Contributing)**.

Template YAML (fields, types, dynamic config, examples): **[Template Reference (Wiki)](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference)**.

The repo file [`CONTRIBUTING.md`](CONTRIBUTING.md) is a short entry point with the same links.

## 📚 Documentation

- **[GitHub Wiki](https://github.com/TCzerny/ha-modbus-manager/wiki)** — User guide, template YAML reference, capabilities, migrations. **Device-specific** register and model docs live only in this repo (`docs/README_*.md` below).
- **[Template reference (Wiki)](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference)** — Full YAML template documentation
- **[docs/SERVICES.md](docs/SERVICES.md)** — Integration services reference
- **[Sungrow SHx Dynamic](docs/README_sungrow_shx_dynamic.md)** - Complete dynamic template documentation
- **[Sungrow SG Dynamic](docs/README_sungrow_sg_dynamic.md)** - Dynamic SG template documentation
- **[Sungrow iHomeManager](docs/README_iHomeManager.md)** - iHomeManager register documentation
- **[Cross-hub Combined Device](docs/README_Combined_Device.md)** - Inverter + iHomeManager / dual-inverter aggregation (1.0.11+)
- **[Generic Device](docs/README_generic_device.md)** — UI register map, hub options (add/edit/remove, map/flags, YAML export; PoC, Discussion #100)
- **[Sungrow SBR Battery](docs/README_sungrow_sbr_battery.md)** - SBR battery template
- **[Solvis SC3](docs/README_solvis_sc3.md)** - Solvis SC2/SC3 template
- **[Compleo eBox Professional](docs/README_compleo_ebox_professional.md)** - EV charger template
- **[Victron EV Charging Station](docs/README_victron_ev_charging_station.md)** - Victron EVCS / EVCS NS (Modbus TCP)
- **[Sungrow AC011E Wallbox](docs/README_sungrow_ac011e_wallbox.md)** - EV wallbox template (AC007, AC011E, AC22E)
- **[Sungrow AC wallbox connection](docs/README_sungrow_wallbox_connection.md)** - inverter LAN proxy `33540` only; full `21xxx` via WiNet forwarding or charger LAN TLS `:516` / unit 248 (HA 2026.9+); iHM (`charger_enabled`; no second TLS client while iHM holds `:516`)
- **[Heidelberg Energy Control](docs/README_heidelberg_energy_control.md)** - EV charger (Modbus RTU via proxy)
- **[AEFA EVSE](docs/README_aefa_evse.md)** - EV charger (Modbus TCP; needs testing). Tested with Greenlight EVB07 and EVE03
- **[BYD Battery Box](docs/README_byd_battery_box.md)** - BYD Battery-Box template (BETA)
- **[Fronius GEN24 Dynamic](docs/README_fronius_dynamic.md)** - Fronius GEN24 template (BETA)
- **[Growatt MIN/MOD/MAX Dynamic](docs/README_growatt_min_mod_max_dynamic.md)** - Growatt template (BETA)
- **[SMA Dynamic](docs/README_sma_dynamic.md)** - SMA Sunny Tripower/Boy template (BETA)
- **[SolaX Dynamic](docs/README_solax_dynamic.md)** - SolaX inverter template (BETA)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Home Assistant Community** for the great platform
- **Device Manufacturers** for Modbus documentation
- **Community Contributors** for device testing
- **[Christoph Berliner](https://github.com/Styx85)** ([@Styx85](https://github.com/Styx85)) for the read-only **KOSTAL PLENTICORE G3** and **KOSTAL Smart Energy Meter** templates, energy-meter firmware on the device page, the SHx protocol version option, and cyclic writes (`keepalive`) ([PR #141](https://github.com/TCzerny/ha-modbus-manager/pull/141), [#143](https://github.com/TCzerny/ha-modbus-manager/pull/143), [#142](https://github.com/TCzerny/ha-modbus-manager/pull/142), [#131](https://github.com/TCzerny/ha-modbus-manager/pull/131), [#147](https://github.com/TCzerny/ha-modbus-manager/pull/147))
- **[silviopen](https://github.com/silviopen)** ([@silviopen](https://github.com/silviopen)) for the Italian translation ([PR #148](https://github.com/TCzerny/ha-modbus-manager/pull/148))
- **[zerox86](https://github.com/zerox86)** ([@zerox86](https://github.com/zerox86)) for the SHx invalid-value sentinel report ([#146](https://github.com/TCzerny/ha-modbus-manager/issues/146))
- **[7weazel7](https://github.com/7weazel7)** ([@7weazel7](https://github.com/7weazel7)) for the **Pichler LG ES2020**, **Inepro PRO380-Mod**, and **KEBA KeContact P30/P40** templates, entity-name translations, and optimizer read groups ([PR #106](https://github.com/TCzerny/ha-modbus-manager/pull/106), [#108](https://github.com/TCzerny/ha-modbus-manager/pull/108), [#104](https://github.com/TCzerny/ha-modbus-manager/pull/104), [#105](https://github.com/TCzerny/ha-modbus-manager/pull/105), [#121](https://github.com/TCzerny/ha-modbus-manager/pull/121), [#128](https://github.com/TCzerny/ha-modbus-manager/pull/128))
- **[IDavinciCode](https://github.com/IDavinciCode)** ([@IDavinciCode](https://github.com/IDavinciCode)) for first-refresh coordinator interval groups ([PR #117](https://github.com/TCzerny/ha-modbus-manager/pull/117))
- **[Ilia Sotnikov](https://github.com/hostcc)** ([@hostcc](https://github.com/hostcc)) for hex string sensors, Core FC16 scalar writes, template icons on controls, and the **AEFA EVSE** template ([PR #101](https://github.com/TCzerny/ha-modbus-manager/pull/101), [#99](https://github.com/TCzerny/ha-modbus-manager/pull/99), [#125](https://github.com/TCzerny/ha-modbus-manager/pull/125), [#130](https://github.com/TCzerny/ha-modbus-manager/pull/130))
- **[Aurimas Navardauskas](https://github.com/AurimasNav)** ([@AurimasNav](https://github.com/AurimasNav)) for the iHomeManager Output Type scale report ([#90](https://github.com/TCzerny/ha-modbus-manager/issues/90))
- **[CaneTLOTW](https://github.com/CaneTLOTW)** ([@CaneTLOTW](https://github.com/CaneTLOTW)) for SH20T + SBH WiNet-S field logs ([#77](https://github.com/TCzerny/ha-modbus-manager/issues/77))
- **[Sean Lanigan](https://github.com/seanlano)** ([@seanlano](https://github.com/seanlano)) for the **Victron EV Charging Station** template ([PR #45](https://github.com/TCzerny/ha-modbus-manager/pull/45))
- **[Jam3s97](https://github.com/Jam3s97)** ([@Jam3s97](https://github.com/Jam3s97)) for **Sungrow SH*RS register mapping**, the RS485 connection type, and related SHx fixes ([#82](https://github.com/TCzerny/ha-modbus-manager/issues/82), [PR #87](https://github.com/TCzerny/ha-modbus-manager/pull/87), [#68](https://github.com/TCzerny/ha-modbus-manager/pull/68), [#69](https://github.com/TCzerny/ha-modbus-manager/pull/69), [#71](https://github.com/TCzerny/ha-modbus-manager/pull/71), [#73](https://github.com/TCzerny/ha-modbus-manager/pull/73), [#88](https://github.com/TCzerny/ha-modbus-manager/pull/88))
- **[tfnico](https://github.com/tfnico)** ([@tfnico](https://github.com/tfnico)) for Sungrow AC011E calculated sensors ([PR #59](https://github.com/TCzerny/ha-modbus-manager/pull/59))
- **[sikelo83](https://github.com/sikelo83)** ([@sikelo83](https://github.com/sikelo83)) for Sungrow SG10RT sensors ([PR #48](https://github.com/TCzerny/ha-modbus-manager/pull/48))
- **[Florian Lindner](https://github.com/floli)** ([@floli](https://github.com/floli)) for dashboard PREFIX_INVERTER / PREFIX_BATTERY ([PR #49](https://github.com/TCzerny/ha-modbus-manager/pull/49))
- **[Vladislav Bespalov](https://github.com/goranach)** ([@goranach](https://github.com/goranach)) for `entity_category`, `force_update`, and related entity options ([PR #39](https://github.com/TCzerny/ha-modbus-manager/pull/39), [#35](https://github.com/TCzerny/ha-modbus-manager/pull/35), [#12](https://github.com/TCzerny/ha-modbus-manager/pull/12), [#4](https://github.com/TCzerny/ha-modbus-manager/pull/4), [#42](https://github.com/TCzerny/ha-modbus-manager/pull/42))
- **[mkaiser](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant)** for the outstanding Sungrow SHx Modbus implementation
- **photovoltaikforum.com** and **forum.iobroker.net** communities for reverse-engineering efforts

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/TCzerny/ha-modbus-manager/issues)
- **Discussions**: [GitHub Discussions](https://github.com/TCzerny/ha-modbus-manager/discussions)
- **Wiki**: [GitHub Wiki](https://github.com/TCzerny/ha-modbus-manager/wiki)

---
