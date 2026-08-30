"""Validate a local design-manifest.json without third-party dependencies."""

import argparse
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import sys
import unicodedata


ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEX_COLOR_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?$")
CSS_LENGTH_PATTERN = re.compile(r"^(?:0|[0-9]+(?:\.[0-9]+)?(?:px|rem|em))$")
CONTENT_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
UNSAFE_CONTENT_KEYS = frozenset(("__proto__", "prototype", "constructor"))
JS_MAX_SAFE_INTEGER = 2**53 - 1
HTML_VOID_ELEMENTS = frozenset(
    (
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    )
)
NON_RENDERED_TEXT_ELEMENTS = frozenset(
    (
        "template", "script", "style", "head", "title", "noscript",
        "select", "datalist", "optgroup", "option", "canvas", "audio", "video",
        "iframe", "object", "embed", "meter", "progress", "rp",
    )
)
HTML_TEXT_CARRIERS = frozenset(
    (
        "a", "abbr", "address", "article", "aside", "b", "bdi", "bdo",
        "blockquote", "button", "caption", "cite", "code", "data",
        "dd", "del", "details", "dfn", "dialog", "div", "dl", "dt", "em",
        "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2",
        "h3", "h4", "h5", "h6", "header", "hgroup", "i", "ins",
        "kbd", "label", "legend", "li", "main", "mark", "menu", "nav",
        "ol", "output", "p", "pre", "q", "rt", "ruby", "s", "samp",
        "search", "section", "small", "span", "strong", "sub", "summary",
        "sup", "td", "textarea", "th", "time", "u", "ul", "var",
    )
)
SVG_TEXT_CARRIERS = frozenset(("text", "tspan"))
SVG_VISIBLE_ANCESTORS = frozenset(
    ("svg", "g", "a", "text", "tspan", "foreignobject")
)
SVG_CONDITIONAL_PROCESSING_ATTRIBUTES = frozenset(
    ("systemlanguage", "requiredextensions", "requiredfeatures")
)
SVG_DECLARATIVE_ANIMATION_ELEMENTS = frozenset(
    (
        "animate",
        "animatecolor",
        "animatemotion",
        "animatetransform",
        "discard",
        "mpath",
        "set",
    )
)
DEFAULT_IGNORABLE_RANGES = (
    (0x00AD, 0x00AD),
    (0x034F, 0x034F),
    (0x061C, 0x061C),
    (0x115F, 0x1160),
    (0x17B4, 0x17B5),
    (0x180B, 0x180F),
    (0x200B, 0x200F),
    (0x202A, 0x202E),
    (0x2060, 0x206F),
    (0x3164, 0x3164),
    (0xFE00, 0xFE0F),
    (0xFEFF, 0xFEFF),
    (0xFFA0, 0xFFA0),
    (0xFFF0, 0xFFF8),
    (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A),
    (0xE0000, 0xE0FFF),
)
TEXT_FILLER_CODEPOINTS = frozenset((0x2800,))


def _is_clean_local_fragment(value):
    return (
        isinstance(value, str)
        and value.startswith("#")
        and not any(
            character.isspace()
            or unicodedata.category(character).startswith("C")
            for character in value
        )
    )


