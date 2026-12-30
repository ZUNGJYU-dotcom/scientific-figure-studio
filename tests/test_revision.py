"""Regression tests for edited PowerPoint callouts, reflows and safe updates."""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/scientific-figure-studio"
sys.path.insert(0, str(SKILL / "scripts"))

import agent_setup as setup
import paper
import parts as ppt
import studio
from evidence import fingerprint, read_json


def run(tool, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        status = tool.main([str(v) for v in args])
    return status, out.getvalue(), err.getvalue()


def shape(root, name):
    for tag in ("sp", "pic"):
        for obj in root.findall(".//p:" + tag, ppt.NS):
            if obj.find(".//p:cNvPr", ppt.NS).get("name") == name:
                return obj
    raise AssertionError(name)


def offset(node):
    return node.find("p:spPr/a:xfrm/a:off", ppt.NS)


class Folder(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()

    def make(self, plan, folder="first"):
        dest = self.work / folder
        dest.mkdir()
        paper.build_one(plan, self.work, dest)
        return dest


class Callouts(Folder):
    def setUp(self):
        super().setUp()
        self.plan = paper.demos()["device"]
        self.base = self.make(self.plan)
        self.source = self.base / "figure.pptx"

    def change(self, action):
        data = ppt.read_zip(self.source)
        root = ppt.xml(data[ppt.SLIDE])
        action(root)
        data[ppt.SLIDE] = ppt.pack(root)
        p = self.work / "edited.pptx"
        p.write_bytes(ppt.archive(data))
        return p

    def check(self, p, expect=None, project=True):
        args = ["check", p, "--strict", "--require-notes"]
        if project:
            args.extend(["--project", self.base / "figure.json"])
        code, out, err = run(studio, *args)
        self.assertEqual(code, int(bool(expect)), err or out)
        report = json.loads(out)
        if expect:
            self.assertIn(expect, {i["code"] for i in report["issues"]})
        return report

    def test_saved_plan_is_accepted_and_all_trios_checked(self):
        report = self.check(self.source)
        self.assertEqual(report["callouts"], {"inspected": 7, "matched_landmarks": 7})
        self.assertEqual(self.check(self.source, project=False)["callouts"]["matched_landmarks"], None)

    def test_dot_on_a_different_opaque_part(self):
        def move(root):
            offset(shape(root, "Anchor 1-1")).attrib.update(offset(shape(root, "Anchor 1-2")).attrib)

        p = self.change(move)
        report = self.check(p, "anchor-drift")
        self.assertIn("overlapping-anchors", {o["code"] for o in report["issues"]})
        self.assertIn("leader-through-anchor", {o["code"] for o in report["issues"]})
        self.check(p, "disconnected-anchor", project=False)

    def test_lost_dot_and_deleted_set(self):
        def remove(root, roles):
            for role in roles:
                root.find("p:cSld/p:spTree", ppt.NS).remove(shape(root, role + " 1-1"))

        p = self.change(lambda root: remove(root, ["Anchor"]))
        self.check(p, "incomplete-callout", project=False)
        p = self.change(lambda root: remove(root, ["Anchor", "Leader", "Leader label"]))
        self.check(p, "incomplete-callout")

    def test_moved_label_and_floating_dot(self):
        for role, dx, dy, reason in [
            ("Anchor 1-1", 85000, 0, "disconnected-anchor"),
            ("Leader label 1-1", 0, 380000, "disconnected-label"),
        ]:

            def move(root):
                spot = offset(shape(root, role))
                spot.set("x", str(int(spot.get("x")) + dx))
                spot.set("y", str(int(spot.get("y")) + dy))

            self.check(self.change(move), reason, project=False)

    def test_wrong_word_needs_matching_plan(self):
        def changed(root):
            shape(root, "Leader label 1-1").find(".//a:t", ppt.NS).text = "Base"

        p = self.change(changed)
        self.check(p, project=False)
        result = self.check(p, "callout-text-mismatch")
        item = next(e for e in result["issues"] if e["code"] == "callout-text-mismatch")
        self.assertEqual((item["expected"], item["actual"]), ("Clamp", "Base"))

    def test_replaced_picture_stretch_and_crop(self):
        data = ppt.read_zip(self.source)
        name = next(n for n in data if n.startswith("ppt/media/"))
        data[name] = (paper.ART / "beam_rest.png").read_bytes()
        p = self.work / "other.pptx"
        p.write_bytes(ppt.archive(data))
        self.check(p, "paper-picture-mismatch")

        def stretch(root):
            shape(root, "Picture 1").find("p:spPr/a:xfrm/a:ext", ppt.NS).set("cy", "1200000")

        self.check(self.change(stretch), "stretched-picture")

        def crop(root):
            fill = shape(root, "Picture 1").find("p:blipFill", ppt.NS)
            ppt.child(fill, "a:srcRect", l="25000")

        cropped = self.change(crop)
        self.check(cropped, "landmark-cropped")
        self.check(cropped, "paper-crop-changed")

    def test_changed_size_and_associated_file(self):
        data = ppt.read_zip(self.source)
        root = ppt.xml(data["ppt/presentation.xml"])
        root.find("p:sldSz", ppt.NS).set("cx", "6180000")
        data["ppt/presentation.xml"] = ppt.pack(root)
        p = self.work / "other-width.pptx"
        p.write_bytes(ppt.archive(data))
        self.check(p, "paper-size-mismatch")

    def test_protected_region_and_moved_leader(self):
        src = self.base / "figure.json"
        d = read_json(src)
        # A small protected area on an otherwise free part of the upper-left background.
        d["panels"][0]["keep_clear"] = [dict(name="Port", box=[0.09, 0.055, 0.12, 0.10])]
        src.write_text(studio.serial(d), encoding="utf8")
        self.assertEqual(self.check(self.source)["protected_zones"], 1)

        def move(root):
            spot = offset(shape(root, "Leader 1-1"))
            spot.set("y", str(int(spot.get("y")) - 385000))

        p = self.change(move)
        self.check(p, "protected-feature")


class Revisions(Folder):
    def test_reflow_sync_and_trace(self):
        original = self.make(paper.demos()["route"])
        before = setup.manifest(original)
        new = self.work / "revision"
        args = [
            "revise",
            original,
            "--rename",
            "Align pillars",
            "Align spacers",
            "--flow",
            "column",
            "--caption",
            "Assembly with spacers.",
            "--width-mm",
            85,
            "--out",
            new,
        ]
        code, _, err = run(paper, *args)
        self.assertEqual(code, 0, err)
        self.assertEqual(setup.manifest(original), before)
        self.assertIn("caption_zh", err)
        result = read_json(new / "report.json")
        self.assertEqual((result["flow"], result["width_mm"]), ("column", 85))
        self.assertEqual(result["revision"]["previous_pptx_sha256"], fingerprint(original / "figure.pptx"))
        for key, digest in result["files"].items():
            self.assertEqual(digest, fingerprint(new / key))
        self.assertEqual(read_json(new / "figure.json")["panels"][1]["detail"], "Align spacers")
        self.assertIn("Assembly with spacers.", (new / "caption.txt").read_text(encoding="utf8"))
        data = ppt.read_zip(new / "figure.pptx")
        self.assertIn(b"Assembly with spacers.", data[ppt.NOTES])
        self.assertIn(b"Align spacers", data[ppt.SLIDE])
        self.assertIn(b"Align spacers", (new / "figure.svg").read_bytes())
        self.assertEqual(run(paper, *args)[0], 2)

    def test_duplicate_and_swap(self):
        plan = paper.demos()["pair"]
        dest = self.make(plan)
        result = self.work / "out"
        args = [
            "revise",
            dest / "figure.json",
            "--rename",
            "Reference state",
            "Under compression",
            "--rename",
            "Under compression",
            "Reference state",
            "--out",
            result,
        ]
        self.assertEqual(run(paper, *args)[0], 0)
        labels = [item["title"] for item in read_json(result / "figure.json")["panels"]]
        self.assertEqual(labels, ["Under compression", "Reference state"])
        plan["panels"][0]["title"] = "Under compression"
        dup = self.make(plan, "ambiguous")
        fresh = self.work / "no-result"
        code, _, err = run(paper, "revise", dup, "--rename", "Under compression", "A", "--out", fresh)
        self.assertEqual(code, 2)
        self.assertIn("panel 2", err)
        self.assertFalse(fresh.exists())

    def test_manual_edit_must_be_reconciled(self):
        original = self.make(paper.demos()["device"])
        for filename in ("figure.pptx", "figure.svg", "caption.txt", "figure.json"):
            with self.subTest(filename=filename):
                f = original / filename
                old = f.read_bytes()
                f.write_bytes(old + b" ")
                p = self.work / "not-created"
                code, _, err = run(paper, "revise", original, "--rename", "Clamp", "Jaw", "--out", p)
                self.assertEqual(code, 2)
                self.assertIn(filename, err)
                self.assertFalse(p.exists())
                self.assertEqual(f.read_bytes(), old + b" ")
                f.write_bytes(old)

    def test_changed_source_art_and_moved_folder(self):
        plan = paper.demos()["pair"]
        for panel in plan["panels"]:
            p = panel["image"][1:] + ".png"
            shutil.copyfile(paper.ART / p, self.work / p)
            panel["image"] = p
        home = self.make(plan)
        new = self.work / "搬移后的项目"
        home.rename(new)
        self.assertEqual(run(paper, "revise", new, "--palette", "mono", "--out", self.work / "ok")[0], 0)
        shutil.copyfile(paper.ART / "electrode.png", new / "artwork-01.png")
        code, _, err = run(paper, "revise", new, "--preset", "single", "--out", self.work / "stop")
        self.assertEqual(code, 2)
        self.assertIn("artwork-01.png", err)
        self.assertFalse((self.work / "stop").exists())


class Install(Folder):
    def setUp(self):
        super().setUp()
        self.project = self.work / "学生项目"
        self.project.mkdir()
        self.target = self.project / ".agents" / "skills" / setup.NAME

    def stage(self):
        self.target.mkdir(parents=True)
        (self.target / "SKILL.md").write_text("Earlier version", encoding="utf8")
        return setup.bundle_id(setup.manifest(self.target))

    def test_extra_local_file_does_not_follow_source(self):
        staging = self.work / "extracted"
        shutil.copytree(SKILL, staging, ignore=shutil.ignore_patterns("__pycache__"))
        (staging / "notes-from-author.txt").write_text("Do not ship", encoding="utf8")
        with patch.object(setup, "SOURCE", staging), contextlib.redirect_stdout(io.StringIO()):
            setup.setup("codex", self.project, True)
        self.assertFalse((self.target / "notes-from-author.txt").exists())
        self.assertEqual(setup.manifest(self.target), setup.payload())

    def test_recognized_upgrade_preview_apply_and_repeat(self):
        digest = self.stage()
        with patch.object(setup, "PREVIOUS", {"0.8.1": digest}), contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(setup.setup("codex", self.project, False, True))
            self.assertFalse((self.project / ".sfs-backups").exists())
            self.assertEqual(setup.setup("codex", self.project, True, True), self.target)
            setup.setup("codex", self.project, True, True)
        (backup,) = list((self.project / ".sfs-backups").iterdir())
        self.assertEqual(setup.bundle_id(setup.manifest(backup)), digest)
        self.assertEqual(setup.manifest(self.target), setup.payload())

    def test_local_edition_is_not_replaced(self):
        self.stage()
        before = setup.manifest(self.target)
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "Local changes"):
            setup.setup("codex", self.project, True, True)
        self.assertEqual(before, setup.manifest(self.target))
        self.assertFalse((self.project / ".sfs-backups").exists())

    def test_upgrade_rolls_back_if_new_folder_cannot_be_promoted(self):
        digest = self.stage()
        rename = Path.rename

        def update(path, target):
            if path.name.startswith(".sfs-") and target == self.target:
                raise PermissionError("Simulated locked destination")
            return rename(path, target)

        with (
            patch.object(setup, "PREVIOUS", {"1.2.0": digest}),
            patch.object(Path, "rename", update),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(PermissionError),
        ):
            setup.setup("codex", self.project, True, True)
        self.assertEqual(setup.bundle_id(setup.manifest(self.target)), digest)
        self.assertFalse(list(self.target.parent.glob(".sfs-*")))

    def test_incomplete_source(self):
        source = self.work / "invalid"
        source.mkdir()
        with self.assertRaisesRegex(ValueError, "Incomplete installation"):
            setup.payload(source)

    def test_actual_core_generation(self):
        code, _, err = run(setup, "--self-test")
        self.assertEqual(code, 0, err)


if __name__ == "__main__":
    unittest.main()
