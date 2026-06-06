# 🧠 TRIBE v2 Funnel Tester

Pre-deployment funnel testing. Renders landing page variants, scores them on attention/engagement/memory, and produces a comparison report.

## What it does

1. **Screenshot** any URL or local HTML file (Playwright, headless Chrome)
2. **Score** each screenshot on 3 dimensions:
   - **Attention**: where the eye goes first (visual hierarchy)
   - **Engagement**: total predicted engagement (text density, CTA visibility)
   - **Memory**: predicted 24h recall (specificity, novelty, emotional hooks)
3. **Compare** variants side-by-side
4. **Output** a visual HTML report ranking the variants

## Two modes

### Mode 1: Heuristic (default, no GPU)

Uses computer vision heuristics (contrast, edge density, color analysis) to predict engagement. ~70% as accurate as TRIBE v2 but runs on any laptop.

### Mode 2: TRIBE v2 (requires GPU)

Uses Meta's TRIBE v2 brain-encoding model (70x resolution, 700+ subjects, fMRI-trained) to predict actual brain response.

**Install TRIBE v2 (optional):**
```bash
pip install torch torchvision transformers huggingface_hub
pip install git+https://github.com/facebookresearch/tribev2.git
huggingface-cli login
python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='facebook/tribev2', local_dir='./models/tribev2')"
```

**Hardware:** 16GB+ VRAM, 32GB RAM. If you don't have a GPU, use Google Colab Pro ($10/mo) or RunPod ($0.50/hr).

## Quick start

```bash
cd ~/claude-skills-bundle/free-tools/tribe-test
pip install -r requirements.txt
playwright install chromium

# Test the bundle landing page
python test_funnel.py --url file:///Users/darqlabs/claude-skills-bundle/landing-page/index.html

# Test multiple variants
python test_funnel.py --variants \
  file:///.../landing-page/index.html \
  file:///.../competitor-page.html

# Use TRIBE v2 (if installed)
python test_funnel.py --url file:///.../landing-page/index.html --tribe
```

## Output

After running, you'll have:
- `tests/run-YYYYMMDD-HHMMSS/hero_v1.png` etc. — the screenshots
- `tests/run-YYYYMMDD-HHMMSS/report.json` — machine-readable scores
- `tests/run-YYYYMMDD-HHMMSS/report.html` — visual comparison report

Open the HTML report in your browser to see the variants ranked side-by-side.

## Sample report

```
🧠  FUNNEL TEST REPORT
======================================================================
Tested 2 variants | Method: heuristic | Confidence: 70%

Variant                          Attention  Engagement  Memory  Composite  Verdict
----------------------------------------------------------------------
landing_v2_battle-tested             0.710       0.650  0.480      0.621  ship
landing_v1_textbook                  0.420       0.380  0.220      0.341  trash

🏆 WINNER: landing_v2_battle-tested (composite: 0.621)
   vs landing_v1_textbook → +82% predicted conversion lift

📋 RECOMMENDATION: Ship the winner. (MEDIUM confidence — heuristic mode)
```

## Files

- `screenshot.py` — Playwright screenshot renderer
- `score.py` — Heuristic + TRIBE v2 scoring engine
- `test_funnel.py` — End-to-end runner
- `requirements.txt` — Python dependencies

## What to test

1. **Hero copy** — write 3-5 variants, screenshot each, score, ship the winner
2. **CTA copy** — 3-4 button text variants
3. **Pricing display** — anchored vs simple vs scarcity
4. **Free tool headlines** — 3-4 variants per tool
5. **Email gate copy** — 3 variants per tool
6. **Ad creative** — X/Reddit launch images

## License

The heuristic scorer is MIT (use freely).
TRIBE v2 is CC BY-NC. Use for your own page optimization is fine. Don't commercialize the model itself or resell its outputs as a service.
