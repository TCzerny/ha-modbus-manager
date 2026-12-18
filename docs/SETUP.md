# Setup parameters

Every field the setup flow can show is listed here. The README links to this page.

### 1. Add a device

**Settings** → **Devices & Services** → **Add Integration** → **Modbus Manager**. The first screen has no fields. It offers **Identify a device**, **Choose a template myself**, **Create a generic device**, or **Combined Device**. Serial RTU is not identified on the detect form; pick a template instead. A hub is stored only after one register read succeeds. A later device on the same hub is added with **Add device**. The hub stays loaded. Connection changes, template reload, device edit, and generic register edits still reload.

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

Uses the connection form above (prefix offered as `GEN`). Then one register at a time. Holding and input only. **Entity type** opens on sensor. Leaving the later **Next** value on **Create hub** stores the rows collected so far. The register fields match [Configuration options](OPTIONS.md) under **Generic device — registers**, with no stored row yet, so the offered default is what is saved:

- **unique_id**, **display name**, and **Modbus address** have no default. You take them from the device manual. `unique_id` is the history key.
- **Register type** holding, **data type** `uint16`, **poll group** Fast, **entity category** empty, **icon**, **mm_group**, and **translation key** empty, **enabled by default** on.
- Extras, only when that type needs them: **scale** `1`, **offset** `0`, **precision** `2`, **unit**, **device class**, and **state class** empty, **force update** off, **never resets** off, **bitmask** and **bit position** empty, **map** and **flags** empty, **byte order** `big`, **word swap** `none`, **count** empty, **encoding** `utf-8`, **max length** empty, **read** and **write function code** empty, **minimum** `0`, **maximum** `100`, **step** `1`, **ON write** `1`, **OFF write** `0`, **ON** and **OFF state** empty, **button press** `1`, **options** empty until you fill a select.

An empty optional number keeps no value. An empty text field stores an empty string.

#### Combined Device

Needs two hubs already set up. It opens no Modbus socket. Leaving the offered values joins the first two hubs in the list.

- **Source entry A**: the first existing hub.
- **Source entry B**: the second existing hub. The same hub twice is rejected.
- **Combined prefix**: the two hub names joined with `_`. It must be unique. `unique_id` is `combined_{entry}_{entry}` and is not a field.
