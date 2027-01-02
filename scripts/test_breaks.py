import html
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import breaks

REPO_ROOT = Path(__file__).resolve().parent.parent
GUIDE_BASE = "https://github.com/conorbronsdon/awesome-blood/blob/main/update-kit/"

GRANT = "error: workspace.blood: 5:9: Grant needs a field 'source'"
LIBC = "[check] rejected service_wiring: this call needs `std.os.Libc`, which the enclosing definition does not hold"
UNBOUND = "[load] rejected unbound_name: yaml.parse_with is not bound"
UNDECLARED = "[load] rejected undeclared_dep: some_package"
VIEW = "[access] rejected view_escapes: borrowed view"


def fake_page(where, title, about, body, script="", repo="", style=""):
    return html.escape(title) + "\n" + html.escape(about) + "\n" + body


def project(repo, message, commit="abcdef123456"):
    return {"repo": repo, "commit": commit, "message": message}


def write_data(root, version, data):
    path = root / "errors" / f"{version}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def render(root, version, projects):
    write_data(root, version, {"blood": version, "note": "test", "projects": projects})
    out = breaks.pages(root, version, fake_page)
    return next(iter(out.values()))


def section(body, key):
    cid = key.replace("_", "-")
    m = re.search(rf'<section class="part" id="{re.escape(cid)}">(.*?)</section>', body, re.S)
    return m.group(1) if m else ""


def github_anchor(text):
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9 _-]", "", text)
    return text.replace(" ", "-")


class BreaksTests(unittest.TestCase):
    def test_each_cause_counted(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            body = render(root, "0.0.30", [
                project("a/grant1", GRANT),
                project("a/grant2", GRANT),
                project("a/libc", LIBC),
                project("a/unbound", UNBOUND),
                project("a/undeclared", UNDECLARED),
                project("a/view", VIEW),
            ])
            self.assertIn("<strong>2 projects</strong>", section(body, "grant_source"))
            for key in ("std_os_libc", "unbound_name", "undeclared_dep", "view_escapes"):
                self.assertIn("<strong>1 project</strong>", section(body, key))

    def test_code_word_only_in_quoted_code_does_not_count(self):
        msg = "\n".join([
            "error: something else",
            "   |",
            "66 |     // [load] rejected unbound_name: x",
            "67 |     // [load] rejected undeclared_dep: y",
            "68 |     // [check] rejected view_escapes: z",
            "69 |     // Grant needs a field 'source'",
            "70 |     // this call needs `std.os.Libc`",
            "   |",
        ])
        self.assertEqual(breaks.classify(msg), set())

    def test_two_causes_count_in_both_but_once_in_total(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            body = render(root, "0.0.30", [project("a/b", GRANT + "\n" + UNBOUND)])
            self.assertIn("<strong>1 project</strong>", section(body, "grant_source"))
            self.assertIn("<strong>1 project</strong>", section(body, "unbound_name"))
            self.assertIn(" 1 had at least one", body)
            self.assertIn(" 0 had none of them", body)

    def test_nothing_from_message_repo_or_commit_reaches_page(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            msg = GRANT + "\n<script>alert('MESSAGE_MARKER')</script>\nUNIQUE_MESSAGE_MARKER"
            page = render(root, "0.0.30", [project("evil/REPO_MARKER", msg, "deadbeef1234")])
            for marker in ("<script>", "MESSAGE_MARKER", "REPO_MARKER", "deadbeef1234"):
                self.assertNotIn(marker, page)
            self.assertIn('id="grant-source"', page)

    def test_causes_ordered_by_count_and_zeros_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            body = render(root, "0.0.30", [
                project("a/1", GRANT),
                project("a/2", GRANT),
                project("a/3", LIBC),
            ])
            self.assertLess(body.index('id="grant-source"'), body.index('id="std-os-libc"'))
            for key in ("unbound_name", "undeclared_dep", "view_escapes"):
                self.assertNotIn(f'id="{key.replace("_", "-")}"', body)

    def test_missing_file_other_version_and_no_projects(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(breaks.pages(root, "0.0.30", fake_page), {})

            write_data(root, "0.0.30", {"blood": "0.0.29", "note": "test", "projects": [project("a/b", GRANT)]})
            self.assertEqual(breaks.pages(root, "0.0.30", fake_page), {})

            write_data(root, "0.0.30", {"blood": "0.0.30", "note": "test", "projects": []})
            self.assertEqual(breaks.pages(root, "0.0.30", fake_page), {})

    def test_malformed_input_raises_value_error(self):
        cases = [
            [],
            {"blood": 1, "projects": []},
            {"blood": "0.0.30", "projects": {}},
            {"blood": "0.0.30", "note": 1, "projects": []},
            {"blood": "0.0.30", "projects": [1]},
            {"blood": "0.0.30", "projects": [{"repo": "a/b", "commit": "abcdef123456"}]},
            {"blood": "0.0.30", "projects": [{"repo": 1, "commit": "abcdef123456", "message": "x"}]},
            {"blood": "0.0.30", "projects": [{"repo": "a/b", "commit": 1, "message": "x"}]},
            {"blood": "0.0.30", "projects": [{"repo": "a/b", "commit": "abcdef123456", "message": []}]},
        ]
        for data in cases:
            with self.subTest(data=data), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                write_data(root, "0.0.30", data)
                with self.assertRaises(ValueError):
                    breaks.pages(root, "0.0.30", fake_page)

    def test_every_guide_link_points_at_a_heading(self):
        kit = REPO_ROOT / "update-kit"
        self.assertTrue(kit.is_dir(), "update-kit folder is missing")
        for c in breaks.CAUSES:
            filename, anchor = c.guide.split("#", 1)
            text = (kit / filename).read_text(encoding="utf-8")
            headings = set()
            for line in text.splitlines():
                m = re.match(r"^#{1,6}\s+(.*?)\s*$", line)
                if m:
                    headings.add(github_anchor(m.group(1)))
            self.assertIn(anchor, headings, f"{c.guide} does not match a heading in update-kit/{filename}")

    def test_rendered_guide_links_use_the_guide_base(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            body = render(root, "0.0.30", [project("a/b", GRANT)])
            self.assertIn(GUIDE_BASE + breaks.CAUSES[0].guide, body)


if __name__ == "__main__":
    unittest.main()
