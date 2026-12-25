#!/usr/bin/env python3
"""Render mobile-legible 1280x640 GitHub Social Preview via headless Chrome.

Zero third-party Python dependencies. Verifies exact (1280, 640) PNG dimensions.
"""

from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PNG = REPO_ROOT / "docs" / "assets" / "agent-career-kit-social-preview.png"

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
    "chromium-browser",
]

HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1280px;
    height: 640px;
    overflow: hidden;
    background: #0B1220;
    color: #F8FAFC;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", system-ui, sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  .canvas {
    width: 1280px;
    height: 640px;
    padding: 54px 56px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    background:
      radial-gradient(820px 420px at 88% 8%, rgba(56, 189, 248, 0.10), transparent 65%),
      radial-gradient(640px 360px at 10% 100%, rgba(16, 185, 129, 0.08), transparent 65%),
      #0B1220;
  }
  .top {
    display: flex;
    flex-direction: column;
    gap: 20px;
  }
  .eyebrow-row {
    display: flex;
    align-items: center;
  }
  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 12px;
    padding: 10px 20px;
    border-radius: 999px;
    background: #131D31;
    border: 1.5px solid #26344D;
    color: #38BDF8;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    line-height: 1;
  }
  .dot {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: #10B981;
    display: inline-block;
  }
  h1 {
    font-size: 92px;
    font-weight: 800;
    letter-spacing: -0.035em;
    line-height: 1.02;
    color: #F8FAFC;
  }
  .subtitle {
    font-size: 34px;
    font-weight: 500;
    line-height: 1.25;
    color: #CBD5E1;
    letter-spacing: -0.01em;
  }
  .cards {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 22px;
  }
  .card {
    background: #131D31;
    border: 1.5px solid #26344D;
    border-radius: 18px;
    padding: 26px 24px 28px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    position: relative;
    overflow: hidden;
  }
  .card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 5px;
    background: #10B981;
  }
  .card.sky::before {
    background: #38BDF8;
  }
  .card-title {
    font-size: 34px;
    font-weight: 800;
    letter-spacing: -0.025em;
    line-height: 1.15;
    color: #F8FAFC;
    white-space: nowrap;
  }
  .card-sub {
    font-size: 23px;
    font-weight: 500;
    line-height: 1.25;
    color: #94A3B8;
  }
</style>
</head>
<body>
  <div class="canvas">
    <div class="top">
      <div class="eyebrow-row">
        <span class="eyebrow">
          <span class="dot"></span>
          OPEN-SOURCE &middot; AGENT-FIRST &middot; ANY PROFESSION
        </span>
      </div>
      <h1>agent-career-kit</h1>
      <p class="subtitle">Paste the repo into any AI agent. Land your next role.</p>
    </div>

    <div class="cards">
      <div class="card">
        <div class="card-title">12-Phase Interview</div>
        <div class="card-sub">Adapts to any career</div>
      </div>
      <div class="card sky">
        <div class="card-title">ATS-Safe CVs</div>
        <div class="card-sub">Zero-install PDF &amp; RTL</div>
      </div>
      <div class="card">
        <div class="card-title">1-Command Tracker</div>
        <div class="card-sub">100% Local &amp; Private</div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def find_chrome() -> str:
    for cand in CHROME_CANDIDATES:
        if Path(cand).is_file():
            return cand
        resolved = shutil.which(cand)
        if resolved:
            return resolved
    raise FileNotFoundError("Could not find Chrome/Edge executable for headless screenshot.")


def read_png_size(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG file: {path}")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def main() -> int:
    chrome = find_chrome()
    OUTPUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "social-preview.html"
        html_path.write_text(HTML_TEMPLATE, encoding="utf-8")
        file_url = html_path.resolve().as_uri()
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            "--window-size=1280,640",
            f"--screenshot={OUTPUT_PNG}",
            file_url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if res.returncode != 0 or not OUTPUT_PNG.is_file():
            print(f"Chrome failed (rc={res.returncode}): {res.stderr}", file=sys.stderr)
            return 1

    size = read_png_size(OUTPUT_PNG)
    assert size == (1280, 640), f"Expected (1280, 640), got {size}"
    print(f"Rendered {OUTPUT_PNG} ({size[0]}x{size[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
