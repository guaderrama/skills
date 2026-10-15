"""Generate a local, dependency-free Artboard Studio workspace."""

import argparse
from html import escape as escape_html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import sys
import tempfile


SCRIPT_DIRECTORY = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIRECTORY.parent
ASSET_DIRECTORY = SKILL_ROOT / "assets" / "artboard-studio"

if str(SCRIPT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIRECTORY))

from validate_design_manifest import load_manifest, validate_manifest


STUDIO_ASSETS = ("index.html", "studio.css", "studio.js")
WORKSPACE_MARKER_NAME = ".codex-design-board"
WORKSPACE_MARKER_CONTENT = b"codex-design-board-v1\n"
VCS_MARKERS = (".git", ".hg", ".svn", ".jj")
HTML_VOID_ELEMENTS = frozenset(
    (
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    )
)


def _json_for_script(value: object, *, indent: int | None = None) -> str:
    encoded = json.dumps(value, ensure_ascii=False, indent=indent)
    return (
        encoded.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _path_identity(path: Path) -> tuple[int, int]:
    metadata = path.lstat()
    return metadata.st_dev, metadata.st_ino


def _assert_force_target_is_safe(
    destination: Path,
) -> tuple[int, int, int | None, int | None] | None:
    protected = {
        Path("/").resolve(),
        Path.home().resolve(),
        SKILL_ROOT.resolve(),
    }
    if destination in protected:
        raise ValueError(f"refusing --force for protected output target: {destination}")

    if not destination.exists():
        if destination.is_symlink():
            raise ValueError(f"refusing --force for symlink output target: {destination}")
        return None
    if destination.is_symlink() or not destination.is_dir():
        raise NotADirectoryError(f"destination is not a directory: {destination}")

    for marker_name in VCS_MARKERS:
        vcs_marker = destination / marker_name
        if vcs_marker.exists() or vcs_marker.is_symlink():
            raise ValueError(f"refusing --force for repository root: {destination}")

    destination_identity = _path_identity(destination)
    if not any(destination.iterdir()):
        return (*destination_identity, None, None)

    marker = destination / WORKSPACE_MARKER_NAME
    try:
        marker_metadata = marker.lstat()
    except OSError as error:
        raise ValueError(
            f"refusing --force for a non-owned design workspace: {destination}"
        ) from error
    if (
        not stat.S_ISREG(marker_metadata.st_mode)
        or marker_metadata.st_size != len(WORKSPACE_MARKER_CONTENT)
    ):
        raise ValueError(
            f"refusing --force for a non-owned design workspace: {destination}"
        )

    descriptor = None
    try:
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        descriptor = os.open(marker, flags)
        opened_metadata = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened_metadata.st_mode)
            or opened_metadata.st_size != len(WORKSPACE_MARKER_CONTENT)
            or (opened_metadata.st_dev, opened_metadata.st_ino)
            != (marker_metadata.st_dev, marker_metadata.st_ino)
        ):
            raise ValueError(
                f"refusing --force for a non-owned design workspace: {destination}"
            )
        marker_content = os.read(descriptor, len(WORKSPACE_MARKER_CONTENT) + 1)
    except OSError as error:
        raise ValueError(
            f"refusing --force for a non-owned design workspace: {destination}"
        ) from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    if marker_content != WORKSPACE_MARKER_CONTENT:
        raise ValueError(
            f"refusing --force for a non-owned design workspace: {destination}"
        )
    return (
        *destination_identity,
        opened_metadata.st_dev,
        opened_metadata.st_ino,
    )


def _check_destination(
    destination: Path, force: bool
) -> tuple[int, int, int | None, int | None] | None:
    if force:
        return _assert_force_target_is_safe(destination)
    if not destination.exists():
        return None
    if destination.is_symlink() or not destination.is_dir():
        raise NotADirectoryError(f"destination is not a directory: {destination}")
    if any(destination.iterdir()) and not force:
        raise FileExistsError(f"destination is not empty: {destination}")
    identity = _path_identity(destination)
    return (*identity, None, None)


