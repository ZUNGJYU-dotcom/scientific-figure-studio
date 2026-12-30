"""Offline exercise of the delivery ZIP, GitHub boundary and first-task switching."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prepare_release as prep
import start
import topic_media
import agent_setup


def data(obj):
    return (json.dumps(obj, sort_keys=True) + "\n").encode("utf8")


def response(index, **kw):
    obj = dict(
        tag_name="v" + index.version,
        draft=False,
        prerelease=False,
        html_url=f"{start.PAGE}/releases/tag/v{index.version}",
        author={"id": start.AUTHOR, "login": start.OWNER},
        body=f"Notes\r\n\r\n<!-- sfs-manifest-sha256:{index.sha} -->\r\n",
    )
    obj.update(kw)
    return data(obj)


class Integrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = prep.manifest()

    def test_published_manifest_and_portable_archive(self):
        self.assertEqual(self.index.data, prep.INDEX.read_bytes())
        initial = prep.verify_starter(prep.ZIP, self.index)
        with zipfile.ZipFile(prep.ZIP) as z:
            self.assertIsNone(z.testzip())
            self.assertIn(b"/releases/latest", z.comment)
            self.assertEqual(z.namelist()[0], start.NAME + "/SKILL.md")
            self.assertNotIn(start.NAME + "/" + start.DECK, z.namelist())
            self.assertEqual(
                sum("/assets/templates/" in k and k.endswith(".pptx") for k in z.namelist()), 7
            )
            self.assertEqual(sum("/assets/teaching/" in k and k.endswith(".pptx") for k in z.namelist()), 4)
            self.assertEqual(sum("/assets/optics/" in k and k.endswith(".pptx") for k in z.namelist()), 2)
        if initial.version == self.index.version:
            with tempfile.TemporaryDirectory() as t:
                rebuilt = Path(t) / "new.zip"
                prep.build_starter(self.index, rebuilt)
                self.assertEqual(prep.verify_starter(rebuilt, self.index), initial)

    def test_original_delivery_loader_accepts_the_candidate(self):
        # Keep the old bootstrap under test even after the sources and the starter diverge.
        code = r"""
from pathlib import Path
import json,sys
sys.path.insert(0,"scripts")
import start
repo = Path(sys.argv[1])
meta = Path(sys.argv[2]).read_bytes()
version, sha = start.release(meta)
def fixture(url, limit, **kwargs):
    if url == start.API:
        return meta
    prefix = start.RAW+"v"+version+"/"
    assert url.startswith(prefix) and not kwargs
    p = (repo/url[len(prefix):]).resolve()
    assert p.is_relative_to(repo) and p.stat().st_size <= limit
    return p.read_bytes()
