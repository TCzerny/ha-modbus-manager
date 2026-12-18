"""Gate: same blocking rules as scripts/check_template_translations.py (option B).

Every template row and keepalive entity needs a ``translation_key``.
Keyed entities must have complete translations; shared-key and duplicate-text
rules fail until resolved (T040).
"""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK_SCRIPT = ROOT / "scripts" / "check_template_translations.py"


def _load_check_module():
    spec = importlib.util.spec_from_file_location(
        "check_template_translations_under_test", CHECK_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    if spec.loader is None:
        raise RuntimeError("could not load check_template_translations")
    spec.loader.exec_module(module)
    return module


class TemplateTranslationsGateTest(unittest.TestCase):
    def test_blocking_findings_are_empty(self) -> None:
        check = _load_check_module()
        blocked = check.blocking_failures()
        if blocked:
            preview = "\n".join(blocked[:40])
            if len(blocked) > 40:
                preview += f"\n… and {len(blocked) - 40} more (see .agent/translation-review.md)"
            self.fail(
                f"{len(blocked)} blocking translation findings. "
                f"Run: python3 scripts/check_template_translations.py\n{preview}"
            )


if __name__ == "__main__":
    unittest.main()
