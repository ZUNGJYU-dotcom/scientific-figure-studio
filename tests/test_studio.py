"""End-to-end checks for the public copy. No network, account or desktop app required."""
import contextlib
import importlib.util
import io
import json
import math
from pathlib import Path
from unittest.mock import patch
import struct
import sys
import tempfile
import unittest
import zlib

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO/"skills/scientific-figure-studio"
sys.path.insert(0, str(SKILL/"scripts"))

import collisions as checks
from composer import LAYOUTS
from drawing import area, position
from evidence import Invalid, fingerprint, library_index, local, read_json, records, safe_id
import parts as pp
from png_source import picture_png
import studio

PIL = importlib.util.find_spec("PIL") is not None


def chunk(tag, content):
    return struct.pack(">I", len(content))+tag+content+struct.pack(">I", zlib.crc32(tag+content))


def small_png(color=0, *, stream=None, width=4):
    """Synthetic pixel fixture only. No visual assets are written to the repository."""
    raw = b"\0"+bytes([color, 50, 20, 255])*min(4, width)
    if stream is None:
        stream = zlib.compress(raw*3)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", struct.pack(">IIBBBBB", width, 3, 8, 6, 0, 0, 0))
            +chunk(b"tEXt", b"Author\x00PRIVATE_TEST_FIELD")+chunk(b"IDAT", stream)+chunk(b"IEND", b""))


