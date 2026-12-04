"""One The Things Gateway at 192.168.1.50, answering status.cgi like its firmware does.

The firmware (TheThingsProducts/gateway, custom_http_app.c, TCPIP_HTTP_Print_gwstatus) serves
the status as one JSON object with a text/html content type; fixtures/status.json is such an answer.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

HOST = "192.168.1.50"
OTHER_HOST = "192.168.1.51"


def status_url(host: str = HOST) -> str:
    return f"http://{host}/status.cgi"


def load_status() -> dict[str, Any]:
    return json.loads((Path(__file__).parent / "fixtures" / "status.json").read_text())


def answer(aioclient_mock: AiohttpClientMocker, host: str = HOST, **changes: Any) -> None:
    """Let the gateway at host answer with its status, changed by changes."""
    aioclient_mock.get(
        status_url(host),
        text=json.dumps({**load_status(), **changes}),
        headers={"Content-Type": "text/html"},
    )


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    return


@pytest.fixture
def gateway(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """The gateway at HOST answers."""
    answer(aioclient_mock)
    return aioclient_mock
