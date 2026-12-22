import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build


class ParseLine(unittest.TestCase):
    def check(self, line, expected):
        entry = build.parse_line(line)
        self.assertEqual(entry and build.format_rule(*entry), expected)

    def test_whole_site(self):
        self.check("*://*.example.com/*", "$discard,site=example.com")
        self.check("*://www.Example.com/*", "$discard,site=example.com")
        self.check("*://*.example.com//*", "$discard,site=example.com")

    def test_extra_dot_is_repaired(self):
        self.check("*://*..example.com/*", "$discard,site=example.com")

    def test_page_keeps_its_scope_and_case(self):
        self.check(
            "*://*.medium.com/@Some.User/*",
            "medium.com/@Some.User^$discard,site=medium.com",
        )
        self.check("*://example.com/a/b*", "example.com/a/b$discard,site=example.com")
        self.check("*://example.com/a", "example.com/a|$discard,site=example.com")

    def test_unsupported(self):
        for line in (
            "*://*.artbreeder/*",
            "*://*./play.ht/*",
            "*://*.com/*",
            "*://*/*",
            "/example\\.com/",
            "@*://example.com/*",
            "*://example.com/a$b/*",
            "*://example.com/a/*/b/*/c/*/d/*",
            "*://example.com/" + "a" * 500 + "/*",
        ):
            with self.subTest(line=line):
                self.assertIsNone(build.parse_line(line))


class ParseList(unittest.TestCase):
    def test_front_matter_and_comments(self):
        text = "---\nname: x\n---\n# note\n*://a.com/*\n\n*://b.com/* # why\nbad\n"
        entries, skipped = build.parse_list(text)
        self.assertEqual(entries, {("a.com", ""), ("b.com", "")})
        self.assertEqual(skipped, ["bad"])


class Render(unittest.TestCase):
    def test_page_rules_of_blocked_sites_are_dropped(self):
        text, total = build.render({("a.com", ""), ("a.com", "/x^"), ("b.com", "/y^")})
        self.assertEqual(total, 2)
        self.assertEqual(build.count_rules(text), 2)
        self.assertNotIn("a.com/x", text)
        self.assertIn("b.com/y^$discard,site=b.com", text)


if __name__ == "__main__":
    unittest.main()
