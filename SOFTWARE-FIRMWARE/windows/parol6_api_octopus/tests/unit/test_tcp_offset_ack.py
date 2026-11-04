"""TCP configuration must preserve the planner command index on the wire."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from parol6.client.async_client import AsyncRobotClient
from parol6.ack_policy import AckPolicy


@pytest.mark.asyncio
async def test_tcp_offset_returns_queued_index_not_success_flag(monkeypatch):
    client = AsyncRobotClient()
    client._ack_policy = AckPolicy(force_ack=None)
    client._transport = object()
    monkeypatch.setattr(client, '_ensure_endpoint', AsyncMock())
    request = AsyncMock(return_value=SimpleNamespace(index=57))
    monkeypatch.setattr(client, '_request_ok_raw', request)
    index = await client.set_tcp_offset(z=80)
    assert index == 57  # Returning 1 makes wait_command complete on an old move.
    assert client._last_command_index == 57
    request.assert_awaited_once()


@pytest.mark.asyncio
async def test_tcp_offset_acceptance_timeout_is_negative(monkeypatch):
    client = AsyncRobotClient()
    client._transport = object()
    monkeypatch.setattr(client, '_ensure_endpoint', AsyncMock())
    monkeypatch.setattr(client, '_request_ok_raw', AsyncMock(side_effect=TimeoutError))
    assert await client.set_tcp_offset(z=80) == -1
