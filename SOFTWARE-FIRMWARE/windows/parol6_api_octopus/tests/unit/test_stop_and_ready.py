"""RC10 stop/torque-release/ready regressions, without robot hardware."""
import ast
import asyncio
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from parol6.commands.system_commands import EstopCommand, ResetCommand
from parol6.protocol.octopus_buffered import ControllerState as FW, Fault, MessageType, Capability
from parol6.protocol.wire import CommandCode, EstopCmd, ResetCmd, pack_ok
from parol6.server.controller import Controller
from parol6.server.state import ControllerState
from tests.unit.test_gravity_fault_recovery import session, frame, publish
from tests.unit.test_octopus_buffered_transport import install_fake


def test_idle_stop_reset_keeps_reference_and_hold(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    assert transport.priority_stop()
    assert transport.reference_is_valid()
    assert sim.state & FW.MOTORS_ENABLED
    assert transport.clear_fault()
    assert transport.reference_is_valid() and sim.state & FW.HOMED


@pytest.mark.parametrize("reason", ["moving", "fault", "released", "reconnect"])
def test_uncertain_reference_cannot_be_restored_by_reset(monkeypatch, reason):
    sim, serial, transport = session(monkeypatch)
    frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    if reason == "moving":
        sim.state |= FW.RUNNING
        assert transport.priority_stop()
    elif reason == "fault":
        sim._latch_fault(Fault.LIMIT)
        publish(sim, serial, transport)
    elif reason == "released":
        assert transport.priority_stop()
        assert transport.release_motors()
        assert not sim.state & FW.MOTORS_ENABLED
    else:
        install_fake(monkeypatch, sim)
        assert transport.connect()
    assert transport.clear_fault()
    assert not transport.reference_is_valid()
    assert not sim.state & FW.HOMED


def controller_stub():
    controller = object.__new__(Controller)
    controller._segment_player = Mock()
    controller._executor = Mock()
    controller._planner = Mock()
    controller._transport_mgr = Mock()
    controller._reply_ok = Mock()
    controller._reply_error = Mock()
    return controller


@pytest.mark.parametrize("retained", [False, True])
def test_host_uses_acknowledged_reference_on_reset(retained):
    controller = controller_stub()
    controller._transport_mgr.clear_fault.return_value = True
    controller._transport_mgr.reference_is_valid.return_value = retained
    state = ControllerState()
    state.Homed_in.fill(1)
    controller._handle_system_command(ResetCommand(ResetCmd()), state, ("FAKE", 0))
    assert bool(state.Homed_in.all()) == retained


def test_stop_failure_is_not_reported_as_success():
    controller = controller_stub()
    controller._transport_mgr.priority_stop.return_value = False
    state = ControllerState()
    state.Homed_in.fill(1)
    controller._handle_system_command(EstopCommand(EstopCmd()), state, ("FAKE", 0))
    assert not state.enabled and not state.Homed_in.any()
    controller._reply_ok.assert_not_called()
    controller._reply_error.assert_called_once()


def test_explicit_release_invalidates_home_and_calls_release_only_after_stop():
    controller = controller_stub()
    controller._transport_mgr.priority_stop.return_value = True
    controller._transport_mgr.release_motors.return_value = True
    state = ControllerState()
    state.Homed_in.fill(1)
    controller._handle_system_command(EstopCommand(EstopCmd(release_motors=True)), state, ("FAKE", 0))
    assert not state.enabled and not state.Homed_in.any()
    assert [call[0] for call in controller._transport_mgr.mock_calls] == ["priority_stop", "release_motors"]


def test_disabled_controller_cannot_execute_late_planner_result():
    controller = controller_stub()
    state = ControllerState()
    state.enabled = False
    state.Speed_out.fill(100)
    controller._execute_commands(state)
    controller._segment_player.tick.assert_not_called()
    assert not state.Speed_out.any()


def test_cancelled_planner_result_is_discarded_even_after_reset():
    from parol6.server.segment_player import SegmentPlayer
    planner = Mock()
    planner.poll_segment.return_value = None
    player = SegmentPlayer(planner)
    state = ControllerState()
    state.next_command_index = 5
    player.cancel(state)
    state.enabled = True
    planner.poll_segment.side_effect = [SimpleNamespace(command_index=4), None]
    assert not player.tick(state)
    assert not player.active


def test_priority_stop_uses_independent_endpoint_even_when_request_lock_is_held():
    from parol6.client.async_client import AsyncRobotClient

    async def run():
        class Receiver(asyncio.DatagramProtocol):
            def connection_made(self, transport):
                self.transport = transport
            def datagram_received(self, data, addr):
                self.transport.sendto(pack_ok(), addr)
        server, _ = await asyncio.get_running_loop().create_datagram_endpoint(
            Receiver, local_addr=("127.0.0.1", 0))
        client = object.__new__(AsyncRobotClient)
        client._host, client._port = server.get_extra_info("sockname")
        client.timeout = 0.25
        client._req_lock = asyncio.Lock()
        try:
            async with client._req_lock:
                assert await asyncio.wait_for(client.estop(), 0.5) == 1
        finally:
            server.close()
    asyncio.run(run())


def control_method(name, globals):
    # Execute actual UI handler source with no browser/live application imports.
    path = Path(__file__).resolve().parents[3] / "waldo_commander/waldo_commander/components/control.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    node = next(node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef) and node.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), globals)
    return globals[name]


@pytest.mark.parametrize("homed", [True, False])
def test_ready_queries_post_reset_home_reference(homed):
    client = SimpleNamespace(reset=AsyncMock(return_value=1),
        status=AsyncMock(return_value=SimpleNamespace(homed=homed)),
        home=AsyncMock(return_value=1), move_j=AsyncMock(return_value=2))
    panel = SimpleNamespace(client=client, _movement_allowed=lambda: True,
                            _clear_active_jog_inputs=lambda: None)
    context = dict(waldoctl=SimpleNamespace(commander=SimpleNamespace(status=SimpleNamespace(editing_mode=False))),
                   PROFILE=SimpleNamespace(default_work_pose_deg=[0]*6),
                   logger=logging.getLogger(__name__), ui=Mock(), motion_recorder=Mock(),
                   _norm_speed=lambda: 0.2, _norm_accel=lambda: 0.2)
    asyncio.run(control_method("reset_to_default", context)(panel))
    assert client.home.await_count == (0 if homed else 1)
    client.move_j.assert_awaited_once()


def test_jog_handler_never_blindly_drains_pending_stop_datagrams():
    import inspect
    assert "drain_buffer(" not in inspect.getsource(Controller._handle_motion_command)


def test_old_firmware_without_idle_retention_is_rejected(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    sim.capabilities &= ~Capability.IDLE_REFERENCE_RETENTION
    assert not transport.connect()
