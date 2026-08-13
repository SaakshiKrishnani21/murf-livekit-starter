"""
Tiny local dashboard for Day 8 call analytics.

Run it with:

    uv run python src/calls_dashboard.py

Then open http://localhost:8788 in a browser. It reads directly
from data/calls.db, so it always reflects real calls made by the
agent (browser or SIP) — no extra services required, nothing
hardcoded.

Uses only the Python standard library on purpose, so there is
nothing extra to install just to see the numbers.

Privacy (Step 6): this page only ever shows a call type, a topic
name, a status, and timestamps. It never shows names, phone
numbers, or conversation content — see calls_store.py.
"""

import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

from calls_store import init_db, list_calls, summary

PORT = 8788


def _render(stats: dict, rows: list[dict]) -> str:
    body_rows = ""
    for r in rows:
        badge = {
            "success": "🟢 success",
            "failed": "🔴 failed",
            "in_progress": "🟡 in progress",
        }.get(r["status"], r["status"])

        body_rows += f"""
        <tr>
            <td><code>{html.escape(r['call_id'][:10])}</code></td>
            <td>{html.escape(r['call_type'] or '')}</td>
            <td>{badge}</td>
            <td>{html.escape(r['outcome_reason'] or '—')}</td>
            <td>{html.escape(r['topic'] or '—')}</td>
            <td>{html.escape(r['started_at'] or '')}</td>
            <td>{html.escape(r['ended_at'] or '—')}</td>
        </tr>
        """

    return f"""
    <html>
    <head>
        <meta charset="utf-8">
        <title>Saathi — Call Analytics</title>
        <meta http-equiv="refresh" content="10">
        <style>
            body {{ font-family: -apple-system, Arial, sans-serif; margin: 32px; background: #fafafa; }}
            h1 {{ margin-bottom: 4px; }}
            .sub {{ color: #666; margin-bottom: 24px; }}
            .stats {{ display: flex; gap: 16px; margin-bottom: 32px; }}
            .stat {{
                background: white; border: 1px solid #e0e0e0; border-radius: 10px;
                padding: 20px 28px; min-width: 140px;
            }}
            .stat .num {{ font-size: 36px; font-weight: 700; }}
            .stat .label {{ color: #666; font-size: 13px; margin-top: 4px; }}
            .stat.success .num {{ color: #3b8f4f; }}
            .stat.failed .num {{ color: #d1453b; }}
            table {{ border-collapse: collapse; width: 100%; background: white; }}
            th, td {{ border: 1px solid #e0e0e0; padding: 8px 10px; font-size: 13px; text-align: left; vertical-align: top; }}
            th {{ background: #f0f0f0; }}
        </style>
    </head>
    <body>
        <h1>📊 Call Analytics</h1>
        <div class="sub">Success = the learner completed a quiz exercise during the call · auto-refreshes every 10s</div>
        <div class="stats">
            <div class="stat">
                <div class="num">{stats['total_calls']}</div>
                <div class="label">Total calls</div>
            </div>
            <div class="stat success">
                <div class="num">{stats['successful_calls']}</div>
                <div class="label">Successful calls</div>
            </div>
            <div class="stat failed">
                <div class="num">{stats['failed_calls']}</div>
                <div class="label">Failed calls</div>
            </div>
        </div>
        <table>
            <tr>
                <th>Call ID</th><th>Type</th><th>Status</th><th>Reason</th>
                <th>Topic</th><th>Started</th><th>Ended</th>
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

        stats = summary()
        rows = list_calls()
        page = _render(stats, rows)

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode("utf-8"))

    def log_message(self, format, *args):
        # Quiet down default request logging.
        pass


if __name__ == "__main__":
    init_db()
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Call analytics dashboard running at http://localhost:{PORT}")
    server.serve_forever()