class _FixtureReferenceParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.references = set()
        self.has_duplicate_fixture_attribute = False
        self.has_nonleaf_fixture_carrier = False
        self.has_unsupported_fixture_carrier = False
        self.has_meta_refresh = False
        self.has_base_element = False
        self.has_target_navigation = False
        self.has_unsafe_href = False
        self.has_svg_declarative_animation = False
        self._stack = []
        self._nesting_invalid = False
        self._open_details_names = set()

    @property
    def has_invalid_structure(self):
        return self._nesting_invalid or bool(self._stack)

    def _namespace_for_start(self, tag, _attrs, parent):
        if tag == "math":
            return "math"
        if tag == "svg" and parent and parent["in_math"]:
            return "math"
        if tag == "svg":
            return "svg"
        if not parent:
            return "html"

        parent_namespace = parent["namespace"]
        if parent_namespace == "math":
            if parent["tag"] == "mtext":
                return "html"
            if parent["tag"] == "annotation-xml":
                return "math"
            return "math"
        if parent_namespace == "svg":
            if parent["tag"] in ("foreignobject", "desc", "title"):
                return "html"
            return "svg"
        return "html"

    def _has_valid_table_carrier_context(self, tag):
        if tag == "caption":
            return bool(
                self._stack
                and self._stack[-1]["namespace"] == "html"
                and self._stack[-1]["tag"] == "table"
            )
        if tag not in ("td", "th"):
            return True
        if not self._stack or self._stack[-1]["tag"] != "tr":
            return False
        if len(self._stack) >= 2 and self._stack[-2]["tag"] == "table":
            return True
        return bool(
            len(self._stack) >= 3
            and self._stack[-2]["tag"] in ("thead", "tbody", "tfoot")
            and self._stack[-3]["tag"] == "table"
        )

    def _handle_start(self, tag, attrs, push):
        tag = tag.lower()
        if tag == "base":
            self.has_base_element = True
        if any(name == "target" for name, _value in attrs):
            self.has_target_navigation = True
        if any(
            name in ("href", "xlink:href")
            and not _is_clean_local_fragment(value)
            for name, value in attrs
        ):
            self.has_unsafe_href = True
        if tag == "meta" and any(
            name == "http-equiv"
            and isinstance(value, str)
            and value.strip().casefold() == "refresh"
            for name, value in attrs
        ):
            self.has_meta_refresh = True
        parent = self._stack[-1] if self._stack else None
        namespace = self._namespace_for_start(tag, attrs, parent)
        if (
            namespace == "svg"
            and tag in SVG_DECLARATIVE_ANIMATION_ELEMENTS
        ):
            self.has_svg_declarative_animation = True
        parent_blocked = self._nesting_invalid or (
            (parent["blocked"] or parent["svg_blocked"])
            if parent
            else False
        )
        parent_in_svg = parent["namespace"] == "svg" if parent else False
        parent_svg_blocked = parent["svg_blocked"] if parent else False
        parent_svg_text_context = (
            parent["svg_text_context"] if parent else False
        )
        parent_in_math = parent["in_math"] if parent else False
        nested_form_ignored = (
            tag == "form"
            and namespace == "html"
            and any(
                frame["tag"] == "form" and frame["namespace"] == "html"
                for frame in self._stack
            )
        )

        math_branch_blocked = False
        if (
            parent
            and parent["namespace"] == "math"
            and parent["tag"] in ("semantics", "maction")
        ):
            math_branch_blocked = parent["has_direct_math_branch"]
            parent["has_direct_math_branch"] = True

        details_child_blocked = False
        if parent and parent["details_closed"]:
            first_direct_summary = (
                tag == "summary" and not parent["has_direct_summary"]
            )
            if first_direct_summary:
                parent["has_direct_summary"] = True
            details_child_blocked = not first_direct_summary

        # Static validation covers DOM/native visibility state. Inline and
        # computed CSS visibility belongs to rendered Browser verification.
        hidden = any(
            name == "hidden"
            or (
                name == "aria-hidden"
                and isinstance(value, str)
                and value.strip().lower() == "true"
            )
            for name, value in attrs
        )
        has_open = any(name == "open" for name, _value in attrs)
        has_popover = any(name == "popover" for name, _value in attrs)
        details_effectively_open = has_open
        if tag == "details" and has_open:
            details_name = next(
                (value for name, value in attrs if name == "name"), None
            )
            if isinstance(details_name, str) and details_name:
                details_effectively_open = (
                    details_name not in self._open_details_names
                )
                self._open_details_names.add(details_name)
        in_math = parent_in_math or namespace == "math"
        blocked = (
            parent_blocked
            or details_child_blocked
            or math_branch_blocked
            or nested_form_ignored
            or hidden
            or has_popover
            or tag in NON_RENDERED_TEXT_ELEMENTS
            or (tag == "dialog" and not has_open)
            or (tag == "annotation-xml" and namespace == "math")
            or (tag == "mphantom" and namespace == "math")
        )
        details_closed = tag == "details" and not details_effectively_open
        carrier_blocked = blocked or details_closed
        in_svg = namespace == "svg"
        has_svg_conditional_processing = in_svg and any(
            name in SVG_CONDITIONAL_PROCESSING_ATTRIBUTES
            for name, _value in attrs
        )
        if not in_svg:
            svg_blocked = False
        elif tag == "svg" and not parent_in_svg:
            svg_blocked = has_svg_conditional_processing
        else:
            invalid_text_structure = (
                (tag == "tspan" and not parent_svg_text_context)
                or (tag == "text" and parent_svg_text_context)
                or (
                    parent_svg_text_context
                    and tag not in ("a", "tspan")
                )
            )
            svg_blocked = (
                parent_svg_blocked
                or has_svg_conditional_processing
                or tag not in SVG_VISIBLE_ANCESTORS
                or invalid_text_structure
            )
        svg_text_context = bool(
            in_svg
            and not svg_blocked
            and (
                tag == "text"
                or (
                    parent_svg_text_context
                    and tag in ("a", "tspan")
                )
            )
        )

        fixture_values = [value for name, value in attrs if name == "data-fixture"]
        if len(fixture_values) > 1:
            self.has_duplicate_fixture_attribute = True
        if not nested_form_ignored and any(
            frame["has_fixture_attribute"] for frame in self._stack
        ):
            self.has_nonleaf_fixture_carrier = True
        if fixture_values:
            fixture_value = fixture_values[0]
            if fixture_value is None:
                fixture_value = ""
            valid_carrier = (
                not carrier_blocked
                and not in_math
                and tag not in HTML_VOID_ELEMENTS
                and (
                    (
                        not in_svg
                        and tag in HTML_TEXT_CARRIERS
                        and self._has_valid_table_carrier_context(tag)
                    )
                    or (tag in SVG_TEXT_CARRIERS and not svg_blocked)
                )
            )
            if valid_carrier:
                self.references.add(fixture_value)
            else:
                self.has_unsupported_fixture_carrier = True

        if push and tag not in HTML_VOID_ELEMENTS and not nested_form_ignored:
            self._stack.append(
                {
                    "tag": tag,
                    "namespace": namespace,
                    "blocked": blocked,
                    "in_svg": in_svg,
                    "in_math": in_math,
                    "svg_blocked": svg_blocked,
                    "svg_text_context": svg_text_context,
                    "details_closed": details_closed,
                    "has_direct_summary": False,
                    "has_direct_math_branch": False,
                    "has_fixture_attribute": bool(fixture_values),
                }
            )

    def handle_starttag(self, tag, attrs):
        self._handle_start(tag, attrs, push=True)

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        parent = self._stack[-1] if self._stack else None
        namespace = self._namespace_for_start(tag, attrs, parent)
        # A slash only self-closes foreign-content elements. HTML parsers ignore
        # it on non-void elements (notably <template/>), so retain that context.
        push = namespace == "html"
        self._handle_start(tag, attrs, push=push)

    def handle_endtag(self, tag):
        tag = tag.lower()
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index]["tag"] == tag:
                if index != len(self._stack) - 1:
                    self._nesting_invalid = True
                del self._stack[index:]
                return
        self._nesting_invalid = True


