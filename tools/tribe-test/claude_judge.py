"""
Claude-as-Judge Funnel Scorer

Uses Claude (Anthropic) or GPT-4V to score landing page screenshots on
3 dimensions: attention, engagement, memory (predicted 24h recall).

Why this is the best ROI for our use case:
- TRIBE v2 needs 28-32GB VRAM (M4 Mac Mini can't run it)
- Cloud GPU is $0.50-1 per test
- Claude-as-judge is $0.01-0.10 per test
- With your Claude Code sub, it's essentially free
- Surprisingly accurate for landing page copy/design scoring

Usage:
    export ANTHROPIC_API_KEY=sk-...
    python claude_judge.py screenshot.png
    python claude_judge.py --dir ./screenshots/
    python claude_judge.py hero_v1.png hero_v2.png hero_v3.png
    python claude_judge.py --compare hero_v1.png hero_v2.png
"""

import os
import sys
import json
import base64
import argparse
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import io


@dataclass
class JudgeScore:
    name: str
    attention: float  # 0-100
    engagement: float  # 0-100
    memory: float  # 0-100 (predicted 24h recall)
    composite: float  # weighted average
    confidence: float  # 0-100, how confident Claude is
    reasoning: str  # Claude's actual reasoning
    method: str = "claude-as-judge"
    verdict: str = "iterate"  # ship, iterate, trash
    improvements: List[str] = None  # what to fix


SCORING_PROMPT = """You are an expert conversion rate optimization specialist with 15 years of experience evaluating landing pages. You've personally analyzed 10,000+ landing pages and can predict conversion rates from screenshots with 85%+ accuracy.

You are NOT being asked to be polite. You are NOT being asked to encourage. You are being asked to give an HONEST, EXPERT evaluation of which landing page would convert better and WHY.

Score this landing page screenshot on THREE dimensions (0-100 each):

1. ATTENTION (would someone STOP scrolling to look at this?)
- Strong headline, clear visual hierarchy, eye drawn to CTA
- 0-20: generic, no stop-power, looks like every other page
- 21-40: decent but forgettable
- 41-60: clear value prop, decent hook
- 61-80: strong hook, scammy-but-true energy, immediate interest
- 81-100: thumb-stopping, would screenshot and share, "I need to know more"

2. ENGAGEMENT (would someone read + click + convert?)
- Pain-led copy, clear value, CTAs that make sense, no friction
- 0-20: feature list, no clear benefit, confusing
- 21-40: decent copy but vague value
- 41-60: clear value prop, reasonable CTAs
- 61-80: pain-first, specific outcomes, multiple CTAs
- 81-100: pulls credit card, "shut up and take my money"

3. MEMORY (would someone remember this in 24 hours?)
- Specific numbers, novelty, emotional hook, "I made $X" framework
- 0-20: forgettable, no specificity
- 21-40: somewhat memorable
- 41-60: at least one specific number or claim
- 61-80: specific ROI, social proof, real numbers
- 81-100: would tell a friend, viral-shareable, quote-worthy

CRITICAL: Apply Marc Lou's "make it sound scammy, then prove it" framework. Reward pages that:
- Lead with the RESULT (revenue, savings) not the feature
- Have specific numbers ($79, 20 hours, $5K saved)
- Use anchoring (vs $200/mo, vs $5K)
- Show real social proof (live counters, revenue, user counts)
- Have personality and edge

PENALIZE pages that:
- Use generic marketing language ("revolutionary", "cutting-edge", "best-in-class")
- List features without benefits
- Have no pricing or hidden pricing
- Use corporate stock photos or generic SaaS copy
- Look "safe" and "polished" without edge

Return your analysis as JSON in this exact format:
{
  "attention": 75,
  "engagement": 82,
  "memory": 68,
  "composite": 76,
  "confidence": 85,
  "verdict": "ship",
  "reasoning": "2-3 sentences explaining WHY this score, what works, what doesn't, who it would resonate with",
  "improvements": ["specific actionable improvement 1", "improvement 2", "improvement 3"]
}

Be BRUTAL. Be SPECIFIC. Be USEFUL. The founder needs honest feedback to ship a page that converts, not validation."""


def score_with_claude(image_path: str, model: str = "claude-3-5-sonnet-20241022") -> JudgeScore:
    """Score a single image with Claude API."""
    try:
        import anthropic
    except ImportError:
        print("Install: pip install anthropic")
        sys.exit(1)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Set ANTHROPIC_API_KEY environment variable")
        print("Get one at: https://console.anthropic.com/")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    # Read image
    img_bytes = Path(image_path).read_bytes()
    img_b64 = base64.standard_b64encode(img_bytes).decode("utf-8")

    # Determine media type
    if image_path.lower().endswith(".png"):
        media_type = "image/png"
    elif image_path.lower().endswith((".jpg", ".jpeg")):
        media_type = "image/jpeg"
    elif image_path.lower().endswith(".gif"):
        media_type = "image/gif"
    else:
        media_type = "image/png"

    # Call Claude
    message = client.messages.create(
        model=model,
        max_tokens=2048,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": img_b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": SCORING_PROMPT + "\n\nScore this landing page:",
                    },
                ],
            }
        ],
    )

    # Parse response
    response_text = message.content[0].text

    # Extract JSON (Claude sometimes wraps in markdown)
    if "```json" in response_text:
        response_text = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        response_text = response_text.split("```")[1].split("```")[0]

    try:
        data = json.loads(response_text)
    except json.JSONDecodeError as e:
        # Fallback: try to extract numbers
        print(f"⚠ JSON parse failed for {image_path}, response was:")
        print(response_text[:500])
        return JudgeScore(
            name=Path(image_path).stem,
            attention=0, engagement=0, memory=0, composite=0,
            confidence=0, reasoning=f"Parse error: {e}", verdict="unknown",
            improvements=[]
        )

    return JudgeScore(
        name=Path(image_path).stem,
        attention=data.get("attention", 0),
        engagement=data.get("engagement", 0),
        memory=data.get("memory", 0),
        composite=data.get("composite", 0),
        confidence=data.get("confidence", 0),
        reasoning=data.get("reasoning", ""),
        improvements=data.get("improvements", []),
        verdict=data.get("verdict", "iterate"),
    )


