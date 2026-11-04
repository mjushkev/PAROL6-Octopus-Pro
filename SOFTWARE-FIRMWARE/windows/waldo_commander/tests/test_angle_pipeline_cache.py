from types import SimpleNamespace

import numpy as np

from waldo_commander.services.urdf_scene import angle_pipeline as pipeline
from waldo_commander.state import ui_state


class _FakeScene:
    def __init__(self):
        self.scene = object()
        self.applied = []

    def set_axis_values(self, values):
        self.applied.append(np.array(values, copy=True))


def test_angle_pipeline_skips_unchanged_values_and_resets_per_scene(monkeypatch):
    for name, value in {
        "_angles_ordered_buffer": np.zeros(6, dtype=np.float64),
        "_index_mapping_array": np.arange(6, dtype=np.int32),
        "_angle_signs_array": np.ones(6, dtype=np.float64),
        "_angle_offsets_array": np.zeros(6, dtype=np.float64),
        "_urdf_reorder_array": np.arange(6, dtype=np.int32),
        "_last_applied_angles": np.zeros(6, dtype=np.float64),
        "_last_scene": None,
        "_has_last_applied_angles": False,
        "_config_valid": True,
    }.items():
        monkeypatch.setattr(pipeline, name, value)

    def copy_input(values, _mapping, _signs, _offsets, _reorder, output):
        np.copyto(output, values[:6])
        return True

    monkeypatch.setattr(pipeline, "angle_pipeline", copy_input)
    monkeypatch.setattr(
        ui_state,
        "robot",
        SimpleNamespace(joints=SimpleNamespace(count=6)),
    )

    first_scene = _FakeScene()
    monkeypatch.setattr(ui_state, "urdf_scene", first_scene)
    pose = np.arange(6, dtype=np.float64)
    pipeline.update_urdf_angles(pose)
    pipeline.update_urdf_angles(pose.copy())
    assert len(first_scene.applied) == 1

    second_scene = _FakeScene()
    monkeypatch.setattr(ui_state, "urdf_scene", second_scene)
    pipeline.update_urdf_angles(pose.copy())
    assert len(second_scene.applied) == 1

    pipeline.invalidate_angle_cache()
    pipeline.update_urdf_angles(pose.copy())
    assert len(second_scene.applied) == 2
