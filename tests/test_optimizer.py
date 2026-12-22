import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from unittest import TestCase
from unittest.mock import patch

from toon_format import loads

from context_optimizer_tool import json_to_toon, optimize_file, optimize_json


class OptimizerTests(TestCase):
    def test_repeated_rows_choose_toon_and_preserve_values(self):
        source = json.dumps({"regions": [{"region": "South", "orders": 120}] * 6})
        result = optimize_json(source)
        self.assertEqual((result.format, result.unit, result.reason),
                         ("toon", "bytes", "smaller_toon"))
        self.assertGreater(result.savings, 0)
        self.assertEqual(loads(result.text), json.loads(source))

    def test_wider_threshold_preserves_compact_json(self):
        source = '{ "nested" : { "city" : "ಬೆಂಗಳೂರು", "active":true } }'
        result = optimize_json(source, min_savings=10_000)
        self.assertEqual(result.format, "json")
        self.assertEqual(result.text, '{"nested":{"city":"ಬೆಂಗಳೂರು","active":true}}')
        self.assertEqual(result.json_size, len(result.text.encode("utf-8")))
        self.assertEqual(result.savings, 0)

    def test_caller_token_counter_changes_choice(self):
        source = '{"rows": [{"id":1},{"id":2}]}'
        calls = []

        def counter(value):
            calls.append(value)
            return 4 if value.startswith("{") else 7

        result = optimize_json(source, count_tokens=counter)
        self.assertEqual((result.format, result.unit, result.json_size, result.toon_size),
                         ("json", "tokens", 4, 7))
        self.assertEqual(len(calls), 2)
        self.assertEqual(optimize_json(source, count_tokens=lambda _: 3).format, "json")
        self.assertEqual(optimize_json(source, count_tokens=counter, mode="toon").savings, -3)

    def test_rejects_bad_scoring_inputs(self):
        for value in (True, -1, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                optimize_json("{}", count_tokens=lambda _: value)
        for value in (True, 0, 2.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                optimize_json("{}", min_savings=value)
        with self.assertRaises(ValueError):
            optimize_json("{}", mode="unknown")

    def test_fallback_only_applies_to_failed_toon_check(self):
        with patch("context_optimizer_tool.optimizer.encode_toon", side_effect=ValueError):
            result = optimize_json('{"valid":[true,1]}')
            self.assertEqual((result.format, result.toon_size, result.reason),
                             ("json", None, "toon_check_failed"))
            with self.assertRaises(ValueError):
                optimize_json("{}", mode="toon")
            with self.assertRaises(ValueError):
                optimize_json('{"duplicate":1,"duplicate":2}')

    def test_check_distinguishes_booleans_from_numbers(self):
        with patch("context_optimizer_tool._core.loads", return_value={"x": 1}):
            with self.assertRaisesRegex(ValueError, "round-trip"):
                json_to_toon('{"x":true}', verify=True)

    def test_file_api_and_mixed_values(self):
        data = {"mixed": [{"region": "Bengaluru", "value": "\n,"}, None, False, 1.25, []]}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "mixed.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = optimize_file(path)
            decode = loads if result.format == "toon" else json.loads
            self.assertEqual(decode(result.text), data)

    def test_cli_stdin_and_stats_do_not_pollute_stdout(self):
        run = subprocess.run(
            [sys.executable, "-m", "context_optimizer_tool", "-", "--format", "auto",
             "--min-savings", "99", "--stats"], input='{"x": 1}',
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(run.stdout, '{"x":1}\n')
        report = json.loads(run.stderr)
        self.assertEqual((report["format"], report["unit"], report["savings"]),
                         ("json", "bytes", 0))

    def test_cli_default_toon_stdin_and_verify(self):
        run = subprocess.run(
            [sys.executable, "-m", "context_optimizer_tool", "-", "--verify"],
            input='{"x": 1}', capture_output=True, text=True, check=True,
        )
        self.assertEqual(run.stdout, "x: 1\n")
        self.assertEqual(run.stderr, "")
