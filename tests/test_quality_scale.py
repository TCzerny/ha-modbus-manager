"""quality_scale.yaml lists every Bronze, Silver, and Gold rule."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "modbus_manager"
SCALE_FILE = COMPONENT / "quality_scale.yaml"
MANIFEST = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")

BRONZE = (
    "action-setup",
    "appropriate-polling",
    "brands",
    "common-modules",
    "config-flow",
    "config-flow-test-coverage",
    "dependency-transparency",
    "docs-actions",
    "docs-conditions",
    "docs-high-level-description",
    "docs-installation-instructions",
    "docs-removal-instructions",
    "docs-triggers",
    "entity-event-setup",
    "entity-unique-id",
    "has-entity-name",
    "runtime-data",
    "test-before-configure",
    "test-before-setup",
    "unique-config-entry",
)
SILVER = (
    "action-exceptions",
    "config-entry-unloading",
    "docs-configuration-parameters",
    "docs-installation-parameters",
    "entity-unavailable",
    "integration-owner",
    "log-when-unavailable",
    "parallel-updates",
    "reauthentication-flow",
    "test-coverage",
)
GOLD = (
    "devices",
    "diagnostics",
    "discovery",
    "discovery-update-info",
    "docs-data-update",
    "docs-examples",
    "docs-known-limitations",
    "docs-supported-devices",
    "docs-supported-functions",
    "docs-troubleshooting",
    "docs-use-cases",
    "dynamic-devices",
    "entity-category",
    "entity-device-class",
    "entity-disabled-by-default",
    "entity-translations",
    "exception-translations",
    "icon-translations",
    "reconfiguration-flow",
    "repair-issues",
    "stale-devices",
)
PLATINUM = ("async-dependency", "inject-websession", "strict-typing")
PUBLISHED = BRONZE + SILVER + GOLD
PLAN_DONE = (
    "appropriate-polling",
    "common-modules",
    "config-flow",
    "runtime-data",
    "test-before-configure",
    "test-before-setup",
    "config-flow-test-coverage",
    "docs-removal-instructions",
    "action-exceptions",
    "docs-configuration-parameters",
    "docs-installation-parameters",
    "parallel-updates",
    "test-coverage",
    "diagnostics",
    "docs-data-update",
    "docs-examples",
    "docs-known-limitations",
    "docs-troubleshooting",
    "docs-use-cases",
    "entity-device-class",
    "entity-translations",
    "exception-translations",
    "icon-translations",
)
DISCOVERY_KEYS = (
    "bluetooth",
    "dhcp",
    "homekit",
    "mqtt",
    "ssdp",
    "usb",
    "zeroconf",
)
DISCOVERY_STEPS = (
    "async_step_bluetooth",
    "async_step_dhcp",
    "async_step_homekit",
    "async_step_mqtt",
    "async_step_ssdp",
    "async_step_usb",
    "async_step_zeroconf",
)
PLATFORMS = (
    "sensor.py",
    "binary_sensor.py",
    "number.py",
    "switch.py",
    "select.py",
    "button.py",
    "text.py",
)


def expect(ok: object, detail: object = "") -> None:
    """Bandit rejects pytest assert statements in this repo."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def _rules() -> dict[str, object]:
    data = yaml.safe_load(SCALE_FILE.read_text(encoding="utf-8"))
    expect(isinstance(data, dict) and isinstance(data.get("rules"), dict), data)
    return data["rules"]


def _status(rule: object) -> tuple[str, str]:
    if isinstance(rule, str):
        return rule, ""
    expect(isinstance(rule, dict), rule)
    status = str(rule.get("status") or "")
    comment = str(rule.get("comment") or "").strip()
    return status, comment


def _text(name: str) -> str:
    return (COMPONENT / name).read_text(encoding="utf-8")


def test_quality_scale_lists_published_rules() -> None:
    rules = _rules()
    missing = [name for name in PUBLISHED if name not in rules]
    unknown = [name for name in rules if name not in PUBLISHED and name not in PLATINUM]
    expect(not missing, missing)
    expect(not unknown, unknown)
    for name, value in rules.items():
        status, comment = _status(value)
        expect(status in {"done", "todo", "exempt"}, f"{name}: {status}")
        if status == "exempt":
            expect(comment, f"{name} exempt without a comment")
        if status == "todo":
            expect(comment, f"{name} todo without a comment")


def test_exempt_rules_are_not_implemented() -> None:
    rules = _rules()
    flow = _text("config_flow.py")
    implemented = {
        "discovery": any(key in MANIFEST for key in DISCOVERY_KEYS)
        or any(step in flow for step in DISCOVERY_STEPS),
        "discovery-update-info": any(key in MANIFEST for key in DISCOVERY_KEYS)
        or any(step in flow for step in DISCOVERY_STEPS),
        "reauthentication-flow": "async_step_reauth" in flow,
        "docs-conditions": (COMPONENT / "conditions.yaml").is_file(),
        "docs-triggers": (COMPONENT / "triggers.yaml").is_file(),
    }
    for name, present in implemented.items():
        status, _comment = _status(rules[name])
        if status == "exempt":
            expect(not present, f"{name} is exempt and still implemented")


