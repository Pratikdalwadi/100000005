from __future__ import annotations

import cgi
import html
import io
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Optional

LATEST_OUTPUT: Optional[str] = None
LATEST_FILENAME = "encoded_spreadsheet.txt"


def load_dataframe(file_name: str, file_bytes: bytes):
    if file_name.endswith(".csv"):
        try:
            import pandas as pd

            return pd.read_csv(io.BytesIO(file_bytes))
        except Exception:
            import csv

            text = file_bytes.decode("utf-8", errors="replace").splitlines()
            reader = csv.DictReader(text)
            return list(reader)

    if file_name.endswith((".xls", ".xlsx")):
        try:
            import pandas as pd

            return pd.read_excel(io.BytesIO(file_bytes))
        except Exception as exc:
            raise ValueError(
                "Excel support requires pandas + openpyxl installed."
            ) from exc

    raise ValueError("Unsupported file type. Upload CSV or XLSX.")


def encode_dataframe(dataframe, neighborhood_distance: int) -> str:
    try:
        from spreadsheet_llm_encoder.encoder import SpreadsheetLLMEncoder
    except ImportError as exc:
        raise RuntimeError(
            "The spreadsheet_llm_encoder package is not installed."
        ) from exc

    encoder = SpreadsheetLLMEncoder(
        dataframe=dataframe,
        neighborhood_distance=neighborhood_distance,
    )

    return "\n".join(encoder.encode_iter())


def render_page(message: str = "", output: str | None = None) -> bytes:
    escaped_message = html.escape(message)
    preview_section = ""

    if output is not None:
        preview_section = f"""
        <section class=\"card\">
          <h2>Encoded output</h2>
          <textarea rows=10 readonly>{html.escape(output[:5000])}</textarea>
          <a class=\"button\" href=\"/download\">Download encoded file</a>
        </section>
        """

    page = f"""
    <!doctype html>
    <html lang=\"en\">
    <head>
      <meta charset=\"utf-8\" />
      <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
      <title>Spreadsheet LLM Encoder</title>
      <style>
        body {{ font-family: Arial, sans-serif; margin: 0; background: #f7f7fb; }}
        header {{ background: #2e3a59; color: white; padding: 20px 32px; }}
        main {{ padding: 24px 32px; }}
        .card {{ background: white; border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 4px 14px rgba(0,0,0,0.06); }}
        label {{ display: block; margin-bottom: 8px; font-weight: 600; }}
        input[type=file], input[type=number] {{ width: 100%; padding: 8px; margin-bottom: 12px; }}
        .button {{ display: inline-block; background: #4f6bed; color: white; padding: 10px 16px; border-radius: 6px; text-decoration: none; border: none; cursor: pointer; }}
        textarea {{ width: 100%; margin-top: 12px; }}
        .message {{ color: #d14343; margin-top: 8px; }}
      </style>
    </head>
    <body>
      <header>
        <h1>📊 Spreadsheet LLM Encoder</h1>
        <p>Upload a CSV or Excel file and generate encoded rows.</p>
      </header>
      <main>
        <section class=\"card\">
          <form method=\"POST\" enctype=\"multipart/form-data\" action=\"/encode\">
            <label for=\"file\">Spreadsheet</label>
            <input id=\"file\" name=\"file\" type=\"file\" accept=\".csv,.xls,.xlsx\" required />
            <label for=\"k\">Neighborhood distance (k)</label>
            <input id=\"k\" name=\"k\" type=\"number\" min=\"1\" max=\"50\" value=\"10\" required />
            <button class=\"button\" type=\"submit\">Encode</button>
            {f'<div class="message">{escaped_message}</div>' if message else ''}
          </form>
        </section>
        {preview_section}
      </main>
    </body>
    </html>
    """
    return page.encode("utf-8")


class EncoderHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.respond_html(render_page())
            return
        if self.path == "/download":
            self.respond_download()
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_POST(self):
        if self.path != "/encode":
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return

        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": self.headers.get("Content-Type"),
            },
        )

        upload = form.getfirst("file")
        file_item = form["file"] if "file" in form else None
        k_value = form.getfirst("k", "10")

        if not file_item or not getattr(file_item, "file", None):
            self.respond_html(render_page("Please upload a file."))
            return

        try:
            neighborhood_distance = int(k_value)
        except ValueError:
            self.respond_html(render_page("Neighborhood distance must be a number."))
            return

        file_name = Path(file_item.filename or "uploaded.csv").name
        file_bytes = file_item.file.read()

        try:
            dataframe = load_dataframe(file_name, file_bytes)
            output = encode_dataframe(dataframe, neighborhood_distance)
        except Exception as exc:
            self.respond_html(render_page(str(exc)))
            return

        global LATEST_OUTPUT
        LATEST_OUTPUT = output

        self.respond_html(render_page("", output))

    def respond_html(self, payload: bytes):
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def respond_download(self):
        if not LATEST_OUTPUT:
            self.respond_html(render_page("No encoded output available yet."))
            return

        payload = LATEST_OUTPUT.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header(
            "Content-Disposition", f"attachment; filename={LATEST_FILENAME}"
        )
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8501), EncoderHandler)
    print("Serving on http://0.0.0.0:8501")
    server.serve_forever()
