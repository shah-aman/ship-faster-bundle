# 🚀 DEPLOY — Speedrun Claude Skills Bundle

This directory contains the **deployable** version of the bundle. Mirrors the structure of the full repo but with build artifacts and dev tools stripped out.

## Structure

```
deploy/
├── landing/                → /index.html on the deployed site
├── tools/                  → /tools/ on the deployed site
│   ├── index.html         → /tools/ (hub)
│   ├── skill-scorer/      → /tools/skill-scorer/
│   ├── mcp-generator/     → /tools/mcp-generator/
│   ├── call-analyzer/     → /tools/call-analyzer/
│   ├── shopify-audit/     → /tools/shopify-audit/
│   └── api/               → Cloudflare Worker for email capture
└── README.md
```

## Deploy in 60 seconds (GitHub Pages)

```bash
# 1. Create the public repo
gh repo create ship-faster-bundle --public --description "3 Claude skills + 4 free tools. $79 once."

# 2. Push the deploy folder to gh-pages branch
cd /Users/darqlabs/claude-skills-bundle/deploy
git init -q
git add -A
git commit -q -m "deploy: bundle v1"
git branch -M gh-pages
git remote add origin git@github.com:YOUR_USER/ship-faster-bundle.git
git push -u origin gh-pages

# 3. Enable GitHub Pages (Settings → Pages → Source: gh-pages)
# Live at: https://YOUR_USER.github.io/ship-faster-bundle/
```

## Deploy with Cloudflare Pages (recommended for speed + custom domain)

```bash
# Install wrangler
npm install -g wrangler
wrangler login

# Deploy each tool as a Pages project
for tool in skill-scorer mcp-generator call-analyzer shopify-audit; do
  cd $tool
  wrangler pages deploy . --project-name $tool
  cd ..
done

# Deploy the hub
wrangler pages deploy . --project-name ship-faster-tools --directory=tools

# Deploy the landing page
cd ../landing
wrangler pages deploy . --project-name ship-faster-landing
```

## Deploy the email capture API

```bash
cd tools/api
npm install
wrangler kv:namespace create EMAIL_CAPTURES   # paste ID into wrangler.toml
wrangler deploy
```

## Custom domain (optional)

Once deployed, add these in your DNS:

```
score.ship-faster.ai    CNAME  YOUR_USER.github.io
mcp.ship-faster.ai      CNAME  YOUR_USER.github.io
coach.ship-faster.ai    CNAME  YOUR_USER.github.io
audit.ship-faster.ai    CNAME  YOUR_USER.github.io
tools.ship-faster.ai    CNAME  YOUR_USER.github.io
ship-faster.ai          CNAME  YOUR_USER.github.io
```

## What's deployed

- **Landing page** (`/`) — bundle sales page (validated 90/100 by Claude-as-judge)
- **4 free tools** (`/tools/...`) — lead magnets with email capture
- **Email capture** (Cloudflare Worker or Google Forms fallback)

## What's NOT deployed (kept private)

- The 3 SKILL.md files (sellable)
- The Python scripts (sellable)
- Tribe-test framework (internal)
- Internal plan/validation docs
