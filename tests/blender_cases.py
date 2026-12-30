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

    def test_crossing_face_contact_without_a_vertex_witness(self):
        self.base.scale=(4.,.4,1.)
        self.tip.scale=(.4,4.,1.)
        contact=self.check(rule="touch",axis="z")
        self.assertFalse(contact["issues"])
        self.assertEqual(contact["witness"],"crossing support edges")
        self.tip.location.x=2.32
        self.assertTrue(self.check(rule="touch",axis="z")["issues"])
        self.tip.location=(0.,0.,.92)
        self.assertTrue(self.check(rule="touch",axis="z")["issues"])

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

    def test_opaque_wrong_part_blocks_a_correct_anchor(self):
        mark = {"name": "Base", "at": [.5, .5], "objects": ["Body"]}
        result = inspect({"targets": [mark]})
        self.assertFalse(result["ok"])
        self.assertEqual(result["targets"][0]["first_hit"], "Probe")
        self.tip.location.x = 2.
        self.assertTrue(inspect({"targets": [mark]})["ok"])
        mark["at"] = [.04, .04]
        miss = inspect({"targets": [mark]})["targets"][0]
        self.assertIsNone(miss["first_hit"])
        self.assertTrue(miss["issues"])

    def test_target_coordinate_system_and_camera_types(self):
        from bpy_extras.object_utils import world_to_camera_view
        self.tip.location = (1.35, .64, 1.)
        self.scene.camera.data.shift_x = .04
        bpy.context.view_layer.update()
        for camera in ("ORTHO", "PERSP"):
            self.scene.camera.data.type = camera
            bpy.context.view_layer.update()
            point = world_to_camera_view(self.scene, self.scene.camera, self.tip.location)
            data = {"name": "Tip", "at": [point.x, 1-point.y], "objects": ["Probe"]}
            report = inspect({"targets": [data]})
            self.assertTrue(report["ok"], report)
            data["at"][1] = point.y
            self.assertFalse(inspect({"targets": [data]})["ok"])

    def test_invalid_target_plan(self):
        record = {"name": "Tip", "at": [.5, .5], "objects": ["Probe"]}
        for bad in [{"at": [1.3, .2]}, {"objects": []}, {"objects": ["Unknown"]}, {"name": ""}]:
            with self.assertRaises(ValueError):
                inspect({"targets": [{**record, **bad}]})
        self.scene.render.use_border = True
        with self.assertRaisesRegex(ValueError, "border"):
            inspect({"targets": [record]})

    def test_invalid_pairs_stop(self):
        for plan in [{"pairs": []}, {"pairs": [{"a": "X", "b": "Probe", "rule": "clear"}]},
                     {"pairs": [{"a": "Body", "b": "Probe", "rule": "gap", "axis": "x", "min": -1}]}]:
            with self.assertRaises(ValueError):
                inspect(plan)


if __name__ == "__main__":
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(GeometryTests)
    if not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful():
        raise RuntimeError("Geometry test failure")
