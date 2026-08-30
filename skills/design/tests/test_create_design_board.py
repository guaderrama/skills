import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
MANIFEST_PATH = FIXTURES / "valid-manifest.json"
MODULE_PATH = ROOT / "scripts" / "create_design_board.py"
STUDIO_HARNESS = ROOT / "tests" / "studio_runtime_harness.js"
SPEC = importlib.util.spec_from_file_location("create_design_board", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

create_board = MODULE.create_board


class CreateDesignBoardTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.manifest_path = MANIFEST_PATH
        self.output_dir = self.root / "board"

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_create_board_generates_complete_workspace(self):
        index = create_board(self.manifest_path, self.output_dir)

        self.assertEqual(index, self.output_dir / "index.html")
        for relative in (
            "index.html",
            "studio.css",
            "studio.js",
            "design-data.js",
            "design-manifest.json",
            ".codex-design-board",
            "artboards/signal-ledger.html",
            "artboards/queue-map.html",
            "artboards/field-notes.html",
        ):
            self.assertTrue((self.output_dir / relative).is_file(), relative)

    def test_create_board_refuses_nonempty_destination_without_force(self):
        self.output_dir.mkdir()
        keep = self.output_dir / "keep.txt"
        keep.write_text("mine", encoding="utf-8")

        with self.assertRaisesRegex(FileExistsError, "destination is not empty"):
            create_board(self.manifest_path, self.output_dir)

        self.assertEqual(keep.read_text(encoding="utf-8"), "mine")

    def test_embedded_manifest_escapes_script_closing_sequences(self):
        data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        data["title"] = "</script><script>alert(1)</script> & complete"
        hostile = self.root / "hostile.json"
        hostile.write_text(json.dumps(data), encoding="utf-8")

        create_board(hostile, self.output_dir)

        embedded = (self.output_dir / "design-data.js").read_text(encoding="utf-8")
        self.assertNotIn("</script>", embedded)
        self.assertIn("\\u003c/script\\u003e", embedded)
        self.assertIn("\\u0026 complete", embedded)

    def test_generated_artboard_uses_shared_fixture_and_message_state(self):
        create_board(self.manifest_path, self.output_dir)

        html = (self.output_dir / "artboards" / "signal-ledger.html").read_text(
            encoding="utf-8"
        )
        self.assertIn("<!doctype html>", html.lower())
        self.assertIn('data-content-fixture="shared"', html)
        self.assertIn("data-fixture", html)
        self.assertIn("message", html)
        self.assertIn("prefers-reduced-motion", html)
        self.assertIn("textContent", html)
        self.assertIn("--design-density", html)

    def test_generated_artboard_materializes_fixture_without_javascript(self):
        create_board(self.manifest_path, self.output_dir)

        html = (self.output_dir / "artboards" / "signal-ledger.html").read_text(
            encoding="utf-8"
        )
        for rendered in (
            '<p data-fixture="eyebrow">Field operations</p>',
            '<h1 id="title" data-fixture="heading">One exception needs an owner</h1>',
            '<p data-fixture="body">Review its context, then make the next assignment.</p>',
            '<button data-fixture="primary_action">Assign owner</button>',
        ):
            self.assertIn(rendered, html)

    def test_materialized_fixture_escapes_text_and_matches_runtime_strings(self):
        data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        data["content_fixture"].update(
            {"body": "<strong>Safe & literal</strong>", "count": 1.0, "active": True}
        )
        for direction in data["directions"]:
            direction["markup"] += (
                '<span data-fixture="count"></span>'
                '<span data-fixture="active"></span>'
            )
        manifest = self.root / "materialized.json"
        manifest.write_text(json.dumps(data), encoding="utf-8")

        create_board(manifest, self.output_dir)

        html = (self.output_dir / "artboards" / "signal-ledger.html").read_text(
            encoding="utf-8"
        )
        self.assertIn("&lt;strong&gt;Safe &amp; literal&lt;/strong&gt;", html)
        self.assertIn('<span data-fixture="count">1.0</span>', html)
        self.assertIn('<span data-fixture="active">true</span>', html)

    def test_invalid_manifest_does_not_create_destination(self):
        data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        data["title"] = ""
        invalid = self.root / "invalid.json"
        invalid.write_text(json.dumps(data), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "invalid design manifest"):
            create_board(invalid, self.output_dir)

        self.assertFalse(self.output_dir.exists())

    def test_force_replaces_only_the_requested_destination_contents(self):
        create_board(self.manifest_path, self.output_dir)
        (self.output_dir / "old.txt").write_text("replace me", encoding="utf-8")
        sibling = self.root / "keep.txt"
        sibling.write_text("outside", encoding="utf-8")

        create_board(self.manifest_path, self.output_dir, force=True)

        self.assertFalse((self.output_dir / "old.txt").exists())
        self.assertEqual(sibling.read_text(encoding="utf-8"), "outside")
        self.assertTrue((self.output_dir / "index.html").is_file())

    def test_force_rejects_an_unowned_nonempty_destination(self):
        self.output_dir.mkdir()
        keep = self.output_dir / "keep.txt"
        keep.write_text("mine", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "owned design workspace"):
            create_board(self.manifest_path, self.output_dir, force=True)

        self.assertEqual(keep.read_text(encoding="utf-8"), "mine")

    def test_force_rejects_a_repository_root_even_with_a_forged_marker(self):
        self.output_dir.mkdir()
        (self.output_dir / ".git").mkdir()
        keep = self.output_dir / "keep.txt"
        keep.write_text("mine", encoding="utf-8")
        (self.output_dir / ".codex-design-board").write_text(
            "codex-design-board-v1\n", encoding="utf-8"
        )

        with self.assertRaisesRegex(ValueError, "repository root"):
            create_board(self.manifest_path, self.output_dir, force=True)

        self.assertEqual(keep.read_text(encoding="utf-8"), "mine")

    def test_force_rejects_a_nonregular_or_corrupt_ownership_marker(self):
        for case in ("symlink", "fifo", "corrupt"):
            with self.subTest(case=case):
                destination = self.root / case
                destination.mkdir()
                keep = destination / "keep.txt"
                keep.write_text("mine", encoding="utf-8")
                marker = destination / ".codex-design-board"
                if case == "symlink":
                    target = self.root / "marker-target.txt"
                    target.write_text("codex-design-board-v1\n", encoding="utf-8")
                    marker.symlink_to(target)
                elif case == "fifo":
                    os.mkfifo(marker)
                else:
                    marker.write_text("not a board\n", encoding="utf-8")

                with self.assertRaisesRegex(ValueError, "owned design workspace"):
                    create_board(self.manifest_path, destination, force=True)

                self.assertEqual(keep.read_text(encoding="utf-8"), "mine")

    def test_failed_atomic_replacement_restores_the_previous_board(self):
        create_board(self.manifest_path, self.output_dir)
        keep = self.output_dir / "old.txt"
        keep.write_text("recover me", encoding="utf-8")
        original_replace = os.replace
        failed_final_replace = False

        def fail_install(source, destination):
            nonlocal failed_final_replace
            if (
                Path(destination).resolve() == self.output_dir.resolve()
                and not failed_final_replace
            ):
                failed_final_replace = True
                raise OSError("simulated final replace failure")
            return original_replace(source, destination)

        with patch.object(MODULE.os, "replace", side_effect=fail_install):
            with self.assertRaisesRegex(OSError, "simulated final replace failure"):
                create_board(self.manifest_path, self.output_dir, force=True)

        self.assertEqual(keep.read_text(encoding="utf-8"), "recover me")
        self.assertTrue((self.output_dir / ".codex-design-board").is_file())

    def test_force_rejects_a_destination_resolving_to_home(self):
        self.output_dir.mkdir()
        keep = self.output_dir / "keep.txt"
        keep.write_text("mine", encoding="utf-8")

        with patch.dict(os.environ, {"HOME": str(self.output_dir)}):
            with self.assertRaisesRegex(ValueError, "protected output target"):
                create_board(self.manifest_path, self.output_dir, force=True)

        self.assertEqual(keep.read_text(encoding="utf-8"), "mine")

    def test_cli_reports_generated_absolute_index_path(self):
        relative_output = self.root / "nested" / "board"

        result = subprocess.run(
            [
                sys.executable,
                str(MODULE_PATH),
                "--manifest",
                str(self.manifest_path),
                "--output",
                str(relative_output),
            ],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str((relative_output / "index.html").resolve()))
        self.assertTrue((relative_output / "index.html").is_file())

    def test_studio_assets_encode_accessible_offline_controls(self):
        index = (ROOT / "assets" / "artboard-studio" / "index.html").read_text(
            encoding="utf-8"
        )
        css = (ROOT / "assets" / "artboard-studio" / "studio.css").read_text(
            encoding="utf-8"
        )
        javascript = (ROOT / "assets" / "artboard-studio" / "studio.js").read_text(
            encoding="utf-8"
        )

        for marker in (
            'id="view-mode"',
            'id="viewport"',
            'id="state"',
            'id="reduced-motion"',
            'id="keyboard-hint"',
            'aria-live="polite"',
            "<noscript>",
            "artboards/",
        ):
            self.assertIn(marker, index)
        for marker in (
            ":focus-visible",
            "--artboard-width",
            "prefers-reduced-motion: reduce",
            ".reduce-motion",
            "overflow-x: hidden",
        ):
            self.assertIn(marker, css)
        for marker in (
            "window.DESIGN_BOARD_MANIFEST",
            "textContent",
            "postMessage",
            'setAttribute("sandbox", "allow-scripts")',
            '"ArrowLeft"',
            '"ArrowRight"',
            '"Enter"',
        ):
            self.assertIn(marker, javascript)
        for forbidden in (
            "innerHTML",
            "localStorage",
            "sessionStorage",
            "document.cookie",
            "fetch(",
            "XMLHttpRequest",
            "sendBeacon",
        ):
            self.assertNotIn(forbidden, javascript)

    def test_valid_range_uses_native_value_for_output_status_and_posted_state(self):
        data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        data["parameters"][1]["default"] = 1.12500000001
        tolerant = self.root / "tolerant-range.json"
        tolerant.write_text(json.dumps(data), encoding="utf-8")
        create_board(tolerant, self.output_dir)

        result = subprocess.run(
            [
                "node",
                str(STUDIO_HARNESS),
                str(self.output_dir / "studio.js"),
                str(self.output_dir / "design-manifest.json"),
            ],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        observed = json.loads(result.stdout)
        native_value = observed["nativeValue"]
        self.assertEqual(observed["outputValue"], native_value)
        self.assertIn(f"Type Scale {native_value}", observed["liveStatus"])
        self.assertEqual(observed["postedValue"], float(native_value))
        self.assertEqual(
            observed["frameSandboxes"],
            ["allow-scripts"] * len(data["directions"]),
        )

    def test_every_viewport_preserves_iframe_context_in_compare_and_focus(self):
        create_board(self.manifest_path, self.output_dir)
        result = subprocess.run(
            [
                "node",
                str(STUDIO_HARNESS),
                str(self.output_dir / "studio.js"),
                str(self.output_dir / "design-manifest.json"),
            ],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        layouts = json.loads(result.stdout)["layouts"]
        self.assertEqual(
            {(layout["mode"], layout["viewport"]) for layout in layouts},
            {
                (mode, viewport)
                for mode in ("compare", "focus")
                for viewport in ("mobile", "tablet", "desktop")
            },
        )
        for layout in layouts:
            for frame in layout["frames"]:
                self.assertEqual(frame["contentWidth"], layout["selectedWidth"])
                self.assertLessEqual(frame["wrapperWidth"], layout["stageWidth"])
                if layout["mode"] == "compare":
                    self.assertGreater(frame["scale"], 0)
                    self.assertLessEqual(frame["scale"], 1)
                    self.assertEqual(frame["overflowX"], "hidden")
                else:
                    self.assertEqual(frame["scale"], 1)
                    self.assertEqual(frame["overflowX"], "auto")

    def test_studio_and_artboards_declare_offline_favicons(self):
        create_board(self.manifest_path, self.output_dir)
        favicon = '<link rel="icon" href="data:image/svg+xml,'
        self.assertIn(
            favicon,
            (self.output_dir / "index.html").read_text(encoding="utf-8"),
        )
        for artboard in (self.output_dir / "artboards").glob("*.html"):
            self.assertIn(favicon, artboard.read_text(encoding="utf-8"), artboard.name)


if __name__ == "__main__":
    unittest.main()
