import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build

META = {"name": "n", "description": "d", "public": "true", "author": "a"}


def goggle(*rules):
    return "\n".join([*(f"! {k}: {v}" for k, v in META.items()), *rules]) + "\n"


class ParseEntry(unittest.TestCase):
    def test_formats(self):
        cases = {
            "*://*.example.com/*": ("example.com", ""),
            "*://example.com/*": ("example.com", ""),
            "0.0.0.0 www.Example.com": ("example.com", ""),
            "example.com": ("example.com", ""),
            "*://*.medium.com/@Some.User/*": ("medium.com", "/@Some.User"),
            "*://*.stmoro.net//*": ("stmoro.net", ""),
            "*://*.play.google.com/store/apps/details?id=a.b/*": ("play.google.com", "/store/apps/details?id=a.b"),
        }
        for line, expected in cases.items():
            with self.subTest(line):
                self.assertEqual(build.parse_entry(line), expected)

    def test_rejects_unusable_lines(self):
        for line in ("*://*./play.ht/*", "*", "com", "*://*/*", "a.com/x$boost", "a.com/x y", "a.com/*a*b*c", "<html>"):
            with self.subTest(line):
                self.assertIsNone(build.parse_entry(line))


class ParseList(unittest.TestCase):
    def test_front_matter_comments_and_section(self):
        text = "---\nname: x.com\n---\n# ----- AI spam\n*://*.a.com/*\n\n# ----- Viruses\n*://*.b.com/*\n"
        self.assertEqual(build.parse_list(text, "AI spam"), ({("a.com", "")}, []))
        self.assertEqual(build.parse_list(text)[0], {("a.com", ""), ("b.com", "")})


class Merge(unittest.TestCase):
    def test_discard_wins_in_either_order(self):
        discard, downrank = ("discard", {("a.com", "")}), ("downrank=10", {("a.com", "")})
        for groups in ([discard, downrank], [downrank, discard]):
            self.assertEqual(build.merge(groups, set()), {("a.com", ""): "discard"})

    def test_drops_only_what_a_broader_rule_covers(self):
        groups = [
            ("discard", {("a.com", ""), ("x.a.com", ""), ("a.com", "/p"), ("x.b.com", "")}),
            ("downrank=10", {("b.com", ""), ("y.b.com", "")}),
        ]
        self.assertEqual(
            build.merge(groups, set()),
            {("a.com", ""): "discard", ("x.b.com", ""): "discard", ("b.com", ""): "downrank=10"},
        )

    def test_allowlist_keeps_path_rules(self):
        groups = [("discard", {("medium.com", ""), ("medium.com", "/@bot")})]
        self.assertEqual(build.merge(groups, {"medium.com"}), {("medium.com", "/@bot"): "discard"})


class Validate(unittest.TestCase):
    def test_accepts_generated_rules(self):
        rules = [build.to_rule("a.com", "", "discard"), build.to_rule("a.com", "/b", "downrank=10")]
        self.assertEqual(rules, ["$discard,site=a.com", "a.com/b^$downrank=10,site=a.com"])
        self.assertEqual(build.validate(goggle(*rules)), 2)

    def test_rejects_bad_goggles(self):
        bad = [
            goggle(),
            goggle("$discard"),  # would hide every result
            goggle("$boost,site=a.com"),
            goggle("a*b*c*d$discard,site=a.com"),
            goggle("x" * 500 + "$discard,site=a.com"),
            "$discard,site=a.com\n",
        ]
        for text in bad:
            with self.subTest(text[:60]), self.assertRaises(build.BuildError):
                build.validate(text)


class Build(unittest.TestCase):
    config = {
        "goggle": META,
        "sources": [
            {"name": "s", "homepage": "h", "license": "l", "action": "discard", "min_rules": 2, "urls": ["u"]}
        ],
    }

    def test_end_to_end(self):
        text = build.build(self.config, {("c.com", "")}, set(), "2026-01-01", lambda _: "a.com\nb.com/x\n")
        self.assertEqual(build.validate(text), 3)

    def test_refuses_shrunken_source(self):
        with self.assertRaises(build.BuildError):
            build.build(self.config, set(), set(), "2026-01-01", lambda _: "a.com\n")


if __name__ == "__main__":
    unittest.main()
