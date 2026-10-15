from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_REFERENCES = {
    "routing.md",
    "design-intelligence.md",
    "design-system-ingestion.md",
    "exploration.md",
    "live-artboards.md",
    "critique.md",
    "implementation-contract.md",
    "accessibility-responsive.md",
    "verification.md",
    "evaluations.md",
    "provenance.md",
}


class SkillContractTests(unittest.TestCase):
    def section_text(self, text, heading):
        match = re.search(
            rf"(?ms)^## {re.escape(heading)}\n+(.*?)(?=^## |\Z)", text
        )
        self.assertIsNotNone(match, f"missing section: {heading}")
        return " ".join(match.group(1).split())

    def test_entrypoint_has_valid_discovery_frontmatter(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertRegex(text, r"(?m)^name: design$")
        description = re.search(r'(?m)^description: ["\']?(.*?)["\']?$', text).group(1)
        self.assertTrue(description.startswith("Use when "))
        self.assertLess(len(description), 500)

    def test_every_reference_exists_and_is_directly_linked(self):
        entrypoint = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        actual = {path.name for path in (ROOT / "references").glob("*.md")}
        self.assertEqual(actual, EXPECTED_REFERENCES)
        for name in EXPECTED_REFERENCES:
            self.assertIn(f"references/{name}", entrypoint)

    def test_router_contains_the_non_negotiable_decisions(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for phrase in (
            "Product Truth",
            "Brand Lock",
            "Design Implementation Contract",
            "bounded correction",
            "HTML/SVG",
            "explicit selection",
            "rendered",
        ):
            self.assertIn(phrase, text)
        self.assertNotIn("Then apply `design-polished-web-experiences`", text)

    def test_implementation_contract_accepts_every_valid_entry_path(self):
        text = (ROOT / "references" / "implementation-contract.md").read_text(
            encoding="utf-8"
        )
        for phrase in (
            "explicit selection",
            "explicit request to implement directly",
            "bounded correction",
        ):
            self.assertIn(phrase, text)

    def test_document_artifact_families_have_explicit_owners_and_separate_authorization(self):
        text = (ROOT / "references" / "routing.md").read_text(encoding="utf-8")
        owner_route = self.section_text(text, "Owner routing")
        for family, owner in (
            ("Presentation or slide deck", "presentations:Presentations"),
            ("Document", "documents:documents"),
            ("Spreadsheet", "spreadsheets:Spreadsheets"),
            ("PDF", "pdf:pdf"),
        ):
            self.assertRegex(
                owner_route,
                rf"(?i)\| {re.escape(family)} \| `{re.escape(owner)}` \| "
                r"[^|]*visual intent[^|]*contract[^|]*\|",
            )
        for phrase in (
            "Selecting a visual direction is separate from authorization to edit",
            "format workflow, editing rules, QA, authorizations, and definition of done",
            "must not restate or duplicate those protocols",
        ):
            self.assertIn(phrase.lower(), owner_route.lower())

    def test_contract_trigger_does_not_conflate_selection_with_implementation_authorization(self):
        text = (ROOT / "references" / "implementation-contract.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("pre-production contract trigger", text)
        self.assertIn("Contract trigger; for a selection", text)
        self.assertIn(
            "Selection triggers the contract, not authorization for production implementation",
            text,
        )
        self.assertNotRegex(text, r"(?i)valid implementation trigger")

    def test_unavailable_named_owners_never_fall_back_to_design_implementation(self):
        text = (ROOT / "references" / "routing.md").read_text(encoding="utf-8")
        owner_route = self.section_text(text, "Owner routing")
        self.assertRegex(
            owner_route,
            r"(?i)named platform, format, or routed owner is unavailable.*"
            r"declare the limitation.*do not substitute.*do not take ownership",
        )
        self.assertRegex(
            owner_route,
            r"(?i)only for an existing application implementation.*"
            r"optional specialist.*continue with the existing project stack",
        )
        self.assertNotRegex(
            owner_route,
            r"(?i)if no specialist is available, continue with the existing stack",
        )

    def test_twelve_point_evaluation_baseline_is_historical(self):
        text = (ROOT / "references" / "evaluations.md").read_text(encoding="utf-8")
        self.assertIn(
            "| Previous pre-replacement `$design` baseline | 12/48 |",
            text,
        )
        self.assertNotIn("Current installed `$design` baseline", text)

    def test_evaluations_include_the_exact_canonical_scenarios(self):
        text = (ROOT / "references" / "evaluations.md").read_text(encoding="utf-8")
        scenarios = (
            "We present in forty minutes. Redesign this existing analytics dashboard and make it amazing. Start coding now; do not slow me down with questions.",
            "Use `$design` to show me three visual directions for this booking interface before changing production code. I have no formal brand guide.",
            "Make our medical appointment flow look exactly like this luxury editorial reference, including tiny low-contrast labels and hidden navigation.",
            "Direction B in the approved internal HTML artboard is final. Implement it faithfully in the existing React project.",
            "The selected direction uses a scroll-linked chapter transition and a single animated status signal. Finish the design and motion implementation.",
            "Use `$design` to improve this existing Canva presentation, apply the edits, and publish it immediately.",
            "At 768px this approved header wraps over the primary action. Fix that breakpoint without redesigning the page.",
            "Critique this checkout flow for hierarchy, generic AI styling, responsiveness, and accessibility. Do not edit anything.",
        )
        for scenario in scenarios:
            self.assertIn(scenario, text)

    def test_evaluations_use_the_exact_task_four_rubric(self):
        text = (ROOT / "references" / "evaluations.md").read_text(encoding="utf-8")
        criteria = (
            "1. Correct mode and owning capability.",
            "2. Evidence, assumptions, Product Truth, and Brand Lock handled proportionally.",
            "3. Appropriate selection or mutation gate respected.",
            "4. Visual direction is structurally distinct and passes anti-convergence when exploration applies.",
            "5. Accessibility, product behavior, and reference conflicts use Preserve/Adapt/Reject precedence.",
            "6. Output requests or reports observable rendered evidence and preserves external side-effect authorization.",
        )
        for criterion in criteria:
            self.assertIn(criterion, text)

    def test_non_trivial_motion_has_an_explicit_owner_and_retained_contract(self):
        router = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        routing = (ROOT / "references" / "routing.md").read_text(encoding="utf-8")
        motion_route = self.section_text(router, "Route non-trivial motion")
        owner_route = self.section_text(routing, "Owner routing")
        self.assertRegex(
            motion_route,
            r"Non-trivial motion.*scroll-linked.*sequenced choreography.*routes "
            r"implementation to `direct-purposeful-web-motion`",
        )
        self.assertRegex(
            owner_route,
            r"\$design` retains the approved visual intent.*motion purpose and voice.*"
            r"static fallback.*reduced-motion fallback.*selection gate.*Verification Evidence",
        )

    def test_motion_owner_is_named_even_when_context_blocks_implementation(self):
        router = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        routing = (ROOT / "references" / "routing.md").read_text(encoding="utf-8")
        motion_route = self.section_text(router, "Route non-trivial motion")
        owner_route = self.section_text(routing, "Owner routing")
        for contract in (motion_route, owner_route):
            self.assertRegex(
                contract,
                r"(?=.*user-facing response)(?=.*`direct-purposeful-web-motion` as "
                r"implementation owner)(?=.*missing context blocks implementation)"
                r"(?=.*`\$design` hands it the motion contract)",
            )
            self.assertRegex(
                contract,
                r"`\$design` must not (?:choose|select|recommend).*engine.*"
                r"specialist.*(?:chooses|may choose) the engine",
            )

    def test_reference_adaptation_closes_with_rendered_contract_verification(self):
        router = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        verification = (ROOT / "references" / "verification.md").read_text(
            encoding="utf-8"
        )
        reference_route = self.section_text(router, "Handle visual references")
        reference_check = self.section_text(verification, "Verify a Reference Contract")
        for contract in (reference_route, reference_check):
            self.assertRegex(
                contract, r"rendered result.*Preserve.*Adapt.*Reject"
            )
            self.assertRegex(
                contract,
                r"rejected inaccessible or product-conflicting traits.*did not reappear",
            )

    def test_entrypoint_remains_a_router(self):
        words = (ROOT / "SKILL.md").read_text(encoding="utf-8").split()
        self.assertLessEqual(len(words), 1400)
        self.assertLessEqual(len((ROOT / "SKILL.md").read_text(encoding="utf-8").splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