def _display_fixture_value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return json.dumps(value, allow_nan=False)
    return str(value)


def _serialized_start_tag(tag: str, attrs: list[tuple[str, str | None]]) -> str:
    serialized = [f"<{tag}"]
    for name, value in attrs:
        serialized.append(f" {name}")
        if value is not None:
            serialized.append(f'="{escape_html(value, quote=True)}"')
    serialized.append(">")
    return "".join(serialized)


class _FixtureMarkupMaterializer(HTMLParser):
    def __init__(self, fixture: dict[str, str]):
        super().__init__(convert_charrefs=False)
        self.fixture = fixture
        self.parts: list[str] = []
        self._suppressed_stack: list[str] = []

    def _fixture_key(self, attrs: list[tuple[str, str | None]]) -> str | None:
        for name, value in attrs:
            if name == "data-fixture":
                return "" if value is None else value
        return None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if self._suppressed_stack:
            if tag not in HTML_VOID_ELEMENTS:
                self._suppressed_stack.append(tag)
            return
        key = self._fixture_key(attrs)
        if key is None:
            self.parts.append(self.get_starttag_text())
            return
        if key not in self.fixture:
            raise ValueError(f"unknown materialized fixture key: {key}")
        self.parts.append(self.get_starttag_text())
        self.parts.append(escape_html(self.fixture[key], quote=False))
        self._suppressed_stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        if self._suppressed_stack:
            return
        tag = tag.lower()
        key = self._fixture_key(attrs)
        if key is None:
            self.parts.append(self.get_starttag_text())
            return
        if key not in self.fixture:
            raise ValueError(f"unknown materialized fixture key: {key}")
        self.parts.append(_serialized_start_tag(tag, attrs))
        self.parts.append(escape_html(self.fixture[key], quote=False))
        self.parts.append(f"</{tag}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if not self._suppressed_stack:
            self.parts.append(f"</{tag}>")
            return
        if self._suppressed_stack[-1] != tag:
            raise ValueError("cannot materialize cross-nested fixture markup")
        self._suppressed_stack.pop()
        if not self._suppressed_stack:
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if not self._suppressed_stack:
            self.parts.append(data)

    def handle_entityref(self, name):
        if not self._suppressed_stack:
            self.parts.append(f"&{name};")

    def handle_charref(self, name):
        if not self._suppressed_stack:
            self.parts.append(f"&#{name};")

    def handle_comment(self, data):
        if not self._suppressed_stack:
            self.parts.append(f"<!--{data}-->")

    def handle_decl(self, declaration):
        if not self._suppressed_stack:
            self.parts.append(f"<!{declaration}>")

    def handle_pi(self, data):
        if not self._suppressed_stack:
            self.parts.append(f"<?{data}>")

    def unknown_decl(self, data):
        if not self._suppressed_stack:
            self.parts.append(f"<![{data}]>")

    def result(self) -> str:
        self.close()
        if self._suppressed_stack:
            raise ValueError("cannot materialize unclosed fixture markup")
        return "".join(self.parts)


def _materialize_fixture_markup(markup: str, fixture: dict[str, str]) -> str:
    parser = _FixtureMarkupMaterializer(fixture)
    parser.feed(markup)
    return parser.result()


def _artboard_document(manifest: dict, direction: dict) -> str:
    tokens = direction["tokens"]
    content_fixture = manifest["content_fixture"]
    parameter_defaults = {
        parameter["id"]: parameter["default"] for parameter in manifest["parameters"]
    }
    nonce = secrets.token_urlsafe(18)
    fixture_display = {
        key: _display_fixture_value(value)
        for key, value in content_fixture.items()
        if key != "id"
    }
    fixture_json = _json_for_script(fixture_display)
    materialized_markup = _materialize_fixture_markup(
        direction["markup"], fixture_display
    )
    parameter_defaults_json = _json_for_script(parameter_defaults)
    parameter_ids_json = _json_for_script(list(parameter_defaults))
    states_json = _json_for_script(manifest["states"])
    initial_state = manifest["states"][0]

    return f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2311130f'/%3E%3Cpath d='M8 16h16' stroke='%23d7ff4f' stroke-width='4'/%3E%3C/svg%3E">
    <meta
      http-equiv="Content-Security-Policy"
      content="default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; img-src data:; font-src 'none'; connect-src 'none'; media-src 'none'; object-src 'none'; frame-src 'none'; base-uri 'none'; form-action 'none'"
    >
    <title>{escape_html(direction["name"])} · design artboard</title>
    <style>
      :root {{
        --design-accent: {tokens["accent"]};
        --design-surface: {tokens["surface"]};
        --design-text: {tokens["text"]};
        --design-radius: {tokens["radius"]};
        --design-density: {tokens["density"]};
        --design-type-scale: {tokens["type_scale"]};
        color-scheme: dark;
        font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      }}

      * {{ box-sizing: border-box; }}
      html, body {{ min-height: 100%; margin: 0; }}
      body {{
        display: grid;
        min-height: 100vh;
        place-items: center;
        padding: clamp(1rem, 5vw, 4rem);
        background: var(--design-surface);
        color: var(--design-text);
        font-size: calc(1rem * var(--design-type-scale));
      }}
      [data-content-fixture] {{ width: min(100%, 64rem); }}
      main {{ display: grid; gap: 1rem; }}
      p, h1 {{ max-width: 32ch; margin: 0; }}
      p {{ line-height: 1.55; }}
      h1 {{ font-size: clamp(2rem, 8vw, 5rem); line-height: 0.96; letter-spacing: -0.045em; }}
      button {{
        width: fit-content;
        min-height: 2.75rem;
        padding: 0.65rem 1rem;
        border: 0;
        border-radius: var(--design-radius);
        background: var(--design-accent);
        color: var(--design-surface);
        font: inherit;
        font-weight: 760;
      }}
      :focus-visible {{ outline: 3px solid var(--design-accent); outline-offset: 3px; }}
      body[data-state="loading"] [data-content-fixture] {{ opacity: 0.55; }}
      body[data-state="empty"] [data-fixture="body"] {{ opacity: 0.6; }}
      body[data-state="error"] {{ box-shadow: inset 0.4rem 0 #ff6b57; }}
      .reduce-motion *, .reduce-motion *::before, .reduce-motion *::after {{
        scroll-behavior: auto !important;
        transition-duration: 0.001ms !important;
        animation-duration: 0.001ms !important;
        animation-iteration-count: 1 !important;
      }}
      @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{
          scroll-behavior: auto !important;
          transition-duration: 0.001ms !important;
          animation-duration: 0.001ms !important;
          animation-iteration-count: 1 !important;
        }}
      }}
    </style>
  </head>
  <body data-state="{escape_html(initial_state, quote=True)}" data-direction="{direction["id"]}">
    <div data-content-fixture="{direction["content_fixture_id"]}">
      {materialized_markup}
    </div>
    <script nonce="{nonce}">
      (function () {{
        "use strict";
        const fixture = {fixture_json};
        const parameterDefaults = {parameter_defaults_json};
        const parameterIds = new Set({parameter_ids_json});
        const allowedStates = new Set({states_json});

        document.querySelectorAll("[data-fixture]").forEach(function (element) {{
          const key = element.dataset.fixture;
          if (Object.prototype.hasOwnProperty.call(fixture, key)) {{
            const value = fixture[key];
            element.textContent = value == null ? "" : String(value);
          }}
        }});

        function applyParameters(parameters) {{
          Object.keys(parameters).forEach(function (identifier) {{
            if (!parameterIds.has(identifier)) {{
              return;
            }}
            const value = String(parameters[identifier]);
            document.body.setAttribute("data-parameter-" + identifier, value);
            document.documentElement.style.setProperty("--design-" + identifier, value);
          }});
        }}

        applyParameters(parameterDefaults);
        window.addEventListener("message", function (event) {{
          const payload = event.data;
          if (!payload || payload.type !== "design-state") {{
            return;
          }}
          if (allowedStates.has(payload.state)) {{
            document.body.dataset.state = payload.state;
          }}
          document.documentElement.classList.toggle(
            "reduce-motion",
            Boolean(payload.reducedMotion)
          );
          if (payload.parameters && typeof payload.parameters === "object") {{
            applyParameters(payload.parameters);
          }}
        }});
      }})();
    </script>
  </body>
