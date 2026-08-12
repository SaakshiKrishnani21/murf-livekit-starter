"""
Tiny local dashboard for Day 7 escalations.

Run it with:

    python src/escalation_dashboard.py

Then open http://localhost:8787 in a browser. It reads directly
from data/escalations.db, so it always reflects what the agent has
created — no extra services required.

Uses only the Python standard library on purpose, so there is
nothing extra to install just to see the queue.
"""

import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from escalation_store import DB_PATH, init_db, list_escalations, set_status

PORT = 8787


def _set_status(reference_id: str, status: str) -> None:
    set_status(reference_id, status)


def _fetch_all() -> list[dict]:
    return list_escalations()


def _render(rows: list[dict]) -> str:
    open_count = sum(1 for r in rows if r["status"] == "open")

    body_rows = ""
    for r in rows:
        badge = "🟢 open" if r["status"] == "open" else "⚪ resolved"
        urgency_color = {
            "high": "#d1453b",
            "medium": "#c98a1f",
            "low": "#3b8f4f",
        }.get(r["urgency"], "#555")

        action = (
            f'<form method="POST" action="/resolve">'
            f'<input type="hidden" name="reference_id" value="{html.escape(r["reference_id"])}">'
            f'<button type="submit">Mark resolved</button></form>'
            if r["status"] == "open"
            else "—"
        )

        body_rows += f"""
        <tr>
            <td><code>{html.escape(r['reference_id'])}</code></td>
            <td>{badge}</td>
            <td style="color:{urgency_color};font-weight:600">{html.escape(r['urgency'])}</td>
            <td>{html.escape(r['reason_category'])}</td>
            <td>{html.escape(r['caller_name'])}</td>
            <td>{html.escape(r['caller_language'])}</td>
            <td>{html.escape(r['preferred_contact'])}</td>
            <td>{html.escape(r['what_happened'])}</td>
            <td>{html.escape(r['what_agent_checked'])}</td>
            <td>{html.escape(r['created_at'])}</td>
            <td>{action}</td>
        </tr>
        """

    return f"""
    <html>
    <head>
        <title>Saathi — Human Help Queue</title>
        <meta http-equiv="refresh" content="15">
        <style>
            body {{ font-family: -apple-system, Arial, sans-serif; margin: 32px; background: #fafafa; }}
            h1 {{ margin-bottom: 4px; }}
            .sub {{ color: #666; margin-bottom: 24px; }}
            table {{ border-collapse: collapse; width: 100%; background: white; }}
            th, td {{ border: 1px solid #e0e0e0; padding: 8px 10px; font-size: 13px; text-align: left; vertical-align: top; }}
            th {{ background: #f0f0f0; }}
            button {{ cursor: pointer; }}
        </style>
    </head>
    <body>
        <h1>🚩 Human Help Queue</h1>
        <div class="sub">{open_count} open request(s) · auto-refreshes every 15s</div>
        <table>
            <tr>
                <th>Reference ID</th><th>Status</th><th>Urgency</th><th>Reason</th>
                <th>Caller</th><th>Language</th><th>Preferred contact</th>
                <th>What happened</th><th>What was checked</th><th>Created</th><th></th>
            </tr>
            {body_rows}
        </table>
    </body>
    </html>
    """


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlparse(self.path).path != "/":
            self.send_response(404)
            self.end_headers()
            return

        rows = _fetch_all()
        page = _render(rows)

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode("utf-8"))

    def do_POST(self):
        if urlparse(self.path).path != "/resolve":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        params = parse_qs(body)
        reference_id = params.get("reference_id", [""])[0]

        if reference_id:
            _set_status(reference_id, "resolved")

        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def log_message(self, format, *args):
        # Quiet down default request logging.
        pass


if __name__ == "__main__":
    init_db()
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Escalation dashboard running at http://localhost:{PORT}")
    server.serve_forever()