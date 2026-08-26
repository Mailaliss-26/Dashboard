"""
Deployment Pulse
-----------------
A tiny Flask app used to visually prove an end-to-end deployment:
  Local build -> Docker image -> Amazon ECR -> EC2 (inside a VPC) -> Nginx reverse proxy

It shows live container metadata (hostname/container id, uptime,
request count, server time) so that during a demo/viva you can hit
refresh and clearly show it is being served by a real running
container behind Nginx, not a static page.
"""

import socket
import time
from datetime import datetime, timezone

from flask import Flask, jsonify

app = Flask(__name__)

START_TIME = time.time()
REQUEST_COUNT = 0


def uptime_string():
    seconds = int(time.time() - START_TIME)
    h, remainder = divmod(seconds, 3600)
    m, s = divmod(remainder, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


@app.route("/")
def home():
    global REQUEST_COUNT
    REQUEST_COUNT += 1

    hostname = socket.gethostname()  # == container ID in Docker
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <title>Deployment Pulse</title>
      <style>
        * {{ box-sizing: border-box; }}
        body {{
          margin: 0;
          min-height: 100vh;
          display: flex;
          align-items: center;
          justify-content: center;
          font-family: 'Segoe UI', system-ui, sans-serif;
          background: radial-gradient(circle at top left, #1f2937, #0b0f19 70%);
          color: #e5e7eb;
        }}
        .card {{
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 16px;
          padding: 40px 48px;
          max-width: 560px;
          width: 90%;
          box-shadow: 0 20px 60px rgba(0,0,0,0.4);
          backdrop-filter: blur(6px);
        }}
        h1 {{
          margin: 0 0 4px;
          font-size: 28px;
          background: linear-gradient(90deg,#38bdf8,#a78bfa);
          -webkit-background-clip: text;
          background-clip: text;
          color: transparent;
        }}
        .sub {{ color:#9ca3af; margin-bottom:28px; font-size:14px; }}
        .row {{
          display:flex; justify-content:space-between;
          padding:10px 0; border-bottom:1px solid rgba(255,255,255,0.06);
          font-size:14px;
        }}
        .row:last-child {{ border-bottom:none; }}
        .label {{ color:#9ca3af; }}
        .value {{ color:#f9fafb; font-weight:600; text-align:right; }}
        .pill {{
          display:inline-block; padding:3px 10px; border-radius:999px;
          background:rgba(34,197,94,0.15); color:#4ade80; font-size:12px;
          font-weight:600; letter-spacing:.5px;
        }}
        .footer {{ margin-top:24px; font-size:12px; color:#6b7280; text-align:center; }}
      </style>
    </head>
    <body>
      <div class="card">
        <span class="pill">● LIVE</span>
        <h1>Deployment Pulse</h1>
        <div class="sub">Docker &rarr; ECR &rarr; EC2 (VPC) &rarr; Nginx reverse proxy</div>

        <div class="row"><span class="label">Container / Host</span><span class="value">{hostname}</span></div>
        <div class="row"><span class="label">Server Time (UTC)</span><span class="value">{now}</span></div>
        <div class="row"><span class="label">Container Uptime</span><span class="value">{uptime_string()}</span></div>
        <div class="row"><span class="label">Requests Served</span><span class="value">{REQUEST_COUNT}</span></div>
        <div class="row"><span class="label">Environment</span><span class="value">Production (EC2 inside VPC)</span></div>

        <div class="footer">Refresh the page — the hostname stays fixed to this container,<br>
        the uptime keeps climbing, and the request count keeps growing.</div>
      </div>
    </body>
    </html>
    """
    return html


@app.route("/health")
def health():
    """Health check endpoint - used by Nginx / load balancer / CI smoke test."""
    return jsonify(status="healthy", uptime=uptime_string(), hostname=socket.gethostname())


@app.route("/api/info")
def api_info():
    """JSON version of the same data, handy for curl demos."""
    return jsonify(
        hostname=socket.gethostname(),
        uptime=uptime_string(),
        requests_served=REQUEST_COUNT,
        server_time_utc=datetime.now(timezone.utc).isoformat(),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
