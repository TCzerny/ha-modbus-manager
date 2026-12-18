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

### Development

Contributors use the VS Code devcontainer ([Development environment](docs/DEVELOPMENT.md)): `scripts/setup` on first build, then `scripts/develop` for Home Assistant and `scripts/pytest.sh` for tests.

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
- **[AEFA EVSE](docs/README_aefa_evse.md)** – EV charger (Modbus TCP). Field checks: Greenlight EVB07, EVE03, and GS22ECO (Honors, Hungary; use a longer timeout and message wait, [discussion #158](https://github.com/TCzerny/ha-modbus-manager/discussions/158)). Other faceplates on the same map are not validated

### ⚠️ Needs Testing
*Template and register map present; limited or no field validation on real hardware — please report issues.*

- **[Heidelberg Energy Control](docs/README_heidelberg_energy_control.md)** – EV charger (Modbus RTU via proxy)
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

### 1. Add a device

**Settings** → **Devices & Services** → **Add Integration** → **Modbus Manager**. The first screen has no fields. It offers **Identify a device**, **Choose a template myself**, **Create a generic device**, or **Combined Device**. Serial RTU is not identified on the detect form; pick a template instead. A hub is stored only after one register read succeeds.

#### Test connection and first readings

When adding a hub manually using a template or generic registers, you can choose how to start polling after a successful register read.

- **Reuse test connection for polling** keeps the connection open during setup on Home Assistant 2026.9 and newer. Enable it for gateways that reject a second connection. It takes priority over the wait setting.
- **Wait before reconnecting (seconds)** closes the test connection and waits 0–600 seconds before setup continues. You can cancel the wait. This setting only affects initial setup.

Both options default to off or zero. If the read fails, correct the connection details and retry. The form retains your values until you close the setup flow.

#### Identify a device

Host and port come from the device or your router. The other values are offered and stored as offered if you leave them.

- **IP address**: required. Empty is rejected.
- **Modbus TCP port**: offered as `502`.
- **Modbus connection type**: offered as TCP. The other choice is RTU over TCP.
- **TLS**: offered off, and only on Home Assistant 2026.9 or newer.
- **Timeout**: offered as `3` seconds.
- **Delay**: offered as `0` seconds.
- **Wait between requests**: offered as `100` milliseconds.
- **Fast / Medium / Slow poll group**: offered as `10` / `30` / `600` seconds. Each must be from 1 to 3600.

A miss opens the template picker. A hit asks you to confirm. Leaving the offered values stores the probe:

- **Device template**: the matched YAML template. You can pick another.
- **Device prefix**: the template's `default_prefix`, or `device`. It must be unique. `unique_id` is not chosen here.
- **Modbus slave ID**: the slave the probe answered.
- **Model**: the probed model, or the first model in the template. Omitted when the template has no model list.
- **Battery slave ID** and **wallbox slave ID**: only when the probe found them. Leaving them stores those slave ids.
- **Connection type**: LAN, WiNet-S, or RS485 when the template defines it. This is the path, not TCP versus RTU. Leaving it stores the probed path, or the template default.
- **Choose a template myself**: offered off. Tick it and the match is discarded.

#### Choose a template myself

- **Device category**: the categories that have a YAML template. One category skips this screen.
- **Manufacturer — model**: templates in that category. One template skips this screen.

A template with `dynamic_config` then uses the connection form. A template without it uses the device form. A simple template asks only for:

- **Device prefix**: the template `default_prefix`, or `device`.
- **Name**: optional. Left empty, no extra name is stored.

The device form for a normal template, when you leave the offered values:

- **Device prefix**: template `default_prefix`, or `device`.
- **IP address**: empty until you type the address from the device or the router.
- **Port** `502`, **slave ID** from the template or `1`, **connection type** TCP, **TLS** off when shown, **timeout** `3`, **delay** `0`, **wait** `100` ms, **delay after writes** `500` ms (`0` turns it off), **Fast / Medium / Slow** `10` / `30` / `600`.

The connection form used by dynamic templates is the same list, and the prefix is prefilled from the template (`SG` when the template has none, `GEN` for a generic device). Slave ID uses the template `default_slave_id` or `1`.

**Select model** is its own screen when the template lists models and detection did not already pick one. It opens on the first model. Leaving it stores that model. Phases, MPPT count, and string count are then taken from the model and are not asked again.

**Device options** are the template `dynamic_config` rows. Each opens on the template default, or on the probed value when detection already found it. Leaving the offered value stores that default. A row the template does not define is not asked. Phases, MPPT, and strings are hidden when a model list defines them. Battery configuration is hidden here for a PV inverter; that question comes next. Battery slave ID is not on this screen.

Rows a template can show: charging connector, RFID, phase switching, model, phases, MPPT trackers, strings, modules, maximum current, connectors, connection type, firmware profile, battery configuration, dual-channel meter, battery registers, channel 2, charger, charger phases, charger region, protocol version, meter type, wallbox, heating circuits 2 and 3, solar, heat pump, PV2Heat, heat meter, entity IDs without prefix, entity ID strategy, preheater, post-heating/cooling, display, and the SunSpec model 103, 160, and 124 start addresses. Entity ID strategy does not change `unique_id`.

**Battery available** is asked for a PV inverter whose template has a battery section. It opens off, or on when the probe already found a battery slave. Off stores no battery. On continues. On WiNet, unless the probe found an SBR pack, On stores a standard battery and skips the template list.

**Battery template** has no default; pick one. `Other` stores a battery with no template. A real template then asks:

- **Battery prefix**: the template `default_prefix`, or `SBR`.
- **Battery slave ID**: the template default, otherwise `200` on LAN or RS485 and `2` on WiNet-S.
- **Battery model**: the first model, when the template lists models. Leaving it stores that model and its module count.
- **Number of battery modules**: offered as `1` when there is no model list.

#### Create a generic device

Uses the connection form above (prefix offered as `GEN`). Then one register at a time. Holding and input only. **Entity type** opens on sensor. Leaving the later **Next** value on **Create hub** stores the rows collected so far. The register fields match **Configuration options → Generic device — registers**, with no stored row yet, so the offered default is what is saved:

- **unique_id**, **display name**, and **Modbus address** have no default. You take them from the device manual. `unique_id` is the history key.
- **Register type** holding, **data type** `uint16`, **poll group** Fast, **entity category** empty, **icon**, **mm_group**, and **translation key** empty, **enabled by default** on.
- Extras, only when that type needs them: **scale** `1`, **offset** `0`, **precision** `2`, **unit**, **device class**, and **state class** empty, **force update** off, **never resets** off, **bitmask** and **bit position** empty, **map** and **flags** empty, **byte order** `big`, **word swap** `none`, **count** empty, **encoding** `utf-8`, **max length** empty, **read** and **write function code** empty, **minimum** `0`, **maximum** `100`, **step** `1`, **ON write** `1`, **OFF write** `0`, **ON** and **OFF state** empty, **button press** `1`, **options** empty until you fill a select.

An empty optional number keeps no value. An empty text field stores an empty string.

#### Combined Device

Needs two hubs already set up. It opens no Modbus socket. Leaving the offered values joins the first two hubs in the list.

- **Source entry A**: the first existing hub.
- **Source entry B**: the second existing hub. The same hub twice is rejected.
- **Combined prefix**: the two hub names joined with `_`. It must be unique. `unique_id` is `combined_{entry}_{entry}` and is not a field.

### 2. Configure Dashboard

Dashboard examples are available in the [Dashboard Examples](Dashboard-Examples/README.md) folder:

- **Battery Dashboards**: Comprehensive battery monitoring with balancing analysis, module details, and advanced metrics
- **PV Dashboards**: PV inverter monitoring with MPPT analysis, energy flow, and statistics

All examples are available in multiple versions:
- **Standard**: Uses built-in Home Assistant cards (no custom cards required)
- **Mushroom**: Enhanced UI with Mushroom Cards (requires HACS installation)
- **Simple**: Minimal version with only essential cards

See the [Dashboard Examples README](Dashboard-Examples/README.md) for installation instructions and customization options.

## ⚙️ Configuration options

Open the hub and choose **Configure**. A **Combined Device** has no options flow. Home Assistant closes that screen and tells you to change the host and port on the two source hubs.

The menu only lists rows that apply to this hub. Each form opens with the stored value filled in. Submitting that value keeps it. A field the template does not show is left unchanged. `unique_id` is not rewritten by these forms.

### Connection

Shown on every hub. Serial RTU is not switched to TCP on this screen. **Modbus connection type** is shown only for TCP and RTU over TCP. **TLS** is shown only on Home Assistant 2026.9 and newer.

- **Modbus connection type**: TCP or RTU over TCP. Opens filled. Submitting the shown choice keeps it. Not shown for serial.
- **TLS**: wraps this TCP connection in TLS. Opens with the stored checkbox. Submitting it keeps that choice. Not shown when Core cannot open a TLS unit.
- **Host**: IP address or hostname, stored on the hub. An empty host is rejected and the stored host stays.
- **Port**: TCP port, stored on the hub. A value that is not a number is rejected and the stored port stays.
- **Timeout**: seconds to wait for a reply, stored in options. Opens with the stored seconds (default 3). Submitting that number keeps it.
- **Delay**: seconds between requests, stored in options. Opens with the stored seconds (default 0). Submitting that number keeps it.
- **Wait between requests**: pause between frames, in milliseconds, stored in options. Opens with the stored value (default 100). Submitting it keeps it.
- **Delay after control writes**: milliseconds to wait after a write before the next poll, stored in options. `0` turns it off. Opens with the stored value (default 500). Submitting it keeps it.
- **Fast poll group**, **Medium poll group**, **Slow poll group**: seconds between polls for that group, stored in options. Each is from 1 to 3600 and opens with the stored seconds. Submitting those numbers keeps them. A group that is missing from the submit keeps its stored seconds.

Changing host or port also reloads a Combined Device that uses this hub.

### Inverter

Shown when the hub has an inverter. Several inverters start with **Device**, a list of stored device ids. Picking one does not change the id. The edit form then has:

- **Device prefix**: entity name prefix on this device. Opens with the stored prefix. An empty prefix is stored as empty. `unique_id` stays.
- **Slave ID**: Modbus unit id on this device. Opens with the stored id. Submitting it keeps it.
- **Select model**: shown when the template lists models. Opens with the stored model, or the first model if the stored one is not in the list. Submitting the shown model keeps it.

Further rows come from the template `dynamic_config`. Each opens with the stored value, or the template default when nothing is stored. If the template does not define the row, the stored value stays. Tunables are stored in options. Firmware and connection type stay on the device record.

- **Phases**, **MPPT trackers**, **strings**, **modules**: how many of each are installed. Controls which registers are exposed.
- **Register mapping (firmware profile)** and **connection type**: which register map and path (LAN, WiNet, and so on) this device uses.
- **Meter type**, **wallbox connected**, **channel 2**, **charger enabled**, **charger phases**, **charger region**, **protocol version**: which meter, wallbox, or charger registers are included.
- **Battery configuration** and **battery slave ID**: how the inverter treats a battery, and that battery's unit id. Hidden when this hub already has a separate battery device. WiNet only offers the battery choices that connection allows.
- **Entity IDs without prefix** and **entity ID strategy**: how the `entity_id` is built. `unique_id` stays.

### Device

Shown for a heating controller, wallbox, or energy manager that is not the inverter or the battery. Same prefix, slave, and model rules as **Inverter**. The template adds only the rows it defines. Each opens filled. A row that is not on the form keeps its stored value.

- **Charging connector**, **RFID**, **phase switching registers**, **display**: charger hardware and what the screen shows.
- **Heating circuit 2**, **heating circuit 3**, **solar**, **heat pump**, **PV2Heat**, **heat meter**: which optional register blocks are read.
- **Integrated preheater** and **external post-heating/cooling**: equipment attached to the controller.
- **Register mapping**, **connection type**, **entity ID strategy**: same meaning as on the inverter. `unique_id` stays.

### Battery

Shown when the hub has a battery device. Several batteries start with the same **Device** picker. The edit form uses the same prefix, slave, and model rules.

- **Modules**, **register mapping**, **battery configuration**, **entity ID strategy**: same meaning as on the inverter, for this pack. Each opens filled. A row the template does not show keeps its stored value. `unique_id` stays.

### Battery template

Shown when the hub has an inverter or a battery. **Battery selection** lists `None`, each battery template this connection allows, and `Other`. It opens with the current pack. `None` or `Other` stores that choice and does not ask for more fields. A template continues to:

- **Battery prefix**: name prefix for the pack. Opens with the stored prefix, or the template default. An empty prefix is stored as empty. A prefix already used by another device is rejected and the stored prefix stays.
- **Battery slave ID**: unit id of the pack. Opens with the stored id, otherwise 200 on LAN or RS485 and 2 on WiNet-S. Submitting it keeps it.
- **Battery model**: shown when the template lists models. Opens with the stored model. Submitting the shown model keeps it.
- **Number of battery modules**: shown when the template has no model list. Opens with the stored count, or 1. Submitting it keeps it.

### Reload register templates

Shown when the hub has at least one YAML template. The screen has no fields. It lists each template and its version. Submit reloads those maps and the hub. A generic device is not in this list. If nothing can be loaded, the flow stops and the stored maps stay.

### Generic device — registers

Shown when the hub has a generic device. Several generic devices start with **Device**. That pick does not change the id.

**Next** is `Save`, `Add`, `Edit`, or `Remove`. It opens on `Save`. Save writes the draft and reloads. Cancel is not a field: leave the flow and the stored registers stay.

**Edit** or **Remove** asks for **Entity (unique_id)**. The id is the history key and is not edited here. The last register cannot be removed.

**Remove** has **Remove from this device**. Leave it unticked and the register stays in the draft. Tick it and the row leaves the draft. The entity registry row is not deleted.

**Add** asks for **Entity type** (sensor, binary sensor, number, select, switch, button, or text). It opens on sensor.

**Register** (add or edit):

- **unique_id**: only when adding. Required. A duplicate on this device is rejected. On edit the id is locked, so history stays on the same id.
- **Display name**, **Modbus address**, **register type** (holding or input), **data type**: required. They open with the stored row when editing. Submitting them keeps those values.
- **Poll group**: Fast, Medium, or Slow. Opens with the stored group. Submitting it keeps it.
- **Entity category**: normal, diagnostic, or config. Opens with the stored category. An empty category stays empty if that is what is stored.
- **Icon**, **mm_group**, **translation key**: optional text. Open with the stored text. An empty box saves an empty value.
- **Enabled by default**: opens with the stored checkbox, or on when nothing is stored. Submitting it keeps that choice.

**Register extras** depend on the entity type and data type. A field that is not on this screen keeps the stored value. Optional numbers with no stored value can be left empty, and the stored value stays. Fields that open with a number save the number you submit.

- **Scale** (default 1), **offset** (default 0), **precision** (default 2), **unit**, **device class**, **state class**, **force update**: numeric registers.
- **Never resets**: sensors only.
- **Bitmask** and **bit position**: 16-bit values and binary sensors. Empty keeps the stored value.
- **Map** and **flags**: numeric sensors. One comma-separated line. An empty box saves an empty map.
- **Byte order** and **word swap**: 32-bit and wider values, and strings. Open with the stored order, or big / none.
- **Register count**: wide values and text. Empty keeps the stored count.
- **String encoding** and **max length**: strings and text. Encoding opens as `utf-8`.
- **Read function code** (3 or 4): sensor, binary sensor, and number. Empty keeps the stored code.
- **Write function code** (6 or 16): number, switch, button, select, and text. Empty keeps the stored code.
- **Minimum** (default 0), **maximum** (default 100), **step** (default 1): number.
- **ON write value** (default 1), **OFF write value** (default 0), **ON state value**, **OFF state value**: switch. Empty state values keep the stored value.
- **Button press value** (default 1): button.
- **Options**: select, required, one comma-separated line. Opens with the stored options.

Save on the register list writes the draft onto the device and reloads the hub.

### Generic device — export YAML

Shown when the hub has a generic device. Several devices start with **Device**. The pick does not change the id. The next screen has no fields: **Write YAML and notify** writes the template under `config/modbus_manager/templates/` and posts a download link that lasts one hour. **Cancel** changes nothing. **Done** returns to the menu after a successful write.

### Remove device

Shown only when the hub has two or more devices. The last device cannot be removed.

- **Device**: which device to drop. Opens as a list. The id is not edited.
- **Remove this device from the hub**: must be ticked. Leave it unticked and the device stays. Tick it and that device is removed from the hub and from the device registry. Other devices and Combined Device entries stay. Recorder history is not deleted by this step.

## Data updates

Modbus Manager polls. The devices do not push register values.

The hub coordinator reads the device. Each register belongs to Fast, Medium, or Slow. The register’s `scan_group` picks the group. A register with no `scan_group` uses Medium. Defaults are Fast 10 seconds, Medium 30 seconds, and Slow 600 seconds. Change the three intervals in the hub options. Each value is from 1 to 3600 seconds.

The coordinator wakes when the next group is due. It does not read every register on every wake.

A Combined Device does no Modbus I/O. It refreshes from the two source hubs every 5 seconds.

On Home Assistant 2026.9 and newer, a dropped link reconnects on the next read. The config entry is not reloaded. On older Home Assistant, the hub retries the connection.

Shorter intervals mean more traffic on the bus. Some devices need a longer timeout or message wait.

Cyclic writes for controls that time out on the device are separate from polling. See [Cyclic writes](docs/KEEPALIVE.md).

`read_group` is a Modbus transaction boundary. It does not set the poll interval. See [Template read groups](docs/TEMPLATE_READ_GROUPS.md).

## Examples

Use a sensor or switch from this integration in an automation. Create the automation under **Settings** → **Automations & scenes**. Replace the entity id with the one on your device page. The default Sungrow prefix `SG` gives `sensor.sg_daily_pv_generation`. Daily PV generation is on the Slow group, so the trigger can lag by up to that interval.

### Notify when daily PV generation reaches 10 kWh

- **Trigger**: Numeric state of daily PV generation above 10
- **Condition**: The same sensor is neither unavailable nor unknown
- **Action**: Create a persistent notification

```yaml
alias: Notify when daily PV generation reaches 10 kWh
triggers:
  - trigger: numeric_state
    entity_id: sensor.sg_daily_pv_generation
    above: 10
conditions:
  - condition: template
    value_template: "{{ states('sensor.sg_daily_pv_generation') not in ['unavailable', 'unknown'] }}"
actions:
  - action: persistent_notification.create
    data:
      title: Daily PV generation
      message: Daily PV generation reached 10 kWh.
```

Dashboard samples stay in [Dashboard Examples](Dashboard-Examples/README.md). Those files are Lovelace cards, not automations.

## 📊 Available Templates

**Device-specific** register and model documentation lives in [`docs/`](docs/) (linked from the [Wiki home](https://github.com/TCzerny/ha-modbus-manager/wiki) and below). **General** guides and the **template YAML reference** are on the [GitHub Wiki](https://github.com/TCzerny/ha-modbus-manager/wiki).

## Known limitations

These are limits of the integration or of the device path. Bugs belong in the [issue tracker](https://github.com/TCzerny/ha-modbus-manager/issues).

- Home Assistant 2025.4.0 is the minimum. See `hacs.json`.
- Several units on one host and port share one TCP session. A second client on the same gateway can fail. Enable **Reuse test connection for polling** when the gateway rejects a second connection.
- On Home Assistant 2026.9 and newer, FC43 identification uses a temporary unit on that shared link. It does not open a second session.
- WiNet-S often allows one TCP client. Path limits for a device stay on that device page, for example [Sungrow SHx](docs/README_sungrow_shx_dynamic.md), [SBR/SBH](docs/README_sungrow_sbr_battery.md), and [AC wallbox connection](docs/README_sungrow_wallbox_connection.md).
- A [Generic Device](docs/README_generic_device.md) reads holding and input registers only. Coils and discrete inputs are out.
- A [Combined Device](docs/README_Combined_Device.md) does no Modbus I/O. It only combines the two source hubs.
- If the host is unreachable, entities show as unavailable. On Home Assistant 2026.9 and newer, the next read reconnects. The config entry is not reloaded.
- Recorder history follows `entity_id`. A new `entity_id` starts a new history. See [Entity ID strategy](docs/ENTITY_ID_STRATEGY.md).
- Device-only limits stay on the device pages listed under Supported Devices.

## Troubleshooting

Each path starts with what you see, then what to check, then what to do next. Service failures are in [Services](docs/SERVICES.md).

### Entities are unavailable

The device page shows entities as unavailable.

Check that the host answers on the configured port, and that no second client holds the same gateway. Look for a line from `custom_components.modbus_manager` in the log.

Wait for the next read. On Home Assistant 2026.9 and newer that read reconnects. Do not reload the config entry just because the link dropped. If the read still fails, correct host, port, slave, timeout, or message wait in **Configure**.

### Identify a device finds nothing

Identify opens the template picker, or the form stays on the connection step with **Failed to connect**.

Check host, port, and that the device answers Modbus TCP. Serial RTU is not identified on that form.

Choose **Choose a template myself**, or tick that box on the confirm step, and finish setup with the template, slave, and connection type you know.

### Host and port already used

Adding a device on a host and port that already has a hub attaches the device to that hub. Changing host or port in **Configure** shows **Another Modbus Manager hub already uses this host and port.**

Check **Settings** → **Devices & Services** for the hub that already owns that endpoint.

Add the new device on the existing hub. Pick a free host and port if this must be a separate hub.

### TLS on port 516

The Sungrow wallbox on its own LAN does not answer Modbus on port 502.

Check that Home Assistant is 2026.9 or newer, TLS is on, the port is 516, and the slave is 248. Use the charger IP, not the inverter or WiNet IP. Do not open this link while iHomeManager already holds charger port 516.

See [AC wallbox connection](docs/README_sungrow_wallbox_connection.md).

### Serial port conflict

Setup or polling fails on a serial path, or the log says the port is busy.

Check that the port path exists and that baud, parity, and slave match the device. Only one process can open the USB-RS485 adapter.

Stop the other integration or hub that uses that port, including Core `modbus:` YAML, then retry.

### Where the log line is

Open **Settings** → **System** → **Logs**. Filter for `custom_components.modbus_manager`.

To raise the detail, set that logger to `debug` in the Home Assistant logger configuration, reproduce the problem, then set it back.

## 🤝 Contributing

Full workflow (fork, layout, documentation, PRs, testing): **[Contributing (GitHub Wiki)](https://github.com/TCzerny/ha-modbus-manager/wiki/Contributing)**.

Template YAML (fields, types, dynamic config, examples): **[Template Reference (Wiki)](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference)**.

The repo file [`CONTRIBUTING.md`](CONTRIBUTING.md) is a short entry point with the same links.

## 📚 Documentation

- **[GitHub Wiki](https://github.com/TCzerny/ha-modbus-manager/wiki)** — User guide, template YAML reference, capabilities, migrations. **Device-specific** register and model docs live only in this repo (`docs/README_*.md` below).
- **[Template reference (Wiki)](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference)** — Full YAML template documentation
- **[docs/SERVICES.md](docs/SERVICES.md)** — Integration services reference
- **[Cyclic writes](docs/KEEPALIVE.md)** — Controls that must be written again on an interval
- **[Template read groups](docs/TEMPLATE_READ_GROUPS.md)** — Optional Modbus transaction boundaries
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
- **[AEFA EVSE](docs/README_aefa_evse.md)** - EV charger (Modbus TCP). Field checks: Greenlight EVB07, EVE03, and GS22ECO (Honors, Hungary; longer timeout and message wait, [discussion #158](https://github.com/TCzerny/ha-modbus-manager/discussions/158))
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
- **[Ian Ramirez-España](https://github.com/ianespana)** ([@ianespana](https://github.com/ianespana)) for keeping the setup connection for the first poll, or waiting before reconnect, and for retaining form values when a register read fails ([PR #162](https://github.com/TCzerny/ha-modbus-manager/pull/162))
- **[Pedro Flores](https://github.com/PedroFlores199)** ([@PedroFlores199](https://github.com/PedroFlores199)) for the Spanish translation ([PR #151](https://github.com/TCzerny/ha-modbus-manager/pull/151))
- **[kalle-1989](https://github.com/kalle-1989)** ([@kalle-1989](https://github.com/kalle-1989)) for SH15T and iHomeManager reports: battery scaling and sentinels, PV generation hours, Combined Device controls, WiNet parameter reads, and hub options ([#152](https://github.com/TCzerny/ha-modbus-manager/issues/152), [#153](https://github.com/TCzerny/ha-modbus-manager/issues/153), [#154](https://github.com/TCzerny/ha-modbus-manager/issues/154), [#155](https://github.com/TCzerny/ha-modbus-manager/issues/155), [#157](https://github.com/TCzerny/ha-modbus-manager/issues/157), [#161](https://github.com/TCzerny/ha-modbus-manager/issues/161))
- **[themicro1](https://github.com/themicro1)** ([@themicro1](https://github.com/themicro1)) for SHx and iHomeManager reports: WiNet connection type, voltage scaling, battery device removal, and flapping status ([#115](https://github.com/TCzerny/ha-modbus-manager/issues/115), [#116](https://github.com/TCzerny/ha-modbus-manager/issues/116), [#119](https://github.com/TCzerny/ha-modbus-manager/issues/119), [#123](https://github.com/TCzerny/ha-modbus-manager/issues/123))
- **[Pranas Ramanauskas](https://github.com/pranelio)** ([@pranelio](https://github.com/pranelio)) for SH10RT meter current and voltage, the AC011E-01 setup report, and the adjustable update interval ([#120](https://github.com/TCzerny/ha-modbus-manager/issues/120), [#124](https://github.com/TCzerny/ha-modbus-manager/issues/124), [#127](https://github.com/TCzerny/ha-modbus-manager/issues/127))
- **[gabter1](https://github.com/gabter1)** ([@gabter1](https://github.com/gabter1)) for the GS22ECO charger field test ([discussion #158](https://github.com/TCzerny/ha-modbus-manager/discussions/158))
- **[Christoph Berliner](https://github.com/Styx85)** ([@Styx85](https://github.com/Styx85)) for the read-only **KOSTAL PLENTICORE G3** and **KOSTAL Smart Energy Meter** templates, energy-meter firmware on the device page, the SHx protocol version option, and cyclic writes (`keepalive`) ([PR #141](https://github.com/TCzerny/ha-modbus-manager/pull/141), [#143](https://github.com/TCzerny/ha-modbus-manager/pull/143), [#142](https://github.com/TCzerny/ha-modbus-manager/pull/142), [#131](https://github.com/TCzerny/ha-modbus-manager/pull/131), [#147](https://github.com/TCzerny/ha-modbus-manager/pull/147), [#149](https://github.com/TCzerny/ha-modbus-manager/pull/149))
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
