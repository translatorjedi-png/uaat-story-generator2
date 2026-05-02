"""
Vercel Serverless Function: /api/generate
==========================================
HTTP-Endpoint, der ein Event-Story-Bild (1080x1920 PNG) erzeugt.

POST /api/generate
Content-Type: application/json
Body:
{
  "title_uk":   "...",
  "title_de":   "...",
  "date_str":   "22. April 2026",
  "date_uk":    "22 квітня 2026",
  "time_str":   "18:00",
  "address":    "...",
  "organizer":  "...",
  "format":     "Офлайн",
  "recurrence": "",
  "price_str":  "Безкоштовно",
  "poster_url": "https://wix-media-url..."
}

Response:
- 200: PNG-Bytes (Content-Type: image/png)
- 400: JSON mit "error" bei ungueltigem Input
- 500: JSON mit "error" bei interner Stoerung

CORS: erlaubt fuer Wix-Domains (.wixsite.com, .wix.com, .uaat.org).
"""

from http.server import BaseHTTPRequestHandler
import json
import sys
import os
from io import BytesIO

# Modul-Pfad fuer Vercel sicherstellen
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from story_generator import build_event_story, _load_poster


ALLOWED_ORIGINS_PREFIXES = (
    "https://www.uaat.org",
    "https://uaat.org",
    "https://manage.wix.com",
    "https://editor.wix.com",
)


def _is_allowed_origin(origin):
    if not origin:
        return False
    return any(origin.startswith(p) for p in ALLOWED_ORIGINS_PREFIXES) \
        or origin.endswith(".wixsite.com") \
        or origin.endswith(".wix.com")


class handler(BaseHTTPRequestHandler):

    def _send_cors_headers(self):
        origin = self.headers.get("Origin", "")
        if _is_allowed_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-UAAT-Token")
            self.send_header("Access-Control-Max-Age", "86400")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def _send_json_error(self, status, message):
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"error": message}).encode("utf-8"))

    def do_POST(self):
        # Optional: einfacher Token-Schutz, damit nicht jeder die Funktion aufrufen kann
        expected_token = os.environ.get("UAAT_API_TOKEN", "").strip()
        if expected_token:
            provided = self.headers.get("X-UAAT-Token", "").strip()
            if provided != expected_token:
                return self._send_json_error(401, "unauthorized")

        # Body lesen
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw    = self.rfile.read(length).decode("utf-8") if length else "{}"
            data   = json.loads(raw)
        except Exception as e:
            return self._send_json_error(400, f"invalid json: {e}")

        poster_url = (data.get("poster_url") or "").strip()
        if not poster_url:
            return self._send_json_error(400, "poster_url ist Pflicht")

        if not (data.get("title_uk") or "").strip():
            return self._send_json_error(400, "title_uk ist Pflicht")

        # Plakat laden
        try:
            poster = _load_poster(poster_url)
        except Exception as e:
            return self._send_json_error(400, f"poster konnte nicht geladen werden: {e}")

        # Story erzeugen
        try:
            img = build_event_story(data, poster)
        except Exception as e:
            return self._send_json_error(500, f"story-generierung fehlgeschlagen: {e}")

        # Als PNG-Bytes zurueckschicken
        buf = BytesIO()
        img.save(buf, "PNG", optimize=True)
        png_bytes = buf.getvalue()

        self.send_response(200)
        self._send_cors_headers()
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(png_bytes)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(png_bytes)
