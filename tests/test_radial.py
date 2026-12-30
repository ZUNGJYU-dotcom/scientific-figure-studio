"""Structural, typographic and provenance checks for both illustrated rings."""

from collections import Counter
import copy
import json
from pathlib import Path
import shutil
import sys
import unittest
from xml.etree import ElementTree as ET

SKILL = Path(__file__).resolve().parents[1] / "skills/scientific-figure-studio"
sys.path.insert(0, str(SKILL / "scripts"))

from evidence import Invalid, read_json
import paper
import radial
import parts as ppt
from test_revision import Folder, run, shape
import studio


class Rings(Folder):
    def test_editable_sources_and_matching_svg(self):
        for kind, pictures, groups, doi in [
            ("taiji", 14, 22, "10.1007/s40820-023-01013-9"),
            ("orbit", 9, 13, "10.1021/acsnano.3c04089"),
        ]:
            with self.subTest(kind=kind):
                dest = self.make(paper.demos()[kind], kind)
                data = ppt.read_zip(dest / "figure.pptx")
                self.assertEqual(data, ppt.read_zip(radial.ART / (kind + ".pptx")))
                root = ppt.xml(data[ppt.SLIDE])
                slide = root.find("p:cSld/p:spTree", ppt.NS)
                ids = [i.get("id") for i in slide.findall(".//p:cNvPr", ppt.NS)]
                self.assertEqual(len(set(ids)), len(ids))
                self.assertEqual(len(slide.findall(".//p:pic", ppt.NS)), pictures)
                self.assertEqual(len(slide.findall(".//p:grpSp", ppt.NS)), groups)
                self.assertTrue(slide.findall(".//a:cubicBezTo", ppt.NS))
                runs = Counter(v.text for v in slide.findall(".//a:t", ppt.NS))
                self.assertGreater(len(runs), 10)
                svg = ET.parse(dest / "figure.svg")
                self.assertEqual(Counter(node.text for node in svg.findall(".//{*}text")), runs)
                self.assertEqual(len(svg.findall(".//{*}g")), groups)
                self.assertEqual(len(svg.findall(".//{*}image")), pictures)
                self.assertTrue(
                    all(
                        node.get("{http://www.w3.org/1999/xlink}href").startswith("data:image/png;base64,")
                        for node in svg.findall(".//{*}image")
                    )
                )
                self.assertIn(doi.encode(), data[ppt.NOTES])
                self.assertIn(b"CC BY 4.0", data[ppt.NOTES])
                self.assertIn(b"fiber_models.py", data[ppt.NOTES])
                self.assertEqual(
                    (dest / "caption.txt").read_text(encoding="utf8").splitlines(),
                    [paper.demos()[kind][key] for key in ("caption_zh", "caption")],
                )

    def test_single_column_preserves_font_and_links_every_key(self):
        for kind, n in (("taiji", 12), ("orbit", 8)):
            draft = self.make(paper.demos()[kind], kind)
            compact = self.work / (kind + "-compact")
            code, _, err = run(paper, "revise", draft, "--width-mm", 85, "--out", compact)
            self.assertEqual(code, 0, err)
            output = read_json(compact / "report.json")
            self.assertEqual(output["width_mm"], 85)
            self.assertEqual(output["label_mode"], "below")
            root = ppt.xml(ppt.read_zip(compact / "figure.pptx")[ppt.SLIDE])
            self.assertTrue(
                all(
                    int(span.get("sz")) >= 900 for span in root.findall(".//p:txBody/a:p/a:r/a:rPr", ppt.NS)
                )
            )
            items = [item["title"] for group in paper.demos()[kind]["sectors"] for item in group["items"]]
            for k in range(n):
                letter = shape(root, "Item label " + str(k + 1)).findtext(".//a:t", namespaces=ppt.NS)
                self.assertEqual(letter, chr(97 + k))
                legend = {}
                for entry in root.findall(".//p:sp", ppt.NS):
                    role = entry.find(".//p:cNvPr", ppt.NS).get("name")
                    if role.startswith("Key letter "):
                        index = role.split()[-1]
                        text = " ".join(
                            t.text for t in shape(root, "Key label " + index).findall(".//a:t", ppt.NS)
                        )
                        legend[entry.findtext(".//a:t", namespaces=ppt.NS)] = text
                self.assertEqual(legend[letter], items[k])
            code, raw, err = run(
                studio,
                "check",
                compact / "figure.pptx",
                "--strict",
                "--require-notes",
                "--project",
                compact / "figure.json",
            )
            self.assertEqual(code, 0, err or raw)
            self.assertTrue(json.loads(raw)["accepted"])

    def test_long_names_move_to_key_without_truncation(self):
        for kind, plan in radial.examples().items():
            plan["center"][0]["title"] = "Reference position without load"
            plan["sectors"][0]["title"] = "Contact mechanics"
            plan["sectors"][0]["items"][0]["title"] = "Spherical contact probe"
            if kind == "taiji":
                plan["bands"][0] = "Experimental loading"
            dest = self.make(plan, kind)
            svg = ET.parse(dest / "figure.svg")
            text = " ".join(node.text for node in svg.findall(".//{*}text"))
            for expected in (
                "Reference position without load",
                "Contact mechanics",
                "Spherical contact probe",
            ):
                self.assertIn(expected, text)
            with self.assertRaises(Invalid):
                paper.render(dict(plan, key="inline"), self.work)

    def test_variable_sector_counts_and_alternatives(self):
        for groups in ((1, 2), (2, 2, 2), (1, 1, 2, 1)):
            plan = radial.examples()["orbit"]
            plan["sectors"] = plan["sectors"][: len(groups)]
            for group, howmany in zip(plan["sectors"], groups):
                group["items"] = group["items"][:howmany]
            dest = self.make(plan, str(len(groups)))
            self.assertEqual(len(read_json(dest / "report.json")["images"]), 1 + sum(groups))

    def test_original_material_cross_folder_rebuild(self):
        plan = radial.examples()["orbit"]
        plan["sources"] = {
            "author": {"kind": "original", "credit": "Author drawings", "locator": "Study A"}
        }
        for j, part in enumerate(radial.rows(plan)):
            path = f"panel {j}.png"
            shutil.copyfile(radial.ART / (part["image"][1:] + ".png"), self.work / path)
            part.update(source="author", image=path)
        first = self.make(plan)
        copied = self.work / "Folder with spaces"
        shutil.copytree(first, copied)
        result = read_json(copied / "figure.json")
        for j, p in enumerate(radial.rows(result), 1):
            self.assertEqual(p["image"], f"artwork-{j:02}.png")
            self.assertTrue((copied / p["image"]).exists())
        second = self.work / "rebuilt"
        code, _, err = run(paper, "build", copied / "figure.json", "--out", second)
        self.assertEqual(code, 0, err)
        self.assertEqual(ppt.read_zip(first / "figure.pptx"), ppt.read_zip(second / "figure.pptx"))
        self.assertEqual((first / "figure.svg").read_bytes(), (second / "figure.svg").read_bytes())
        notes = ppt.read_zip(second / "figure.pptx")[ppt.NOTES]
        self.assertIn(b"Author drawings", notes)
        self.assertNotIn(b"fiber_models.py", notes)

    def test_moved_inset_crosses_curved_sector_even_when_no_labels_touch(self):
        home = self.make(paper.demos()["taiji"])
        data = ppt.read_zip(home / "figure.pptx")
        root = ppt.xml(data[ppt.SLIDE])
        pos = shape(root, "Item picture 1").find("p:spPr/a:xfrm/a:off", ppt.NS)
        pos.set("x", str(int(pos.get("x")) + 340000))
        data[ppt.SLIDE] = ppt.pack(root)
        path = self.work / "moved.pptx"
        path.write_bytes(ppt.archive(data))
        self.assertEqual(run(studio, "check", path, "--strict")[0], 0)
        code, raw, err = run(studio, "check", path, "--strict", "--project", home / "figure.json")
        self.assertEqual(code, 1, err)
        report = json.loads(raw)
        self.assertEqual(report["sector_checks"], 41)
        self.assertIn("picture-crosses-sector", {v["code"] for v in report["issues"]})

    def test_swapping_intact_pictures_between_sectors(self):
        home = self.make(paper.demos()["orbit"])
        data = ppt.read_zip(home / "figure.pptx")
        root = ppt.xml(data[ppt.SLIDE])
        a, b = [shape(root, "Item picture " + str(i)).find("p:spPr/a:xfrm/a:off", ppt.NS) for i in (1, 2)]
        a.attrib, b.attrib = b.attrib, a.attrib
        data[ppt.SLIDE] = ppt.pack(root)
        path = self.work / "swapped.pptx"
        path.write_bytes(ppt.archive(data))
        code, out, err = run(studio, "check", path, "--strict", "--project", home / "figure.json")
        self.assertEqual(code, 1, err)
        self.assertEqual(len([v for v in json.loads(out)["issues"] if v["code"] == "wrong-sector"]), 2)

    def test_reject_missing_or_mislabeled_art(self):
        base = radial.examples()["taiji"]
        for name, change in {
            "missing center": lambda p: p["center"].pop(),
            "removed sector": lambda p: p["sectors"].pop(),
            "extra exemplar": lambda p: p["sectors"][0]["items"].append(p["center"][0]),
            "empty heading": lambda p: p["bands"].__setitem__(0, ""),
            "non-English": lambda p: p["sectors"][0].update(title="外圈"),
            "demo as evidence": lambda p: p["sources"]["model"].update(kind="original"),
            "uncredited": lambda p: p["center"][0].pop("source"),
            "legend": lambda p: p.update(key="cut"),
            "arrows": lambda p: p.update(arrows="yes"),
            "unknown art": lambda p: p["center"][0].update(image="@not_here"),
        }.items():
            plan = copy.deepcopy(base)
            change(plan)
            with self.subTest(name=name), self.assertRaises(Invalid):
                paper.render(plan, self.work)


if __name__ == "__main__":
    unittest.main()