def _is_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if isinstance(value, int):
        return -JS_MAX_SAFE_INTEGER <= value <= JS_MAX_SAFE_INTEGER
    return math.isfinite(value) and (
        not value.is_integer()
        or -JS_MAX_SAFE_INTEGER <= value <= JS_MAX_SAFE_INTEGER
    )


def _is_default_ignorable_or_filler(character):
    codepoint = ord(character)
    return codepoint in TEXT_FILLER_CODEPOINTS or any(
        start <= codepoint <= end for start, end in DEFAULT_IGNORABLE_RANGES
    )


def _has_visible_text(value):
    if not isinstance(value, str):
        return False
    return any(
        not character.isspace()
        and unicodedata.category(character)[0] not in ("C", "M")
        and not _is_default_ignorable_or_filler(character)
        for character in value
    )


def _is_non_empty(value):
    return bool(value) and (not isinstance(value, str) or _has_visible_text(value))


def _require_mapping_field(mapping, key, path, errors, non_empty=False):
    if key not in mapping:
        errors.append(f"{path}.{key}: missing required field")
        return None
    value = mapping[key]
    if non_empty and not _is_non_empty(value):
        errors.append(f"{path}.{key}: expected a non-empty value")
    return value


def _validate_id(value, path, errors):
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
        errors.append(f"{path}: expected a lowercase hyphenated id")
        return False
    return True


