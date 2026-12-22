import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import toon_format

from context_optimizer_tool import json_file_to_toon, json_to_toon


class ConverterTests(TestCase):
    def test_tabular_format(self):
        source = '{"regions":[{"region":"South","orders":120},{"region":"West","orders":94}]}'
        self.assertEqual(
            json_to_toon(source), "regions[2]{region,orders}:\n  South,120\n  West,94"
        )

    def test_round_trip(self):
        for data in [
            {"label": "ಬೆಂಗಳೂರು, Bogotá", "nested": [None, True, 0, 2.25, {"key": "x\ny"}]},
            ["a", "b,c"], 42, "café", None, {}, [],
        ]:
            with self.subTest(data=data):
                self.assertEqual(toon_format.loads(json_to_toon(json.dumps(data))), data)

    def test_rejects_invalid_json(self):
        for source in ["{", '{"x":1,"x":2}', "[NaN]", "[Infinity]", "[1e400]"]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                json_to_toon(source)

    def test_file_and_cli(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "source.json"
            source = '{"name":"ಬೆಂಗಳೂರು"}'
            path.write_text(source, encoding="utf-8")
            expected = json_file_to_toon(path)
            run = subprocess.run(
                [sys.executable, "-m", "context_optimizer_tool", str(path)],
                capture_output=True, check=True,
            )
            self.assertEqual(run.stdout.decode("utf-8"), expected + "\n")
            self.assertEqual(path.read_text(encoding="utf-8"), source)

    def test_cli_error(self):
        with TemporaryDirectory() as directory:
            run = subprocess.run(
                [sys.executable, "-m", "context_optimizer_tool", str(Path(directory) / "missing.json")],
                capture_output=True,
            )
            self.assertEqual(run.returncode, 1)
            self.assertFalse(run.stdout)
            self.assertIn(b"context-optimizer:", run.stderr)
