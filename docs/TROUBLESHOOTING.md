# Troubleshooting

Each path starts with what you see, then what to check, then what to do next. Service failures are in [Services](SERVICES.md).

## Entities are unavailable

The device page shows entities as unavailable.

Check that the host answers on the configured port, and that no second client holds the same gateway. Look for a line from `custom_components.modbus_manager` in the log.

Wait for the next read. On Home Assistant 2026.9 and newer that read reconnects. Do not reload the config entry just because the link dropped. If the read still fails, correct host, port, slave, timeout, or message wait in **Configure**.

If one register range fails several reads in a row, Home Assistant shows a repair under **Settings** → **System** → **Repairs**. The repair names the scan group and its seconds. Raise that group's seconds in **Configure**, or disable the named entities. The repair clears when a later read of that range succeeds. A single failed read, a dropped link, and a WiNet exception 0x04 that keeps the last value do not raise this repair.

## Identify a device finds nothing

Identify opens the template picker, or the form stays on the connection step with **Failed to connect**.

Check host, port, and that the device answers Modbus TCP. Serial RTU is not identified on that form.

Choose **Choose a template myself**, or tick that box on the confirm step, and finish setup with the template, slave, and connection type you know.

## Host and port already used

Adding a device on a host and port that already has a hub attaches the device to that hub. Changing host or port in **Configure** shows **Another Modbus Manager hub already uses this host and port.**

Check **Settings** → **Devices & Services** for the hub that already owns that endpoint.

Add the new device on the existing hub. Pick a free host and port if this must be a separate hub.

## TLS on port 516

The Sungrow wallbox on its own LAN does not answer Modbus on port 502.

Check that Home Assistant is 2026.9 or newer, TLS is on, the port is 516, and the slave is 248. Use the charger IP, not the inverter or WiNet IP. Do not open this link while iHomeManager already holds charger port 516.

See [AC wallbox connection](README_sungrow_wallbox_connection.md).

## Serial port conflict

Setup or polling fails on a serial path, or the log says the port is busy.

Check that the port path exists and that baud, parity, and slave match the device. Only one process can open the USB-RS485 adapter.

Stop the other integration or hub that uses that port, including Core `modbus:` YAML, then retry.

## Where the log line is

Open **Settings** → **System** → **Logs**. Filter for `custom_components.modbus_manager`.

To raise the detail, set that logger to `debug` in the Home Assistant logger configuration, reproduce the problem, then set it back.
