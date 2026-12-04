[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)
![Project Maintenance][maintenance-shield]

[![Donate via PayPal](https://img.shields.io/badge/Donate-PayPal-blue.svg?style=for-the-badge&logo=paypal)](https://www.paypal.me/cyberjunkynl/)
[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub-red.svg?style=for-the-badge&logo=github)](https://github.com/sponsors/cyberjunky)

# TTN Gateway Custom Integration

A Home Assistant custom integration that monitors a [The Things Gateway](https://www.thethingsnetwork.org/docs/gateways/gateway/) (the original Kickstarter edition, also called The Things Kickstarter Gateway or TTKG) on your local network. It reads the status page the gateway serves itself, so it works without any cloud account and regardless of which network server (The Things Stack v3 or another) the gateway forwards its packets to.

NOTE: I got the original code from a GitHub Gist, but cannot find the source any more to refer to. If you happen to find it please tell me.

## Supported Features

All entities are grouped under one device per gateway, with its hardware and firmware version.

**Sensors**

- **Packets up** / **Packets down** - LoRaWAN packets forwarded since the gateway started
- **Uptime** - Time since the gateway started *(diagnostic)*
- **Interface** - Ethernet, Wi-Fi, Wi-Fi and Ethernet, or none *(diagnostic)*
- **SSID** - Wi-Fi network the gateway uses *(diagnostic)*
- **Region** - Frequency plan, for example `EU_863_870` *(diagnostic)*
- **Gateway card** - Frequency band of the LoRa card, for example `868Mhz` *(diagnostic)*
- **Hardware version**, **Bootloader version**, **Firmware version** *(diagnostic)*

**Binary sensors**

- **Broker connected** - The gateway is connected to its network server
- **Connected** - The gateway has a network connection *(diagnostic)*
- **Configured** - The gateway has a valid frequency plan *(diagnostic)*
- **Activation locked** *(diagnostic)*
- **External storage** - An SD card is mounted *(diagnostic)*
- **Gateway** - Always on; disabled by default *(diagnostic)*

The gateway is read every 30 seconds.

## Requirements

- A The Things Gateway (Kickstarter edition) reachable from Home Assistant; check that `http://YOUR_GATEWAY_IP/status.cgi` opens in a browser
- Home Assistant 2026.3.0 or newer

To keep the gateway working with The Things Stack (v3), it needs firmware v1.0.8 or newer, see the [The Things Stack documentation](https://www.thethingsindustries.com/docs/hardware/gateways/models/thethingskickstartergateway/).

## Installation

### HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=cyberjunky&repository=home-assistant-ttn_gateway&category=integration)

Alternatively:

1. Install [HACS](https://hacs.xyz) if not already installed
2. Search for "TTN Gateway" in HACS
3. Click **Download**
4. Restart Home Assistant
5. Add via Settings → Devices & Services

### Manual Installation

1. Copy the `custom_components/ttn_gateway` folder to your `<config>/custom_components/` directory
2. Restart Home Assistant
3. Add via Settings → Devices & Services

## Configuration

### Adding the Integration

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ttn_gateway)

1. Navigate to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for **"TTN Gateway"**
4. Enter the **Host**: the IP address or hostname of your gateway

The integration reads the status page of the gateway before it is added, and creates all entities automatically. Disable entities you don't need via the entity settings.

### Changing the Address

If the gateway gets another IP address, go to **Settings** → **Devices & Services** → **TTN Gateway**, open the menu (⋮) of the entry and choose **Reconfigure**. The new address is checked before it is saved; the entities and their history are kept.

### Migrating from YAML

> **Note:** YAML configuration is deprecated as of v2.0.0

If you previously configured this integration in `configuration.yaml`, the gateway is **automatically imported** on the first restart after updating, and a repair issue asks you to remove the YAML.

**Your old YAML config** (will be migrated):

```yaml
sensor:
  - platform: ttn_gateway
    host: 192.168.1.50
    scan_interval: 10  # Ignored - the gateway is read every 30 seconds
    resources:         # Ignored - all entities are now created
      - gateway
      - uptime
      ...
```

**After migration:**

1. Remove the YAML configuration from `configuration.yaml`
2. Restart Home Assistant
3. Disable unwanted entities through the entity settings

The entity IDs change, for example `sensor.ttn_gw_packets_up` becomes `sensor.ttn_gateway_packets_up`, and the true/false values are now binary sensors (on/off). Update automations and dashboards that use the old entities.

## Troubleshooting

### Enable Debug Logging

Add to `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.ttn_gateway: debug
```

Alternatively, enable debug logging via the UI in **Settings** → **Devices & Services** → **TTN Gateway** → **Enable debug logging**. Then perform any steps to reproduce the issue and disable debug logging again. It will download the relevant log file automatically.

### Common Issues

**Integration won't connect:**

- Verify the IP address of your gateway
- Check that `http://YOUR_GATEWAY_IP/status.cgi` opens in a browser on the same network as Home Assistant

## Development

Quick-start (from project root):

```bash
uv venv -p 3.14 .venv
uv pip install -r requirements_test.txt
uv run pytest -q            # tests
uvx ruff check custom_components tests
```

The linters used by the pre-commit configuration are in `requirements_lint.txt` (`./scripts/lint`).

## 💖 Support This Project

If you find this integration useful, please consider supporting its continued development and maintenance:

### 🌟 Ways to Support

- **⭐ Star this repository** - Help others discover the project
- **💰 Financial Support** - Contribute to development and hosting costs
- **🐛 Report Issues** - Help improve stability and compatibility
- **📖 Spread the Word** - Share with other developers

### 💳 Financial Support Options

[![Donate via PayPal](https://img.shields.io/badge/Donate-PayPal-blue.svg?style=for-the-badge&logo=paypal)](https://www.paypal.me/cyberjunkynl/)
[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub-red.svg?style=for-the-badge&logo=github)](https://github.com/sponsors/cyberjunky)

**Why Support?**

- Keeps the project actively maintained
- Enables faster bug fixes and new features
- Supports testing infrastructure and CI/CD
- Shows appreciation for development time

Every contribution, no matter the size, makes a difference and is greatly appreciated! 🙏

## Community

Questions, ideas or just want to chat? Join The Junkyard on Discord:

<a href="https://discord.gg/hUBQxRhJCU">
  <img src="https://raw.githubusercontent.com/cyberjunky/cyberjunky/main/assets/junkyard-discord.svg"
       alt="Join The Junkyard on Discord" width="600">
</a>

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

[releases-shield]: https://img.shields.io/github/release/cyberjunky/home-assistant-ttn_gateway.svg?style=for-the-badge
[releases]: https://github.com/cyberjunky/home-assistant-ttn_gateway/releases
[commits-shield]: https://img.shields.io/github/commit-activity/y/cyberjunky/home-assistant-ttn_gateway.svg?style=for-the-badge
[commits]: https://github.com/cyberjunky/home-assistant-ttn_gateway/commits/master
[license-shield]: https://img.shields.io/github/license/cyberjunky/home-assistant-ttn_gateway.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-cyberjunky-blue.svg?style=for-the-badge