def test_stale_devices_and_repairs_are_done() -> None:
    rules = _rules()
    status, _comment = _status(rules["stale-devices"])
    expect(status == "done", f"stale-devices is {status}")
    status, _comment = _status(rules["repair-issues"])
    expect(status == "done", f"repair-issues is {status}")
    init = _text("__init__.py")
    expect("async_remove_config_entry_device" in init, "device page hook")
    repairs = _text("repairs.py")
    expect("async_create_issue" in repairs, "repair issue")
    expect("repeated_no_response" in repairs, "repeated no response")
    english = json.loads(
        (COMPONENT / "translations" / "en.json").read_text(encoding="utf-8")
    )
    expect("repeated_no_response" in english.get("issues", {}), "issue translation")


def test_dynamic_devices_adds_without_reload() -> None:
    rules = _rules()
    status, _comment = _status(rules["dynamic-devices"])
    expect(status == "done", f"dynamic-devices is {status}")
    flow = _text("config_flow.py")
    expect("async_attach_added_device" in flow, "attach helper")
    expect("async_schedule_reload" not in flow, "add device still schedules a reload")
    expect("async_reload" in flow, "reload stays for connection and edits")
    helper = _text("dynamic_devices.py")
    expect("only_missing=True" in helper, "platforms add only new entities")
    expect("invalidate_cache" in helper, "coordinator rebuilds registers")


def test_unique_config_entry_is_set_on_hubs() -> None:
    rules = _rules()
    status, _comment = _status(rules["unique-config-entry"])
    expect(status == "done", f"unique-config-entry is {status}")
    flow = _text("config_flow.py")
    expect("async_set_unique_id" in flow, "async_set_unique_id")
    expect("_abort_if_unique_id_configured" in flow, "abort unique id")
    expect("hub_config_unique_id" in flow, "hub unique id")
    expect("device_added_to_existing_hub" in flow, "attach stays")


def test_platinum_rules_match_the_code() -> None:
    rules = _rules()
    for name in PLATINUM:
        expect(name in rules, name)
    status, _comment = _status(rules["async-dependency"])
    expect(status == "done", f"async-dependency is {status}")
    status, comment = _status(rules["inject-websession"])
    expect(status == "exempt", f"inject-websession is {status}")
    expect(comment, "inject-websession exempt without a comment")
    status, _comment = _status(rules["strict-typing"])
    expect(status == "done", f"strict-typing is {status}")
    workflow = (ROOT / ".github" / "workflows" / "validate.yml").read_text(
        encoding="utf-8"
    )
    expect("mypy custom_components/modbus_manager" in workflow, "mypy job")
    expect((ROOT / "mypy.ini").is_file(), "mypy.ini")


def test_plan_rules_marked_done_still_hold() -> None:
    rules = _rules()
    for name in PLAN_DONE:
        status, _comment = _status(rules[name])
        expect(status == "done", f"{name} is {status}")
        _DONE_CHECKS[name]()


def _check_appropriate_polling() -> None:
    coordinator = _text("coordinator.py")
    expect("seconds_until_next_due" in coordinator, "coordinator schedule")
    const = _text("const.py")
    expect("DEFAULT_SCAN_GROUP_FAST: Final = 10" in const, "fast default")
    expect("DEFAULT_SCAN_GROUP_MEDIUM: Final = 30" in const, "medium default")
    expect("DEFAULT_SCAN_GROUP_SLOW: Final = 600" in const, "slow default")


def _check_common_modules() -> None:
    expect("class ModbusEntity" in _text("entity.py"), "entity.py")
    expect("class ModbusCoordinator" in _text("coordinator.py"), "coordinator.py")
    for name in PLATFORMS:
        expect("ModbusEntity" in _text(name), name)


def _check_config_flow() -> None:
    expect(MANIFEST.get("config_flow") is True, "manifest config_flow")
    expect((COMPONENT / "config_flow.py").is_file(), "config_flow.py")
    english = json.loads(
        (COMPONENT / "translations" / "en.json").read_text(encoding="utf-8")
    )
    expect("data_description" in json.dumps(english), "data_description")


def _check_runtime_data() -> None:
    expect("entry.runtime_data" in _text("__init__.py"), "runtime_data assignment")
    expect((COMPONENT / "runtime_data.py").is_file(), "runtime_data.py")


def _check_test_before_configure() -> None:
    flow = _text("config_flow.py")
    expect("async_one_register_read_succeeds" in flow, "setup read")
    expect("cannot_connect" in flow, "cannot_connect")


def _check_test_before_setup() -> None:
    init = _text("__init__.py")
    expect("ConfigEntryNotReady" in init, "ConfigEntryNotReady")
    expect("ConfigEntryError" in init, "ConfigEntryError")


def _check_config_flow_test_coverage() -> None:
    expect((ROOT / "tests" / "test_config_flow.py").is_file(), "test_config_flow.py")


