"""Portable Skill checks in new student projects. No agent credentials required."""
import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "scientific-figure-studio"
sys.path.insert(0, str(SKILL / "scripts"))

import agent_setup
import paper
import parts
import rename_label
import word_figure
from evidence import Invalid, fingerprint, read_json
from studio import serial


class Projects(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()

    def run_paper(self, *args):
        err=io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code=paper.main([str(v) for v in args])
        self.last_output=err.getvalue()
        return code

    def exercise(self, plan, name="example", expect=0, **options):
        source = self.root / "figure.json"
        source.write_text(serial(plan), encoding="utf8")
        output = self.root / name
        flags = [v for k, val in options.items() for v in ("--"+k.replace("_","-"), val)]
        self.assertEqual(self.run_paper("build",source,"--out",output,*flags), expect, self.last_output)
        if expect:
            self.assertFalse(output.exists())
            self.assertFalse(list(self.root.glob(".studio-*")))
            return None
        report = read_json(output / "report.json")
        self.assertTrue(report["preflight"]["ok"])
        self.assertEqual(report["sha256"], fingerprint(output / "figure.pptx"))
        return report

    def test_project_targets_and_local_execution(self):
        folders = {"codex":".agents/skills", "claude":".claude/skills", "gemini":".gemini/skills",
                   "cursor":".cursor/skills", "copilot":".github/skills", "qwen":".qwen/skills",
                   "qoder":".qoder/skills", "opencode":".opencode/skills", "trae":".trae/skills",
                   "openclaw":"skills"}
        self.assertEqual(folders,agent_setup.PROJECTS)
        original = agent_setup.manifest(SKILL)
        for host, location in folders.items():
            with self.subTest(host=host), contextlib.redirect_stdout(io.StringIO()):
                root = self.root / ("thesis 论文 "+host)
                root.mkdir()
                installed = root/location/agent_setup.NAME
                agent_setup.setup(host,root)
                self.assertFalse(installed.exists())
                agent_setup.setup(host,root,True)
                self.assertEqual(agent_setup.manifest(installed),original)
                agent_setup.setup(host,root,True)
                steps=root/"steps.txt"
                steps.write_text("1. Mold film\n2. Coat film\n3. Assemble layers",encoding="utf8")
                for args in (["agent_setup.py"],["paper.py","route",steps,"--out","test"]):
                    subprocess.run([sys.executable,"-B","-S",installed/"scripts"/args[0],
                                    *args[1:]],cwd=root,capture_output=True,check=True)
                self.assertTrue((root/"test"/"figure.pptx").is_file())
                (installed/"SKILL.md").write_text("Local changes",encoding="utf8")
                with self.assertRaises(ValueError):
                    agent_setup.setup(host,root,True)
                self.assertEqual((installed/"SKILL.md").read_text(encoding="utf8"),"Local changes")

    def test_reproduce_all_four_presentations(self):
        output=self.root/"demos"
        self.assertEqual(self.run_paper("demo","--out",output),0,self.last_output)
        for kind, count in {"device":1,"plate":4,"route":4,"pair":2}.items():
            files=output/kind
            report=read_json(files/"report.json")
            self.assertEqual(report["width_mm"],150)
            self.assertEqual(report["kind"],kind)
            self.assertEqual(report["preflight"]["notes"],1)
            self.assertEqual(parts.read_zip(files/"figure.pptx"),parts.read_zip(paper.ART/(kind+".pptx")))
            svg=ET.parse(files/"figure.svg")
            self.assertEqual(len(svg.findall(".//{*}image")),count)
            self.assertTrue(all(x.get("{http://www.w3.org/1999/xlink}href").startswith("data:image/png;")
                                for x in svg.findall(".//{*}image")))
            self.assertEqual(len((files/"caption.txt").read_text(encoding="utf8").splitlines()),2)
        self.assertEqual(self.run_paper("demo","--out",output),2)

    def test_workflow_reflows_at_small_widths_and_keeps_step_count(self):
        for n in range(2,9):
            plan=dict(kind="route",title="Instrument check",panels=[{"title":"Step "+str(i+1)} for i in range(n)])
            for preset,width in (("single",85),("thesis",150),("double",178),("defense",305)):
                with self.subTest(count=n,preset=preset):
                    info=self.exercise(plan,preset+str(n),preset=preset)
                    self.assertEqual(info["steps"],n)
                    self.assertEqual(info["width_mm"],width)
                    self.assertEqual(info["preflight"]["labels"],n*2)
                    if n>=3 and preset=="single":
                        self.assertEqual(info["flow"],"column")
        plan["panels"].append({"title":"Extra stage"})
        self.exercise(plan,expect=2)

    def test_long_names_keep_their_terms(self):
        plan={"title":"Workflow","kind":"route","panels":[
            {"title":s} for s in ["Polymer characterization","Electrochemical impedance spectroscopy",
                                   "Mechanical test","Analysis"]]}
        self.assertNotEqual(self.exercise(plan)["flow"],"row")
        plan["flow"]="row"
        self.exercise(plan,"too-narrow",expect=2)

    def test_named_anchors_check_visible_parts(self):
        for name, spec in read_json(paper.ART/"library.json").items():
            if not spec["marks"]:
                continue
            labels=[dict(text=m["name"],at=m["at"]) for m in spec["marks"]]
            plan=dict(kind="device",panels=[dict(image="@"+name)],labels=labels)
            self.assertEqual(len(paper.check_demo_marks(plan)),len(labels))
            labels[0]["at"]=labels[-1]["at"]
            with self.assertRaisesRegex(Invalid,"supplied model"):
                paper.check_demo_marks(plan)

    def test_source_sample_precedes_marker_and_does_not_validate_photo_labels(self):
        plan=paper.demos()["device"]
        plan["panels"][0]["image"]="sensor.png"
        shutil.copyfile(paper.ART/"pillars.png",self.root/"sensor.png")
        plan["labels"]=[{"text":"Spacers","at":[.415,.519],"side":"left"},
                        {"text":"Base film","at":[.423,.714],"side":"right"}]
        report=self.exercise(plan)
        self.assertEqual(report["matched_demo_parts"],[])
        if paper.importlib.util.find_spec("PIL") is None:
            self.assertEqual(report["anchor_samples"],[])
            return
        top,base=report["anchor_samples"]
        self.assertEqual(top["pixel_xy"],[672,508])
        self.assertEqual(base["pixel_xy"],[685,699])
        self.assertEqual(top["rgb"],"#AACBCA")
        self.assertEqual(base["rgb"],"#2D4B64")
        self.assertEqual(base["alpha"],255)

    def test_renamed_picture_and_guarded_zones(self):
        plan=paper.demos()["device"]
        plan["labels"][0]["text"]="Holder"
        info=self.exercise(plan)
        self.assertEqual(len(info["matched_demo_parts"]),6)
        self.assertIn("unverified"," ".join(info["inspect"]))
        plan["panels"][0]["keep_clear"]=[dict(name="Clamp",box=[.1,.24,.22,.38])]
        self.exercise(plan,"blocked",expect=2)

    def test_image_source_required_and_project_portable(self):
        plan=paper.demos()["pair"]
        plan["panels"][0].pop("source")
        self.exercise(plan,"missing",expect=2)
        plan=paper.demos()["pair"]
        plan["sources"]["model"]["kind"]="original"
        self.exercise(plan,"wrong",expect=2)
        plan=paper.demos()["pair"]
        for panel in plan["panels"]:
            name=panel["image"][1:]+".png"
            shutil.copyfile(paper.ART/name,self.root/name)
            panel["image"]=name
        info=self.exercise(plan)
        moved=self.root/"project with spaces"
        (self.root/"example").rename(moved)
        self.assertEqual(self.run_paper("build",moved/"figure.json","--out",self.root/"second"),0)
        self.assertEqual(info["sha256"],fingerprint(self.root/"second"/"figure.pptx"))
        self.assertEqual(len(info["source_hashes"]),2)
        self.assertFalse(str(self.root) in (moved/"figure.svg").read_text(encoding="utf8"))

    def test_no_hidden_language_or_clipping(self):
        plan=paper.demos()["device"]
        for i,text in enumerate(("夹具","Supercalifragilisticexpialidocious","")):
            plan["labels"][0]["text"]=text
            self.exercise(plan,"bad"+str(i),expect=2)
        plan=paper.demos()["pair"]
        for i,size in enumerate((0,5.5,8.25,62)):
            self.exercise(plan,"font"+str(i),expect=2,font_pt=size)

    def test_limit_rename_to_one_text_run(self):
        source=paper.ART/"device.pptx"
        output=self.root/"revised.pptx"
        original=parts.read_zip(source)
        first=fingerprint(source)
        page,uid=rename_label.rename(source,"Clamp","Jaw",output,1)
        self.assertEqual(page,1)
        self.assertTrue(uid)
        changed=parts.read_zip(output)
        self.assertEqual(original.keys(),changed.keys())
        self.assertEqual([k for k in changed if original[k]!=changed[k]],[parts.SLIDE])
        self.assertIn(b">Jaw<",changed[parts.SLIDE])
        self.assertEqual(fingerprint(source),first)
        with self.assertRaises(Invalid):
            rename_label.rename(source,"Clamp","Jaw",output)
        for failed in ("Not present","Clamp"):
            with self.assertRaises(Invalid):
                rename_label.rename(source,failed,"This very long label cannot fit on one line",self.root/"bad.pptx")
            self.assertFalse((self.root/"bad.pptx").exists())

    def test_reject_old_proof_and_substitute_bitmap(self):
        self.exercise(paper.demos()["device"])
        home=self.root/"example"
        proof=self.root/"proof"
        proof.mkdir()
        picture=proof/"page-001.png"
        shutil.copyfile(paper.ART/"beam.png",picture)
        report=dict(accepted=True,text_metrics="complete",slides=1,sha256="old",
                    proof_files={picture.name:fingerprint(picture)})
        (proof/"report.json").write_text(serial(report),encoding="utf8")
        with self.assertRaisesRegex(Invalid,"exact presentation"):
            word_figure.create(home,proof,self.root/"wrong.docx")
        report["sha256"]=fingerprint(home/"figure.pptx")
        (proof/"report.json").write_text(serial(report),encoding="utf8")
        shutil.copyfile(paper.ART/"compressed.png",picture)
        with self.assertRaisesRegex(Invalid,"preview has changed"):
            word_figure.create(home,proof,self.root/"wrong.docx")
        self.assertFalse((self.root/"wrong.docx").exists())


if __name__=="__main__":
    unittest.main()