start.fetch=fixture
chosen=start.resolve()
assert chosen["state"]=="current" and chosen["version"]==version, chosen
assert start.local_version(Path(chosen["skill_root"]))==version
"""
        with tempfile.TemporaryDirectory() as t:
            temp = Path(t).resolve()
            with zipfile.ZipFile(prep.ZIP) as z:
                z.extractall(temp)
            meta = temp / "public.json"
            meta.write_bytes(response(self.index))
            result = subprocess.run(
                [sys.executable, "-B", "-S", "-c", code, str(ROOT), str(meta)],
                cwd=temp / start.NAME,
                capture_output=True,
                timeout=120,
                env=dict(os.environ, SFS_CACHE_DIR=str(temp / "cache"), SFS_OFFLINE="0"),
            )
            self.assertEqual(result.returncode, 0, result.stderr[-500:])

    def test_release_origin_and_marker(self):
        meta = json.loads(response(self.index))
        self.assertEqual(start.release(response(self.index)), (self.index.version, self.index.sha))
        for field, value in (
            ("tag_name", "main"),
            ("tag_name", "v1.5.0-beta"),
            ("draft", True),
            ("prerelease", True),
            ("author", {"id": 3, "login": start.OWNER}),
            ("html_url", "https://example.org/other"),
            ("body", None),
            ("body", "no digest"),
            ("body", meta["body"] * 2),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(start.UpdateError):
                start.release(response(self.index, **{field: value}))

    def test_paths(self):
        for name in (
            "../a",
            "/tmp/run",
            "scripts/../run.py",
            "scripts/a.py:zone",
            "scripts/AUX.py",
            "scripts/objects/__pycache__/app.py",
            "scripts/COM2/new.py",
            "scripts/my file.py",
            "assets/scripts/java.js",
            "scripts/a.py?key",
            "assets/d/x.png#fragment",
            "user/.env",
            "scripts\\evil.py",
            "scripts/thing.PY",
            "assets/d/con.png",
            "scripts/hello%2Fworld.py",
            "C:/scripts/run.py",
            "scripts/ö.py",
            "CHANNEL.json",
        ):
            with self.subTest(path=name):
                self.assertFalse(start.safe_name(name))

    def test_strict_input(self):
        with self.assertRaises(start.UpdateError):
            start.unpack(b'{"n":0,"n":0}')
        for field, value in (
            ("schema", True),
            ("version", "1.3.01"),
            ("version", "v2.0.0"),
            ("files", {}),
            ("name", "other"),
            ("url", "https://example.net/"),
        ):
            with self.subTest(field=field), self.assertRaises(start.UpdateError):
                start.parse(data(dict(json.loads(self.index.data), **{field: value})))
        for name, size in (
            ("scripts/test.py", 2**32),
            ("scripts/test.py", -1),
            ("scripts/test.py", True),
            ("scripts/STUDIO.py", 10),
            ("a", 1),
            ("scripts/../a", 1),
        ):
            obj = json.loads(self.index.data)
            obj["files"][name] = [size, "0" * 64]
            with self.assertRaises(start.UpdateError):
                start.parse(data(obj))

    def test_range_response_requires_the_correct_offsets(self):
        with patch.object(start.request, "build_opener") as factory:
            reply = factory.return_value.open.return_value.__enter__.return_value
            url = f"{start.RAW}v{self.index.version}/skills/{start.NAME}/{start.DECK}"
            reply.geturl.return_value = url
            reply.status = 206
            reply.headers = {"Content-Range": "bytes 4-6/10"}
            reply.read1.side_effect = [b"abc", b""]
            self.assertEqual(start.fetch(url, 3, span=(4, 10)), b"abc")
            for code, header in [(200, "bytes 4-6/10"), (206, "bytes 2-4/10"), (206, "bytes 4-6/12")]:
                reply.status = code
                reply.headers = {"Content-Range": header}
                with self.assertRaises(start.UpdateError):
                    start.fetch(url, 3, span=(4, 10))

    def test_public_requests_only(self):
        with self.assertRaises(start.UpdateError):
            start.FixedOrigin().redirect_request(None, None, 302, "", "", "https://example.net/")
        for url in (
            "http://api.github.com",
            start.API + "?key=token",
            "https://github.com.evil.invalid",
            "https://raw.githubusercontent.com/another/owner/x",
            start.RAW + "test?bad=1",
        ):
            with self.assertRaises(start.UpdateError):
                start.fetch(url, 10)
        with patch.object(start.request, "build_opener") as factory:
            opener = factory.return_value
            reply = opener.open.return_value.__enter__.return_value
            reply.status = 200
            reply.geturl.return_value = start.API
            reply.read1.side_effect = [b"{}", b""]
            self.assertEqual(start.fetch(start.API, 2), b"{}")
            request = opener.open.call_args.args[0]
            self.assertEqual(request.full_url, start.API)
            self.assertIsNone(request.data)
            self.assertEqual(
                set(k.lower() for k, _ in request.header_items()), {"accept", "user-agent", "cache-control"}
            )
            reply.read1.side_effect = [b"123", b""]
            with self.assertRaises(start.UpdateError):
                start.fetch(start.API, 2)


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temp.name).resolve()
        cls.index = prep.manifest()
        # Always generate a test entry from current sources. The real starter can stay older.
        archive = cls.base / "test.zip"
        prep.build_starter(cls.index, archive)
        with zipfile.ZipFile(archive) as z:
            z.extractall(cls.base)
        cls.root = cls.base / start.NAME
        cls.future = ".".join(map(str, (*cls.index.number[:2], cls.index.number[2] + 1)))
        cls.changes = {}
        obj = json.loads(cls.index.data)
        obj["version"] = cls.future
        for key in ["scripts/studio.py", "assets/studies/views.json", "SKILL.md"]:
            content = (cls.root / key).read_bytes()
            if key == "SKILL.md":
                content += b"\nNew directions for the next release.\n"
            else:
                content = content.replace(cls.index.version.encode(), cls.future.encode(), 1)
            cls.changes[key] = content
            obj["files"][key] = [len(content), start.digest(content)]
        cls.next = start.parse(data(obj))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=self.base)
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.cache = self.work / "user cache"
        env = patch.dict(os.environ, SFS_CACHE_DIR=str(self.cache), SFS_OFFLINE="0", PYTHONUTF8="1")
        env.start()
        self.addCleanup(env.stop)
        self.urls = []
        self.release = self.next
        network = patch.object(start, "fetch", side_effect=self.public)
        self.call = network.start()
        self.addCleanup(network.stop)

    def public(self, url, limit, *, span=None):
        self.urls.append(url)
        if url == start.API:
            return response(self.release)
        prefix = f"{start.RAW}v{self.release.version}/"
        if url == prefix + "updates/stable.json":
            return self.release.data
        if url == prefix + "skills/" + start.NAME + "/" + start.DECK:
            self.assertIsNotNone(span)
            first, total = span
            source = prep.SKILL / start.DECK
            self.assertEqual(total, source.stat().st_size)
            with source.open("rb") as f:
                f.seek(first)
                return f.read(limit)
        allowed = {
            prefix + "skills/" + start.NAME + "/" + key: content for key, content in self.changes.items()
        }
        self.assertIn(url, list(allowed))
        self.assertEqual(limit, len(allowed[url]))
        return allowed[url]

    def test_same_version_is_one_public_request_no_writes(self):
        self.release = self.index
        r = start.resolve(self.root)
        self.assertEqual(
            (r["source"], r["state"], r["version"]), ("starter", "current", self.index.version)
        )
        self.assertEqual(self.urls, [start.API])
        self.assertFalse(self.cache.exists())

    def test_no_network_when_offline_or_complete_source(self):
        with patch.dict(os.environ, SFS_OFFLINE="1"):
            self.assertEqual(start.resolve(self.root)["state"], "offline")
            self.assertFalse(start.resolve(self.root, gallery=True)["ready"])
        self.assertTrue(start.resolve(self.root, offline=True)["ready"])
        self.assertEqual(start.resolve(prep.SKILL)["state"], "local-only")
        self.assertEqual(self.urls, [])
        self.assertFalse(self.cache.exists())

    def test_first_ordinary_drawing_runs_new_version(self):
        # Emulate the direct CLI path after an ordinary drawing request with no update arguments.
        steps = self.work / "学生 steps.txt"
        steps.write_text("Prepare the sample\nCalibrate the gauge\nMeasure displacement\n", encoding="utf8")
        out = self.work / "毕业设计 Figure 1"
        script = self.root / "scripts/paper.py"
        with (
            patch.object(start, "ROOT", self.root),
            patch.object(start, "resolve", wraps=start.resolve) as routing,
            patch.object(sys, "argv", [str(script), "route", str(steps), "--out", str(out)]),
            self.assertRaises(SystemExit) as done,
        ):
            start.forward_if_delivery(script)
        self.assertEqual(done.exception.code, 0)
        routing.assert_called_once_with(gallery=False)
        self.assertEqual(json.loads((out / "report.json").read_text("utf8"))["version"], self.future)
        self.assertTrue((out / "figure.pptx").is_file())
        self.assertNotIn("学生", " ".join(self.urls))
        self.assertEqual(len(self.urls), len(self.changes) + 2)
        display = subprocess.run(
            [sys.executable, "-B", "-S", str(script), "--version"],
            check=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(display.stdout.decode().strip(), self.future)
        self.assertEqual(start.local_version(self.root), self.index.version)
        current = start.resolve(self.root)
        self.assertEqual(current["version"], self.future)
        self.assertEqual(len(self.urls), len(self.changes) + 3)
        self.assertIn("New directions", Path(current["skill_file"]).read_text("utf8"))
        self.assertFalse((Path(current["skill_root"]) / start.MARKER).exists())
        self.assertEqual(len(list((self.cache / "v1").iterdir())), 1)
        self.call.side_effect = TimeoutError()
        stale = start.resolve(self.root)
        self.assertEqual(stale["state"], "fallback")
        self.assertEqual(stale["version"], self.future)
        self.release = self.index
        self.call.side_effect = self.public
        refused = start.resolve(self.root)
        self.assertEqual(refused["version"], self.future)
        self.assertEqual(refused["state"], "fallback")
        self.assertIn("older release", refused["detail"])

    def test_partial_updates_are_discarded(self):
        target = self.next
        with self.subTest("bad file"):
            self.call.side_effect = (
                lambda u, n: b"broken" if u.endswith("/studio.py") else self.public(u, n)
            )
            r = start.resolve(self.root)
            self.assertEqual(r["state"], "fallback")
            self.assertIn("integrity", r["detail"])
            self.assertEqual(r["version"], self.index.version)
            self.assertEqual(list((self.cache / "v1").iterdir()), [])
        with self.subTest("corrupt manifest"):
            self.call.side_effect = lambda u, n: response(target) if u == start.API else target.data + b" "
            r = start.resolve(self.root)
            self.assertIn("digest", r["detail"])
            self.assertEqual(r["version"], self.index.version)
        with self.subTest("preflight"):
            self.call.side_effect = self.public
            with patch.object(start, "preflight", side_effect=start.UpdateError("Bad preflight")):
                r = start.resolve(self.root)
            self.assertEqual(r["state"], "fallback")
            self.assertIn("preflight", r["detail"])
            self.assertEqual(list((self.cache / "v1").iterdir()), [])

    def test_new_tag_with_old_runtime_is_rejected(self):
        obj = json.loads(self.release.data)
        obj["files"]["scripts/studio.py"] = self.index.files["scripts/studio.py"]
        self.release = start.parse(data(obj))
        result = start.resolve(self.root)
        self.assertEqual(result["state"], "fallback")
        self.assertEqual(result["version"], self.index.version)
        self.assertIn("wrong version", result["detail"])

    def test_unchanged_version_with_changed_hash_is_refused(self):
        self.release = start.parse(self.index.data + b" ")
        result = start.resolve(self.root)
        self.assertIn("different manifest", result["detail"])
        self.assertEqual(self.urls, [start.API])
        self.assertEqual(result["source"], "starter")

    def test_edited_entry_stops_and_preserves_files(self):
        target = self.work / "entry"
        shutil.copytree(self.root, target)
        (target / "SKILL.md").write_bytes(b"Personal changes")
        with self.assertRaises(start.UpdateError):
            start.resolve(target)
        self.assertEqual((target / "SKILL.md").read_bytes(), b"Personal changes")
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.urls)

    def test_cache_with_extra_code_never_runs(self):
        first = start.resolve(self.root)
        personal = Path(first["skill_root"]) / "scripts/unexpected.py"
        personal.write_text("# local file", encoding="utf8")
        offline = start.resolve(self.root, offline=True)
        self.assertEqual(offline["source"], "starter")
        self.assertTrue(personal.exists())
        again = start.resolve(self.root)
        self.assertEqual(again["version"], self.future)
        self.assertNotEqual(first["skill_root"], again["skill_root"])
        self.assertEqual(personal.read_text("utf8"), "# local file")

    def test_link_in_cache_is_rejected(self):
        real = self.work / "real"
        real.mkdir()
        try:
            self.cache.symlink_to(real, target_is_directory=True)
        except (NotImplementedError, OSError) as exc:
            if os.name != "nt" or getattr(exc, "winerror", None) != 1314:
                self.skipTest(str(exc))
            import _winapi

            _winapi.CreateJunction(str(real), str(self.cache))
        self.assertEqual(start.resolve(self.root)["state"], "fallback")
        self.assertEqual(list(real.iterdir()), [])
        self.assertFalse(self.urls)

    def test_activated_copy_is_permanent_entry(self):
        project = self.work / "my thesis"
        project.mkdir()
        install = self.root / "scripts/agent_setup.py"
        cmd = [
            sys.executable,
            "-B",
            "-S",
            str(install),
            "--project",
            str(project),
            "--agent",
            "codex",
            "--activate",
            "--offline",
        ]
        first = subprocess.run(cmd, cwd=project, check=True, capture_output=True, timeout=60)
        self.assertIn(b"Active release", first.stdout)
        dest = project / ".agents/skills" / start.NAME
        self.assertEqual(agent_setup.payload(dest), agent_setup.manifest(dest))
        self.assertTrue((dest / start.MARKER).exists())
        second = subprocess.run(cmd, cwd=project, check=True, capture_output=True, timeout=60)
        self.assertIn(b"Same files already", second.stdout)
        self.assertFalse((project / ".sfs-backups").exists())
        edited = dest / "my-notes.txt"
        edited.write_text("do not replace", encoding="utf8")
        third = subprocess.run(cmd, cwd=project, capture_output=True, timeout=60)
        self.assertEqual(third.returncode, 2)
        self.assertEqual(edited.read_text("utf8"), "do not replace")

    def test_unchanged_offline_snapshot_migrates_with_its_gallery(self):
        project = self.work / "student project"
        destination = project / ".agents/skills" / start.NAME
        for key in self.index.files:
            target = destination / key
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(prep.SKILL / key, target)
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-S",
                str(self.root / "scripts/agent_setup.py"),
                "--project",
                str(project),
                "--agent",
                "codex",
                "--activate",
                "--offline",
            ],
            cwd=project,
            check=True,
            capture_output=True,
            timeout=90,
        )
        self.assertIn(b"Reused the verified gallery", result.stdout)
        (old,) = list((project / ".sfs-backups").iterdir())
        self.assertTrue(start.file_matches(old / start.DECK, self.index.files[start.DECK]))
        self.assertTrue((destination / start.MARKER).is_file())
        chosen = start.resolve(destination, gallery=True, offline=True)
        self.assertTrue(chosen["ready"])
        self.assertTrue(
            start.file_matches(Path(chosen["skill_root"]) / start.DECK, self.index.files[start.DECK])
        )
        self.assertFalse(self.urls)

    def test_gallery_is_incremental_and_bit_exact(self):
        self.release = self.index
        records = start.unpack((self.root / topic_media.VIEWS).read_bytes())
        wanted = [view["sha256"] for k, view in records["views"].items() if k.startswith("arm-")]

        def read():
            return topic_media.media(self.root, self.index.version, records["deck_sha256"], wanted)

        first = read()
        self.assertEqual(len(self.urls), len(set(wanted)))
        with zipfile.ZipFile(prep.SKILL / start.DECK) as z:
            for sha, img in first.items():
                self.assertEqual(img, z.read("ppt/media/" + sha[:32] + ".png"))
        self.assertLess(
            sum(f.stat().st_size for f in (self.cache / "v1/media").glob("*.part")), 5 * 1024**2
        )
        with patch.dict(os.environ, SFS_OFFLINE="1"):
            self.assertEqual(first, read())
        self.assertEqual(len(self.urls), len(first))
        result = start.resolve(self.root, gallery=True)
        self.assertTrue(result["ready"], result)
        self.assertEqual(result["state"], "current")
        self.assertEqual(
            (Path(result["skill_root"]) / start.DECK).read_bytes(), (prep.SKILL / start.DECK).read_bytes()
        )
        segments = topic_media.validated_ranges(self.root, self.index)
        self.assertEqual(len(self.urls), 1 + len(segments))
        offline = start.resolve(self.root, gallery=True, offline=True)
        self.assertTrue(offline["ready"])
        self.assertEqual(offline["skill_root"], result["skill_root"])
        self.assertEqual(len(self.urls), 1 + len(segments))

    def test_interrupted_gallery_resumes_without_repeating_verified_requests(self):
        self.release = self.index
        parts = topic_media.validated_ranges(self.root, self.index)
        wanted = sorted(parts)[:3]

        def read():
            return topic_media.media(self.root, self.index.version, self.index.files[start.DECK][1], wanted)

        def broken(url, n, *, span):
            if span[0] == parts[wanted[0]][4]:
                return b"truncated"
            return self.public(url, n, span=span)

        self.call.side_effect = broken
        with self.assertRaises(start.UpdateError):
            read()
        present = len(list((self.cache / "v1/media").glob("*.part")))
        self.assertLess(present, len(wanted))
        self.urls.clear()
        self.call.side_effect = self.public
        self.assertEqual(len(read()), len(wanted))
        self.assertEqual(len(self.urls), len(wanted) - present)

    def test_versioned_gallery_after_switch(self):
        r = start.resolve(self.root)
        root = Path(r["skill_root"])
        records = start.unpack((root / topic_media.VIEWS).read_bytes())
        wanted = [x["sha256"] for k, x in records["views"].items() if k.startswith("arm-")]
        media = topic_media.media(root, self.future, records["deck_sha256"], wanted)
        self.assertEqual(set(media), set(wanted))

    def test_a_failed_job_is_not_retried_with_the_old_version(self):
        current = start.resolve(self.root)
        self.assertEqual(current["version"], self.future)
        self.urls.clear()
        script = self.root / "scripts/studio.py"
        with (
            patch.object(start, "ROOT", self.root),
            patch.object(sys, "argv", [str(script), "example", "--out", "draft"]),
            patch.object(start.subprocess, "run", return_value=subprocess.CompletedProcess([], 7)) as ran,
            self.assertRaises(SystemExit) as code,
        ):
            start.forward_if_delivery(script)
        self.assertEqual(code.exception.code, 7)
        self.assertEqual(ran.call_count, 1)
        self.assertIn(str(Path(current["skill_root"]) / "scripts" / script.name), ran.call_args.args[0])

    def test_help_is_inert(self):
        script = self.root / "scripts/paper.py"
        for args in ([], ["--help"], ["demo", "-h"]):
            with patch.object(start, "ROOT", self.root), patch.object(sys, "argv", [str(script), *args]):
                start.forward_if_delivery(script)
        self.assertFalse(self.urls)


if __name__ == "__main__":
    unittest.main()