def _validate_required_object(value, path, errors):
    if not isinstance(value, dict) or not value:
        errors.append(f"{path}: expected a non-empty object")
        return None
    return value


def _validate_brief(brief, errors):
    if _validate_required_object(brief, "$.brief", errors) is None:
        return
    for key in ("product", "audience", "job", "primary_action"):
        value = _require_mapping_field(brief, key, "$.brief", errors)
        if key in brief and not _has_visible_text(value):
            errors.append(f"$.brief.{key}: expected a non-empty string")
    for key in ("constraints", "evidence", "assumptions"):
        value = _require_mapping_field(brief, key, "$.brief", errors)
        if key in brief and not (
            isinstance(value, list)
            and all(_has_visible_text(item) for item in value)
        ):
            errors.append(
                f"$.brief.{key}: expected a list of non-empty strings"
            )


def _validate_brand_lock(brand_lock, errors):
    if _validate_required_object(brand_lock, "$.brand_lock", errors) is None:
        return
    for key in ("colors", "typography"):
        value = _require_mapping_field(brand_lock, key, "$.brand_lock", errors)
        if key in brand_lock and not isinstance(value, dict):
            errors.append(f"$.brand_lock.{key}: expected a mapping")
        elif key in brand_lock and not all(
            _has_visible_text(item_key)
            and _has_visible_text(item_value)
            for item_key, item_value in value.items()
        ):
            errors.append(
                f"$.brand_lock.{key}: expected non-empty string keys and values"
            )
    for key in ("assets", "verified", "inferred", "unknown"):
        value = _require_mapping_field(brand_lock, key, "$.brand_lock", errors)
        if key in brand_lock and not (
            isinstance(value, list)
            and all(_has_visible_text(item) for item in value)
        ):
            errors.append(
                f"$.brand_lock.{key}: expected a list of non-empty strings"
            )
    classifications = [
        brand_lock.get(key) for key in ("verified", "inferred", "unknown")
    ]
    if all(isinstance(value, list) for value in classifications) and not any(
        classifications
    ):
        errors.append(
            "$.brand_lock: expected at least one entry across verified, inferred, or unknown"
        )


