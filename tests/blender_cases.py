"""Run in a disposable Blender process. Never save or change an existing scene file."""
from pathlib import Path
import sys
import unittest

import bpy

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use Blender in background with --factory-startup and no input scene")

SKILL = Path(__file__).resolve().parents[1]/"skills/scientific-figure-studio"
sys.path.insert(0, str(SKILL/"scripts"))
from mesh_check import inspect


def cube(name, location, side=1.):
    bpy.ops.mesh.primitive_cube_add(size=side, location=location)
    obj = bpy.context.object
    obj.name = name
    return obj


class GeometryTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.base = cube("Body", (0., 0., 0.))
        self.tip = cube("Probe", (0., 0., 1.))
        bpy.ops.object.camera_add(location=(0., 0., 10.))
        self.scene.camera = bpy.context.object
        self.scene.camera.data.type = 'ORTHO'
        self.scene.camera.data.ortho_scale = 10.

    def check(self, **kwargs):
        return inspect({"pairs": [{"a": "Body", "b": "Probe", **kwargs}]})["checks"][0]

    def test_floating_and_penetrating_probe(self):
        self.assertFalse(self.check(rule="touch", axis="z")["issues"])
        for z in (1.05, .95):
            self.tip.location.z = z
            self.assertTrue(self.check(rule="touch", axis="z")["issues"])

    def test_same_height_missing_contact(self):
        self.tip.location.x = 1.1
        row = self.check(rule="touch", axis="z")
        self.assertAlmostEqual(row["gap"], 0.)
        self.assertIn("no verified vertex-to-face contact", row["issues"])

    def test_camera_overlap_with_positive_world_gap(self):
        self.tip.location.z = 2.
        self.assertFalse(self.check(rule="gap", axis="z", min=.25)["issues"])
        row = self.check(rule="gap", axis="z", min=.25, projection={"axis": "x", "min": .02})
        self.assertLess(row["image_gap"], 0.)
        self.assertTrue(row["issues"])
        self.tip.location.x = 2.5
        self.assertFalse(self.check(rule="gap", axis="z", min=.25,
                                    projection={"axis": "x", "min": .02})["issues"])

    def test_surface_and_containment(self):
        self.tip.location.z = 3.
        self.assertFalse(self.check(rule="clear")["issues"])
        self.tip.location = (.25, .25, .35)
        self.assertIn("surface intersection or unintended contact", self.check(rule="clear")["issues"])
        self.tip.location = (0., 0., 0.)
        self.tip.scale = (.2, .2, .2)
        self.assertIn("nested or interleaved bounds, inspect containment", self.check(rule="clear")["issues"])

    def test_sampled_motion_restores_frame(self):
        for frame, z in [(1, 2.), (8, .8), (16, 2.)]:
            self.tip.location.z = z
            self.tip.keyframe_insert(data_path="location", frame=frame)
        self.scene.frame_set(21)
        result = inspect({"frames": [1, 8, 16], "pairs": [
            {"a": "Body", "b": "Probe", "rule": "gap", "axis": "z", "min": .25}]})
        self.assertFalse(result["ok"])
        self.assertEqual([r["frame"] for r in result["checks"] if r["issues"]], [8])
        self.assertEqual(self.scene.frame_current, 21)

    def test_invalid_pairs_stop(self):
        for plan in [{"pairs": []}, {"pairs": [{"a": "X", "b": "Probe", "rule": "clear"}]},
                     {"pairs": [{"a": "Body", "b": "Probe", "rule": "gap", "axis": "x", "min": -1}]}]:
            with self.assertRaises(ValueError):
                inspect(plan)


if __name__ == "__main__":
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(GeometryTests)
    if not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful():
        raise RuntimeError("Geometry test failure")
