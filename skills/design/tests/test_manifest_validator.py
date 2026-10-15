from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
MODULE_PATH = ROOT / "scripts" / "validate_design_manifest.py"
SPEC = importlib.util.spec_from_file_location("validate_design_manifest", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

load_manifest = MODULE.load_manifest
main = MODULE.main
validate_manifest = MODULE.validate_manifest


class ManifestValidatorTests(unittest.TestCase):
    def setUp(self):
        self.valid = json.loads((FIXTURES / "valid-manifest.json").read_text(encoding="utf-8"))

    def errors_for_markup(self, markup, content_fixture=None):
        data = deepcopy(self.valid)
        if content_fixture is not None:
            data["content_fixture"] = content_fixture
        for direction in data["directions"]:
            direction["markup"] = markup
        return validate_manifest(data)

    def test_valid_manifest_has_no_errors(self):
        self.assertEqual(validate_manifest(self.valid), [])

    def test_schema_version_rejects_boolean(self):
        data = deepcopy(self.valid)
        data["schema_version"] = True
        self.assertIn("$.schema_version: expected 1", validate_manifest(data))

    def test_schema_version_rejects_float(self):
        data = deepcopy(self.valid)
        data["schema_version"] = 1.0
        self.assertIn("$.schema_version: expected 1", validate_manifest(data))

    def test_product_truth_rejects_invalid_required_strings_and_list_items(self):
        cases = (
            ("product", None, "$.brief.product: expected a non-empty string"),
            ("audience", "   ", "$.brief.audience: expected a non-empty string"),
            (
                "constraints",
                [42],
                "$.brief.constraints: expected a list of non-empty strings",
            ),
            (
                "evidence",
                ["Observed workflow", ""],
                "$.brief.evidence: expected a list of non-empty strings",
            ),
            (
                "assumptions",
                "Known assumptions",
                "$.brief.assumptions: expected a list of non-empty strings",
            ),
        )
        for field, value, expected_error in cases:
            with self.subTest(field=field, value=value):
                data = deepcopy(self.valid)
                data["brief"][field] = value
                self.assertIn(expected_error, validate_manifest(data))

    def test_product_truth_lists_may_be_empty_without_inventing_data(self):
        data = deepcopy(self.valid)
        data["brief"].update(
            {"constraints": [], "evidence": [], "assumptions": []}
        )
        self.assertEqual(validate_manifest(data), [])

    def test_brand_lock_rejects_invalid_mapping_and_list_types_or_items(self):
        cases = (
            ("colors", [], "$.brand_lock.colors: expected a mapping"),
            (
                "typography",
                "System sans-serif",
                "$.brand_lock.typography: expected a mapping",
            ),
            (
                "assets",
                "Existing status icon set",
                "$.brand_lock.assets: expected a list of non-empty strings",
            ),
            (
                "verified",
                [""],
                "$.brand_lock.verified: expected a list of non-empty strings",
            ),
            (
                "inferred",
                None,
                "$.brand_lock.inferred: expected a list of non-empty strings",
            ),
            (
                "unknown",
                [42],
                "$.brand_lock.unknown: expected a list of non-empty strings",
            ),
        )
        for field, value, expected_error in cases:
            with self.subTest(field=field, value=value):
                data = deepcopy(self.valid)
                data["brand_lock"][field] = value
                self.assertIn(expected_error, validate_manifest(data))

    def test_brand_lock_object_entries_require_non_empty_string_keys_and_values(self):
        cases = (
            (
                "colors",
                {"accent": ""},
                "$.brand_lock.colors: expected non-empty string keys and values",
            ),
            (
                "typography",
                {"body": 42},
                "$.brand_lock.typography: expected non-empty string keys and values",
            ),
        )
        for field, value, expected_error in cases:
            with self.subTest(field=field):
                data = deepcopy(self.valid)
                data["brand_lock"][field] = value
                self.assertIn(expected_error, validate_manifest(data))

    def test_brand_lock_may_be_unknown_only_without_inventing_evidence(self):
        data = deepcopy(self.valid)
        data["brand_lock"] = {
            "colors": {},
            "typography": {},
            "assets": [],
            "verified": [],
            "inferred": [],
            "unknown": ["No brand evidence supplied"],
        }
        with self.subTest(case="unknown-only"):
            self.assertEqual(validate_manifest(data), [])

        data["brand_lock"]["unknown"] = []
        with self.subTest(case="no-classification"):
            self.assertIn(
                "$.brand_lock: expected at least one entry across verified, inferred, or unknown",
                validate_manifest(data),
            )

    def test_comparison_requires_three_directions(self):
        data = deepcopy(self.valid)
        data["directions"] = data["directions"][:2]
        self.assertIn("$.directions: comparison requires at least 3 directions", validate_manifest(data, True))

    def test_duplicate_direction_ids_are_rejected(self):
        data = deepcopy(self.valid)
        data["directions"][1]["id"] = data["directions"][0]["id"]
        self.assertIn("$.directions[1].id: duplicate direction id 'signal-ledger'", validate_manifest(data))

    def test_negative_fixtures_each_report_only_their_targeted_error(self):
        expected = {
            "duplicate-direction-manifest.json": [
                "$.directions[1].id: duplicate direction id 'signal-ledger'"
            ],
            "unsafe-viewport-manifest.json": [
                "$.viewports[0].width: expected integer from 240 through 2560"
            ],
        }
        for fixture_name, expected_errors in expected.items():
            with self.subTest(fixture=fixture_name):
                data = json.loads((FIXTURES / fixture_name).read_text(encoding="utf-8"))
                self.assertEqual(validate_manifest(data), expected_errors)

    def test_unsafe_viewport_is_rejected(self):
        data = deepcopy(self.valid)
        data["viewports"][0]["width"] = 120
        self.assertIn("$.viewports[0].width: expected integer from 240 through 2560", validate_manifest(data))

    def test_invalid_token_formats_are_rejected(self):
        data = deepcopy(self.valid)
        data["directions"][0]["tokens"]["accent"] = "lime"
        data["directions"][0]["tokens"]["radius"] = "rounded"
        errors = validate_manifest(data)
        self.assertIn("$.directions[0].tokens.accent: expected a hex color", errors)
        self.assertIn("$.directions[0].tokens.radius: expected a CSS length", errors)

    def test_all_directions_use_the_shared_fixture(self):
        data = deepcopy(self.valid)
        data["directions"][2]["content_fixture_id"] = "alternate"
        self.assertIn("$.directions[2].content_fixture_id: expected 'shared'", validate_manifest(data))

    def test_shared_content_fixture_requires_meaningful_content(self):
        data = deepcopy(self.valid)
        data["content_fixture"] = {"id": "shared"}
        self.assertIn(
            "$.content_fixture: expected at least one non-id content field",
            validate_manifest(data),
        )

    def test_shared_content_fixture_accepts_optional_json_scalars(self):
        data = deepcopy(self.valid)
        optional_content = {
            "optional_owner": "",
            "optional_note": None,
            "count": 3,
            "active": False,
        }
        data["content_fixture"].update(optional_content)
        placeholders = "".join(
            f'<span data-fixture="{key}"></span>' for key in optional_content
        )
        for direction in data["directions"]:
            direction["markup"] += placeholders
        self.assertEqual(validate_manifest(data), [])

    def test_content_strings_must_be_empty_or_contain_visible_unicode(self):
        expected_error = (
            "$.content_fixture.optional_owner: expected empty or visible Unicode text"
        )
        for value in ("   \t\n", "\u200b", "\x00"):
            with self.subTest(value=repr(value)):
                data = deepcopy(self.valid)
                data["content_fixture"]["optional_owner"] = value
                for direction in data["directions"]:
                    direction["markup"] += (
                        '<span data-fixture="optional_owner"></span>'
                    )
                self.assertIn(expected_error, validate_manifest(data))

        data = deepcopy(self.valid)
        data["content_fixture"].update(
            {"optional_owner": "", "optional_note": None, "count": 3}
        )
        placeholders = (
            '<span data-fixture="optional_owner"></span>'
            '<span data-fixture="optional_note"></span>'
            '<span data-fixture="count"></span>'
        )
        for direction in data["directions"]:
            direction["markup"] += placeholders
        with self.subTest(value="empty-alongside-meaningful"):
            self.assertEqual(validate_manifest(data), [])

    def test_human_text_fields_require_visible_unicode(self):
        for field, value in (("product", "\u200b"), ("audience", "\x00")):
            with self.subTest(field=field):
                data = deepcopy(self.valid)
                data["brief"][field] = value
                self.assertIn(
                    f"$.brief.{field}: expected a non-empty string",
                    validate_manifest(data),
                )

        data = deepcopy(self.valid)
        data["brief"]["evidence"] = ["\u200b"]
        self.assertIn(
            "$.brief.evidence: expected a list of non-empty strings",
            validate_manifest(data),
        )

    def test_visible_unicode_requires_a_base_character(self):
        expected_error = "$.brief.product: expected a non-empty string"
        invisible_only = (
            "\ufe0f",  # variation selector-16
            "\u034f",  # combining grapheme joiner
            "\u2800",  # braille pattern blank
            "\u3164",  # Hangul filler
            "\u0301",  # combining acute accent
            "\u115f",  # Hangul choseong filler
            "\u1160",  # Hangul jungseong filler
            "\u17b4",  # Khmer vowel inherent Aq
            "\u180b",  # Mongolian free variation selector one
            "\uffa0",  # halfwidth Hangul filler
            "\U000e0100",  # variation selector-17
        )
        for value in invisible_only:
            with self.subTest(value=f"U+{ord(value):04X}"):
                data = deepcopy(self.valid)
                data["brief"]["product"] = value
                self.assertIn(expected_error, validate_manifest(data))

        for value in ("A\u0301", "✅\ufe0f"):
            with self.subTest(value=repr(value)):
                data = deepcopy(self.valid)
                data["brief"]["product"] = value
                self.assertNotIn(expected_error, validate_manifest(data))

    def test_shared_content_fixture_requires_safe_names_and_meaningful_value(self):
        for key in ("", "__proto__", "prototype", "constructor"):
            with self.subTest(case="unsafe-name", key=key):
                data = deepcopy(self.valid)
                data["content_fixture"][key] = "Unsafe content"
                for direction in data["directions"]:
                    direction["markup"] += f'<span data-fixture="{key}"></span>'
                self.assertIn(
                    f"$.content_fixture: unsafe content field name '{key}'",
                    validate_manifest(data),
                )

        data = deepcopy(self.valid)
        data["content_fixture"] = {
            "id": "shared",
            "optional_owner": "  ",
            "optional_note": None,
        }
        for direction in data["directions"]:
            direction["markup"] = (
                '<span data-fixture="optional_owner"></span>'
                '<span data-fixture="optional_note"></span>'
            )
        with self.subTest(case="no-meaningful-value"):
            self.assertIn(
                "$.content_fixture: expected at least one meaningful content value",
                validate_manifest(data),
            )

        for value in ("Ready", 0, False):
            with self.subTest(case="isolated-meaningful-value", value=value):
                data = deepcopy(self.valid)
                data["content_fixture"] = {"id": "shared", "signal": value}
                for direction in data["directions"]:
                    direction["markup"] = '<span data-fixture="signal"></span>'
                self.assertEqual(validate_manifest(data), [])

    def test_content_fixture_non_string_keys_return_a_deterministic_api_error(self):
        expected_error = "$.content_fixture: content field names must be strings"
        for key in (42, None, ("tuple",)):
            with self.subTest(key=key):
                data = deepcopy(self.valid)
                data["content_fixture"][key] = "Unsafe content"
                self.assertIn(expected_error, validate_manifest(data))

    def test_shared_content_fixture_rejects_nested_and_non_finite_values(self):
        expected_error = (
            "$.content_fixture.heading: expected a JSON scalar "
            "(string, finite number, boolean, or null)"
        )
        for value in ({"nested": "value"}, ["nested"], float("inf"), float("nan")):
            with self.subTest(value=value):
                data = deepcopy(self.valid)
                data["content_fixture"]["heading"] = value
                self.assertIn(expected_error, validate_manifest(data))

    def test_each_direction_markup_represents_exactly_the_shared_content_fields(self):
        data = deepcopy(self.valid)
        body_placeholder = '<p data-fixture="body"></p>'
        data["directions"][1]["markup"] = data["directions"][1]["markup"].replace(
            body_placeholder, f"<!-- {body_placeholder} -->"
        )
        self.assertIn(
            "$.directions[1].markup: missing shared content field 'body'",
            validate_manifest(data),
        )

        data = deepcopy(self.valid)
        data["directions"][2]["markup"] += '<p data-fixture="alternate"></p>'
        self.assertIn(
            "$.directions[2].markup: unknown shared content field 'alternate'",
            validate_manifest(data),
        )

        data = deepcopy(self.valid)
        data["directions"][0]["markup"] += "<span data-fixture></span>"
        self.assertIn(
            "$.directions[0].markup: unknown shared content field ''",
            validate_manifest(data),
        )

    def test_duplicate_fixture_attributes_are_rejected_and_do_not_satisfy_keys(self):
        data = deepcopy(self.valid)
        data["directions"][0]["markup"] = (
            '<main data-fixture="eyebrow" data-fixture="heading" '
            'data-fixture="body" data-fixture="primary_action"></main>'
        )
        errors = validate_manifest(data)
        self.assertIn(
            "$.directions[0].markup: each element may declare data-fixture at most once",
            errors,
        )
        self.assertIn(
            "$.directions[0].markup: missing shared content field 'heading'",
            errors,
        )

    def test_fixture_carriers_must_not_contain_descendant_elements(self):
        content_fixture = {
            "id": "shared",
            "heading": "Heading",
            "body": "Body",
        }
        invalid_carriers = (
            (
                '<div data-fixture="heading">'
                '<span data-fixture="body"></span></div>',
                content_fixture,
            ),
            (
                '<button data-fixture="signal">'
                '<span aria-hidden="true">→</span></button>',
                {"id": "shared", "signal": "Continue"},
            ),
            (
                '<p data-fixture="signal"><div></div></p>',
                {"id": "shared", "signal": "Visible"},
            ),
        )
        for markup, fixture in invalid_carriers:
            with self.subTest(markup=markup):
                self.assertIn(
                    "$.directions[0].markup: data-fixture carriers must not "
                    "contain descendant elements",
                    self.errors_for_markup(markup, fixture),
                )

        siblings = (
            '<div data-fixture="heading"></div>'
            '<span data-fixture="body"></span>'
        )
        self.assertEqual(self.errors_for_markup(siblings, content_fixture), [])
        self.assertEqual(
            self.errors_for_markup(
                '<button data-fixture="signal"> \n<!-- placeholder --></button>',
                {"id": "shared", "signal": "Continue"},
            ),
            [],
        )

    def test_fixture_references_require_visible_text_rendering_carriers(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )

        def errors_for(markup, content_fixture=None):
            data = deepcopy(self.valid)
            if content_fixture is not None:
                data["content_fixture"] = content_fixture
            for direction in data["directions"]:
                direction["markup"] = markup
            return validate_manifest(data)

        all_template = (
            "<template>"
            '<p data-fixture="eyebrow"></p>'
            '<span data-fixture="heading"></span>'
            '<button data-fixture="body"></button>'
            '<p data-fixture="primary_action"></p>'
            "</template>"
        )
        with self.subTest(case="template-ancestor"):
            errors = errors_for(all_template)
            self.assertIn(carrier_error, errors)
            self.assertIn(
                "$.directions[0].markup: missing shared content field 'heading'",
                errors,
            )

        void_markup = (
            '<input data-fixture="eyebrow">'
            '<img data-fixture="heading">'
            '<br data-fixture="body">'
            '<hr data-fixture="primary_action">'
        )
        with self.subTest(case="void-elements"):
            errors = errors_for(void_markup)
            self.assertIn(carrier_error, errors)
            self.assertIn(
                "$.directions[0].markup: missing shared content field 'eyebrow'",
                errors,
            )

        hidden_markup = (
            '<div hidden><p data-fixture="eyebrow"></p>'
            '<span data-fixture="heading"></span></div>'
            '<p hidden data-fixture="body"></p>'
            '<div aria-hidden="TRUE">'
            '<button data-fixture="primary_action"></button></div>'
        )
        with self.subTest(case="hidden-self-or-ancestor"):
            errors = errors_for(hidden_markup)
            self.assertIn(carrier_error, errors)
            self.assertIn(
                "$.directions[0].markup: missing shared content field 'body'",
                errors,
            )

        startend_bypass = (
            "<template/>"
            '<p data-fixture="eyebrow"></p>'
            '<span data-fixture="heading"></span>'
            '<button data-fixture="body"></button>'
            '<p data-fixture="primary_action"></p>'
        )
        with self.subTest(case="html-startend-does-not-close-template"):
            errors = errors_for(startend_bypass)
            self.assertIn(carrier_error, errors)
            self.assertIn(
                "$.directions[0].markup: missing shared content field 'heading'",
                errors,
            )

        unsupported_tags = (
            "script", "style", "head", "title", "noscript", "select",
            "datalist", "optgroup", "canvas", "audio", "video", "iframe",
            "object", "embed",
        )
        for tag in unsupported_tags:
            with self.subTest(case="unsupported-html-carrier", tag=tag):
                markup = f'<{tag} data-fixture="signal"></{tag}>'
                self.assertIn(
                    carrier_error,
                    errors_for(markup, {"id": "shared", "signal": "Visible"}),
                )

        svg_tags = (
            "svg", "g", "path", "rect", "circle", "ellipse", "line",
            "polyline", "polygon", "image", "use", "defs", "symbol", "mask",
            "clippath", "pattern", "marker", "filter", "foreignobject",
        )
        for tag in svg_tags:
            with self.subTest(case="unsupported-svg-carrier", tag=tag):
                markup = (
                    f'<svg><{tag} data-fixture="signal"></{tag}></svg>'
                    if tag != "svg"
                    else '<svg data-fixture="signal"></svg>'
                )
                self.assertIn(
                    carrier_error,
                    errors_for(markup, {"id": "shared", "signal": "Visible"}),
                )

        visible_markup = (
            '<p data-fixture="eyebrow"></p>'
            '<span data-fixture="heading"></span>'
            '<button data-fixture="body"></button>'
            '<svg><text data-fixture="primary_action"></text></svg>'
        )
        with self.subTest(case="visible-html-and-svg-text"):
            self.assertEqual(errors_for(visible_markup), [])

        with self.subTest(case="visible-svg-tspan"):
            self.assertEqual(
                errors_for(
                    '<svg><text><tspan data-fixture="signal"></tspan></text></svg>',
                    {"id": "shared", "signal": "Visible"},
                ),
                [],
            )

        with self.subTest(case="html-startend-span-remains-unclosed"):
            self.assertIn(
                "$.directions[0].markup: expected balanced, properly nested "
                "non-void elements",
                errors_for(
                    '<span data-fixture="signal"/>',
                    {"id": "shared", "signal": "Visible"},
                ),
            )

    def test_fixture_carriers_use_positive_html_and_svg_allowlists(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        unsupported_markup = {
            "meter-self": '<meter data-fixture="signal"></meter>',
            "meter-child": '<meter><span data-fixture="signal"></span></meter>',
            "progress-self": '<progress data-fixture="signal"></progress>',
            "progress-child": (
                '<progress><span data-fixture="signal"></span></progress>'
            ),
            "colgroup": '<table><colgroup data-fixture="signal"></colgroup></table>',
            "picture": '<picture data-fixture="signal"></picture>',
            "mathml-annotation": (
                '<math><annotation data-fixture="signal"></annotation></math>'
            ),
            "ruby-parentheses-fallback": (
                '<ruby>Base<rp data-fixture="signal"></rp></ruby>'
            ),
            "nested-html-root": '<html data-fixture="signal"></html>',
            "nested-body-root": '<body data-fixture="signal"></body>',
            "custom-element": '<fixture-copy data-fixture="signal"></fixture-copy>',
        }
        for case, markup in unsupported_markup.items():
            with self.subTest(case=case):
                self.assertIn(
                    carrier_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

        html_carriers = (
            "p", "span", "h1", "h2", "h3", "h4", "h5", "h6", "button",
            "a", "label", "li", "dt", "dd", "legend",
            "output", "pre", "code", "blockquote", "section", "article", "div",
            "main", "header", "footer", "nav", "form", "figure", "figcaption",
        )
        for tag in html_carriers:
            with self.subTest(case="supported-html", tag=tag):
                self.assertEqual(
                    self.errors_for_markup(
                        f'<{tag} data-fixture="signal"></{tag}>',
                        {"id": "shared", "signal": "Visible"},
                    ),
                    [],
                )

        supported_svg = {
            "text": '<svg><text data-fixture="signal"></text></svg>',
            "text-tspan": (
                '<svg><text><tspan data-fixture="signal"></tspan></text></svg>'
            ),
        }
        for case, markup in supported_svg.items():
            with self.subTest(case="supported-svg", structure=case):
                self.assertEqual(
                    self.errors_for_markup(
                        markup,
                        {"id": "shared", "signal": "Visible"},
                    ),
                    [],
                )

    def test_svg_text_carriers_require_valid_text_context(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        invalid_structures = (
            '<svg><tspan data-fixture="signal"></tspan></svg>',
            '<svg><g><tspan data-fixture="signal"></tspan></g></svg>',
            '<svg><text><text data-fixture="signal"></text></text></svg>',
            '<svg><text><g><tspan data-fixture="signal"></tspan></g></text></svg>',
        )
        for markup in invalid_structures:
            with self.subTest(case="invalid-svg-text-context", markup=markup):
                errors = self.errors_for_markup(
                    markup, {"id": "shared", "signal": "Visible"}
                )
                self.assertIn(carrier_error, errors)
                self.assertIn(missing_error, errors)

        valid_structures = (
            '<svg><text data-fixture="signal"></text></svg>',
            '<svg><g><text data-fixture="signal"></text></g></svg>',
            '<svg><text><tspan data-fixture="signal"></tspan></text></svg>',
            '<svg><text><tspan><tspan data-fixture="signal"></tspan>'
            "</tspan></text></svg>",
        )
        for markup in valid_structures:
            with self.subTest(case="valid-svg-text-context", markup=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_svg_desc_and_title_block_html_descendant_fixture_carriers(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        hidden_metadata = (
            ('<svg><desc><span data-fixture="signal"></span></desc></svg>', True),
            (
                '<svg><g><desc><section><span data-fixture="signal"></span>'
                "</section></desc></g></svg>",
                True,
            ),
            ('<svg><title><span data-fixture="signal"></span></title></svg>', False),
            (
                '<svg><g><title><div><span data-fixture="signal"></span>'
                "</div></title></g></svg>",
                False,
            ),
            (
                '<svg><defs><foreignObject><span data-fixture="signal"></span>'
                "</foreignObject></defs></svg>",
                True,
            ),
            (
                '<svg><symbol><foreignObject><span data-fixture="signal"></span>'
                "</foreignObject></symbol></svg>",
                True,
            ),
            (
                '<svg><text><foreignObject><span data-fixture="signal"></span>'
                "</foreignObject></text></svg>",
                True,
            ),
            (
                '<svg><clipPath><foreignObject><span data-fixture="signal"></span>'
                "</foreignObject></clipPath></svg>",
                True,
            ),
        )
        for markup, exposes_carrier in hidden_metadata:
            with self.subTest(case="non-rendering-svg-metadata", markup=markup):
                errors = self.errors_for_markup(
                    markup, {"id": "shared", "signal": "Visible"}
                )
                if exposes_carrier:
                    self.assertIn(carrier_error, errors)
                self.assertIn(missing_error, errors)

        visible_foreign_content = (
            '<svg><foreignObject><span data-fixture="signal"></span>'
            "</foreignObject></svg>",
            '<svg><foreignObject><section><span data-fixture="signal"></span>'
            "</section></foreignObject></svg>",
        )
        for markup in visible_foreign_content:
            with self.subTest(case="visible-foreign-object", markup=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_svg_conditional_processing_attributes_fail_closed(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        conditional_attributes = (
            ('systemLanguage', 'zz-ZZ'),
            ('requiredExtensions', 'urn:example:unsupported'),
            ('requiredFeatures', 'urn:example:unsupported'),
        )
        for attribute, value in conditional_attributes:
            hidden_markup = (
                f'<svg><text {attribute}="{value}" '
                'data-fixture="signal"></text></svg>',
                f'<svg {attribute}="{value}"><g><text '
                'data-fixture="signal"></text></g></svg>',
                f'<svg><g {attribute}="{value}"><text '
                'data-fixture="signal"></text></g></svg>',
                f'<svg><foreignObject {attribute}="{value}"><span '
                'data-fixture="signal"></span></foreignObject></svg>',
            )
            for markup in hidden_markup:
                with self.subTest(attribute=attribute, markup=markup):
                    errors = self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    )
                    self.assertIn(carrier_error, errors)
                    self.assertIn(missing_error, errors)

        visible_controls = (
            '<svg><text data-fixture="signal"></text></svg>',
            '<svg><g><text data-fixture="signal"></text></g></svg>',
            '<svg><foreignObject><span data-fixture="signal"></span>'
            '</foreignObject></svg>',
        )
        for markup in visible_controls:
            with self.subTest(control=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_meta_refresh_navigation_is_rejected(self):
        expected_error = (
            "$.directions[0].markup: meta refresh navigation is not allowed"
        )
        refresh_markup = (
            '<meta http-equiv="refresh" '
            'content="0;url=https://example.org/">'
            '<p data-fixture="signal"></p>',
            '<META HTTP-EQUIV="REFRESH" CONTENT="0; URL=/elsewhere">'
            '<p data-fixture="signal"></p>',
            '<meta content="5 ; URL = //example.org/path" '
            'http-equiv="  ReFrEsH  ">'
            '<p data-fixture="signal"></p>',
            '<meta http-equiv="refresh"><p data-fixture="signal"></p>',
            '<meta content="" http-equiv="refresh">'
            '<p data-fixture="signal"></p>',
            '<meta content http-equiv="refresh">'
            '<p data-fixture="signal"></p>',
        )
        for markup in refresh_markup:
            with self.subTest(markup=markup):
                self.assertIn(
                    expected_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

        non_refresh_metadata = (
            '<meta name="refresh" content="0;url=https://example.org/">'
            '<p data-fixture="signal"></p>',
            '<meta http-equiv="x-refresh" content="0;url=/elsewhere">'
            '<p data-fixture="signal"></p>',
            '<meta name="description" content="refresh">'
            '<p data-fixture="signal"></p>',
        )
        for markup in non_refresh_metadata:
            with self.subTest(control=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_markup_target_attributes_are_rejected(self):
        expected_error = (
            "$.directions[0].markup: target navigation is not allowed"
        )
        targeted_markup = (
            '<a target="_top" href="#local" '
            'data-fixture="signal"></a>',
            '<A HREF="#local" TARGET="_blank" '
            'data-fixture="signal"></A>',
            '<form target="frame"><span data-fixture="signal"></span></form>',
            '<button target data-fixture="signal"></button>',
            '<svg><a target="_top" href="#local"><text '
            'data-fixture="signal"></text></a></svg>',
        )
        for markup in targeted_markup:
            with self.subTest(markup=markup):
                self.assertIn(
                    expected_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

    def test_markup_base_elements_are_rejected(self):
        expected_error = "$.directions[0].markup: base elements are not allowed"
        base_markup = (
            '<base><p data-fixture="signal"></p>',
            '<BASE href="#local"><p data-fixture="signal"></p>',
            '<base target="_top"><a href="#local" '
            'data-fixture="signal"></a>',
        )
        for markup in base_markup:
            with self.subTest(markup=markup):
                self.assertIn(
                    expected_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

    def test_markup_href_attributes_require_clean_local_fragments(self):
        expected_error = (
            "$.directions[0].markup: href navigation must use a clean "
            "local fragment"
        )
        unsafe_markup = (
            '<a href="/trap-top" data-fixture="signal"></a>',
            '<a href="https://example.org/" data-fixture="signal"></a>',
            '<a href="//example.org/path" data-fixture="signal"></a>',
            '<a href="javascript:void(0)" data-fixture="signal"></a>',
            '<a href="" data-fixture="signal"></a>',
            '<a href=" #local" data-fixture="signal"></a>',
            '<a href="#local " data-fixture="signal"></a>',
            '<a href="&#10;#local" data-fixture="signal"></a>',
            '<map><area href="/trap"><span data-fixture="signal"></span>'
            '</map>',
            '<svg><a href="/trap"><text data-fixture="signal"></text>'
            '</a></svg>',
            '<svg><a xlink:href="https://example.org/"><text '
            'data-fixture="signal"></text></a></svg>',
        )
        for markup in unsafe_markup:
            with self.subTest(markup=markup):
                self.assertIn(
                    expected_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

        local_fragments = (
            '<a href="#local" data-fixture="signal"></a>',
            '<a href="#" data-fixture="signal"></a>',
            '<a href="#sección" data-fixture="signal"></a>',
            '<map><area href="#map-target"><span '
            'data-fixture="signal"></span></map>',
            '<svg><a href="#label"><text data-fixture="signal"></text>'
            '</a></svg>',
            '<svg><use xlink:href="#symbol"></use><text '
            'data-fixture="signal"></text></svg>',
        )
        for markup in local_fragments:
            with self.subTest(control=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_svg_set_cannot_mutate_a_local_href_into_navigation(self):
        markup = (
            '<svg><a id="jump" href="#safe"><text '
            'data-fixture="signal"></text><set attributeName="href" '
            'to="/trap-smil" begin="0s" fill="freeze"/></a></svg>'
        )
        self.assertIn(
            "$.directions[0].markup: SVG declarative animation elements "
            "are not allowed",
            self.errors_for_markup(
                markup, {"id": "shared", "signal": "Visible"}
            ),
        )

    def test_svg_declarative_animation_elements_fail_closed(self):
        expected_error = (
            "$.directions[0].markup: SVG declarative animation elements "
            "are not allowed"
        )
        declarative_animation_markup = (
            '<svg><a href="#safe"><text data-fixture="signal"></text>'
            '<SET ATTRIBUTENAME="xlink:href" TO="/trap"/></a></svg>',
            '<svg><a id="jump" href="#safe"><text '
            'data-fixture="signal"></text><animate attributeName="href" '
            'values="#safe;/trap"/></a></svg>',
            '<svg><text data-fixture="signal"><animateTransform '
            'attributeName="transform" type="translate" to="20 20"/>'
            '</text></svg>',
            '<svg><text data-fixture="signal"></text><animateMotion '
            'xlink:href="#moving" path="M0,0 L20,20"/></svg>',
            '<svg><mpath xlink:href="#motion-path"/><text '
            'data-fixture="signal"></text></svg>',
            '<svg><text data-fixture="signal"><animateColor '
            'attributeName="fill" to="red"/></text></svg>',
            '<svg><a id="jump" href="#safe"><text '
            'data-fixture="signal"></text></a><discard href="#jump" '
            'begin="0s"/></svg>',
        )
        for markup in declarative_animation_markup:
            with self.subTest(markup=markup):
                self.assertIn(
                    expected_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

        static_svg_markup = (
            '<svg><g transform="translate(20 20)"><text '
            'data-fixture="signal"></text></g></svg>',
            '<svg><style>@keyframes pulse { from { opacity: .5; } '
            'to { opacity: 1; } } text { animation: pulse 1s; }</style>'
            '<text data-fixture="signal"></text></svg>',
            '<svg><a href="#safe"><text data-fixture="signal"></text>'
            '</a></svg>',
        )
        for markup in static_svg_markup:
            with self.subTest(control=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_table_text_carriers_require_rendered_table_context(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        for tag in ("caption", "th", "td"):
            with self.subTest(case="standalone", tag=tag):
                errors = self.errors_for_markup(
                    f'<{tag} data-fixture="signal"></{tag}>',
                    {"id": "shared", "signal": "Visible"},
                )
                self.assertIn(carrier_error, errors)
                self.assertIn(missing_error, errors)

        valid_table_carriers = (
            '<table><caption data-fixture="signal"></caption></table>',
            '<table><thead><tr><th data-fixture="signal"></th>'
            "</tr></thead></table>",
            '<table><tbody><tr><td data-fixture="signal"></td>'
            "</tr></tbody></table>",
        )
        for markup in valid_table_carriers:
            with self.subTest(case="valid-table", markup=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_crossed_end_tags_cannot_escape_blocked_ancestors(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        for case, opening, closing in (
            ("hidden", "<div hidden>", "div"),
            ("closed-dialog", "<dialog>", "dialog"),
            ("meter", "<meter>", "meter"),
        ):
            with self.subTest(case=case):
                markup = (
                    f"{opening}<table></{closing}>"
                    '<span data-fixture="signal"></span></table>'
                )
                errors = self.errors_for_markup(
                    markup, {"id": "shared", "signal": "Visible"}
                )
                self.assertIn(carrier_error, errors)
                self.assertIn(missing_error, errors)

        valid_nesting = (
            "<div><table><tbody><tr><td>"
            '<span data-fixture="signal"></span>'
            "</td></tr></tbody></table></div>"
        )
        self.assertEqual(
            self.errors_for_markup(
                valid_nesting, {"id": "shared", "signal": "Visible"}
            ),
            [],
        )

    def test_nested_form_start_tag_cannot_act_as_a_fixture_carrier(self):
        errors = self.errors_for_markup(
            '<form><form data-fixture="signal"></form></form>',
            {"id": "shared", "signal": "Visible"},
        )
        self.assertIn(
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier",
            errors,
        )
        self.assertIn(
            "$.directions[0].markup: missing shared content field 'signal'",
            errors,
        )
        self.assertEqual(
            self.errors_for_markup(
                '<form data-fixture="signal"></form>',
                {"id": "shared", "signal": "Visible"},
            ),
            [],
        )

    def test_markup_closes_every_context_before_the_generated_runtime(self):
        structure_error = (
            "$.directions[0].markup: expected balanced, properly nested "
            "non-void elements"
        )
        invalid_markup = (
            '<textarea data-fixture="signal">',
            '<span data-fixture="signal"></span><textarea>',
            '<span data-fixture="signal"></span><template>',
            '<span data-fixture="signal"></span><style>',
            '<span data-fixture="signal"></span><noscript>',
            '<textarea data-fixture="signal"/>',
        )
        for markup in invalid_markup:
            with self.subTest(case="runtime-capturing-context", markup=markup):
                self.assertIn(
                    structure_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

        valid_markup = (
            '<textarea data-fixture="signal"></textarea>',
            '<span data-fixture="signal"></span><textarea></textarea>',
            '<span data-fixture="signal"></span><template></template>',
            '<span data-fixture="signal"></span><style></style>',
            '<span data-fixture="signal"></span><noscript></noscript>',
        )
        for markup in valid_markup:
            with self.subTest(case="closed-context", markup=markup):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_rp_fallback_blocks_descendant_fixture_carriers(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        markup = '<rp><span data-fixture="signal"></span></rp>'
        errors = self.errors_for_markup(
            markup, {"id": "shared", "signal": "Visible"}
        )
        self.assertIn(carrier_error, errors)
        self.assertIn(
            "$.directions[0].markup: missing shared content field 'signal'",
            errors,
        )

    def test_mathml_annotation_xml_blocks_descendant_fixture_carriers(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        hidden_annotation_markup = (
            (
                "text-html-direct",
                '<math><semantics><annotation-xml encoding="text/html">'
                '<span data-fixture="signal"></span>'
                "</annotation-xml></semantics></math>",
            ),
            (
                "text-html-case-and-nested",
                '<math><semantics><annotation-xml encoding="TEXT/HTML">'
                '<section><span data-fixture="signal"></span></section>'
                "</annotation-xml></semantics></math>",
            ),
            (
                "xhtml-encoding",
                '<math><semantics><annotation-xml '
                'encoding="Application/XHTML+XML">'
                '<div><span data-fixture="signal"></span></div>'
                "</annotation-xml></semantics></math>",
            ),
            (
                "unknown-encoding-fails-closed",
                '<math><semantics><annotation-xml encoding="application/xml">'
                '<svg><text data-fixture="signal"></text></svg>'
                "</annotation-xml></semantics></math>",
            ),
        )
        for case, markup in hidden_annotation_markup:
            with self.subTest(case=case):
                errors = self.errors_for_markup(
                    markup, {"id": "shared", "signal": "Visible"}
                )
                self.assertIn(carrier_error, errors)
                self.assertIn(missing_error, errors)

        visible_breakout_markup = (
            '<math><annotation><span data-fixture="signal"></span>'
            "</annotation></math>"
        )
        with self.subTest(case="mathml-breakout-fails-closed"):
            errors = self.errors_for_markup(
                visible_breakout_markup,
                {"id": "shared", "signal": "Visible"},
            )
            self.assertIn(carrier_error, errors)
            self.assertIn(missing_error, errors)

        outside_math_markup = (
            '<annotation-xml><span data-fixture="signal"></span></annotation-xml>'
        )
        with self.subTest(case="custom-element-outside-math-remains-valid"):
            self.assertEqual(
                self.errors_for_markup(
                    outside_math_markup,
                    {"id": "shared", "signal": "Visible"},
                ),
                [],
            )

    def test_self_closing_mathml_does_not_leak_hidden_annotation_context(self):
        visible_after_foreign_close = (
            (
                "math-root",
                '<math/><annotation-xml><span data-fixture="signal"></span>'
                "</annotation-xml>",
            ),
            (
                "annotation-xml",
                '<math><annotation-xml/></math>'
                '<span data-fixture="signal"></span>',
            ),
        )
        for case, markup in visible_after_foreign_close:
            with self.subTest(case=case):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_mathml_fixture_carriers_fail_closed_in_every_branch(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        blocked_cases = (
            (
                "mphantom-descendant",
                '<math><mphantom><mtext><span data-fixture="signal"></span>'
                "</mtext></mphantom></math>",
            ),
            (
                "mspace-descendant",
                '<math><mspace><span data-fixture="signal"></span>'
                "</mspace></math>",
            ),
            (
                "math-svg-stays-mathml",
                '<math><svg><text data-fixture="signal"></text></svg></math>',
            ),
            (
                "semantics-later-mtext",
                '<math><semantics><mrow></mrow><mtext><span data-fixture="signal">'
                "</span></mtext></semantics></math>",
            ),
            (
                "semantics-later-mtext-after-self-closing-foreign-child",
                '<math><semantics><mrow/><mtext><span data-fixture="signal">'
                "</span></mtext></semantics></math>",
            ),
            (
                "semantics-later-svg",
                '<math><semantics><mrow/><svg><text data-fixture="signal">'
                "</text></svg></semantics></math>",
            ),
            (
                "maction-always-renders-first-child",
                '<math><maction selection="2"><mtext>First</mtext><mtext>'
                '<span data-fixture="signal"></span></mtext></maction></math>',
            ),
            (
                "semantics-first-mtext",
                '<math><semantics><mtext><span data-fixture="signal"></span>'
                "</mtext><mrow/></semantics></math>",
            ),
            (
                "maction-first-mtext",
                '<math><maction selection="2"><mtext>'
                '<span data-fixture="signal"></span></mtext>'
                "<mtext>Hidden second</mtext></maction></math>",
            ),
        )
        for case, markup in blocked_cases:
            with self.subTest(case=case):
                errors = self.errors_for_markup(
                    markup, {"id": "shared", "signal": "Visible"}
                )
                self.assertIn(carrier_error, errors)
                self.assertIn(missing_error, errors)

    def test_nonrendered_native_containers_block_descendant_carriers(self):
        missing_error = (
            "$.directions[0].markup: missing shared content field 'signal'"
        )
        native_containers = (
            "template", "script", "style", "head", "title", "noscript",
            "select", "datalist", "canvas", "audio", "video", "iframe",
            "object", "meter", "progress", "noembed", "noframes",
        )
        for tag in native_containers:
            with self.subTest(tag=tag):
                markup = f'<{tag}><span data-fixture="signal"></span></{tag}>'
                self.assertIn(
                    missing_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

    def test_option_blocks_descendant_fixture_carriers(self):
        errors = self.errors_for_markup(
            '<option><span data-fixture="signal"></span></option>',
            {"id": "shared", "signal": "Visible"},
        )
        self.assertIn(
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier",
            errors,
        )
        self.assertIn(
            "$.directions[0].markup: missing shared content field 'signal'",
            errors,
        )

    def test_dialog_carriers_require_the_open_state(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        for case, markup in (
            ("closed-self", '<dialog data-fixture="signal"></dialog>'),
            (
                "closed-descendant",
                '<dialog><span data-fixture="signal"></span></dialog>',
            ),
        ):
            with self.subTest(case=case):
                self.assertIn(
                    carrier_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

        for case, markup in (
            ("open-self", '<dialog open data-fixture="signal"></dialog>'),
            (
                "open-descendant",
                '<dialog open><span data-fixture="signal"></span></dialog>',
            ),
        ):
            with self.subTest(case=case):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_popover_attribute_blocks_self_and_descendant_carriers(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        for case, markup in (
            ("self", '<div popover data-fixture="signal"></div>'),
            (
                "descendant",
                '<section popover="manual"><span data-fixture="signal"></span></section>',
            ),
        ):
            with self.subTest(case=case):
                self.assertIn(
                    carrier_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

    def test_css_visibility_is_deferred_to_rendered_browser_verification(self):
        for case, markup in (
            (
                "inline-style",
                '<span style="display: none" data-fixture="signal"></span>',
            ),
            (
                "computed-style",
                '<style>.concealed { visibility: hidden; }</style>'
                '<span class="concealed" data-fixture="signal"></span>',
            ),
        ):
            with self.subTest(case=case):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

    def test_details_visibility_follows_open_and_first_direct_summary_rules(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        for case, markup in (
            (
                "closed-first-direct-summary",
                '<details><summary data-fixture="signal"></summary></details>',
            ),
            (
                "closed-first-summary-descendant",
                '<details><summary><span data-fixture="signal"></span></summary></details>',
            ),
            (
                "open-child",
                '<details open><p data-fixture="signal"></p></details>',
            ),
            (
                "open-self",
                '<details open data-fixture="signal"></details>',
            ),
        ):
            with self.subTest(case=case):
                self.assertEqual(
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                    [],
                )

        for case, markup in (
            ("closed-self", '<details data-fixture="signal"></details>'),
            (
                "closed-ordinary-child",
                '<details><summary>Title</summary><p data-fixture="signal"></p></details>',
            ),
            (
                "closed-second-summary",
                '<details><summary>First</summary><summary data-fixture="signal"></summary></details>',
            ),
        ):
            with self.subTest(case=case):
                self.assertIn(
                    carrier_error,
                    self.errors_for_markup(
                        markup, {"id": "shared", "signal": "Visible"}
                    ),
                )

    def test_named_details_groups_only_keep_the_first_member_effectively_open(self):
        carrier_error = (
            "$.directions[0].markup: data-fixture requires a visible "
            "text-rendering carrier"
        )
        same_group_body = (
            '<details name="group" open><summary>First</summary></details>'
            '<details name="group" open><summary>Second</summary>'
            '<p data-fixture="signal"></p></details>'
        )
        errors = self.errors_for_markup(
            same_group_body, {"id": "shared", "signal": "Visible"}
        )
        self.assertIn(carrier_error, errors)
        self.assertIn(
            "$.directions[0].markup: missing shared content field 'signal'",
            errors,
        )

        second_direct_summary = (
            '<details name="group" open><summary>First</summary></details>'
            '<details name="group" open>'
            '<summary data-fixture="signal"></summary><p>Hidden body</p>'
            "</details>"
        )
        self.assertEqual(
            self.errors_for_markup(
                second_direct_summary,
                {"id": "shared", "signal": "Visible"},
            ),
            [],
        )

        different_groups = (
            '<details name="alpha" open><summary>Alpha</summary></details>'
            '<details name="beta" open><summary>Beta</summary>'
            '<p data-fixture="signal"></p></details>'
        )
        self.assertEqual(
            self.errors_for_markup(
                different_groups, {"id": "shared", "signal": "Visible"}
            ),
            [],
        )

    def test_selected_direction_must_be_null_or_known(self):
        data = deepcopy(self.valid)
        data["selected_direction"] = "unknown-direction"
        self.assertIn("$.selected_direction: expected null or a known direction id", validate_manifest(data))

    def test_selected_direction_accepts_null_or_known_id_and_rejects_other_types(self):
        expected_error = "$.selected_direction: expected null or a known direction id"
        for value in (None, "signal-ledger"):
            with self.subTest(value=value):
                data = deepcopy(self.valid)
                data["selected_direction"] = value
                self.assertNotIn(expected_error, validate_manifest(data))
        for value in ([], {}, 7, True):
            with self.subTest(value=value):
                data = deepcopy(self.valid)
                data["selected_direction"] = value
                self.assertIn(expected_error, validate_manifest(data))

    def test_json_compatible_mutation_corpus_never_raises(self):
        json_values = (None, False, 7, 1.5, "invalid", [], {})
        corpus = []

        def add(label, data):
            corpus.append((label, data))

        for value in json_values:
            add(f"root={type(value).__name__}", deepcopy(value))

        for field in self.valid:
            for value in json_values:
                data = deepcopy(self.valid)
                data[field] = deepcopy(value)
                add(f"$.{field}={type(value).__name__}", data)

        for section in ("brief", "brand_lock", "content_fixture"):
            for field in self.valid[section]:
                for value in json_values:
                    data = deepcopy(self.valid)
                    data[section][field] = deepcopy(value)
                    add(f"$.{section}.{field}={type(value).__name__}", data)

        for index, viewport in enumerate(self.valid["viewports"]):
            for value in json_values:
                data = deepcopy(self.valid)
                data["viewports"][index] = deepcopy(value)
                add(f"$.viewports[{index}]={type(value).__name__}", data)
            for field in viewport:
                for value in json_values:
                    data = deepcopy(self.valid)
                    data["viewports"][index][field] = deepcopy(value)
                    add(
                        f"$.viewports[{index}].{field}={type(value).__name__}",
                        data,
                    )

        for index, parameter in enumerate(self.valid["parameters"]):
            for value in json_values:
                data = deepcopy(self.valid)
                data["parameters"][index] = deepcopy(value)
                add(f"$.parameters[{index}]={type(value).__name__}", data)
            for field in parameter:
                for value in json_values:
                    data = deepcopy(self.valid)
                    data["parameters"][index][field] = deepcopy(value)
                    add(
                        f"$.parameters[{index}].{field}={type(value).__name__}",
                        data,
                    )

        for index, direction in enumerate(self.valid["directions"]):
            for value in json_values:
                data = deepcopy(self.valid)
                data["directions"][index] = deepcopy(value)
                add(f"$.directions[{index}]={type(value).__name__}", data)
            for field in direction:
                for value in json_values:
                    data = deepcopy(self.valid)
                    data["directions"][index][field] = deepcopy(value)
                    add(
                        f"$.directions[{index}].{field}={type(value).__name__}",
                        data,
                    )
            for field in direction["tokens"]:
                for value in json_values:
                    data = deepcopy(self.valid)
                    data["directions"][index]["tokens"][field] = deepcopy(value)
                    add(
                        f"$.directions[{index}].tokens.{field}="
                        f"{type(value).__name__}",
                        data,
                    )

        for index in range(len(self.valid["states"])):
            for value in json_values:
                data = deepcopy(self.valid)
                data["states"][index] = deepcopy(value)
                add(f"$.states[{index}]={type(value).__name__}", data)

        for value in json_values:
            data = deepcopy(self.valid)
            data["revision_notes"] = [deepcopy(value)]
            add(f"$.revision_notes[0]={type(value).__name__}", data)

        for value in (None, "signal-ledger", "unknown", False, 7, 1.5, [], {}):
            data = deepcopy(self.valid)
            data["selected_direction"] = deepcopy(value)
            add(f"selected-explicit={type(value).__name__}", data)

        self.assertGreaterEqual(len(corpus), 771)
        for label, data in corpus:
            with self.subTest(mutation=label):
                errors = validate_manifest(data)
                self.assertIsInstance(errors, list)
                self.assertTrue(all(isinstance(error, str) for error in errors))

    def test_parameter_contract_is_validated(self):
        data = deepcopy(self.valid)
        data["parameters"][1]["step"] = 0
        self.assertIn("$.parameters[1].step: expected a positive number", validate_manifest(data))

    def test_range_default_must_align_to_minimum_and_step(self):
        data = deepcopy(self.valid)
        data["parameters"][1].update(
            {"min": 0.1, "max": 0.5, "step": 0.1, "default": 0.3}
        )
        alignment_error = (
            "$.parameters[1].default: expected alignment to min + n * step"
        )
        self.assertNotIn(alignment_error, validate_manifest(data))

        data["parameters"][1]["default"] = 0.35
        self.assertIn(alignment_error, validate_manifest(data))

    def test_numeric_contract_rejects_non_finite_values_and_booleans(self):
        source = (FIXTURES / "valid-manifest.json").read_text(encoding="utf-8")
        source = source.replace('"step": 0.025', '"step": 1e999', 1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "overflow.json"
            path.write_text(source, encoding="utf-8")
            overflow_data = load_manifest(path)
        with self.subTest(source="JSON 1e999"):
            self.assertIn(
                "$.parameters[1].step: expected a positive number",
                validate_manifest(overflow_data),
            )

        cases = (
            (
                lambda data: data["parameters"][1].__setitem__("max", float("inf")),
                "$.parameters[1]: expected numeric min less than max",
            ),
            (
                lambda data: data["parameters"][1].__setitem__("step", float("inf")),
                "$.parameters[1].step: expected a positive number",
            ),
            (
                lambda data: data["parameters"][1].__setitem__("default", float("nan")),
                "$.parameters[1].default: expected a number inside the range",
            ),
            (
                lambda data: data["directions"][0]["tokens"].__setitem__(
                    "type_scale", float("inf")
                ),
                "$.directions[0].tokens.type_scale: expected number from 1.0 through 1.5",
            ),
            (
                lambda data: data["parameters"][1].__setitem__("step", True),
                "$.parameters[1].step: expected a positive number",
            ),
            (
                lambda data: data["directions"][0]["tokens"].__setitem__(
                    "type_scale", True
                ),
                "$.directions[0].tokens.type_scale: expected number from 1.0 through 1.5",
            ),
        )
        for mutate, expected_error in cases:
            with self.subTest(expected_error=expected_error):
                data = deepcopy(self.valid)
                mutate(data)
                self.assertIn(expected_error, validate_manifest(data))

    def test_numeric_contract_never_throws_on_extreme_finite_values(self):
        bounds_error = "$.parameters[1]: expected numeric min less than max"
        overflow_ranges = (
            {"min": 0.0, "max": 1e308, "step": 1e-308, "default": 1e308},
            {"min": -1e308, "max": 1e308, "step": 1.0, "default": 1e308},
        )
        for bounds in overflow_ranges:
            with self.subTest(case="finite-float-overflow", bounds=bounds):
                data = deepcopy(self.valid)
                data["parameters"][1].update(bounds)
                self.assertIn(bounds_error, validate_manifest(data))

        huge_integer = 10**400
        with self.subTest(case="huge-range-integer"):
            data = deepcopy(self.valid)
            data["parameters"][1].update(
                {"min": 0, "max": huge_integer, "step": 1, "default": huge_integer}
            )
            self.assertIn(
                "$.parameters[1]: expected numeric min less than max",
                validate_manifest(data),
            )

        with self.subTest(case="huge-content-integer"):
            data = deepcopy(self.valid)
            data["content_fixture"]["huge_count"] = huge_integer
            for direction in data["directions"]:
                direction["markup"] += '<span data-fixture="huge_count"></span>'
            self.assertIn(
                "$.content_fixture.huge_count: expected a JSON scalar "
                "(string, finite number, boolean, or null)",
                validate_manifest(data),
            )

        with self.subTest(case="outside-js-safe-integer"):
            data = deepcopy(self.valid)
            data["content_fixture"]["count"] = 2**53
            for direction in data["directions"]:
                direction["markup"] += '<span data-fixture="count"></span>'
            self.assertIn(
                "$.content_fixture.count: expected a JSON scalar "
                "(string, finite number, boolean, or null)",
                validate_manifest(data),
            )

        with self.subTest(case="js-safe-integer-boundary"):
            data = deepcopy(self.valid)
            data["content_fixture"]["count"] = 2**53 - 1
            for direction in data["directions"]:
                direction["markup"] += '<span data-fixture="count"></span>'
            self.assertEqual(validate_manifest(data), [])

    def test_integral_floats_must_stay_inside_javascript_safe_integer_range(self):
        scalar_error = (
            "$.content_fixture.count: expected a JSON scalar "
            "(string, finite number, boolean, or null)"
        )
        data = deepcopy(self.valid)
        data["content_fixture"]["count"] = float(2**53)
        for direction in data["directions"]:
            direction["markup"] += '<span data-fixture="count"></span>'
        with self.subTest(case="unsafe-integral-float"):
            self.assertIn(scalar_error, validate_manifest(data))

        data = deepcopy(self.valid)
        data["content_fixture"]["count"] = float(2**53 - 1)
        for direction in data["directions"]:
            direction["markup"] += '<span data-fixture="count"></span>'
        with self.subTest(case="safe-integral-float-boundary"):
            self.assertEqual(validate_manifest(data), [])

    def test_missing_required_sections_are_rejected(self):
        data = deepcopy(self.valid)
        del data["brief"]
        del data["parameters"]
        errors = validate_manifest(data)
        self.assertIn("$.brief: missing required field", errors)
        self.assertIn("$.parameters: missing required field", errors)

    def test_invalid_id_format_is_rejected(self):
        data = deepcopy(self.valid)
        data["directions"][0]["id"] = "Signal Ledger"
        self.assertIn("$.directions[0].id: expected a lowercase hyphenated id", validate_manifest(data))

    def test_duplicate_viewport_and_parameter_ids_are_rejected(self):
        data = deepcopy(self.valid)
        data["viewports"][1]["id"] = "mobile"
        data["parameters"][1]["id"] = "density"
        errors = validate_manifest(data)
        self.assertIn("$.viewports[1].id: duplicate viewport id 'mobile'", errors)
        self.assertIn("$.parameters[1].id: duplicate parameter id 'density'", errors)

    def test_malformed_select_options_are_rejected(self):
        data = deepcopy(self.valid)
        data["parameters"][0]["options"] = ["compact", "compact"]
        errors = validate_manifest(data)
        self.assertIn("$.parameters[0].options: expected at least 2 unique string options", errors)
        self.assertIn("$.parameters[0].default: expected a value from options", errors)

    def test_invalid_range_bounds_and_default_are_rejected(self):
        data = deepcopy(self.valid)
        data["parameters"][1].update({"min": 2, "max": 1, "default": 3})
        errors = validate_manifest(data)
        self.assertIn("$.parameters[1]: expected numeric min less than max", errors)
        self.assertIn("$.parameters[1].default: expected a number inside the range", errors)

    def test_unsupported_density_and_nonnumeric_type_scale_are_rejected(self):
        data = deepcopy(self.valid)
        data["directions"][0]["tokens"]["density"] = "dense"
        data["directions"][0]["tokens"]["type_scale"] = "large"
        errors = validate_manifest(data)
        self.assertIn("$.directions[0].tokens.density: expected compact, balanced, or airy", errors)
        self.assertIn("$.directions[0].tokens.type_scale: expected number from 1.0 through 1.5", errors)

    def test_empty_markup_and_non_list_revision_notes_are_rejected(self):
        data = deepcopy(self.valid)
        data["directions"][0]["markup"] = ""
        data["revision_notes"] = "note"
        errors = validate_manifest(data)
        self.assertIn("$.directions[0].markup: expected a non-empty string", errors)
        self.assertIn("$.revision_notes: expected a list", errors)

    def test_revision_notes_must_be_non_empty_strings(self):
        data = deepcopy(self.valid)
        data["revision_notes"] = [""]
        self.assertIn("$.revision_notes[0]: expected a non-empty string", validate_manifest(data))

    def test_load_manifest_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_manifest(path)

    def test_cli_exit_codes(self):
        valid_path = FIXTURES / "valid-manifest.json"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(valid_path), "--require-comparison"]), 0)
        with tempfile.TemporaryDirectory() as directory:
            directory_path = Path(directory)
            invalid_path = directory_path / "invalid.json"
            invalid = deepcopy(self.valid)
            invalid["directions"] = []
            invalid_path.write_text(json.dumps(invalid), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(invalid_path)]), 1)
            malformed_path = directory_path / "malformed.json"
            malformed_path.write_text("{", encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(malformed_path)]), 2)


if __name__ == "__main__":
    unittest.main()
