"""
End-to-end funnel test runner

Renders multiple variants + scores them on attention/engagement/memory.

Usage:
    # Test current landing page
    python test_funnel.py --url file:///Users/darqlabs/claude-skills-bundle/landing-page/index.html

    # Test multiple variants
    python test_funnel.py --variants hero_a.html hero_b.html hero_c.html --output-dir ./tests/run1

    # Test with TRIBE v2 (requires GPU)
    python test_funnel.py --url ... --tribe
"""

import sys
import os
import subprocess
import argparse
import json
from pathlib import Path
from datetime import datetime
import asyncio


PYTHON = "python3"

def render_variants(urls, output_dir, width=1200, height=800, full_page=True, selector=None):
    """Use screenshot.py to render each variant."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    cmd = [PYTHON, "screenshot.py", "--variants"] + urls + ["--output-dir", output_dir, "--width", str(width), "--height", str(height)]
    if not full_page:
        cmd.append("--viewport")
    if selector:
        cmd.extend(["--selector", selector])
    subprocess.run(cmd, check=True)


def score_variants(output_dir, use_tribe=False, use_heuristic=False):
    """Use score.py to score the rendered variants."""
    cmd = [PYTHON, "score.py", "--dir", output_dir, "--report"]
    if use_tribe:
        cmd.append("--tribe")
    elif use_heuristic:
        cmd.append("--heuristic")
    save_path = f"{output_dir}/report.json"
    cmd.extend(["--save", save_path])
    subprocess.run(cmd, check=True)
    return save_path


def generate_html_report(output_dir):
    """Generate a visual HTML report comparing variants."""
    report_path = f"{output_dir}/report.json"
    if not Path(report_path).exists():
        return None

    data = json.loads(Path(report_path).read_text())
    scores = data["scores"]
    winner = data["winner"]

    # Sort by composite
    scores.sort(key=lambda x: -x["composite"])

    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Funnel Test Report — {datetime.now().strftime("%Y-%m-%d %H:%M")}</title>
<style>
body {{ font-family: -apple-system, sans-serif; background: #0a0a0a; color: #fafafa; padding: 40px; max-width: 1400px; margin: 0 auto; }}
h1 {{ font-size: 32px; margin-bottom: 8px; }}
.subhead {{ color: #a3a3a3; margin-bottom: 32px; }}
.variant {{ background: #141414; border: 1px solid #262626; border-radius: 12px; padding: 24px; margin-bottom: 24px; display: grid; grid-template-columns: 320px 1fr; gap: 24px; }}
.variant.winner {{ border-color: #ff6b35; box-shadow: 0 0 0 1px #ff6b35; }}
.variant img {{ width: 100%; border-radius: 8px; }}
.metrics {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 16px; }}
.metric {{ background: #1a1a1a; padding: 12px 16px; border-radius: 8px; flex: 1; min-width: 120px; }}
.metric-num {{ font-size: 28px; font-weight: 800; font-family: 'JetBrains Mono', monospace; }}
.metric-label {{ font-size: 11px; color: #737373; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 4px; }}
.metric.good .metric-num {{ color: #10b981; }}
.metric.warn .metric-num {{ color: #f59e0b; }}
.metric.bad .metric-num {{ color: #ef4444; }}
.verdict {{ display: inline-block; padding: 6px 12px; border-radius: 6px; font-family: 'JetBrains Mono', monospace; font-size: 12px; font-weight: 700; }}
.verdict.ship {{ background: rgba(16, 185, 129, 0.2); color: #10b981; }}
.verdict.iterate {{ background: rgba(245, 158, 11, 0.2); color: #f59e0b; }}
.verdict.trash {{ background: rgba(239, 68, 68, 0.2); color: #ef4444; }}
.variant-name {{ font-size: 20px; font-weight: 700; margin-bottom: 12px; }}
</style></head><body>
<h1>🧠 Funnel Test Report</h1>
<p class="subhead">{len(scores)} variants tested · Method: {scores[0]['method']} · Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}</p>
"""

    for s in scores:
        verdict = s["verdict"]
        html += f"""
<div class="variant{' winner' if s['name'] == winner else ''}">
  <div>
    <img src="{s['name']}.png" alt="{s['name']}">
  </div>
  <div>
    <div class="variant-name">{s['name']}{' 🏆' if s['name'] == winner else ''}</div>
    <div class="metrics">
      <div class="metric good"><div class="metric-num">{s['composite']:.3f}</div><div class="metric-label">Composite</div></div>
      <div class="metric"><div class="metric-num">{s['attention']:.3f}</div><div class="metric-label">Attention</div></div>
      <div class="metric"><div class="metric-num">{s['engagement']:.3f}</div><div class="metric-label">Engagement</div></div>
      <div class="metric"><div class="metric-num">{s['memory']:.3f}</div><div class="metric-label">Memory</div></div>
    </div>
    <div class="verdict {verdict}">{verdict.upper()}</div>
  </div>
</div>
"""
    html += "</body></html>"

    report_html = f"{output_dir}/report.html"
    Path(report_html).write_text(html)
    return report_html


async def run(urls, output_dir, use_tribe=False, use_heuristic=False):
    """End-to-end run."""
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = f"{output_dir}/run-{timestamp}"
    Path(run_dir).mkdir(parents=True, exist_ok=True)

    print(f"📸 Rendering {len(urls)} variant(s)...")
    render_variants(urls, run_dir)

    print(f"\n🧠 Scoring variants...")
    score_variants(run_dir, use_tribe, use_heuristic)

    print(f"\n📄 Generating HTML report...")
    report_path = generate_html_report(run_dir)
    if report_path:
        print(f"✓ Open this to see the visual comparison: {report_path}")

    print(f"\n✅ Test complete. All artifacts in: {run_dir}")


def main():
    parser = argparse.ArgumentParser(description="End-to-end funnel test runner")
    parser.add_argument("--url", type=str, help="Single URL to test")
    parser.add_argument("--variants", nargs="+", help="Multiple URLs/files to test")
    parser.add_argument("--output-dir", default="./tests", help="Output directory")
    parser.add_argument("--tribe", action="store_true", help="Use TRIBE v2 (requires GPU)")
    parser.add_argument("--heuristic", action="store_true", help="Use heuristic scorer (no GPU)")
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=800)

    args = parser.parse_args()

    urls = []
    if args.url:
        urls.append(args.url)
    if args.variants:
        urls.extend(args.variants)

    if not urls:
        print("Usage: python test_funnel.py --url <url> [--variants url2 url3 ...] [--tribe|--heuristic]")
        sys.exit(1)

    asyncio.run(run(urls, args.output_dir, args.tribe, args.heuristic))


if __name__ == "__main__":
    main()
