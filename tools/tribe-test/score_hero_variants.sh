#!/bin/bash
# Score landing page variants with Claude as judge
# Usage: ./score_hero_variants.sh
set -e
BUNDLE=~/claude-skills-bundle
TEST=$BUNDLE/free-tools/tribe-test
PY=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3

cd $TEST
echo "📸 Rendering screenshots..."
$PY screenshot.py --variants \
  $BUNDLE/landing-page/variants/hero-a-current.html \
  $BUNDLE/landing-page/variants/hero-b-built-this.html \
  $BUNDLE/landing-page/variants/hero-c-stop-doing.html \
  $BUNDLE/landing-page/variants/hero-d-curated.html \
  $BUNDLE/landing-page/variants/hero-e-unfair.html \
  --output-dir ./hero-screenshots \
  --viewport

echo ""
echo "🧠 Scoring with Claude (5 parallel API calls)..."
$PY score_variants.py ./hero-screenshots ./hero-judge-report.json