def find(page, name):
    for node in page.iter():
        if node.tag not in (pp.q("p:sp"), pp.q("p:pic"), pp.q("p:grpSp")):
            continue
        if node.find(".//p:cNvPr", pp.NS).get("name") == name:
            return node
    raise AssertionError(name)


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def file(self, name, content):
        result = self.path/name
        result.parent.mkdir(parents=True, exist_ok=True)
        result.write_bytes(content if isinstance(content, bytes) else studio.serial(content).encode())
        return result

    def edit(self, callback, layout="pair"):
        package = pp.read_zip(studio.TEMPLATES/(layout+".pptx"))
        page = pp.xml(package[pp.SLIDE])
        callback(page)
        package[pp.SLIDE] = pp.pack(page)
        return self.file("changed.pptx", pp.archive(package))

    def command(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return studio.main([str(i) for i in args])

    def project(self, *layouts):
        return studio.selection(read_json(studio.EXAMPLE), layouts)


class BuildTests(Workspace):
    def test_all_templates_and_collection(self):
        result = studio.build(studio.EXAMPLE, self.path/"demo", bundle=True)
        self.assertEqual([x["layout"] for x in result["figures"]], list(LAYOUTS))
        for row in result["figures"]:
            with self.subTest(row["layout"]):
                file = self.path/"demo"/row["pptx"]
                self.assertEqual(row["sha256"], fingerprint(file))
                self.assertEqual(pp.read_zip(file), pp.read_zip(studio.TEMPLATES/(row["layout"]+".pptx")))
                self.assertEqual(row["audit"]["notes"], 1)
                self.assertFalse(row["audit"]["review"])
                self.assertTrue(row["audit"]["ok"])
                self.assertTrue(row["source_keys"])
                data = pp.read_zip(file)
                self.assertTrue(pp.xml(data[pp.SLIDE]).findall(".//p:grpSp", pp.NS))
                self.assertFalse(any(k.startswith(("ppt/charts/", "ppt/embeddings/")) for k in data))
                self.assertNotIn(b"<a:tbl", data[pp.SLIDE])
                self.assertNotIn(b"@template", data[pp.SLIDE])
                self.assertIn(b"Sources", data[pp.NOTES])
                self.assertFalse(any("\u3400" <= c <= "\u9fff" for text in pp.xml(data[pp.SLIDE]).itertext()
                                     for c in text))
                if row["layout"] in ("atlas", "taxonomy"):
                    self.assertIn(b"creativecommons.org/licenses/by/4.0/", data[pp.NOTES])
        audit = result["collection"]["audit"]
        self.assertEqual((audit["slides"], audit["notes"], audit["labels"]), (7, 7, 176))
        self.assertEqual(len(list((self.path/"demo").glob("*.pptx"))), 8)
        self.assertTrue(audit["ok"])
        self.assertFalse(audit["review"])

    def test_target_plans_follow_embedded_images(self):
        sample = read_json(studio.EXAMPLE)
        source = {f["layout"]: f for f in sample["figures"]}
        left, right = source["pair"]["panels"]
        for key, panel in [("reference", left), ("compressed", right), ("exploded", source["assembly"])]:
            plan = read_json(SKILL/"assets/checks"/("targets-"+key+".json"))
            self.assertEqual([(row["name"], row["at"]) for row in plan["targets"]],
                             [(row["text"], row["at"]) for row in panel["labels"]])

    def test_selection_and_manifest(self):
        command = self.command
        self.assertEqual(command("init", "--layout", "route", "--out", self.path/"new"), 0)
        cfg = self.path/"new/project.json"
        self.assertEqual(len(read_json(cfg)["figures"]), 1)
        self.assertEqual(command("build", cfg, "--out", self.path/"ready"), 0)
        self.assertEqual(command("build", cfg, "--out", self.path/"ready"), 2)
        self.assertEqual(command("build", cfg, "--layout", "assembly", "--out", self.path/"other"), 2)
        manifest = read_json(self.path/"ready/manifest.json")
        self.assertEqual(manifest["project_sha256"], fingerprint(cfg))
        self.assertFalse((self.path/"other").exists())
        self.assertFalse(any(self.path.glob(".studio-*")))

    def test_real_replacement_no_example_carryover(self):
        plan = self.project("pair")
        plan.pop("example")
        plan["sources"] = {
            "device": {"kind": "model", "credit": "Laboratory A", "locator": "Fixture 2"},
            "paper": {"kind": "reference", "credit": "Author", "locator": "Figure 1",
                      "doi": "https://doi.org/10.1007/s40820-023-01013-9"}}
        fig = plan["figures"][0]
        fig.update(title="Elastic response", caption="Two states of a mount.", id="rebound",
                   refs={"Physical context": "paper"})
        fig.pop("credit")
        fig.pop("note", None)
        for i, p in enumerate(fig["panels"], 1):
            p.pop("motion", None)
            p.update(title="Phase "+str(i), labels=[], image={
                "path": f"art/{i}.png", "alt": f"Test drawing {i}", "source": "device"})
            self.file(f"art/{i}.png", small_png(i))
        fig["panels"][0]["motion"] = {"start": [.25, .1], "end": [.25, .35]}
        result = studio.build(self.file("new.json", plan), self.path/"custom", bundle=True)
        self.assertFalse(result["figures"][0]["example"])
        self.assertEqual(list(result["figures"][0]["source_keys"]), ["device", "paper"])
        pkg = pp.read_zip(self.path/"custom/rebound.pptx")
        raw = b"".join(pkg.values())
        for token in (b"PRIVATE_TEST_FIELD", b"Dial gauge", b"Motion 2", b"Reference position",
                      b"Leader label", b"spring_scene.py", b"original Blender illustration"):
            self.assertNotIn(token, raw)
        self.assertIn(b"Motion 1", raw)
        self.assertIn(b"https://doi.org/10.1007/s40820-023-01013-9", raw)
        self.assertEqual(len(set(v for k, v in pkg.items() if k.startswith("ppt/media/"))), 2)
        self.assertEqual(result["collection"]["audit"]["labels"], 4)

    def test_failed_build_publishes_nothing(self):
        for field, val in [("example", False), ("version", 4), ("example", "false")]:
            plan = self.project("pair")
            plan[field] = val
            with self.assertRaises(Invalid):
                studio.build(self.file("plan.json", plan), self.path/"none")
            self.assertFalse((self.path/"none").exists())
        self.assertFalse(list(self.path.glob(".studio-*")))

    def test_duplicate_ids_missing_sources_and_wrong_arity(self):
        for mode in ("duplicate", "missing", "arity", "unknown", "size", "reserved"):
            plan = self.project("pair", "route")
            first, second = plan["figures"]
            if mode == "duplicate":
                second["id"] = first["id"]
            if mode == "missing":
                second["steps"][1]["image"]["source"] = "absent"
            if mode == "arity":
                second["steps"].pop()
            if mode == "unknown":
                first["panels"][0]["captionn"] = "X"
            if mode == "size":
                first["panels"][0]["title"] = "W"*100
            if mode == "reserved":
                second["id"] = "collection"
            with self.subTest(mode), self.assertRaises(Invalid):
                studio.build(self.file("invalid.json", plan), self.path/"invalid", bundle=True)
            self.assertFalse((self.path/"invalid").exists())

    def test_reject_non_english_figure_label(self):
        plan = self.project("taxonomy")
        plan["figures"][0]["topics"][0]["terms"][0] = "\u89e6\u89c9"
        with self.assertRaisesRegex(Invalid, "English"):
            studio.build(self.file("localized.json", plan), self.path/"invalid")

    def test_prevent_reference_as_art_and_chart_layout(self):
        plan = self.project("pair")
        plan["sources"]["rig"].update(kind="reference", doi="10.1007/s40820-023-01013-9")
        with self.assertRaises(Invalid):
            studio.build(self.file("ref.json", plan), self.path/"failed")
        plan["figures"][0]["layout"] = "results"
        with self.assertRaisesRegex(Invalid, "Unknown schematic layout"):
            studio.build(self.file("results.json", plan), self.path/"failed")


class ProofTests(Workspace):
    def test_estimate_and_measured_reports_are_distinct(self):
        file = studio.TEMPLATES/"pair.pptx"
        out = self.path/"first.json"
        self.assertEqual(self.command("check", file, "--out", out), 0)
        self.assertEqual(read_json(out)["text_metrics"], "geometry-only")
        self.assertEqual(checks.audit(file, metrics=[])["text_metrics"], "incomplete")
        bad = self.file("empty.json", dict(sha256=fingerprint(file), unit="px96", pages=1, text=None))
        self.assertEqual(self.command("check", file, "--metrics", bad), 2)

    @staticmethod
    def simulated_export(file, directory, width, skip_pdf, drop=False, missing_image=False):
        """The CLI contract is tested without requiring a licensed Office install."""
        page = pp.xml(pp.read_zip(file)[pp.SLIDE])
        tree = page.find("p:cSld/p:spTree", pp.NS)
        rows = []
        for node in tree.findall(".//p:sp", pp.NS):
            text = node.find("p:txBody", pp.NS)
            if text is None or not "".join(text.itertext()).strip():
                continue
            uid = node.find(".//p:cNvPr", pp.NS).get("id")
            x, y, w, h = area(node)
            rows.append(dict(page=1, id=int(uid), left=x, top=y, width=w, height=h, rotation=0))
        directory.mkdir()
        if not missing_image:
            (directory/"page-001.png").write_bytes(small_png())
        data = dict(unit="px96", pages=1, sha256=fingerprint(file), text=rows[1:] if drop else rows)
        (directory/"metrics.json").write_text(studio.serial(data), encoding="utf8")

    def test_proof_saves_strict_report_with_file_hash(self):
        file = studio.TEMPLATES/"pair.pptx"
        with patch.object(studio, "run_office", self.simulated_export):
            out = self.path/"proof"
            self.assertEqual(self.command("proof", file, "--out", out, "--skip-pdf"), 0)
        report = read_json(out/"report.json")
        self.assertEqual(report["text_metrics"], "complete")
        self.assertEqual(report["sha256"], fingerprint(file))
        self.assertTrue(report["accepted"])
        self.assertEqual(report["measured"], report["labels"])

    def test_incomplete_office_export_is_rejected(self):
        file = studio.TEMPLATES/"pair.pptx"
        with patch.object(studio, "run_office",
                          side_effect=lambda *args: self.simulated_export(*args, drop=True)):
            out = self.path/"miss-text"
            self.assertEqual(self.command("proof", file, "--out", out, "--skip-pdf"), 1)
            self.assertFalse(read_json(out/"report.json")["accepted"])
        with patch.object(studio, "run_office",
                          side_effect=lambda *args: self.simulated_export(*args, missing_image=True)):
            self.assertEqual(self.command("proof", file, "--out", self.path/"miss-png", "--skip-pdf"), 2)
        with patch.object(studio, "run_office", self.simulated_export):
            self.assertEqual(self.command("proof", file, "--out", self.path/"miss-pdf"), 2)

    def test_proof_does_not_reuse_a_folder(self):
        with patch.object(studio.subprocess, "run") as proc:
            self.assertEqual(self.command("proof", studio.TEMPLATES/"pair.pptx", "--out", self.path), 2)
            proc.assert_not_called()


class CollisionTests(Workspace):
    def codes(self, path, **kwargs):
        return {x["code"] for x in checks.audit(path, **kwargs)["issues"]}

    def test_old_dial_label_and_off_canvas(self):
        def overlap(page):
            position(find(page, "Leader label 1-2"), (507, 210, 130, 50))
            position(find(page, "Panel 2"), (1363, 12, 222, 54))
        bad = self.edit(overlap)
        self.assertTrue({"text-picture", "off-canvas"} <= self.codes(bad))
        self.assertEqual(self.command("check", bad, "--strict"), 1)

    def test_right_aligned_terminal_space_before_measurement(self):
        # At 13.5 pt the observed PowerPoint right bound extended 4.84 slide
        # pixels beyond the nominal end. A line 8 px away violated the gutter.
        from drawing import line_path, set_text
        def make(offset, align):
            def adjust(page):
                lab = find(page, "Leader label 1-1")
                set_text(lab, "Lead screw", align=align, pt=13.5, low=13.5)
                x, y, w, h = area(lab)
                line_path(find(page, "Leader 1-1"), [(x+w+offset, y+h/2), (225, y+h/2)])
            return self.edit(adjust)
        self.assertIn("line-text", self.codes(make(8, "r")))
        self.assertNotIn("line-text", self.codes(make(14, "r")))
        self.assertNotIn("line-text", self.codes(make(8, "l")))

    def test_measured_bounds_replace_estimate(self):
        shape = pp.xml(pp.read_zip(studio.TEMPLATES/"pair.pptx")[pp.SLIDE])
        tree = shape.find("p:cSld/p:spTree", pp.NS)
        lab = find(shape, "Leader label 1-1")
        uid = lab.find(".//p:cNvPr", pp.NS).get("id")
        x, y, w, h = area(lab)
        def right(metrics):
            objs = checks.collect(tree, checks.IDENTITY, [], set(), 1, metrics)
            return checks.bounds(next(z.rect for z in objs if z.uid == uid))[2]
        self.assertGreater(right({}), x+w+4)
        measured = {(1, uid): dict(left=x, top=y, width=w+1, height=h, rotation=0)}
        self.assertAlmostEqual(right(measured), x+w+1)

    def test_spacing_tracks_font_stroke_and_padding(self):
        from drawing import leader_offset
        self.assertEqual(leader_offset(18., 2.), 14.)
        self.assertGreater(leader_offset(28., 3.), 14.)
        self.assertGreater(leader_offset(18., 2., 11.), 19.)
        self.assertGreater(leader_offset(18., 9.), 14.)
        with self.assertRaises(Invalid):
            leader_offset(16., 2., -1)

    def test_subtitle_and_picture_need_actual_separation(self):
        def example(gap):
            def set_gap(page):
                x, y, w, h = area(find(page, "Picture 1"))
                position(find(page, "Panel 1"), (x, y-48-gap, w, 48))
            return self.edit(set_gap)
        self.assertIn("text-picture", self.codes(example(2)))
        self.assertNotIn("text-picture", self.codes(example(5)))

    def test_text_collision(self):
        def crowd(page):
            position(find(page, "Leader label 1-1"), area(find(page, "Leader label 1-3")))
        self.assertIn("text-text", self.codes(self.edit(crowd)))

    def test_image_collision(self):
        def crowd(page):
            position(find(page, "Picture 1"), area(find(page, "Picture 2")))
        self.assertIn("picture-picture", self.codes(self.edit(crowd)))

    def test_cross_and_collinear_leaders(self):
        from drawing import line_path
        for pts in [[(99, 620), (298, 421)], [(150, 471), (234, 555)]]:
            def cross(page):
                line_path(find(page, "Leader 1-1"), [(99, 420), (298, 619)])
                line_path(find(page, "Leader 1-3"), pts)
            self.assertIn("crossed-leaders", self.codes(self.edit(cross)))

    def test_protect_dial_face_and_moved_leader(self):
        from drawing import line_path
        plan = self.project("pair")
        figure = plan["figures"][0]
        baseline = checks.audit(studio.TEMPLATES/"pair.pptx", figures=[figure])
        self.assertTrue(baseline["ok"])
        self.assertEqual(baseline["protected_zones"], 2)

        def move_leader(page):
            line_path(find(page, "Leader 1-2"), [(574, 208), (518, 274)])
            position(find(page, "Anchor 1-2"), (513, 269, 10, 10))

        bad = self.edit(move_leader)
        self.assertIn("protected-feature", self.codes(bad, figures=[figure]))
        self.assertEqual(self.command("check", bad, "--project", self.file("plan.json", plan),
                                      "--out", self.path/"reports/qa.json"), 1)
        self.assertTrue((self.path/"reports/qa.json").is_file())

    def test_invalid_region_and_wrong_slide(self):
        figure = self.project("pair")["figures"][0]
        zones = figure["panels"][0]["image"]["keep_clear"]
        zones[0]["box"] = [.82, .2, .75, .3]
        with self.assertRaisesRegex(Invalid, "positive width"):
            checks.audit(studio.TEMPLATES/"pair.pptx", figures=[figure])
        with self.assertRaisesRegex(Invalid, "page|Page"):
            checks.audit(studio.TEMPLATES/"wheel.pptx", figures=[figure])

    def test_line_in_text(self):
        from drawing import line_path
        def cross(page):
            line_path(find(page, "Leader 1-1"), [(25, 50), (491, 50)])
        self.assertIn("line-text", self.codes(self.edit(cross)))

    def test_scaled_rotated_nested_group(self):
        tr = pp.xml(f'<a:xfrm xmlns:a="{pp.NS["a"]}" rot="5400000" flipH="1">'
                    '<a:off x="95250" y="190500"/><a:ext cx="381000" cy="190500"/>'
                    '<a:chOff x="9525" y="19050"/><a:chExt cx="190500" cy="95250"/>'
                    '</a:xfrm>'.encode())
        mat, _, _ = checks.transform(tr, checks.shift(50, 60), True)
        self.assertEqual(tuple(round(v) for v in checks.xy(mat, (11, 7))), (80, 90))
        self.assertEqual(tuple(round(v) for v in checks.xy(mat, (1, 2))), (90, 110))
        r = checks.rectangle(checks.rotate(45), 60, 10)
        self.assertFalse(checks.overlap(r, checks.rectangle(checks.shift(31, 0), 6, 5)))
        self.assertTrue(checks.overlap(r, checks.rectangle(checks.shift(31, 33), 6, 5)))

    def test_padding_and_invalid_inputs(self):
        a = checks.rectangle(checks.IDENTITY, 10, 10)
        b = checks.rectangle(checks.shift(12, 0), 10, 10)
        self.assertFalse(checks.overlap(a, b, 2))
        self.assertTrue(checks.overlap(a, b, 3))
        for padding in [math.nan, -1, math.inf]:
            with self.assertRaises(Invalid):
                checks.audit(studio.TEMPLATES/"pair.pptx", padding)

    def test_measured_text_can_exceed_box(self):
        path = studio.TEMPLATES/"pair.pptx"
        page = pp.xml(pp.read_zip(path)[pp.SLIDE])
        objects = checks.collect(page.find("p:cSld/p:spTree", pp.NS), checks.IDENTITY, [], set(), 1, {})
        rows = []
        for obj in objects:
            if obj.kind == "text":
                x, y, r, b = checks.bounds(obj.rect)
                if obj.name == "Leader label 1-2":
                    x = 500
                rows.append(dict(page=1, id=obj.uid, left=x, top=y, width=r-x, height=b-y, rotation=0))
        self.assertIn("text-picture", self.codes(path, metrics=rows))
        self.assertIn("incomplete-metrics", self.codes(path, metrics=rows[:-1]))
        with self.assertRaises(Invalid):
            checks.audit(path, metrics=rows+[rows[-1]])
        report = self.file("proof.json", dict(pages=1, unit="px96", sha256="old", text=rows))
        self.assertEqual(self.command("check", path, "--metrics", report), 2)

    @unittest.skipUnless(PIL, "optional Pillow dependency")
    def test_marker_must_hit_at_its_center(self):
        # Previous coordinates sat over transparent space. The marker edge
        # still touched a solid pixel, so an edge-only check missed them.
        for layout, name, x, y in [("pair", "Anchor 2-3", 998.73, 480.97),
                                   ("assembly", "Anchor 1-3", 577.68, 724.71)]:
            def shift_to_gap(page):
                position(find(page, name), (x-5, y-5, 10, 10))
            self.assertIn("anchor-center-clear", self.codes(self.edit(shift_to_gap, layout),
                                                            silhouettes=True))

    @unittest.skipUnless(PIL, "optional Pillow dependency")
    def test_silhouettes_and_moved_arrow(self):
        from drawing import line_path
        path = studio.TEMPLATES/"pair.pptx"
        positive = checks.audit(path, silhouettes=True)
        self.assertEqual(positive["silhouettes"], {"anchors": 8, "motion_arrows": 1})
        self.assertTrue(positive["ok"])
        self.assertFalse(positive["review"])
        def alter(page):
            line_path(find(page, "Motion 2"), [(1047, 140), (1047, 241)])
            position(find(page, "Anchor 1-2"), (161, 121, 10, 10))
        found = self.codes(self.edit(alter), silhouettes=True)
        self.assertTrue({"motion-on-object", "anchor-off-object"} <= found)


class InputTests(Workspace):
    def test_csl_and_zotero(self):
        one = {"DOI": "https://doi.org/10.1002/advs.202514499", "title": "Soft sensors",
               "issued": {"date-parts": [[2026]]}, "author": [{"family": "Yuan"}],
               "note": "PRIVATE", "attachments": [{"path": "UNPUBLISHED"}]}
        two = {"doi": "10.1002/ADVS.202514499", "title": "Conflicting record"}
        data = [one, two, dict(one, itemType="attachment"), {"title": "No DOI"},
                {"title": "Broken DOI", "DOI": "text"}]
        for sample in [data, {"items": data}]:
            book = self.file("local.json", sample)
            result = library_index(book)
            self.assertEqual((result["duplicates"], result["skipped"]), (1, 3))
            self.assertEqual(result["items"][0]["authors"], ["Yuan"])
            self.assertEqual(result["items"][0]["year"], "2026")
            self.assertTrue(result["items"][0]["conflicting_titles"])
            self.assertNotIn("PRIVATE", str(result))
            self.assertNotIn("UNPUBLISHED", str(result))
        self.assertEqual(self.command("sources", book, "--out", self.path/"new.json"), 0)

    def test_permissions_and_https(self):
        base = dict(kind="adaptation", credit="Origin", locator="Fig. 1", doi="10.1007/s40820-023-01013-9")
        for update in [{}, {"rights": "CC BY 4.0"}, {"kind": "reuse"}, {"kind": "model", "url": "file:private"},
                       {"kind": "model", "url": "https://user:password@example.org/doc"}]:
            with self.assertRaises(Invalid):
                records({"source": {**base, **update}})
        self.assertTrue(records({"source": {**base, "rights": "CC BY 4.0", "changes": "Cropped"}}))

    def test_only_project_relative_inputs(self):
        good = self.file("assets/view.png", small_png())
        self.assertEqual(local(self.path, "assets/view.png"), good.resolve())
        for invalid in ["../view.png", "c:/view.png", "//host/share.png", "a\\b", "/view.png"]:
            with self.assertRaises(Invalid):
                local(self.path, invalid)
        for invalid in ["CON", "aux", "lpt1", "..", "demo.xlsx", "/absolute", "AA", "x"*64]:
            with self.assertRaises(Invalid):
                safe_id(invalid)

    def test_malformed_json(self):
        for data in [b'{"a":1,"a":2}',b'{"x":NaN}',b'{"number":Infinity}']:
            with self.assertRaises(Invalid):
                read_json(self.file("invalid.json", data))

    def test_png_size_and_structure(self):
        data = small_png()
        buf, dims = picture_png(self.file("image.png", data))
        self.assertEqual(dims, (4, 3))
        self.assertNotIn(b"PRIVATE", buf)
        for blob in [data[:-1], data+b"tail", b"empty", small_png(stream=b"bad"),
                     small_png(stream=zlib.compress(b"\0"*90)), small_png(width=25001),
                     small_png(stream=zlib.compress(b"\x05"+b"\0"*50))]:
            with self.assertRaises(Invalid):
                picture_png(self.file("invalid.png", blob))

    def test_package_validation(self):
        for name in ["../escape", "bad\\file", "/root", "c:/file"]:
            with self.assertRaises(Invalid):
                pp.read_zip(io.BytesIO(pp.archive({name: b"x"})))
        with self.assertRaises(Invalid):
            pp.xml(b'<!DOCTYPE n><n/>')
        data = pp.read_zip(studio.TEMPLATES/"pair.pptx")
        del data[pp.NOTES]
        errors = checks.audit(self.file("missing.pptx", pp.archive(data)), require_notes=True)
        self.assertIn("broken-link", {i["code"] for i in errors["issues"]})
        self.assertIn("missing-notes", {i["code"] for i in errors["issues"]})


if __name__ == "__main__":
    unittest.main()
