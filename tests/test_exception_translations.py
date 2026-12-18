"""Form errors, abort reasons, and exceptions stay translated in every catalog."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "modbus_manager"
TRANSLATIONS = COMPONENT / "translations"
LANGS = ("en", "de", "es", "it")
SECTIONS = ("config", "options", "config_subentries", "exceptions")
PLACEHOLDER = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")
ERROR_TYPES = {
    "HomeAssistantError",
    "ServiceValidationError",
    "ConfigEntryError",
    "ConfigEntryNotReady",
}
FLOW_SECTIONS = {
    "ModbusManagerConfigFlow": ("config",),
    "ModbusManagerDeviceSubentryFlow": ("config_subentries", "device"),
    "ModbusManagerOptionsFlow": ("options",),
    "_GenericEntityLoopMixin": ("config",),
}


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _catalog(lang: str) -> dict:
    return json.loads((TRANSLATIONS / f"{lang}.json").read_text(encoding="utf-8"))


def _leaves(obj: object, prefix: str = "") -> dict[str, str]:
    found: dict[str, str] = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(value, dict):
                found.update(_leaves(value, path))
            else:
                found[path] = str(value)
    return found


def _section(catalog: dict, path: tuple[str, ...]) -> dict:
    node: object = catalog
    for part in path:
        expect(isinstance(node, dict) and part in node, path)
        node = node[part]
    expect(isinstance(node, dict), path)
    return node


def _placeholders(text: str) -> set[str]:
    return set(PLACEHOLDER.findall(text))


def test_catalogs_share_config_options_and_exception_keys() -> None:
    catalogs = {lang: _catalog(lang) for lang in LANGS}
    english = {}
    for section in SECTIONS:
        english.update(_leaves(catalogs["en"].get(section, {}), section))
    expect(english, "en.json has config, options, and exception strings")
    for lang in LANGS[1:]:
        other = {}
        for section in SECTIONS:
            other.update(_leaves(catalogs[lang].get(section, {}), section))
        missing = sorted(set(english) - set(other))
        expect(not missing, f"{lang}.json missing {missing}")
        mismatched = [
            key
            for key, text in english.items()
            if _placeholders(text) != _placeholders(other[key])
        ]
        expect(not mismatched, f"{lang}.json placeholder mismatch {mismatched}")


def test_flow_errors_and_aborts_exist_in_every_catalog() -> None:
    catalogs = {lang: _catalog(lang) for lang in LANGS}
    tree = ast.parse((COMPONENT / "config_flow.py").read_text(encoding="utf-8"))
    missing: list[str] = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name not in FLOW_SECTIONS:
            continue
        section = FLOW_SECTIONS[node.name]
        abort_block = _section(catalogs["en"], section).get("abort", {})
        error_block = _section(catalogs["en"], section).get("error", {})
        mixin_errors = node.name == "_GenericEntityLoopMixin"
        for child in ast.walk(node):
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
                if child.func.attr != "async_abort":
                    continue
                reason = None
                for keyword in child.keywords:
                    if keyword.arg == "reason" and isinstance(
                        keyword.value, ast.Constant
                    ):
                        reason = keyword.value.value
                if not isinstance(reason, str):
                    continue
                if reason not in abort_block:
                    missing.append(f"{node.name} abort {reason}")
            if isinstance(child, ast.Assign):
                for target in child.targets:
                    if not (
                        isinstance(target, ast.Subscript)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "errors"
                        and isinstance(child.value, ast.Constant)
                        and isinstance(child.value.value, str)
                    ):
                        continue
                    key = child.value.value
                    if key not in error_block:
                        missing.append(f"{node.name} error {key}")
                    if mixin_errors:
                        sub_errors = catalogs["en"]["config_subentries"]["device"].get(
                            "error", {}
                        )
                        if key not in sub_errors:
                            missing.append(f"subentry error {key}")
    expect(not missing, missing)
    for lang in LANGS:
        for section in (
            ("config",),
            ("options",),
            ("config_subentries", "device"),
        ):
            block = _section(catalogs[lang], section)
            expect("abort" in block or "error" in block, (lang, section))


def test_handlers_raise_translated_exceptions() -> None:
    catalogs = {lang: _catalog(lang) for lang in LANGS}
    english = catalogs["en"]["exceptions"]
    used: set[str] = set()
    raw: list[str] = []
    for path in sorted(COMPONENT.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id == "action_error" and len(node.args) >= 2:
                    key = node.args[1]
                    if isinstance(key, ast.Constant) and isinstance(key.value, str):
                        used.add(key.value)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "_write_error"
                and node.args
            ):
                key = node.args[0]
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    used.add(key.value)
            if not isinstance(node, ast.Raise) or node.exc is None:
                continue
            call = node.exc
            if not isinstance(call, ast.Call):
                continue
            name = ""
            if isinstance(call.func, ast.Name):
                name = call.func.id
            elif isinstance(call.func, ast.Attribute):
                name = call.func.attr
            if name not in ERROR_TYPES:
                continue
            keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg}
            if call.args and isinstance(call.args[0], ast.Constant):
                raw.append(f"{path.name}:{node.lineno}")
            key_node = keywords.get("translation_key")
            if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
                used.add(key_node.value)
            elif "translation_key" not in keywords and name != "action_error":
                if not (
                    isinstance(call.func, ast.Name) and call.func.id == "action_error"
                ):
                    raw.append(f"{path.name}:{node.lineno} missing translation_key")
    expect(not raw, raw)
    expect(used, "handlers use exception translation keys")
    for key in sorted(used):
        expect(key in english, f"en.json exceptions missing {key}")
        english_placeholders = _placeholders(english[key]["message"])
        for lang in LANGS:
            block = catalogs[lang]["exceptions"]
            expect(key in block, f"{lang}.json exceptions missing {key}")
            expect(
                _placeholders(block[key]["message"]) == english_placeholders,
                f"{lang}.json {key} placeholders",
            )


def test_options_menu_labels_match_the_catalogs() -> None:
    catalogs = {lang: _catalog(lang) for lang in LANGS}
    tree = ast.parse((COMPONENT / "config_flow.py").read_text(encoding="utf-8"))
    labels = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "_OPTIONS_MENU_LABELS":
                    labels = ast.literal_eval(node.value)
    expect(isinstance(labels, dict), "_OPTIONS_MENU_LABELS")
    expect(set(labels) == set(LANGS), set(labels))
    english_keys = set(labels["en"])
    for lang in LANGS:
        expect(set(labels[lang]) == english_keys, f"{lang} menu keys")
        catalog = catalogs[lang]["options"]["step"]
        expected = {
            **catalog["init"]["menu_options"],
            **catalog["generic_export"]["menu_options"],
        }
        expect(labels[lang] == expected, f"{lang} menu labels")