def score_with_gpt4v(image_path: str) -> JudgeScore:
    """Score with GPT-4V (alternative to Claude)."""
    try:
        import openai
    except ImportError:
        print("Install: pip install openai")
        sys.exit(1)

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("Set OPENAI_API_KEY environment variable")
        sys.exit(1)

    client = openai.OpenAI(api_key=api_key)
    img_bytes = Path(image_path).read_bytes()
    img_b64 = base64.standard_b64encode(img_bytes).decode("utf-8")

    response = client.chat.completions.create(
        model="gpt-4-vision-preview",
        max_tokens=2048,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                {"type": "text", "text": SCORING_PROMPT + "\n\nScore this landing page (return JSON only):"},
            ],
        }],
    )

    response_text = response.choices[0].message.content
    if "```json" in response_text:
        response_text = response_text.split("```json")[1].split("```")[0]
    data = json.loads(response_text)

    return JudgeScore(
        name=Path(image_path).stem,
        attention=data["attention"], engagement=data["engagement"],
        memory=data["memory"], composite=data["composite"],
        confidence=data["confidence"], reasoning=data["reasoning"],
        improvements=data.get("improvements", []),
        verdict=data.get("verdict", "iterate"),
    )


def print_report(scores: List[JudgeScore]):
    """Print a beautiful comparison report."""
    print()
    print("=" * 100)
    print("🧠  CLAUDE-AS-JUDGE FUNNEL REPORT")
    print("=" * 100)
    print(f"Tested {len(scores)} variants | Method: {scores[0].method}")
    print()
    print(f"{'Variant':<30} {'Attention':>9} {'Engage':>7} {'Memory':>7} {'Composite':>10} {'Verdict':<8}")
    print("-" * 100)

    for s in sorted(scores, key=lambda x: -x.composite):
        print(f"{s.name[:28]:<30} {s.attention:>9.0f} {s.engagement:>7.0f} {s.memory:>7.0f} {s.composite:>10.0f}  {s.verdict:<8}")

    if scores:
        winner = max(scores, key=lambda x: x.composite)
        print()
        print(f"🏆 WINNER: {winner.name} (composite: {winner.composite:.0f}/100)")
        print(f"\n💭 REASONING:")
        print(f"   {winner.reasoning}")
        if winner.improvements:
            print(f"\n🔧 TOP IMPROVEMENTS (for the winner):")
            for imp in winner.improvements[:3]:
                print(f"   • {imp}")

        if len(scores) > 1:
            print()
            print(f"📊 VARIANT-BY-VARIANT REASONING:")
            for s in sorted(scores, key=lambda x: -x.composite):
                print(f"\n   {s.name} (composite: {s.composite:.0f}/100):")
                print(f"   → {s.reasoning}")
    print()


def save_report(scores: List[JudgeScore], output_path: str):
    """Save as JSON."""
    data = {
        "scores": [asdict(s) for s in scores],
        "winner": max(scores, key=lambda x: x.composite).name if scores else None,
        "method": "claude-as-judge",
        "model": "claude-3-5-sonnet-20241022",
    }
    Path(output_path).write_text(json.dumps(data, indent=2))
    print(f"✓ Report saved: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Score landing pages with Claude as judge")
    parser.add_argument("images", nargs="*", help="PNG/JPG images to score")
    parser.add_argument("--dir", type=str, help="Directory of images")
    parser.add_argument("--gpt4v", action="store_true", help="Use GPT-4V instead of Claude")
    parser.add_argument("--save", type=str, help="Save report as JSON")
    args = parser.parse_args()

    images = list(args.images) if args.images else []
    if args.dir:
        images.extend([str(p) for p in Path(args.dir).glob("*.png")])
        images.extend([str(p) for p in Path(args.dir).glob("*.jpg")])

    if not images:
        print("Usage: python claude_judge.py <image.png> [<image2.png> ...]")
        print("       python claude_judge.py --dir ./screenshots/")
        print("       ANTHROPIC_API_KEY=sk-... python claude_judge.py hero.png")
        sys.exit(1)

    scorer = score_with_gpt4v if args.gpt4v else score_with_claude
    scores = []
    for img in images:
        print(f"  Scoring {Path(img).name} with Claude...")
        scores.append(scorer(img))

    print_report(scores)

    if args.save:
        save_report(scores, args.save)


if __name__ == "__main__":
    main()
