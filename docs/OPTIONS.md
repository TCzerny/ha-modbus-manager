# Configuration options

Every options-flow field is listed here. The README links to this page.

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
