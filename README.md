# Pluggit for Home Assistant

Home Assistant integration for Pluggit ventilation units (Avent AP190, AP310,
AP460) over Modbus TCP. It polls the unit locally; no cloud is involved.

The integration is built to the standards of Home Assistant Core and is meant
to be submitted there. Until then you can install it as a custom integration.
The domain (`pluggit`) and the unique IDs of all entities will stay the same, so
switching to the Core version later keeps your history and automations.

Tested with an AP310, firmware 2.68.

![Ventilation dashboard built from the integration's entities](docs/dashboard.png)

Fan level and operating mode, the four air temperatures, heat recovery
efficiency, bypass, filter and alarm status, all in one dashboard. It uses only
built-in cards; the [dashboard template](examples/README.md) (English and German)
lets you set it up in a few minutes.

## Installation

### Marketplace (Home Assistant 2026.11 and newer)

Home Assistant's built-in Marketplace replaces HACS from 2026.11 on.

1. Go to **Settings → Marketplace** and select **Add from link** in the upper
   right corner.
2. Enter `https://github.com/t11z/ha-pluggit` and select **Add**. The first
   time, the Marketplace asks you to connect GitHub.
3. Open **Pluggit** in the list and select **Install**.
4. If the Marketplace asks for a restart, restart Home Assistant.

Updates then appear under **Settings → Updates**.

### HACS (Home Assistant 2026.10)

1. In HACS, open the menu, choose **Custom repositories**, and add
   `https://github.com/t11z/ha-pluggit` with type **Integration**.
2. Install **Pluggit** and restart Home Assistant.

### Manual

Copy `custom_components/pluggit` into the `custom_components` folder of your
Home Assistant configuration and restart.

## Configuration

**Settings → Devices & services → Add integration → Pluggit.** Enter the IP
address or hostname of the unit and the Modbus TCP port (502 by default). The
unit must be reachable on your network; Modbus TCP is enabled on Pluggit units
with a network connection.

You can change the address later with **Reconfigure** on the integration entry.

The integration uses Home Assistant's Modbus integration for the connection, so
it can share the connection with other consumers of the same unit. You do not
need to configure the Modbus integration yourself.

## Entities

### Fan

One fan entity controls the ventilation:

- **Speed**: the four fan levels map to 25, 50, 75 and 100 %. Turning the fan
  off sets level 0; turning it on without a speed sets level 1.
- **Preset modes**: manual, demand, week program, away and fireplace. Away and
  fireplace are temporary modes; switching to another preset ends them first.
  While the unit is in a mode that is not a preset (for example defrost), the
  preset is empty.

Night and summer mode are not offered: an AP310 with firmware 2.68 ignores
these commands.

### Sensors

| Sensor | Notes |
| --- | --- |
| Outdoor, supply, extract and exhaust air temperature | T1 to T4 |
| Room temperature | Only if a T5 room sensor is connected |
| Fan 1 speed, fan 2 speed | rpm |
| Fan level | 0 to 4 |
| Operating mode | Standby, manual, demand, week program, away, summer, night, … |
| Alarm | Last active alarm, "none" when everything is fine |
| Bypass damper | Closed, opening, open, closing |
| Filter remaining | Days until the filter change |
| Operating hours | Diagnostic |
| Filter change interval, preheater duty cycle, humidity, bypass thresholds | Disabled by default |

Values refresh every 30 seconds, and right after every command.

## Known limitations

- The unit does not reliably report which optional sensors are installed, so
  humidity is disabled by default. Enable it if your unit has an RH sensor.
- The unit cannot be discovered on the network; enter its address manually.

## Removal

Delete the integration entry under **Settings → Devices & services**, then
remove it in HACS (or delete `custom_components/pluggit`) and restart.

## Development

Home Assistant does not run on Windows; run the tests on Linux or WSL:

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

The device library is [pypluggit](https://github.com/t11z/pypluggit).

## License

MIT