def _validate_content_fixture(content_fixture, errors):
    if _validate_required_object(content_fixture, "$.content_fixture", errors) is None:
        return None, set()

    content_fixture_id = content_fixture.get("id")
    _validate_id(content_fixture_id, "$.content_fixture.id", errors)
    content_keys = {
        key
        for key in content_fixture
        if isinstance(key, str) and key != "id"
    }
    if not content_keys:
        errors.append("$.content_fixture: expected at least one non-id content field")
    has_meaningful_value = False
    for key in content_fixture:
        if key == "id":
            continue
        if not isinstance(key, str):
            errors.append(
                "$.content_fixture: content field names must be strings"
            )
            continue
        if not CONTENT_KEY_PATTERN.fullmatch(key) or key in UNSAFE_CONTENT_KEYS:
            errors.append(f"$.content_fixture: unsafe content field name '{key}'")
        value = content_fixture[key]
        valid_string = (
            isinstance(value, str)
            and (value == "" or _has_visible_text(value))
        )
        valid_scalar = (
            value is None
            or isinstance(value, bool)
            or valid_string
            or _is_number(value)
        )
        if (
            isinstance(value, bool)
            or _is_number(value)
            or (isinstance(value, str) and _has_visible_text(value))
        ):
            has_meaningful_value = True
        if isinstance(value, str) and not valid_string:
            errors.append(
                f"$.content_fixture.{key}: expected empty or visible Unicode text"
            )
        elif not valid_scalar:
            errors.append(
                f"$.content_fixture.{key}: expected a JSON scalar "
                "(string, finite number, boolean, or null)"
            )
    if content_keys and not has_meaningful_value:
        errors.append(
            "$.content_fixture: expected at least one meaningful content value"
        )
    return content_fixture_id, content_keys


def _validate_viewports(viewports, errors):
    if not isinstance(viewports, list) or not viewports:
        errors.append("$.viewports: expected a non-empty list")
        return

    known_ids = set()
    for index, viewport in enumerate(viewports):
        path = f"$.viewports[{index}]"
        if not isinstance(viewport, dict):
            errors.append(f"{path}: expected an object")
            continue
        identifier = _require_mapping_field(viewport, "id", path, errors)
        if _validate_id(identifier, f"{path}.id", errors) and identifier in known_ids:
            errors.append(f"{path}.id: duplicate viewport id '{identifier}'")
        elif isinstance(identifier, str) and ID_PATTERN.fullmatch(identifier):
            known_ids.add(identifier)

        width = _require_mapping_field(viewport, "width", path, errors)
        if not isinstance(width, int) or isinstance(width, bool) or not 240 <= width <= 2560:
            errors.append(f"{path}.width: expected integer from 240 through 2560")


def _validate_states(states, errors):
    if not isinstance(states, list) or not states:
        errors.append("$.states: expected a non-empty list")
        return
    for index, state in enumerate(states):
        if not _has_visible_text(state):
            errors.append(f"$.states[{index}]: expected a non-empty string")


def _validate_parameters(parameters, errors):
    if not isinstance(parameters, list):
        errors.append("$.parameters: expected a list")
        return

    known_ids = set()
    for index, parameter in enumerate(parameters):
        path = f"$.parameters[{index}]"
        if not isinstance(parameter, dict):
            errors.append(f"{path}: expected an object")
            continue
        identifier = _require_mapping_field(parameter, "id", path, errors)
        if _validate_id(identifier, f"{path}.id", errors) and identifier in known_ids:
            errors.append(f"{path}.id: duplicate parameter id '{identifier}'")
        elif isinstance(identifier, str) and ID_PATTERN.fullmatch(identifier):
            known_ids.add(identifier)

        kind = _require_mapping_field(parameter, "type", path, errors)
        if kind == "select":
            options = _require_mapping_field(parameter, "options", path, errors)
            default = _require_mapping_field(parameter, "default", path, errors)
            valid_options = (
                isinstance(options, list)
                and len(options) >= 2
                and all(_has_visible_text(option) for option in options)
                and len(set(options)) == len(options)
            )
            if not valid_options:
                errors.append(f"{path}.options: expected at least 2 unique string options")
            if not valid_options or default not in options:
                errors.append(f"{path}.default: expected a value from options")
        elif kind == "range":
            minimum = _require_mapping_field(parameter, "min", path, errors)
            maximum = _require_mapping_field(parameter, "max", path, errors)
            step = _require_mapping_field(parameter, "step", path, errors)
            default = _require_mapping_field(parameter, "default", path, errors)
            valid_bounds = _is_number(minimum) and _is_number(maximum) and minimum < maximum
            if not valid_bounds:
                errors.append(f"{path}: expected numeric min less than max")
            if not _is_number(step) or step <= 0:
                errors.append(f"{path}.step: expected a positive number")
            if not _is_number(default) or not valid_bounds or default < minimum or default > maximum:
                errors.append(f"{path}.default: expected a number inside the range")
            elif _is_number(step) and step > 0:
                try:
                    step_offset = (default - minimum) / step
                    aligned = math.isfinite(step_offset) and math.isclose(
                        step_offset,
                        round(step_offset),
                        rel_tol=0.0,
                        abs_tol=1e-9,
                    )
                except (OverflowError, ValueError):
                    aligned = False
                if not aligned:
                    errors.append(
                        f"{path}.default: expected alignment to min + n * step"
                    )
        else:
            errors.append(f"{path}.type: expected select or range")


