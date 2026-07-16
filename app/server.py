from __future__ import annotations

import json
import mimetypes
from email.parser import BytesParser
from email.policy import default
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from app.dashboard_service import analyze_files, get_ai_status, get_dashboard_data

ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "app" / "static"


class PMORequestHandler(BaseHTTPRequestHandler):
    server_version = "PMOAssistant/0.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/dashboard":
            self.send_json(get_dashboard_data())
            return

        if parsed.path == "/api/ai-status":
            self.send_json(get_ai_status())
            return

        if parsed.path in {"/", "/index.html"}:
            self.serve_static("index.html", "text/html; charset=utf-8")
            return

        if parsed.path == "/styles.css":
            self.serve_static("styles.css", "text/css; charset=utf-8")
            return

        if parsed.path == "/app.js":
            self.serve_static("app.js", "application/javascript; charset=utf-8")
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/analyze":
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        content_type = self.headers.get("Content-Type", "")
        body = self.rfile.read(content_length)

        if "multipart/form-data" not in content_type:
            self.send_json({"error": "Expected multipart/form-data request."}, status=HTTPStatus.BAD_REQUEST)
            return

        fields = self.parse_multipart(content_type, body)
        weekly = fields.get("weeklyTracker")
        contract = fields.get("contractTracker")

        if not weekly or not contract:
            self.send_json(
                {"error": "Please upload both the weekly tracker PPTX and the contract tracker Excel file."},
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        try:
            dashboard = analyze_files(
                weekly_tracker_bytes=weekly["content"],
                contract_tracker_bytes=contract["content"],
                weekly_name=weekly["filename"],
                contract_name=contract["filename"],
            )
        except Exception as exc:  # noqa: BLE001
            self.send_json({"error": f"Failed to analyze uploaded files: {exc}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        self.send_json(dashboard)

    def parse_multipart(self, content_type: str, body: bytes) -> dict:
        message = BytesParser(policy=default).parsebytes(
            f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8") + body
        )

        fields: dict = {}
        for part in message.iter_parts():
            if part.get_content_disposition() != "form-data":
                continue
            name = part.get_param("name", header="content-disposition")
            if not name:
                continue
            fields[name] = {
                "filename": part.get_filename() or "",
                "content": part.get_payload(decode=True) or b"",
            }
        return fields

    def serve_static(self, filename: str, content_type: str | None = None) -> None:
        path = STATIC_DIR / filename
        if not path.exists():
            self.send_error(HTTPStatus.NOT_FOUND, "Static asset not found")
            return

        content = path.read_bytes()
        mime = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    httpd = ThreadingHTTPServer((host, port), PMORequestHandler)
    print(f"PMO AI Assistant running at http://{host}:{port}")
    httpd.serve_forever()


if __name__ == "__main__":
    import os
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    run_server(host=host, port=port)
