"""Adding a gateway, giving it another address, and importing it from YAML."""

from __future__ import annotations

import aiohttp
import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.ttn_gateway.const import DOMAIN

from .conftest import HOST, OTHER_HOST, answer, status_url


async def start(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_add(hass: HomeAssistant, gateway) -> None:
    result = await start(hass)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: f" {HOST} "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "TTN Gateway"
    assert result["data"] == {CONF_HOST: HOST}
    # The status has no gateway ID or EUI, so the gateway is known by its address
    assert result["result"].unique_id == HOST


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        ({"exc": aiohttp.ClientConnectionError()}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
        ({"status": 404}, "cannot_connect"),
        ({"text": "<html>router login</html>"}, "invalid_data"),
        ({"text": '{"model": "something else"}'}, "invalid_data"),
        ({"text": "[1, 2]"}, "invalid_data"),
    ],
)
async def test_no_gateway_at_the_address(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, reply: dict, error: str
) -> None:
    aioclient_mock.get(status_url(), **reply)
    result = await start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    aioclient_mock.clear_requests()
    answer(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_unexpected_error(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(status_url(), exc=RuntimeError("boom"))
    result = await start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["errors"] == {"base": "unknown"}


async def test_added_once(hass: HomeAssistant, gateway) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id=HOST, data={CONF_HOST: HOST}).add_to_hass(hass)
    result = await start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_reconfigure_to_a_new_address(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    answer(aioclient_mock)
    answer(aioclient_mock, OTHER_HOST)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=HOST, data={CONF_HOST: HOST})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: OTHER_HOST}
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data == {CONF_HOST: OTHER_HOST}
    assert entry.unique_id == OTHER_HOST
    assert entry.runtime_data.host == OTHER_HOST


async def test_reconfigure_keeps_the_address(hass: HomeAssistant, gateway) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=HOST, data={CONF_HOST: HOST})
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"


async def test_reconfigure_errors(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(status_url(OTHER_HOST), exc=aiohttp.ClientConnectionError())
    entry = MockConfigEntry(domain=DOMAIN, unique_id=HOST, data={CONF_HOST: HOST})
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: OTHER_HOST}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert entry.data == {CONF_HOST: HOST}

    # The address of another gateway that is already added
    MockConfigEntry(domain=DOMAIN, unique_id=OTHER_HOST, data={CONF_HOST: OTHER_HOST}).add_to_hass(
        hass
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: OTHER_HOST}
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"
    assert entry.data == {CONF_HOST: HOST}


async def test_import(hass: HomeAssistant, gateway) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_IMPORT}, data={CONF_HOST: HOST}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_HOST: HOST}
    assert result["result"].unique_id == HOST

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_IMPORT}, data={CONF_HOST: HOST}
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_import_without_answer(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(status_url(), exc=TimeoutError())
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_IMPORT}, data={CONF_HOST: HOST}
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "cannot_connect"
    assert not hass.config_entries.async_entries(DOMAIN)
