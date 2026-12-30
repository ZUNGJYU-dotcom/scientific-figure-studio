"""Validate packaged teaching illustrations, direction marks, and transferable source plans."""

import json
import math
from pathlib import Path
import sys
import unittest
import zipfile
from xml.etree import ElementTree as ET

SKILL = Path(__file__).resolve().parents[1] / "skills/scientific-figure-studio"
sys.path.insert(0, str(SKILL / "scripts"))

import gallery
import parts
import studio
from evidence import read_json, fingerprint, records
from studies.catalog import CASES, TOPICS, citation
from test_revision import Folder, run, shape


class Archive(Folder):
    @classmethod
    def setUpClass(cls):
        cls.index = read_json(gallery.LIBRARY / "views.json")
        cls.views = cls.index["views"]

    def test_release_is_complete_and_registered(self):
        deck = gallery.LIBRARY / gallery.ATLAS
        self.assertEqual(self.index["version"], studio.VERSION)
        self.assertEqual(self.index["deck_sha256"], fingerprint(deck))
        self.assertEqual(set(CASES), set(TOPICS))
        self.assertEqual(len(TOPICS), 15)
        self.assertEqual(len(self.views), 47)
        with zipfile.ZipFile(deck) as z:
            self.assertIsNone(z.testzip())
            for key, case in TOPICS.items():
                rec = records({k: citation(k) for k in case["refs"]})
                self.assertTrue(rec)
                for mm in rec.values():
                    self.assertIn("doi" if "doi" in mm else "url", mm)
                    self.assertEqual(mm["kind"], "reference")
                views = [self.views[key + "-" + v] for v in gallery.view_names(key)]
                self.assertTrue(views[0]["labels"])
                self.assertEqual(len(case["labels"]), len(views) - 1)
                for meta in views[1:]:
                    self.assertEqual(meta["projection"], views[1]["projection"])
                for meta in views:
                    raw = z.read("ppt/media/" + meta["sha256"][:32] + ".png")
                    self.assertEqual(gallery.digest(raw), meta["sha256"])
                    self.assertEqual(
                        [int.from_bytes(raw[i : i + 4], "big") for i in [16, 20]], meta["size"]
                    )
                    self.assertTrue(meta["conditions"] or meta["pairs"] or meta["landmarks"])
                    self.assertTrue(all(not p["issues"] for p in meta["pairs"]))
                    self.assertEqual(len(meta["landmarks"]), len(meta["labels"]))
                    for p, t in zip(meta["landmarks"], meta["labels"]):
                        self.assertFalse(p["issues"])
                        self.assertIn(p["first_hit"], p["expected"])
                        self.assertEqual(p["at"], t["at"])
                        self.assertEqual(p["name"], t["text"])

    def test_individual_figures_and_combined_deck(self):
        out = self.work / "research copy"
        code, _, err = run(gallery, "build", "--subjects", "arm", "eye", "--collection", "--out", out)
        self.assertEqual(code, 0, err)
        report = studio.audit(out / gallery.ATLAS, require_notes=True)
        self.assertEqual((report["slides"], report["notes"], report["ok"]), (4, 4, True))
        for subject in ("eye", "arm"):
            for label in ("structure", "comparison"):
                folder = out / "figures" / (subject + "-" + label)
                self.assertTrue((folder / "figure.svg").is_file())
                info = read_json(folder / "report.json")
                self.assertTrue(info["preflight"]["ok"])
                plan = read_json(folder / "figure.json")
                self.assertTrue(all((folder / p["image"]).is_file() for p in plan["panels"]))
                self.assertEqual(
                    run(
                        studio,
                        "check",
                        folder / "figure.pptx",
                        "--project",
                        folder / "figure.json",
                        "--strict",
                        "--require-notes",
                    )[0],
                    0,
                )
                self.assertEqual(len((folder / "caption.txt").read_text("utf8").splitlines()), 2)
        self.assertEqual(run(gallery, "build", "--subjects", "eye", "--out", out)[0], 2)

    def test_every_subject_has_complementary_views(self):
        grouped = {field: [k for k, v in TOPICS.items() if v["field"] == field] for field in gallery.FIELDS}
        for field in ("Biology", "Chemistry", "Environment", "Materials", "Medicine"):
            self.assertGreaterEqual(len(grouped[field]), 2)
        deck = parts.read_zip(gallery.LIBRARY / gallery.ATLAS)
        self.assertEqual(len([key for key in deck if key.startswith("ppt/media/")]), len(self.views))
        for i, case in enumerate(TOPICS.values()):
            for j, role in enumerate(("structure", "comparison")):
                n = i * 2 + j + 1
                page = parts.xml(deck[f"ppt/slides/slide{n}.xml"])
                self.assertEqual(page.find("p:cSld", parts.NS).get("name"), case[role][0])
                notes = deck[f"ppt/notesSlides/notesSlide{n}.xml"].decode("utf8")
                self.assertIn(case[role][2], notes)
                self.assertIn("Background 1", notes)

    def test_arrow_direction_is_checked_against_the_original(self):
        out = self.work / "battery"
        self.assertEqual(run(gallery, "build", "--subjects", "cell", "--out", out)[0], 0)
        folder = out / "figures/cell-comparison"
        p = folder / "figure.pptx"
        pkg = parts.read_zip(p)
        root = parts.xml(pkg[parts.SLIDE])
        trace = shape(root, "Path 1-1 shaft")
        xf = trace.find("p:spPr/a:xfrm", parts.NS)
        xf.set("flipH", "1")
        pkg[parts.SLIDE] = parts.pack(root)
        revised = self.work / "reversed.pptx"
        revised.write_bytes(parts.archive(pkg))
        code, data, err = run(studio, "check", revised, "--strict", "--project", folder / "figure.json")
        self.assertEqual(code, 1, err)
        findings = json.loads(data)["issues"]
        self.assertIn("direction-drift", {i["code"] for i in findings})
        self.assertIn("disconnected-arrowhead", {i["code"] for i in findings})

    def test_check_registered_enlargements_and_crop_drift(self):
        out = self.work / "robot"
        code, _, err = run(gallery, "build", "--subjects", "arm", "--out", out)
        self.assertEqual(code, 0, err)
        folder = out / "figures/arm-comparison"
        d = read_json(folder / "figure.json")
        self.assertEqual(len(d["detail_box"]), 4)
        report = read_json(folder / "report.json")
        self.assertEqual(len(report["images"]), 6)
        self.assertTrue(all(p["ppi"] >= 300 for p in report["images"]))
        self.assertTrue(all(a["detail_box"] == d["detail_box"] for a in report["images"][3:]))
        svg = ET.parse(folder / "figure.svg")
        self.assertEqual(len(svg.findall(".//{*}svg")), 3)
        data = parts.read_zip(folder / "figure.pptx")
        slide = parts.xml(data[parts.SLIDE])
        detail = shape(slide, "Detail b")
        detail.find("p:blipFill/a:srcRect", parts.NS).set("l", "51700")
        data[parts.SLIDE] = parts.pack(slide)
        bad = out / "crop.pptx"
        bad.write_bytes(parts.archive(data))
        ret, raw, err = run(studio, "check", bad, "--project", folder / "figure.json", "--strict")
        self.assertEqual(ret, 1, err)
        self.assertIn("paper-crop-changed", {e["code"] for e in json.loads(raw)["issues"]})

    def test_no_title_revision_keeps_sources_and_caption(self):
        import paper

        out = self.work / "source"
        self.assertEqual(run(gallery, "build", "--subjects", "cell", "--out", out)[0], 0)
        original = out / "figures/cell-comparison"
        fresh = self.work / "new"
        code, _, err = run(paper, "revise", original, "--no-heading", "--no-legend", "--out", fresh)
        self.assertEqual(code, 0, err)
        before, after = [parts.read_zip(p / "figure.pptx") for p in (original, fresh)]
        self.assertEqual(before[parts.NOTES], after[parts.NOTES])
        self.assertNotIn(b"Figure heading", after[parts.SLIDE])
        self.assertNotIn(b"Figure key", after[parts.SLIDE])
        self.assertEqual((original / "caption.txt").read_bytes(), (fresh / "caption.txt").read_bytes())

    def test_scientific_direction_conventions(self):
        for mode, sign in (("discharge", 1), ("charge", -1)):
            arrows = self.views["cell-" + mode]["arrows"]
            self.assertEqual(len(arrows), 2)
            self.assertTrue(all((a["end"][0] - a["start"][0]) * sign > 0 for a in arrows))
        for mode, sign in (("send", 1), ("echo", -1)):
            (arrow,) = self.views["ultrasound-" + mode]["arrows"]
            self.assertGreater((arrow["end"][1] - arrow["start"][1]) * sign, 0)
        paths = self.views["heatpipe-section"]["arrows"]
        self.assertEqual([p["color"] for p in paths], ["copper", "blue"])
        self.assertGreater(paths[0]["end"][0], paths[0]["start"][0])
        self.assertLess(paths[1]["end"][0], paths[1]["start"][0])
        for mode in ("near", "far"):
            rays = self.views["eye-" + mode]["arrows"]
            self.assertTrue(all(not ray["head"] for ray in rays))
            self.assertLess(math.dist(rays[2]["end"], rays[5]["end"]), 0.0001)

    def test_parallel_jaw_contacts_and_lift(self):
        for mode, jaw, fixture in [
            ("approach", "gap", "touch"),
            ("grasp", "touch", "touch"),
            ("transfer", "touch", "gap"),
        ]:
            pairs = self.views["arm-" + mode]["pairs"]
            checks = {(c["a"], c["b"]): c["rule"] for c in pairs}
            self.assertEqual(checks["Pad 0", "Workpiece"], jaw)
            self.assertEqual(checks["Workpiece", "Pad 1"], jaw)
            self.assertEqual(checks["Fixture", "Workpiece"], fixture)
            self.assertTrue(all(not r["issues"] for r in pairs))


