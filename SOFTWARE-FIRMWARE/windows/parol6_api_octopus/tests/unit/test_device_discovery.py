"""Device discovery never blocks input or changes the selected devices."""
import asyncio
import threading
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from waldo_commander.components import settings as mod


def panel():
    obj = mod.SettingsContent(Mock())
    obj._port_select = SimpleNamespace(value='COM4', options=['COM4'], is_deleted=False, update=Mock())
    obj._cam_select = SimpleNamespace(value='custom', options={-1:'Disabled', 'custom':'custom'}, is_deleted=False, update=Mock())
    return obj


@pytest.mark.asyncio
async def test_hidden_panel_does_not_probe(monkeypatch):
    probe = Mock(side_effect=AssertionError('hidden scan'))
    monkeypatch.setattr(mod, 'get_available_serial_ports', probe)
    await panel()._refresh_devices()
    probe.assert_not_called()


@pytest.mark.asyncio
async def test_scan_responsive_cached_and_preserves_selection(monkeypatch):
    entered, release = threading.Event(), threading.Event()
    def ports():
        entered.set()
        assert release.wait(2)
        return ['COM7']
    probe = Mock(side_effect=ports)
    monkeypatch.setattr(mod, 'get_available_serial_ports', probe)
    monkeypatch.setattr(mod, 'enumerate_video_devices', lambda:[{'index':0,'label':'Webcam'}])
    obj = panel(); obj.set_devices_visible(True)
    first = asyncio.create_task(obj._refresh_devices())
    try:
        for _ in range(100):
            if entered.is_set(): break
            await asyncio.sleep(.005)
        assert entered.is_set()
        second = asyncio.create_task(obj._refresh_devices())
        await asyncio.sleep(.03)
        assert not first.done()  # event loop remains responsive during probe
        assert probe.call_count == 1
    finally:
        release.set()
    await first; await second
    assert obj._port_select.value == 'COM4'
    assert obj._port_select.options == ['COM7','COM4']
    assert obj._cam_select.value == 'custom'
    assert obj._cam_select.options[0] == 'Webcam'
    await obj._refresh_devices()
    assert probe.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('action', ['hide','cleanup','cancel'])
async def test_inflight_scan_lifecycle(monkeypatch, action):
    entered, release = threading.Event(), threading.Event()
    def ports():
        entered.set(); assert release.wait(2); return ['COM7']
    probe = Mock(side_effect=ports)
    monkeypatch.setattr(mod, 'get_available_serial_ports', probe)
    monkeypatch.setattr(mod, 'enumerate_video_devices', lambda:[])
    obj = panel(); obj.set_devices_visible(True)
    task = asyncio.create_task(obj._refresh_devices())
    try:
        for _ in range(100):
            if entered.is_set(): break
            await asyncio.sleep(.005)
        assert entered.is_set()
        if action == 'cleanup': obj.cleanup()
        else: obj.set_devices_visible(False)
        if action == 'cancel':
            task.cancel()
            with pytest.raises(asyncio.CancelledError): await task
    finally:
        release.set()
    if action != 'cancel': await task
    else: await obj._device_scan
    obj._port_select.update.assert_not_called()
    obj._cam_select.update.assert_not_called()
    if action != 'cleanup':
        obj.set_devices_visible(True)
        await obj._refresh_devices()
        assert probe.call_count == 1


@pytest.mark.asyncio
async def test_probe_failure_keeps_selection(monkeypatch):
    monkeypatch.setattr(mod, 'get_available_serial_ports', Mock(side_effect=OSError('unavailable')))
    obj = panel(); obj.set_devices_visible(True)
    await obj._refresh_devices()
    assert obj._port_select.value == 'COM4'
    obj._port_select.update.assert_not_called()
