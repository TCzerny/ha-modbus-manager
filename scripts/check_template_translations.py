#!/usr/bin/env python3
"""Write the template translation review and fail on incomplete keyed names.

For every device template the review lists one line per entity. A missing
``translation_key`` fails the check. A key with no translated name also fails.
Keepalive group switches and status sensors use
``keepalive_<group_id>`` and ``keepalive_<group_id>_status``.

English display names keep a capital on each word (``Controller Firmware
Version``, ``Auto Air Temperature``). The check does not ask for Home
Assistant sentence case.

The same template ``unique_id`` on the same platform is one entity when the
translation keys differ only by a single prefix (``shx_daily_imported_energy``
and ``sg_daily_imported_energy``). Those share one key. The review lists every
language whose text still differs, so the wording can be held to one string.
``unique_id`` is unchanged.

The YAML ``name`` is the historical label. It is not compared with ``en.json``.
Home Assistant shows the translation, not the YAML name, when a key is set.

    python3 scripts/check_template_translations.py

A vendor prefix on a translation key (``shx_yearly_pv_generation_current``)
is listed with the bare key that would replace it. Two keys whose translated
name is the same text are listed as one generic key. The files are not changed.

Exit 1 when a template row or keepalive entity has no translation key, a
keyed name is missing a translation, the same unique_id still has two keys,
or two keys carry the same translated name.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = ROOT / "custom_components" / "modbus_manager" / "device_templates"
TRANSLATION_DIR = ROOT / "custom_components" / "modbus_manager" / "translations"
REVIEW = ROOT / ".agent" / "translation-review.md"

SECTION_PLATFORM = {
    "sensors": "sensor",
    "calculated": "sensor",
    "binary_sensors": "binary_sensor",
}
SECTIONS = (
    ("sensors", "sensor"),
    ("calculated", "sensor"),
    ("binary_sensors", "binary_sensor"),
    ("controls", ""),
)


def load_templates() -> list[tuple[str, dict]]:
    """Load every device template. The stem is the file name without .yaml."""
    loaded = []
    for path in sorted(TEMPLATE_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            raise SystemExit(f"{path.name} is not a mapping")
        loaded.append((path.stem, data))
    return loaded


def load_translations() -> dict[str, dict]:
    """Load translations/*.json. Language code is the file stem."""
    loaded = {}
    for path in sorted(TRANSLATION_DIR.glob("*.json")):
        loaded[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    if "en" not in loaded:
        raise SystemExit("translations/en.json is missing")
    return loaded


def platform_for(section: str, row: dict) -> str:
    """Home Assistant platform for one template row."""
    if section == "controls":
        return str(row.get("type") or "").strip()
    return SECTION_PLATFORM.get(section, "")


_WORD = re.compile(r"[A-Za-z][A-Za-z0-9+\-]*")


def title_case_words(name: str) -> list[str]:
    """Return ordinary words that start with a capital after the first word.

    Abbreviations and tokens with a digit (``DC``, ``MPPT1``, ``L1``) are
    skipped. Used to prefer ``Controller Firmware Version`` over a lowercase
    copy when two English names differ only by case.
    """
    bad = []
    for index, word in enumerate(_WORD.findall(name)):
        if word.isupper() or len(word) == 1 or any(ch.isdigit() for ch in word):
            continue
        if index == 0:
            if word[0].islower():
                bad.append(word)
            continue
        if word[0].isupper() and word[1:].islower():
            bad.append(word)
    return bad


def prefixed_key(unique_id: str, key: str) -> bool:
    """True when the key is the unique_id or that id with one prefix token.

    ``daily_imported_energy`` and ``shx_daily_imported_energy`` match.
    ``shx_total_imported_energy`` does not match ``imported_energy``.
    """
    if key == unique_id:
        return True
    suffix = f"_{unique_id}"
    if not key.endswith(suffix):
        return False
    prefix = key[: -len(suffix)]
    return bool(prefix) and "_" not in prefix


def translated_name(translations: dict, platform: str, key: str) -> str | None:
    """Return the entity name, or None when that key has no name."""
    entity = translations.get("entity")
    if not isinstance(entity, dict):
        return None
    domain = entity.get(platform)
    if not isinstance(domain, dict):
        return None
    entry = domain.get(key)
    if not isinstance(entry, dict):
        return None
    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        return None
    return name


def same_unique_id(
    templates: list[tuple[str, dict]],
    languages: dict[str, dict],
) -> list[str]:
    """One line per unique_id whose translation keys differ only by a prefix.

    The line names every language whose text is not the same yet. Matching
    text still counts: two keys for one unique_id keep the files larger.
    """
    groups: dict[tuple[str, str], dict[str, set[str]]] = {}
    for stem, data in templates:
        for section, platform in SECTIONS:
            rows = data.get(section) or []
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                unique_id = str(row.get("unique_id") or "").strip()
                key = str(row.get("translation_key") or "").strip()
                if not unique_id or not key or not prefixed_key(unique_id, key):
                    continue
                domain = (
                    platform_for(section, row) if section == "controls" else platform
                )
                if not domain:
                    continue
                bucket = groups.setdefault((domain, unique_id), {})
                bucket.setdefault(key, set()).add(stem)
    lines = []
    for (domain, unique_id), keys in sorted(groups.items()):
        if len(keys) < 2:
            continue
        ordered = sorted(keys)
        by_language: dict[str, list[str]] = {}
        for language in sorted(languages):
            by_language[language] = [
                translated_name(languages[language], domain, key) or "<missing>"
                for key in ordered
            ]
        english = by_language.get("en", [])
        form = _preferred_english(english)
        listed = " / ".join(ordered)
        other = []
        for language, names in by_language.items():
            if language == "en" or len(set(names)) < 2:
                continue
            shown = ", ".join(f"{key}={name!r}" for key, name in zip(ordered, names))
            other.append(f"{language}: {shown}")
        if form and len(set(english)) > 1:
            detail = f"English form: {form!r}"
        elif len(set(english)) > 1:
            shown = ", ".join(f"{key}={name!r}" for key, name in zip(ordered, english))
            detail = f"en: {shown}"
        elif other:
            detail = "English matches"
        else:
            detail = "texts match"
        if other:
            detail = f"{detail}; " + "; ".join(other)
        lines.append(f"- decide: `{domain}.{unique_id}` — {listed} — {detail}")
    return lines


def _preferred_english(names: list[str]) -> str | None:
    """Return one English text when the copies differ only by case.

    Each word stays capitalized: ``Controller Firmware Version``,
    ``Auto Air Temperature``.
    """
    usable = [name for name in names if name != "<missing>"]
    if not usable or len({name.casefold() for name in usable}) != 1:
        return None
    return sorted(usable, key=lambda name: (-len(title_case_words(name)), name))[0]


_FILLER_WORDS = {"sungrow"}
_DIRECTION_WORDS = {"to", "from"}
_VENDOR_PREFIXES = frozenset({"shx", "sg", "ac011e", "keba", "inepro"})


def _words(name: str) -> list[str]:
    """Lowercase words. Punctuation is a separator."""
    return re.sub(r"[^A-Za-z0-9]+", " ", name).casefold().split()


def _other_language_words_differ(
    languages: dict[str, dict], domain: str, keys: list[str]
) -> bool:
    """True when a language other than English does not use the same words."""
    for language, translations in languages.items():
        if language == "en":
            continue
        sets = []
        for key in keys:
            name = translated_name(translations, domain, key) or ""
            sets.append(
                tuple(
                    sorted(word for word in _words(name) if word not in _FILLER_WORDS)
                )
            )
        if len(set(sets)) > 1:
            return True
    return False


def almost_same(
    templates: list[tuple[str, dict]],
    languages: dict[str, dict],
) -> list[str]:
    """Names that read as the same thing across templates, on different keys.

    Case, word order, and a leading brand word count. ``Battery to grid`` and
    ``Grid to battery`` stay apart. A pair already listed under the same
    unique_id is not repeated. The files are not changed.
    """
    used: dict[tuple[str, str], dict[str, set[str]]] = {}
    for stem, data in templates:
        for section, platform in SECTIONS:
            rows = data.get(section) or []
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                key = str(row.get("translation_key") or "").strip()
                unique_id = str(row.get("unique_id") or "").strip()
                if not key:
                    continue
                domain = (
                    platform_for(section, row) if section == "controls" else platform
                )
                if not domain:
                    continue
                bucket = used.setdefault((domain, key), {"uids": set(), "stems": set()})
                bucket["uids"].add(unique_id)
                bucket["stems"].add(stem)
    groups: dict[tuple[str, tuple[str, ...]], list[str]] = {}
    for (domain, key), _info in used.items():
        english = translated_name(languages["en"], domain, key)
        if not english:
            continue
        tokens = tuple(
            sorted(word for word in _words(english) if word not in _FILLER_WORDS)
        )
        if not tokens:
            continue
        groups.setdefault((domain, tokens), []).append(key)
    lines = []
    for (domain, tokens), keys in sorted(groups.items()):
        ordered = sorted(set(keys))
        if len(ordered) < 2:
            continue
        stems = set()
        uids = set()
        for key in ordered:
            stems |= used[(domain, key)]["stems"]
            uids |= used[(domain, key)]["uids"]
        if len(stems) < 2:
            continue
        if len(uids) == 1 and all(
            prefixed_key(next(iter(uids)), key) for key in ordered
        ):
            continue
        names = [
            translated_name(languages["en"], domain, key) or "<missing>"
            for key in ordered
        ]
        ordered_phrases = [
            tuple(word for word in _words(name) if word not in _FILLER_WORDS)
            for name in names
        ]
        if _DIRECTION_WORDS.intersection(tokens) and len(set(ordered_phrases)) > 1:
            continue
        form = _preferred_english(names)
        if len(set(ordered_phrases)) > 1 and _other_language_words_differ(
            languages, domain, ordered
        ):
            # English word order matches, but another language uses different
            # words (Current L1 / Strom L1 beside L1 current / Strom Phase 1).
            continue
        if form and len(set(names)) > 1:
            detail = f"English form: {form!r}"
        elif len(set(ordered_phrases)) > 1:
            shown = ", ".join(repr(name) for name in names)
            detail = f"same words, different order: {shown}"
        elif any("sungrow" in _words(name) for name in names) and len(set(names)) > 1:
            shown = ", ".join(repr(name) for name in names)
            detail = f"same words aside from the brand: {shown}"
        else:
            detail = "texts match" if form else "same words"
        other = []
        for language in sorted(languages):
            if language == "en":
                continue
            foreign = [
                translated_name(languages[language], domain, key) or "<missing>"
                for key in ordered
            ]
            if len(set(foreign)) > 1:
                shown = ", ".join(
                    f"{key}={name!r}" for key, name in zip(ordered, foreign)
                )
                other.append(f"{language}: {shown}")
        if other:
            detail = f"{detail}; " + "; ".join(other)
        listed = " / ".join(ordered)
        uid_note = ", ".join(sorted(uids))
        lines.append(
            f"- alike: `{domain}` — {listed} — unique_id {uid_note} — {detail}"
        )
    return lines


def _vendor_prefix(key: str) -> tuple[str, str] | None:
    """Split one vendor token off a translation key.

    ``shx_yearly_pv_generation_current`` is ``shx`` plus
    ``yearly_pv_generation_current``. ``current_l1`` is not a vendor prefix.
    """
    prefix, separator, rest = key.partition("_")
    if not separator or not rest or prefix not in _VENDOR_PREFIXES:
        return None
    return prefix, rest


def _entity_names(languages: dict[str, dict]) -> dict[str, dict[str, dict]]:
    """Platform, then key, then language, then the entity name."""
    found: dict[str, dict[str, dict]] = {}
    for language, translations in languages.items():
        entity = translations.get("entity")
        if not isinstance(entity, dict):
            continue
        for platform, entries in entity.items():
            if not isinstance(entries, dict):
                continue
            for key, entry in entries.items():
                if not isinstance(entry, dict):
                    continue
                name = entry.get("name")
                if not isinstance(name, str) or not name.strip():
                    continue
                found.setdefault(platform, {}).setdefault(key, {})[language] = name
    return found


def generic_keys(languages: dict[str, dict]) -> list[str]:
    """Vendor-prefixed translation keys, and the bare key that would replace them.

    A bare key that already exists with a different name stays. The files
    are not changed.
    """
    names = _entity_names(languages)
    lines = []
    for platform, keys in sorted(names.items()):
        for key in sorted(keys):
            split = _vendor_prefix(key)
            if split is None:
                continue
            _prefix, bare = split
            english = keys[key].get("en", "<missing>")
            if bare not in keys:
                lines.append(
                    f"- generic: `{platform}.{bare}` — now `{key}` — {english}"
                )
                continue
            other = keys[bare].get("en", "<missing>")
            if other.casefold() == english.casefold():
                continue
            lines.append(
                f"- keep: `{platform}.{key}` — `{bare}` is {other!r}, this is {english!r}"
            )
    return lines


def _digit_tokens(phrase: tuple[str, ...]) -> tuple[str, ...]:
    """Number tokens in the order they are written."""
    return tuple(
        word for word in phrase if any(character.isdigit() for character in word)
    )


def _preferred_key(keys: list[str]) -> str:
    """Prefer a key with no vendor prefix, then one that is not a raw copy."""

    def rank(key: str) -> tuple[int, int, str]:
        prefixed = 1 if _vendor_prefix(key) else 0
        raw = 1 if key.endswith("_raw") else 0
        return (prefixed, raw, key)

    return sorted(keys, key=rank)[0]


def duplicate_texts(languages: dict[str, dict]) -> list[str]:
    """Keys on one platform whose translated name is the same text.

    Word order that another language spells with different words stays apart.
    Reordered numbers stay apart (``Battery 1 Module 2`` and
    ``Battery 2 Module 1``). The files are not changed.
    """
    names = _entity_names(languages)
    lines = []
    for platform, keys in sorted(names.items()):
        groups: dict[tuple[str, ...], list[str]] = {}
        for key, by_language in keys.items():
            english = by_language.get("en")
            if not english:
                continue
            tokens = tuple(
                sorted(word for word in _words(english) if word not in _FILLER_WORDS)
            )
            if tokens:
                groups.setdefault(tokens, []).append(key)
        for tokens, grouped in sorted(groups.items()):
            ordered = sorted(set(grouped))
            if len(ordered) < 2:
                continue
            phrases = [
                tuple(
                    word
                    for word in _words(keys[key].get("en", ""))
                    if word not in _FILLER_WORDS
                )
                for key in ordered
            ]
            if _DIRECTION_WORDS.intersection(tokens) and len(set(phrases)) > 1:
                continue
            if len(set(_digit_tokens(phrase) for phrase in phrases)) > 1:
                continue
            if len(set(phrases)) > 1 and _other_language_words_differ(
                languages, platform, ordered
            ):
                continue
            bare_groups = {}
            for key in ordered:
                split = _vendor_prefix(key)
                bare_groups.setdefault(split[1] if split else key, []).append(key)
            if len(bare_groups) == 1 and all(_vendor_prefix(key) for key in ordered):
                continue
            chosen = _preferred_key(ordered)
            english = [keys[key].get("en", "<missing>") for key in ordered]
            form = _preferred_english(english) or english[0]
            other = []
            for language in sorted(languages):
                if language == "en":
                    continue
                foreign = [keys[key].get(language, "<missing>") for key in ordered]
                if len(set(foreign)) > 1:
                    shown = ", ".join(
                        f"{key}={name!r}" for key, name in zip(ordered, foreign)
                    )
                    other.append(f"{language}: {shown}")
            detail = f"→ `{chosen}` — {form!r}"
            if other:
                detail = f"{detail}; " + "; ".join(other)
            listed = " / ".join(ordered)
            lines.append(f"- duplicate: `{platform}` — {listed} — {detail}")
    return lines


def collect(
    templates: list[tuple[str, dict]],
    languages: dict[str, dict],
) -> dict[str, list[str]]:
    """Open review lines per template stem.

    The YAML name is listed for entities that have no key. It is not compared
    with en.json. Sentence case is checked on the English translation.
    """
    open_lines: dict[str, list[str]] = {stem: [] for stem, _data in templates}
    seen: set[tuple[str, str, str, str]] = set()
    for stem, data in templates:
        for section, platform in SECTIONS:
            rows = data.get(section) or []
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                key = str(row.get("translation_key") or "").strip()
                name = str(row.get("name") or "").strip()
                unique_id = str(row.get("unique_id") or "").strip()
                if not key:
                    label = unique_id or name or "(no unique_id)"
                    open_lines[stem].append(f"- no key: `{label}` — {name}")
                    continue
                domain = (
                    platform_for(section, row) if section == "controls" else platform
                )
                if not domain:
                    open_lines[stem].append(
                        f"- missing platform: `{key}` — YAML has no control type"
                    )
                    continue
                translation_id = f"{domain}.{key}"
                missing_languages = []
                for language, translations in languages.items():
                    marker = (stem, language, domain, key)
                    if marker in seen:
                        continue
                    seen.add(marker)
                    current = translated_name(translations, domain, key)
                    if current is None:
                        missing_languages.append(language)
                if missing_languages:
                    listed = ", ".join(missing_languages)
                    open_lines[stem].append(
                        f"- missing {listed}: `{translation_id}` — YAML {name!r}"
                    )
    return open_lines


def keepalive_failures(
    templates: list[tuple[str, dict]],
    languages: dict[str, dict],
) -> list[str]:
    """Missing names for keepalive group switches and status sensors."""
    lines = []
    seen: set[tuple[str, str, str]] = set()
    for stem, data in templates:
        groups = data.get("keepalive_groups") or {}
        if not isinstance(groups, dict):
            continue
        for group_id in groups:
            group_id = str(group_id).strip()
            if not group_id:
                continue
            for platform, key in (
                ("switch", f"keepalive_{group_id}"),
                ("sensor", f"keepalive_{group_id}_status"),
            ):
                missing = []
                for language, translations in languages.items():
                    marker = (language, platform, key)
                    if marker in seen:
                        continue
                    seen.add(marker)
                    if translated_name(translations, platform, key) is None:
                        missing.append(language)
                if missing:
                    listed = ", ".join(missing)
                    lines.append(
                        f"- missing {listed}: `{platform}.{key}` — {stem} keepalive"
                    )
    return lines


def questionable(
    templates: list[tuple[str, dict]],
    languages: dict[str, dict],
) -> list[str]:
    """Unkeyed names that are one word, or a word order, away from a translation.

    These are not given a key. Phase letters already counted as L1 are an
    exact match and are not listed here. The files are not changed.
    """
    catalog: dict[str, list[tuple[str, str]]] = {}
    for platform, entries in _entity_names(languages).items():
        for key, by_language in entries.items():
            english = by_language.get("en")
            if english:
                catalog.setdefault(platform, []).append((key, english))
    lines = []
    for stem, data in templates:
        for section, platform in SECTIONS:
            rows = data.get(section) or []
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict) or row.get("translation_key"):
                    continue
                unique_id = str(row.get("unique_id") or "").strip()
                name = str(row.get("name") or "").strip()
                if not name:
                    continue
                domain = (
                    platform_for(section, row) if section == "controls" else platform
                )
                if not domain:
                    continue
                own = [word for word in _words(name) if word not in _FILLER_WORDS]
                if not own:
                    continue
                own_set = set(own)
                order_hits = []
                word_hits = []
                for key, english in catalog.get(domain, []):
                    theirs = [
                        word for word in _words(english) if word not in _FILLER_WORDS
                    ]
                    if not theirs:
                        continue
                    if tuple(own) != tuple(theirs) and sorted(own) == sorted(theirs):
                        if _digit_tokens(tuple(own)) != _digit_tokens(tuple(theirs)):
                            continue
                        order_hits.append((key, english, "order"))
                        continue
                    extra = own_set.symmetric_difference(theirs)
                    if len(extra) != 1:
                        continue
                    token = next(iter(extra))
                    if any(character.isdigit() for character in token):
                        continue
                    word_hits.append((key, english, token))
                if order_hits:
                    hits = order_hits
                elif 1 <= len(word_hits) <= 3:
                    hits = word_hits
                else:
                    continue
                shown = "; ".join(
                    f"`{key}` {english!r} ({note})" for key, english, note in hits
                )
                lines.append(
                    f"- ask: `{stem}` `{domain}.{unique_id}` — {name!r} — {shown}"
                )
    return lines


def render(
    open_lines: dict[str, list[str]],
    split_lines: list[str],
    alike_lines: list[str],
    generic_lines: list[str],
    duplicate_lines: list[str],
    ask_lines: list[str],
) -> str:
    """Shared unique_ids first, then one section per template."""
    parts = [
        "# Template translation review",
        "",
        "Generated by `scripts/check_template_translations.py`. Do not edit.",
        "The YAML `name` is the historical label and is not compared with `en.json`.",
        "Templates with no translation key come first, then one decide line where",
        "the same unique_id has keys that differ by a prefix or by spelling.",
        "Then names that read as the same thing on different keys. A vendor",
        "prefix on a translation key (`shx_`, `sg_`, `ac011e_`, `keba_`,",
        "`inepro_`) is listed with the bare key that would replace",
        "it. Two keys with the same translated name are one generic key.",
        "English that differs only by case keeps a capital on each word",
        "(`Controller Firmware Version`). The script does not change the files.",
        "One line per entity below that. A missing key comes before a missing",
        "translation.",
        "",
        "## No translation key",
        "",
    ]
    unkeyed = []
    for stem, lines in open_lines.items():
        count = sum(1 for line in lines if line.startswith("- no key:"))
        if count:
            unkeyed.append(f"- {stem}: {count}")
    if unkeyed:
        parts.extend(unkeyed)
    else:
        parts.append("Nothing open.")
    parts.extend(["", "## Same unique_id", ""])
    if split_lines:
        parts.extend(split_lines)
    else:
        parts.append("Nothing open.")
    parts.extend(["", "## Almost the same name", ""])
    if alike_lines:
        parts.extend(alike_lines)
    else:
        parts.append("Nothing open.")
    parts.extend(["", "## Generic key", ""])
    if generic_lines:
        parts.extend(generic_lines)
    else:
        parts.append("Nothing open.")
    parts.extend(["", "## Same translation text", ""])
    if duplicate_lines:
        parts.extend(duplicate_lines)
    else:
        parts.append("Nothing open.")
    parts.extend(["", "## Questionable", ""])
    if ask_lines:
        parts.extend(ask_lines)
    else:
        parts.append("Nothing open.")
    parts.append("")
    order = ("- no key:", "- missing ")
    for stem, lines in open_lines.items():
        parts.append(f"## {stem}")
        parts.append("")
        if not lines:
            parts.append("Nothing open.")
        else:
            parts.extend(sorted(lines, key=lambda line: _rank(line, order)))
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def _rank(line: str, order: tuple[str, ...]) -> int:
    """Sort key. A missing translation key comes before the other findings."""
    for index, prefix in enumerate(order):
        if line.startswith(prefix):
            return index
    return len(order)


def blocking(lines: list[str]) -> list[str]:
    """Lines that fail the check, including a missing translation key."""
    return list(lines)


def blocking_failures() -> list[str]:
    """Findings that fail the gate, including entities without ``translation_key``."""
    templates = load_templates()
    languages = load_translations()
    split_lines = same_unique_id(templates, languages)
    alike_lines = almost_same(templates, languages)
    duplicate_lines = duplicate_texts(languages)
    open_lines = collect(templates, languages)
    return (
        split_lines
        + alike_lines
        + duplicate_lines
        + keepalive_failures(templates, languages)
        + [line for lines in open_lines.values() for line in blocking(lines)]
    )


def main() -> int:
    templates = load_templates()
    languages = load_translations()
    split_lines = same_unique_id(templates, languages)
    alike_lines = almost_same(templates, languages)
    generic_lines = generic_keys(languages)
    duplicate_lines = duplicate_texts(languages)
    ask_lines = questionable(templates, languages)
    open_lines = collect(templates, languages)
    keepalive_lines = keepalive_failures(templates, languages)
    REVIEW.parent.mkdir(parents=True, exist_ok=True)
    REVIEW.write_text(
        render(
            open_lines,
            split_lines,
            alike_lines,
            generic_lines,
            duplicate_lines,
            ask_lines,
        ),
        encoding="utf-8",
    )
    blocked = blocking_failures()
    for line in keepalive_lines:
        print(line)
    unkeyed = sum(
        1
        for lines in open_lines.values()
        for line in lines
        if line.startswith("- no key:")
    )
    missing = sum(1 for line in blocked if line.startswith("- missing"))
    print(f"translation review: {REVIEW.relative_to(ROOT)}")
    print(
        f"{len(split_lines)} to decide, {len(alike_lines)} almost the same, "
        f"{len(generic_lines)} generic, {len(duplicate_lines)} duplicate text, "
        f"{len(ask_lines)} questionable, "
        f"{missing} missing, {unkeyed} no key"
    )
    for line in blocked:
        print(line)
    return 1 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
