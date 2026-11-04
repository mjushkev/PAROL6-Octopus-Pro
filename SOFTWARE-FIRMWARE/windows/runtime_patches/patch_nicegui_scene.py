"""Apply the PAROL6 TransformControls event fix to the pinned NiceGUI fork.

The NiceGUI commit pinned by Waldo Commander attaches TransformControls to
``record.mesh`` but later emits transform events through an undefined
``object`` variable.  The gizmo renders and can highlight, yet dragging never
reaches Commander's start/move/end callbacks.  Keep this small, fail-closed
runtime patch until the pinned dependency includes the upstream correction.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

PATCH_MARKER = "PAROL6_FIX_TRANSFORM_RECORD_MESH"
APPEARANCE_MARKER = "PAROL6_SOFT_MODEL_EDGES_V1"
FOREARM_MARKER = "PAROL6_FOREARM_COVER_DEPTH_V1"


def patch_forearm_surface_source(source: str) -> tuple[str, bool]:
    """Resolve the cover/housing coplanar faces without moving the model."""
    if FOREARM_MARKER in source:
        return source, False
    anchor = "      object.mesh.name = name;"
    if source.count(anchor) != 1:
        raise RuntimeError('NiceGUI name method differs from reviewed version')
    patch = anchor + """
      // PAROL6_FOREARM_COVER_DEPTH_V1
      if (name === 'robot-component:part:L4:06') {
        object.mesh.traverse(child => {
          if (child.isMesh && child.material) {
            child.material.polygonOffset = true;
            child.material.polygonOffsetFactor = -1;
            child.material.polygonOffsetUnits = -1;
            child.material.needsUpdate = true;
          }
        });
      }"""
    return source.replace(anchor, patch, 1), True


def patch_appearance_source(source: str) -> tuple[str, bool]:
    """Soft shape lighting and restrained crease edges on robot parts only."""
    if APPEARANCE_MARKER in source:
        return source, False
    lighting = """    this.scene.add(new THREE.AmbientLight(0xffffff, 0.7 * Math.PI));
    const light = new THREE.DirectionalLight(0xffffff, 0.3 * Math.PI);
    light.position.set(5, 10, 40);
    this.scene.add(light);"""
    soft_lighting = """    // PAROL6_SOFT_MODEL_EDGES_V1
    this.scene.add(new THREE.HemisphereLight(0xf1f5ff, 0x737981, 0.48 * Math.PI));
    const light = new THREE.DirectionalLight(0xfff5e8, 0.62 * Math.PI);
    light.position.set(-3, -4, 7);
    this.scene.add(light);
    const fill = new THREE.DirectionalLight(0xe6eeff, 0.18 * Math.PI);
    fill.position.set(4, 2, 3);
    this.scene.add(fill);"""
    name_anchor = "      object.mesh.name = name;"
    name_patch = name_anchor + """
      if (name.startsWith('robot-component:') && !object.mesh.userData.parolSoftEdges) {
        object.mesh.userData.parolSoftEdges = true;
        const surfaces = [];
        object.mesh.traverse(child => { if (child.isMesh && child.geometry) surfaces.push(child); });
        for (const surface of surfaces) {
          if (surface.material?.isMeshPhongMaterial) {
            surface.material.shininess = 35;
            surface.material.specular.setHex(0x303030);
          }
          const edges = new THREE.LineSegments(
            new THREE.EdgesGeometry(surface.geometry, 40),
            new THREE.LineBasicMaterial({color: 0x414951, transparent: true,
              opacity: 0.16, depthTest: true, depthWrite: false}));
          edges.userData.parolSoftEdge = true;
          edges.raycast = () => {};
          surface.add(edges);
        }
      }"""
    # STL.apply_material traverses children, so restore crease styling after
    # color/opacity updates (including preview and settings hover changes).
    end_anchor = """    },
    async move(object_id, x, y, z) {"""
    end_patch = """      object.mesh.traverse(child => {
        if (child.userData.parolSoftEdge) {
          child.material.color.setHex(0x414951);
          child.material.opacity = 0.16 * (opacity ?? 1);
          child.material.depthWrite = false;
        }
      });
    },
    async move(object_id, x, y, z) {"""
    for anchor in (lighting, name_anchor, end_anchor):
        if source.count(anchor) != 1:
            raise RuntimeError('NiceGUI appearance source differs from reviewed version')
    return source.replace(lighting, soft_lighting).replace(name_anchor, name_patch).replace(end_anchor, end_patch), True
BROKEN_ANCHOR = """      const record = await get_object(this.objects, object_id);
      if (!record) return false;
      const existing = this.transform_controls.get(object_id);"""
FIXED_ANCHOR = f"""      const record = await get_object(this.objects, object_id);
      if (!record) return false;
      const object = record.mesh; // {PATCH_MARKER}
      const existing = this.transform_controls.get(object_id);"""


def patch_source(source: str) -> tuple[str, bool]:
    """Return patched JavaScript and whether a modification was required."""
    if PATCH_MARKER in source:
        return source, False
    if BROKEN_ANCHOR not in source:
        raise RuntimeError(
            "Pinned NiceGUI scene.js no longer matches the reviewed source; "
            "refusing an unverified runtime patch."
        )
    if "object.getWorldPosition" not in source or "object_name: object.name" not in source:
        raise RuntimeError("NiceGUI transform emitter shape is not the reviewed version.")
    return source.replace(BROKEN_ANCHOR, FIXED_ANCHOR, 1), True


def locate_scene_js() -> Path:
    """Resolve the active NiceGUI scene component without importing NiceGUI."""
    spec = importlib.util.find_spec("nicegui")
    if spec is None or spec.origin is None:
        raise RuntimeError("NiceGUI is not installed in the Commander runtime.")
    return Path(spec.origin).resolve().parent / "elements" / "scene" / "scene.js"


def apply_runtime_patch(path: Path | None = None) -> tuple[Path, bool]:
    """Patch the selected runtime file in place and verify the result."""
    target = (path or locate_scene_js()).resolve()
    source = target.read_text(encoding="utf-8")
    patched, changed = patch_source(source)
    patched, appearance_changed = patch_appearance_source(patched)
    patched, forearm_changed = patch_forearm_surface_source(patched)
    changed = changed or appearance_changed or forearm_changed
    if changed:
        target.write_text(patched, encoding="utf-8", newline="\n")
    verified = target.read_text(encoding="utf-8")
    if PATCH_MARKER not in verified:
        raise RuntimeError(f"NiceGUI TransformControls patch did not verify: {target}")
    return target, changed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="verify without modifying")
    args = parser.parse_args()
    target = locate_scene_js()
    if args.check:
        if any(marker not in target.read_text(encoding="utf-8") for marker in (PATCH_MARKER, APPEARANCE_MARKER, FOREARM_MARKER)):
            raise RuntimeError(f"NiceGUI TransformControls patch is missing: {target}")
        print(f"Verified NiceGUI TransformControls patch: {target}")
        return 0
    patched_path, changed = apply_runtime_patch(target)
    verb = "Applied" if changed else "Verified"
    print(f"{verb} NiceGUI TransformControls patch: {patched_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
