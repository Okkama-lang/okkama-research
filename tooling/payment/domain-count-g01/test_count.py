import json
from pathlib import Path
import unittest

from count import classify, code_lines, count


class CounterTests(unittest.TestCase):
    def test_code_and_comment_only(self):
        src = '\n// only\nx = 1; // trailing\n/** block\n * details\n */ x++;\n// last'
        self.assertEqual(list(code_lines(src)), [3, 6])

    def test_comment_markers_and_quotes_inside_text(self):
        src = 'println("http://x/*foo*/");\n' + "let x = '/';\n"
        src += 'let s = "a\\"/*"; // trailing\nlet done = 1;'
        self.assertEqual(list(code_lines(src)), [1, 2, 3, 4])

    def test_go_backtick_tags_and_contents(self):
        src = 'tag string `json:"key"`\nraw := `//not a comment\n\n/*not one*/`'
        self.assertEqual(list(code_lines(src)), [1, 2, 4])

    def test_rust_lifetimes_and_char_literals(self):
        src = "fn get<'a>(x: &'a str) -> &'a str { x }\nlet mark = 'a';"
        self.assertEqual(list(code_lines(src, rust=True)), [1, 2])

    def test_mixed_is_not_counted_as_domain_and_blank_is_ignored(self):
        src = "do_rule();\n// comment\nrule_and_serialize();\nencode();"
        parts = classify(src, {"domain": ["1-2"], "mixed": ["3"], "boundary": ["4"]})
        self.assertEqual(parts, dict(domain=[1], mixed=[3], boundary=[4], other=[]))

    def test_manifest_validation(self):
        for regions in ({"domain": ["1-2"]}, {"domain": ["1"], "mixed": ["1"]}, {}):
            with self.subTest(regions=regions), self.assertRaises(ValueError):
                classify("a", regions)

    def test_pinned_result(self):
        root = Path(__file__).resolve().parent
        observed = count(root / "upstream", json.loads((root / "manifest.json").read_text()))
        self.assertEqual(observed, json.loads((root / "counts.json").read_text()))
        expected = {
            "Go": (180,104,47,28,1), "Java": (153,106,47,0,0),
            "Rust": (305,159,107,38,1), "Scala": (125,84,41,0,0),
            "Okkama": (393,237,143,13,0),
        }
        for language, data in observed["languages"].items():
            parts = data["counts"]
            self.assertEqual((data["total"], *parts.values()), expected[language])
            self.assertEqual(data["total"], sum(parts.values()))
        self.assertEqual(observed["fixture_rows"], 16)


if __name__ == "__main__":
    unittest.main()