def _check_docs_removal() -> None:
    expect("Removing the integration" in README, "removal heading")
    expect("Remove device" in README, "remove device")


def _check_action_exceptions() -> None:
    init = _text("__init__.py")
    expect("ServiceValidationError" in init, "ServiceValidationError")
    expect("HomeAssistantError" in init, "HomeAssistantError")
    expect((ROOT / "tests" / "test_action_exceptions.py").is_file(), "action tests")


def _check_docs_configuration() -> None:
    expect("docs/OPTIONS.md" in README, "README options link")
    expect((ROOT / "docs" / "OPTIONS.md").is_file(), "OPTIONS.md")


def _check_docs_installation() -> None:
    expect("docs/SETUP.md" in README, "README setup link")
    expect((ROOT / "docs" / "SETUP.md").is_file(), "SETUP.md")


def _check_parallel_updates() -> None:
    for name in PLATFORMS:
        expect("PARALLEL_UPDATES = 0" in _text(name), name)


def _check_test_coverage() -> None:
    workflow = (ROOT / ".github" / "workflows" / "validate.yml").read_text(
        encoding="utf-8"
    )
    expect("check_module_coverage.py" in workflow, "coverage gate")
    expect((ROOT / "scripts" / "check_module_coverage.py").is_file(), "coverage script")


def _check_diagnostics() -> None:
    diagnostics = _text("diagnostics.py")
    expect("async_get_config_entry_diagnostics" in diagnostics, "entry diagnostics")
    expect("async_get_device_diagnostics" in diagnostics, "device diagnostics")
    expect("async_redact_data" in diagnostics, "redact")


def _check_docs_data_update() -> None:
    expect("## Data updates" in README, "data updates")
    expect("Fast 10 seconds" in README, "fast default in README")


def _check_docs_examples() -> None:
    expect("## Examples" in README, "examples heading")
    expect("docs/EXAMPLES.md" in README, "examples link")


def _check_docs_known_limitations() -> None:
    expect("## Known limitations" in README, "known limitations")


def _check_docs_troubleshooting() -> None:
    expect("## Troubleshooting" in README, "troubleshooting heading")
    expect("docs/TROUBLESHOOTING.md" in README, "troubleshooting link")


def _check_docs_use_cases() -> None:
    expect("## Use cases" in README, "use cases")


def _check_entity_device_class() -> None:
    expect("_attr_device_class" in _text("binary_sensor.py"), "binary device class")
    expect(
        (ROOT / "tests" / "test_template_device_class.py").is_file(),
        "device class test",
    )


def _check_entity_translations() -> None:
    missing: list[str] = []
    for path in sorted((COMPONENT / "device_templates").glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for row in _walk_rows(data):
            if not str(row.get("translation_key") or "").strip():
                missing.append(f"{path.name} {row.get('unique_id')}")
    expect(not missing, missing[:8])
    english = json.loads(
        (COMPONENT / "translations" / "en.json").read_text(encoding="utf-8")
    )
    expect(isinstance(english.get("entity"), dict), "entity translations")


def _check_exception_translations() -> None:
    english = json.loads(
        (COMPONENT / "translations" / "en.json").read_text(encoding="utf-8")
    )
    expect(isinstance(english.get("exceptions"), dict), "exceptions")
    expect(
        (ROOT / "tests" / "test_exception_translations.py").is_file(),
        "exception translation test",
    )


def _check_icon_translations() -> None:
    expect((COMPONENT / "icons.json").is_file(), "icons.json")
    expect((ROOT / "tests" / "test_icons.py").is_file(), "icon test")
    for name in PLATFORMS:
        expect('_attr_icon = register_config.get("icon")' not in _text(name), name)


def _walk_rows(obj: object):
    if isinstance(obj, dict):
        if obj.get("unique_id"):
            yield obj
        for value in obj.values():
            yield from _walk_rows(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk_rows(item)


_DONE_CHECKS = {
    "appropriate-polling": _check_appropriate_polling,
    "common-modules": _check_common_modules,
    "config-flow": _check_config_flow,
    "runtime-data": _check_runtime_data,
    "test-before-configure": _check_test_before_configure,
    "test-before-setup": _check_test_before_setup,
    "config-flow-test-coverage": _check_config_flow_test_coverage,
    "docs-removal-instructions": _check_docs_removal,
    "action-exceptions": _check_action_exceptions,
    "docs-configuration-parameters": _check_docs_configuration,
    "docs-installation-parameters": _check_docs_installation,
    "parallel-updates": _check_parallel_updates,
    "test-coverage": _check_test_coverage,
    "diagnostics": _check_diagnostics,
    "docs-data-update": _check_docs_data_update,
    "docs-examples": _check_docs_examples,
    "docs-known-limitations": _check_docs_known_limitations,
    "docs-troubleshooting": _check_docs_troubleshooting,
    "docs-use-cases": _check_docs_use_cases,
    "entity-device-class": _check_entity_device_class,
    "entity-translations": _check_entity_translations,
    "exception-translations": _check_exception_translations,
    "icon-translations": _check_icon_translations,
}
