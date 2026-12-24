import json
import runpy
import unittest
from pathlib import Path

from context_optimizer_tool import optimize_json

examples = runpy.run_path(str(Path(__file__).resolve().parents[1] / "examples/compare.py"))


class ExampleTests(unittest.TestCase):
    def test_published_byte_counts_and_selection(self):
        sizes = [(92, 56), (7, 10), (1912, 581), (52, 56), (107, 79), (127, 108)]
        for (name, source), pair in zip(examples["samples"](), sizes, strict=True):
            with self.subTest(name=name):
                result = optimize_json(source)
                self.assertEqual((result.json_size, result.toon_size), pair)
                self.assertEqual(result.format, "toon" if pair[1] < pair[0] else "json")

    def test_missing_count_and_threshold(self):
        source = dict(examples["samples"]())["queues"]
        self.assertIsNone(json.loads(source)["queues"][1]["held"])
        self.assertEqual(optimize_json(source, min_savings=36).format, "toon")
        self.assertEqual(optimize_json(source, min_savings=37).format, "json")
