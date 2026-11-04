from pathlib import Path
import struct
import pytest

from waldo_commander.services.urdf_scene.component_meshes import (
    split_stl_components,
    _binary_triangle_records, _connected_triangle_groups, _separate_touching_parts,
)


def _write_stl(path: Path, triangles: list[tuple[tuple[float, float, float], ...]]) -> None:
    with path.open("wb") as stream:
        stream.write(b"test".ljust(80, b" "))
        stream.write(struct.pack("<I", len(triangles)))
        for triangle in triangles:
            values = (0.0, 0.0, 1.0, *(value for vertex in triangle for value in vertex))
            stream.write(struct.pack("<12fH", *values, 0))


def test_split_stl_components_groups_shared_vertices(tmp_path: Path) -> None:
    source = tmp_path / "assembly.stl"
    _write_stl(
        source,
        [
            ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
            ((1.0, 0.0, 0.0), (1.0, 1.0, 0.0), (0.0, 1.0, 0.0)),
            ((10.0, 0.0, 0.0), (11.0, 0.0, 0.0), (10.0, 1.0, 0.0)),
        ],
    )

    components = split_stl_components(source, tmp_path / "cache")

    assert [component.triangle_count for component in components] == [2, 1]
    assert all(component.path.exists() for component in components)
    assert split_stl_components(source, tmp_path / "cache") == components


def test_point_contact_does_not_join_parts(tmp_path):
    source = tmp_path / 'touching.stl'
    _write_stl(source, [((0,0,0),(1,0,0),(0,1,0)),
                        ((0,0,0),(-1,0,0),(0,-1,0))])
    parts = split_stl_components(source, tmp_path / 'cache')
    assert [p.triangle_count for p in parts] == [1,1]
    assert [p.parent_index for p in parts] == [1,1]


@pytest.mark.parametrize('name,parent_index,sizes', [
    ('L2', 1, [1308,572]), ('L4', 1, [1040,858]), ('L5', 3, [564,380]),
])
def test_owner_touching_shells_keep_geometry_and_legacy_ids(name,parent_index,sizes):
    source = Path(__file__).parents[2] / 'parol6_api_octopus/parol6/urdf_model/meshes' / f'{name}_simplified.stl'
    records = _binary_triangle_records(source.read_bytes())[1]
    original = _connected_triangle_groups(records)
    parts = _separate_touching_parts(records)
    assert sorted(i for group,_ in parts for i in group) == list(range(len(records)))
    assert [parent for _,parent in parts[:len(original)]] == list(range(1,len(original)+1))
    assert sorted([len(g) for g,p in parts if p == parent_index], reverse=True) == sizes
    for group,old in parts:
        assert set(group) <= set(original[old-1])
