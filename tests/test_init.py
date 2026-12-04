"""The gateway in Home Assistant: its device, entities, and what happens when it doesn't answer."""

from __future__ import annotations

from datetime import timedelta

import aiohttp
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.ttn_gateway.const import DOMAIN

from .conftest import HOST, answer, status_url


async def add(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=HOST, title="TTN Gateway", data={CONF_HOST: HOST}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def next_read(hass: HomeAssistant, freezer) -> None:
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_the_gateway_as_a_device(hass: HomeAssistant, gateway) -> None:
    entry = await add(hass)
    assert entry.state is ConfigEntryState.LOADED
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.identifiers == {(DOMAIN, entry.entry_id)}
    assert device.name == "TTN Gateway"
    assert device.manufacturer == "The Things Products"
    assert device.model == "The Things Gateway"
    assert device.hw_version == "v1"
    assert device.sw_version == "v1.0.8-a6e6a7c3"
    assert device.configuration_url == f"http://{HOST}"


async def test_the_values_of_the_status(hass: HomeAssistant, gateway) -> None:
    await add(hass)
    states = {
        "sensor.ttn_gateway_packets_up": "1532",
        "sensor.ttn_gateway_packets_down": "12",
        "sensor.ttn_gateway_interface": "ethernet",
        "sensor.ttn_gateway_ssid": "Things-Gateway-0A1B2C",
        "sensor.ttn_gateway_region": "EU_863_870",
        "sensor.ttn_gateway_gateway_card": "868Mhz",
        "sensor.ttn_gateway_hardware_version": "v1",
        "sensor.ttn_gateway_bootloader_version": "r2-c463e87e (2018-02-23T14:42:40Z)",
        "sensor.ttn_gateway_firmware_version": "v1.0.8-a6e6a7c3 (2020-06-15T06:39:03Z)",
        "binary_sensor.ttn_gateway_broker_connected": STATE_ON,
        "binary_sensor.ttn_gateway_connected": STATE_ON,
        "binary_sensor.ttn_gateway_configured": STATE_ON,
        "binary_sensor.ttn_gateway_activation_locked": STATE_ON,
        "binary_sensor.ttn_gateway_external_storage": STATE_ON,
    }
    for entity_id, expected in states.items():
        state = hass.states.get(entity_id)
        assert state is not None, entity_id
        assert state.state == expected, entity_id

    packets = hass.states.get("sensor.ttn_gateway_packets_up")
    assert packets.attributes["state_class"] == "total_increasing"
    assert packets.attributes["unit_of_measurement"] == "packets"

    uptime = hass.states.get("sensor.ttn_gateway_uptime")
    assert uptime.attributes["device_class"] == "duration"
    assert uptime.attributes["unit_of_measurement"] == "h"
    assert float(uptime.state) == pytest.approx(47165 / 3600, abs=0.01)

    registry = er.async_get(hass)
    assert registry.async_get("sensor.ttn_gateway_packets_up").entity_category is None
    assert registry.async_get("sensor.ttn_gateway_firmware_version").entity_category == "diagnostic"
    # Always on, so off by default
    gateway_entity = registry.async_get("binary_sensor.ttn_gateway_gateway")
    assert gateway_entity.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_changes_and_odd_values(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer
) -> None:
    answer(aioclient_mock)
    await add(hass)

    aioclient_mock.clear_requests()
    answer(
        aioclient_mock,
        pup=1600,
        connbroker=False,
        interface="WIFI & Ethernet",
        ssid="",
        estor=None,
    )
    await next_read(hass, freezer)
    assert hass.states.get("sensor.ttn_gateway_packets_up").state == "1600"
    assert hass.states.get("binary_sensor.ttn_gateway_broker_connected").state == STATE_OFF
    assert hass.states.get("sensor.ttn_gateway_interface").state == "wifi_ethernet"
    assert hass.states.get("sensor.ttn_gateway_ssid").state == STATE_UNKNOWN
    assert hass.states.get("binary_sensor.ttn_gateway_external_storage").state == STATE_UNKNOWN

    aioclient_mock.clear_requests()
    answer(aioclient_mock, interface="Something new")
    await next_read(hass, freezer)
    assert hass.states.get("sensor.ttn_gateway_interface").state == STATE_UNKNOWN


async def test_not_ready_without_answer(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(status_url(), exc=aiohttp.ClientConnectionError())
    entry = await add(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_unavailable_while_it_does_not_answer(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer
) -> None:
    answer(aioclient_mock)
    await add(hass)

    aioclient_mock.clear_requests()
    aioclient_mock.get(status_url(), exc=TimeoutError())
    await next_read(hass, freezer)
    assert hass.states.get("sensor.ttn_gateway_packets_up").state == STATE_UNAVAILABLE

    aioclient_mock.clear_requests()
    aioclient_mock.get(status_url(), text="not json", headers={"Content-Type": "text/html"})
    await next_read(hass, freezer)
    assert hass.states.get("sensor.ttn_gateway_packets_up").state == STATE_UNAVAILABLE

    aioclient_mock.clear_requests()
    answer(aioclient_mock)
    await next_read(hass, freezer)
    assert hass.states.get("sensor.ttn_gateway_packets_up").state == "1532"


async def test_unload(hass: HomeAssistant, gateway) -> None:
    entry = await add(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert hass.states.get("sensor.ttn_gateway_packets_up").state == STATE_UNAVAILABLE


YAML = {
    "sensor": [
        {
            "platform": DOMAIN,
            "host": HOST,
            "scan_interval": 10,
            "resources": ["gateway", "uptime", "packetsup", "packetsdown"],
        }
    ]
}


async def test_yaml_is_imported(hass: HomeAssistant, gateway) -> None:
    assert await async_setup_component(hass, "sensor", YAML)
    await hass.async_block_till_done()

    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert entry.data == {CONF_HOST: HOST}
    assert entry.unique_id == HOST
    assert hass.states.get("sensor.ttn_gateway_packets_up").state == "1532"

    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"deprecated_yaml_{HOST}")
    assert issue is not None
    assert issue.translation_key == "deprecated_yaml"
    assert issue.severity is ir.IssueSeverity.WARNING


async def test_yaml_of_a_gateway_that_does_not_answer(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(status_url(), exc=aiohttp.ClientConnectionError())
    assert await async_setup_component(hass, "sensor", YAML)
    await hass.async_block_till_done()

    assert not hass.config_entries.async_entries(DOMAIN)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"deprecated_yaml_import_failed_{HOST}")
    assert issue is not None
    assert issue.translation_key == "deprecated_yaml_import_failed"