def _validate_tokens(tokens, path, errors):
    if not isinstance(tokens, dict):
        errors.append(f"{path}.tokens: expected an object")
        return
    for key in ("accent", "surface", "text", "radius", "density", "type_scale"):
        _require_mapping_field(tokens, key, f"{path}.tokens", errors)

    for key in ("accent", "surface", "text"):
        value = tokens.get(key)
        if not isinstance(value, str) or not HEX_COLOR_PATTERN.fullmatch(value):
            errors.append(f"{path}.tokens.{key}: expected a hex color")
    radius = tokens.get("radius")
    if not isinstance(radius, str) or not CSS_LENGTH_PATTERN.fullmatch(radius):
        errors.append(f"{path}.tokens.radius: expected a CSS length")
    density = tokens.get("density")
    if density not in ("compact", "balanced", "airy"):
        errors.append(f"{path}.tokens.density: expected compact, balanced, or airy")
    type_scale = tokens.get("type_scale")
    if not _is_number(type_scale) or not 1.0 <= type_scale <= 1.5:
        errors.append(f"{path}.tokens.type_scale: expected number from 1.0 through 1.5")


def _validate_directions(
    directions, content_fixture_id, content_keys, require_comparison, errors
):
    if not isinstance(directions, list) or not directions:
        errors.append("$.directions: expected a non-empty list")
        return set()
    if require_comparison and len(directions) < 3:
        errors.append("$.directions: comparison requires at least 3 directions")

    known_ids = set()
    required_fields = (
        "id", "name", "thesis", "tradeoff", "signature_move", "avoided_cliche",
        "axes", "content_fixture_id", "tokens", "markup",
    )
    for index, direction in enumerate(directions):
        path = f"$.directions[{index}]"
        if not isinstance(direction, dict):
            errors.append(f"{path}: expected an object")
            continue
        for field in required_fields:
            _require_mapping_field(direction, field, path, errors)

        identifier = direction.get("id")
        if _validate_id(identifier, f"{path}.id", errors) and identifier in known_ids:
            errors.append(f"{path}.id: duplicate direction id '{identifier}'")
        elif isinstance(identifier, str) and ID_PATTERN.fullmatch(identifier):
            known_ids.add(identifier)

        for field in ("name", "thesis", "tradeoff", "signature_move", "avoided_cliche"):
            if not _has_visible_text(direction.get(field)):
                errors.append(f"{path}.{field}: expected a non-empty string")

        markup = direction.get("markup")
        if not isinstance(markup, str) or not markup.strip():
            errors.append(f"{path}.markup: expected a non-empty string")
        if isinstance(markup, str) and markup.strip():
            parser = _FixtureReferenceParser()
            parser.feed(markup)
            parser.close()
            if parser.has_invalid_structure:
                errors.append(
                    f"{path}.markup: expected balanced, properly nested "
                    "non-void elements"
                )
            if parser.has_duplicate_fixture_attribute:
                errors.append(
                    f"{path}.markup: each element may declare data-fixture at most once"
                )
            if parser.has_nonleaf_fixture_carrier:
                errors.append(
                    f"{path}.markup: data-fixture carriers must not contain "
                    "descendant elements"
                )
            if parser.has_unsupported_fixture_carrier:
                errors.append(
                    f"{path}.markup: data-fixture requires a visible "
                    "text-rendering carrier"
                )
            if parser.has_meta_refresh:
                errors.append(
                    f"{path}.markup: meta refresh navigation is not allowed"
                )
            if parser.has_base_element:
                errors.append(f"{path}.markup: base elements are not allowed")
            if parser.has_target_navigation:
                errors.append(f"{path}.markup: target navigation is not allowed")
            if parser.has_unsafe_href:
                errors.append(
                    f"{path}.markup: href navigation must use a clean "
                    "local fragment"
                )
            if parser.has_svg_declarative_animation:
                errors.append(
                    f"{path}.markup: SVG declarative animation elements "
                    "are not allowed"
                )
            for key in sorted(content_keys - parser.references):
                errors.append(f"{path}.markup: missing shared content field '{key}'")
            for key in sorted(parser.references - content_keys):
                errors.append(f"{path}.markup: unknown shared content field '{key}'")

        axes = direction.get("axes")
        valid_axes = (
            isinstance(axes, list)
            and len(axes) >= 3
            and all(_has_visible_text(axis) for axis in axes)
            and len(set(axes)) == len(axes)
        )
        if not valid_axes:
            errors.append(f"{path}.axes: expected at least 3 unique non-empty strings")

        fixture_id = direction.get("content_fixture_id")
        if content_fixture_id is not None and fixture_id != content_fixture_id:
            errors.append(f"{path}.content_fixture_id: expected '{content_fixture_id}'")
        _validate_tokens(direction.get("tokens"), path, errors)
    return known_ids


