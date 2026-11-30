import contextlib
import io
import json
import unittest
from pathlib import Path

from evaluator import evaluate_source


MAIN = Path(__file__).with_name("main.v")


def literal(value):
    return json.dumps(value)


class TemplateTests(unittest.TestCase):
    def test_render_substitutes_escaped_values(self):
        cases = [
            ("Hello {{name}}!", {"name": "Ada"}, "Hello Ada!"),
            ("{{a}}{{b}}", {"a": "x", "b": "y"}, "xy"),
            ("no placeholders", {}, "no placeholders"),
            ("n={{n}}", {"n": 3}, "n=3"),
            ("{{v}}", {"v": "<b>&\"</b>"}, "&lt;b&gt;&amp;&quot;&lt;/b&gt;"),
        ]
        for template, values, expected in cases:
            with self.subTest(template=template, values=values):
                _, env = evaluate_source(
                    't = import("modules/template.v");'
                    'result = t.render(%s, %s);' % (literal(template), literal(values)),
                    source_path=MAIN)
                self.assertEqual(env["result"], expected)

    def test_render_reports_template_errors(self):
        cases = [
            ("Hi {{name}}", {}, "Assertion failed: Template key is missing"),
            ("Hi {{name", {"name": "x"}, "Assertion failed: Template placeholder is not closed"),
            ("Hi {{a}}b}}", {"a": "x"}, "Assertion failed: Template placeholder is not closed"),
        ]
        for template, values, message in cases:
            with self.subTest(template=template, values=values):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    result, env = evaluate_source(
                        't = import("modules/template.v");'
                        'result = t.render(%s, %s);'
                        'after = 1' % (literal(template), literal(values)),
                        source_path=MAIN)
                self.assertEqual(result, (1, "exit"))
                self.assertNotIn("result", env)
                self.assertNotIn("after", env)
                self.assertIn(message, out.getvalue() + err.getvalue())


if __name__ == "__main__":
    unittest.main()
