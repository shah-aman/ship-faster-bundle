"""Standalone Claude-as-judge scorer (OpenRouter-compatible)."""
import os, sys, json, base64, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# Try anthropic first, fall back to openai (for OpenRouter)
USE_OPENAI = False
if os.environ.get("ANTHROPIC_API_KEY") and "sk-ant" in os.environ.get("ANTHROPIC_API_KEY", "")[:20]:
    # Test it
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        client.messages.create(model="claude-3-5-sonnet-20241022", max_tokens=10, messages=[{"role":"user","content":"hi"}])
    except Exception as e:
        print(f"Anthropic key failed: {str(e)[:100]}")
        print("Falling back to OpenRouter...")
        USE_OPENAI = True
else:
    USE_OPENAI = True

if USE_OPENAI or not os.environ.get("ANTHROPIC_API_KEY"):
    # Try OpenRouter
    if not os.environ.get("OPENROUTER_API_KEY"):
        env = Path.home() / ".hermes" / ".env"
        if env.exists():
            for line in env.read_text().split("\n"):
                if line.startswith("OPENROUTER_API_KEY" + "=") and "sk-or" in line:
                    os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()
                    break
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("No working API key found.")
        sys.exit(1)
    import openai
    client = openai.OpenAI(
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api/v1"
    )
    MODEL = "anthropic/claude-sonnet-4.5"
    print(f"Using OpenRouter: {MODEL}")
else:
    MODEL = "claude-3-5-sonnet-20241022"
    print(f"Using Anthropic: {MODEL}")

PROMPT = "You are an expert CRO specialist. Score this landing page hero on 3 dimensions (0-100 each): attention, engagement, memory. Return JSON only with: attention, engagement, memory, composite (weighted avg), confidence, verdict (ship/iterate/trash), reason (2-3 sentences), improvements (array of 3 specific actions). Apply Marc Lou 'make it sound scammy then prove it' framework. Reward: result-first headlines, specific numbers ($79, 20 hrs, $5K), anchoring, real social proof, edge. Penalize generic marketing language."

def score(png):
    name = png.stem
    img = base64.standard_b64encode(png.read_bytes()).decode()
    t0 = time.time()
    if USE_OPENAI:
        # OpenRouter / OpenAI format
        resp = client.chat.completions.create(
            model=MODEL,
            max_tokens=1500,
            messages=[{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}},
                {"type": "text", "text": PROMPT}
            ]}],
        )
        text = resp.choices[0].message.content
    else:
        # Anthropic format
        msg = client.messages.create(
            model=MODEL, max_tokens=1500,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": img}},
                {"type": "text", "text": PROMPT}
            ]}],
        )
        text = msg.content[0].text
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    try:
        data = json.loads(text)
    except Exception as e:
        data = {"error": str(e), "raw": text[:500]}
    return name, data, time.time() - t0

dir_in = Path(sys.argv[1] if len(sys.argv) > 1 else "hero-screenshots")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "hero-judge-report.json")
screenshots = sorted(dir_in.glob("*.png"))
print(f"Scoring {len(screenshots)} variants in parallel...")
results = {}
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = {ex.submit(score, s): s for s in screenshots}
    for f in as_completed(futs):
        n, d, t = f.result()
        results[n] = d
        print(f"  scored {n} ({t:.1f}s): {d.get('composite', '?')}/100")

out.write_text(json.dumps({"scores": [{"name": n, **d} for n, d in results.items()]}, indent=2))

print("\n" + "=" * 90)
print("CLAUDE-AS-JUDGE: HERO COPY VARIANTS")
print("=" * 90)
print(f"{'Variant':<32} {'Attn':>5} {'Eng':>5} {'Mem':>5} {'Comp':>5}  {'Verdict':<8}")
print("-" * 90)
ranked = sorted(results.items(), key=lambda x: -x[1].get("composite", 0))
for n, d in ranked:
    print(f"{n:<32} {d.get('attention', 0):>5.0f} {d.get('engagement', 0):>5.0f} {d.get('memory', 0):>5.0f} {d.get('composite', 0):>5.0f}  {d.get('verdict', ''):<8}")
print("-" * 90)
if ranked:
    w = ranked[0]
    print(f"\nWINNER: {w[0]} (composite: {w[1].get('composite', 0)}/100)")
    print(f"   {w[1].get('reason', '')}")
    print(f"   Improvements: {w[1].get('improvements', [])}")
    print(f"\nReport: {out}")