def validate_manifest(data: object, require_comparison: bool = False) -> list[str]:
    """Return every deterministic manifest validation error in traversal order."""
    errors = []
    if not isinstance(data, dict):
        return ["$: expected an object"]

    schema_version = data.get("schema_version")
    if not isinstance(schema_version, int) or isinstance(schema_version, bool) or schema_version != 1:
        errors.append("$.schema_version: expected 1")
    for field in ("title", "revision"):
        if not _has_visible_text(data.get(field)):
            errors.append(f"$.{field}: expected a non-empty string")

    for field in (
        "brief", "brand_lock", "content_fixture", "viewports", "states",
        "parameters", "directions", "selected_direction", "revision_notes",
    ):
        if field not in data:
            errors.append(f"$.{field}: missing required field")

    _validate_brief(data.get("brief"), errors)
    _validate_brand_lock(data.get("brand_lock"), errors)

    content_fixture_id, content_keys = _validate_content_fixture(
        data.get("content_fixture"), errors
    )

    _validate_viewports(data.get("viewports"), errors)
    _validate_states(data.get("states"), errors)
    _validate_parameters(data.get("parameters"), errors)
    direction_ids = _validate_directions(
        data.get("directions"),
        content_fixture_id,
        content_keys,
        require_comparison,
        errors,
    )

    selected_direction = data.get("selected_direction")
    if selected_direction is not None and (
        not isinstance(selected_direction, str)
        or selected_direction not in direction_ids
    ):
        errors.append("$.selected_direction: expected null or a known direction id")

    revision_notes = data.get("revision_notes")
    if not isinstance(revision_notes, list):
        errors.append("$.revision_notes: expected a list")
    else:
        for index, note in enumerate(revision_notes):
            if not _has_visible_text(note):
                errors.append(f"$.revision_notes[{index}]: expected a non-empty string")
    return errors


def load_manifest(path: Path) -> dict:
    """Load JSON from *path*, converting parse errors into a caller-friendly ValueError."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON: {error.msg}") from error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a design manifest.")
    parser.add_argument("path", type=Path, help="Path to design-manifest.json")
    parser.add_argument("--require-comparison", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        manifest = load_manifest(arguments.path)
    except (OSError, ValueError) as error:
        print(f"Unable to load design manifest: {error}", file=sys.stderr)
        return 2

    errors = validate_manifest(manifest, arguments.require_comparison)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print(f"Valid design manifest: {arguments.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
