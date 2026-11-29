"""Small standard-library server for the polyurethane structure explorer."""

from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from jsonschema import Draft202012Validator


CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
}
WEB_ASSETS = frozenset({"index.html", "styles.css", "app.js", "web_logic.mjs"})
DEFAULT_MODEL_CARD_PATH = Path("artifacts/polly-tg-model-card.json")
DEFAULT_PALS_EVIDENCE_PATH = Path("artifacts/polly-pals-evidence.json")
DEFAULT_VALIDATION_STATUS_PATH = Path("research/scientific-validation-status.json")
DEFAULT_MD_OPENINGS_PATH = Path("artifacts/md-full-ramp-openings.json")
MODEL_CARD_DATA_ROUTE = "/data/polly-tg-model-card.json"
PALS_EVIDENCE_DATA_ROUTE = "/data/polly-pals-evidence.json"
VALIDATION_STATUS_DATA_ROUTE = "/data/scientific-validation-status.json"
MD_OPENINGS_DATA_ROUTE = "/data/md-full-ramp-openings.json"
MODEL_CARD_SCHEMA = "polly-tg-model-card.schema.json"
PALS_EVIDENCE_SCHEMA = "polly-pals-evidence.schema.json"
VALIDATION_STATUS_SCHEMA = "scientific-validation-status.schema.json"
MD_OPENINGS_SCHEMA = "md-full-ramp-openings.schema.json"


def validate_bundled_artifact(value: Any, schema_name: str, source: Path) -> None:
    """Run the packaged JSON Schema and report the first actionable error."""

    schema_text = files("window_light_polymer").joinpath("schemas", schema_name).read_text(encoding="utf-8")
    schema = json.loads(schema_text)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(value), key=lambda error: list(error.absolute_path))
    if errors:
        error = errors[0]
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        raise ValueError(f"Artifact schema validation failed for {source} at {location}: {error.message}")


def health_payload(
    model_ready: bool = False,
    pals_evidence_ready: bool = False,
    md_openings_ready: bool = False,
) -> dict[str, Any]:
    """Return a small, stable readiness record for local preview tooling."""

    return {
        "ready": True,
        "service": "Window Light Polymer",
        "guide": "Polly",
        "mode": "educational structure explorer",
        "model_ready": model_ready,
        "pals_evidence_ready": pals_evidence_ready,
        "md_openings_ready": md_openings_ready,
    }


def resolve_asset(path: str) -> str | None:
    """Map an HTTP path to a packaged asset without permitting traversal."""

    parsed_path = urlparse(path).path
    asset_name = "index.html" if parsed_path in ("/", "/index.html") else parsed_path.lstrip("/")
    return asset_name if asset_name in WEB_ASSETS else None


def load_model_card(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load model card {path}: {exc}") from exc
    validate_bundled_artifact(value, MODEL_CARD_SCHEMA, path)
    return value


def load_pals_evidence(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load PALS evidence {path}: {exc}") from exc
    validate_bundled_artifact(value, PALS_EVIDENCE_SCHEMA, path)
    return value


def load_validation_status(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load scientific validation status {path}: {exc}") from exc
    validate_bundled_artifact(value, VALIDATION_STATUS_SCHEMA, path)
    return value


def load_md_openings(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load MD openings artifact {path}: {exc}") from exc
    validate_bundled_artifact(value, MD_OPENINGS_SCHEMA, path)
    return value


def make_handler(
    model_card_path: Path | None = DEFAULT_MODEL_CARD_PATH,
    pals_evidence_path: Path | None = DEFAULT_PALS_EVIDENCE_PATH,
    validation_status_path: Path | None = DEFAULT_VALIDATION_STATUS_PATH,
    md_openings_path: Path | None = DEFAULT_MD_OPENINGS_PATH,
):
    web_root = files("window_light_polymer").joinpath("web")
    model_card = load_model_card(model_card_path)
    pals_evidence = load_pals_evidence(pals_evidence_path)
    validation_status = load_validation_status(validation_status_path)
    md_openings = load_md_openings(md_openings_path)

    class Handler(BaseHTTPRequestHandler):
        server_version = "WindowLightPolymer/0.1"

        def send_json(self, value: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
            body = json.dumps(value).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            path = urlparse(self.path).path
            if path == "/favicon.ico":
                self.send_response(HTTPStatus.NO_CONTENT)
                self.end_headers()
                return
            if path == MODEL_CARD_DATA_ROUTE:
                if model_card is None:
                    self.send_json(
                        {"error": "Bundled model card unavailable. Run window-light-polymer-train."},
                        HTTPStatus.SERVICE_UNAVAILABLE,
                    )
                else:
                    self.send_json(model_card)
                return
            if path == PALS_EVIDENCE_DATA_ROUTE:
                if pals_evidence is None:
                    self.send_json(
                        {"error": "Bundled PALS evidence unavailable. Run window-light-polymer-literature-proxy."},
                        HTTPStatus.SERVICE_UNAVAILABLE,
                    )
                else:
                    self.send_json(pals_evidence)
                return
            if path == VALIDATION_STATUS_DATA_ROUTE:
                if validation_status is None:
                    self.send_json(
                        {"error": "Scientific validation status unavailable."},
                        HTTPStatus.SERVICE_UNAVAILABLE,
                    )
                else:
                    self.send_json(validation_status)
                return
            if path == MD_OPENINGS_DATA_ROUTE:
                if md_openings is None:
                    self.send_json(
                        {"error": "MD connected-opening artifact unavailable."},
                        HTTPStatus.SERVICE_UNAVAILABLE,
                    )
                else:
                    self.send_json(md_openings)
                return
            if path == "/api/health":
                self.send_json(health_payload(
                    model_card is not None,
                    pals_evidence is not None,
                    md_openings is not None,
                ))
                return
            if path == "/api/model-card":
                if model_card is None:
                    self.send_json(
                        {"error": "Model card unavailable. Run window-light-polymer-train."},
                        HTTPStatus.SERVICE_UNAVAILABLE,
                    )
                else:
                    self.send_json(model_card)
                return
            if path == "/api/pals-evidence":
                if pals_evidence is None:
                    self.send_json(
                        {"error": "PALS evidence unavailable. Run window-light-polymer-literature-proxy."},
                        HTTPStatus.SERVICE_UNAVAILABLE,
                    )
                else:
                    self.send_json(pals_evidence)
                return
            if path == "/api/md-openings":
                if md_openings is None:
                    self.send_json(
                        {"error": "MD connected-opening artifact unavailable."},
                        HTTPStatus.SERVICE_UNAVAILABLE,
                    )
                else:
                    self.send_json(md_openings)
                return

            asset_name = resolve_asset(path)
            if asset_name is None:
                self.send_error(HTTPStatus.NOT_FOUND)
                return

            body = web_root.joinpath(asset_name).read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", CONTENT_TYPES[Path(asset_name).suffix])
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(body)

    return Handler


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Serve the Window Light Polymer explorer.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4175)
    parser.add_argument("--model-card", type=Path, default=DEFAULT_MODEL_CARD_PATH)
    parser.add_argument("--pals-evidence", type=Path, default=DEFAULT_PALS_EVIDENCE_PATH)
    parser.add_argument("--validation-status", type=Path, default=DEFAULT_VALIDATION_STATUS_PATH)
    parser.add_argument("--md-openings", type=Path, default=DEFAULT_MD_OPENINGS_PATH)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    server = ThreadingHTTPServer(
        (args.host, args.port),
        make_handler(args.model_card, args.pals_evidence, args.validation_status, args.md_openings),
    )
    print(f"Window Light Polymer: http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
