"""Check that documented capabilities refer to existing code and tests."""

import importlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CapabilitiesTests(unittest.TestCase):
    def test_capability_references(self):
        entries = json.loads((ROOT / "docs/capabilities.json").read_text(encoding="utf-8"))
        for name, entry in entries.items():
            with self.subTest(capability=name):
                self.assertIn(entry["status"], {"implemented", "experimental", "simulated",
                                                "planned", "unavailable"})
                if entry["status"] in {"implemented", "experimental", "simulated"}:
                    module, symbol = entry["symbol"].rsplit(".", 1)
                    self.assertTrue(callable(getattr(importlib.import_module(module), symbol)))
                    self.assertTrue((ROOT / entry["test"]).is_file())