</html>
'''


def _generate_workspace(staging: Path, manifest: dict) -> None:
    (staging / WORKSPACE_MARKER_NAME).write_bytes(WORKSPACE_MARKER_CONTENT)
    for asset_name in STUDIO_ASSETS:
        shutil.copy2(ASSET_DIRECTORY / asset_name, staging / asset_name)

    serialized_manifest = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    (staging / "design-manifest.json").write_text(
        serialized_manifest, encoding="utf-8"
    )
    embedded = (
        "window.DESIGN_BOARD_MANIFEST = "
        + _json_for_script(manifest, indent=2)
        + ";\n"
    )
    (staging / "design-data.js").write_text(embedded, encoding="utf-8")

    artboard_directory = staging / "artboards"
    artboard_directory.mkdir()
    for direction in manifest["directions"]:
        artboard = _artboard_document(manifest, direction)
        (artboard_directory / f"{direction['id']}.html").write_text(
            artboard, encoding="utf-8"
        )


def create_board(
    manifest_path: Path, output_dir: Path, force: bool = False
) -> Path:
    """Validate *manifest_path* and atomically generate a local design board."""
    manifest = load_manifest(Path(manifest_path))
    errors = validate_manifest(manifest)
    if errors:
        details = "\n".join(f"- {error}" for error in errors)
        raise ValueError(f"invalid design manifest:\n{details}")

    missing_assets = [
        name for name in STUDIO_ASSETS if not (ASSET_DIRECTORY / name).is_file()
    ]
    if missing_assets:
        raise FileNotFoundError(
            "missing Artboard Studio assets: " + ", ".join(missing_assets)
        )

    requested_destination = Path(output_dir).expanduser()
    if not requested_destination.is_absolute():
        requested_destination = requested_destination.absolute()
    destination = requested_destination.resolve()
    destination_identity = _check_destination(destination, force)
    destination.parent.mkdir(parents=True, exist_ok=True)

    staging = Path(
        tempfile.mkdtemp(prefix=f".{destination.name}.tmp-", dir=destination.parent)
    )
    backup_container = None
    backup_destination = None
    try:
        _generate_workspace(staging, manifest)
        if destination.exists():
            current_identity = _check_destination(destination, force)
            if current_identity != destination_identity:
                raise ValueError(
                    f"destination changed during generation: {destination}"
                )
            backup_container = Path(
                tempfile.mkdtemp(
                    prefix=f".{destination.name}.backup-", dir=destination.parent
                )
            )
            backup_destination = backup_container / "previous"
            os.replace(destination, backup_destination)
        try:
            os.replace(staging, destination)
        except BaseException as install_error:
            if backup_destination is not None and backup_destination.exists():
                if destination.exists() or destination.is_symlink():
                    raise RuntimeError(
                        "replacement failed; previous board is preserved at "
                        f"{backup_destination}"
                    ) from install_error
                try:
                    os.replace(backup_destination, destination)
                except OSError as restore_error:
                    raise RuntimeError(
                        "replacement and rollback failed; previous board is preserved at "
                        f"{backup_destination}"
                    ) from restore_error
            raise
        if backup_container is not None:
            shutil.rmtree(backup_container)
            backup_container = None
    finally:
        if staging.exists():
            shutil.rmtree(staging)
        if backup_container is not None and backup_container.exists():
            if backup_destination is None or not backup_destination.exists():
                backup_container.rmdir()

    return requested_destination / "index.html"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate a local Artboard Studio workspace."
    )
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--force", action="store_true")
    arguments = parser.parse_args(argv)

    try:
        index = create_board(arguments.manifest, arguments.output, arguments.force)
    except (OSError, ValueError) as error:
        print(f"Unable to create design board: {error}", file=sys.stderr)
        return 1

    print(index.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