class Portable(Folder):
    def test_all_taiji_lettering_keeps_requested_type_size(self):
        import paper

        plan = self.work / "plan"
        self.assertEqual(run(paper, "init", "taiji", "--portable", "--font-pt", 9, "--out", plan)[0], 0)
        raw = read_json(plan / "figure.json")
        self.assertEqual(len(list(plan.glob("artwork-*.png"))), 14)
        self.assertFalse(any(d["image"].startswith("@") for d in paper.radial.rows(raw)))
        large = self.work / "large"
        small = self.work / "small"
        self.assertEqual(run(paper, "build", plan / "figure.json", "--out", large)[0], 0)
        code, _, err = run(
            paper, "revise", large, "--width-mm", 85, "--rename", "Indented", "Loaded", "--out", small
        )
        self.assertEqual(code, 0, err)
        for path in (large, small):
            tree = parts.xml(parts.read_zip(path / "figure.pptx")[parts.SLIDE])
            sizes = {int(x.get("sz")) for x in tree.findall(".//a:r/a:rPr", parts.NS)}
            self.assertEqual(sizes, {900})
            svg = ET.parse(path / "figure.svg")
            self.assertEqual({float(x.get("font-size")) for x in svg.findall(".//{*}text")}, {9.0})
            self.assertEqual(len(list(path.glob("artwork-*.png"))), 14)
        self.assertIn(b"Loaded", (small / "figure.svg").read_bytes())
        self.assertIn(b"Indented", (large / "figure.svg").read_bytes())

    def test_orbit_is_always_nondirectional(self):
        import radial
        import paper

        d = radial.examples()["orbit"]
        d["arrows"] = False
        self.make(d)
        with self.assertRaises(ValueError):
            paper.render(dict(d, arrows=True), self.work)


if __name__ == "__main__":
    unittest.main()
