# Email Capture API Deployment

The free tools capture emails via localStorage by default. For production, deploy this Cloudflare Worker as a backend.

## Setup (10 minutes)

### 1. Install Wrangler

```bash
npm install -g wrangler
```

### 2. Login to Cloudflare

```bash
wrangler login
```

### 3. Create KV namespace

```bash
wrangler kv:namespace create EMAIL_CAPTURES
# Copy the ID, paste into wrangler.toml
```

### 4. (Optional) Add secrets

```bash
# Resend for welcome emails
wrangler secret put RESEND_API_KEY
# Paste: re_xxxxx

# Loops for drip sequences
wrangler secret put LOOPS_API_KEY

# Slack for real-time notifications
wrangler secret put SLACK_WEBHOOK_URL
```

### 5. Deploy

```bash
wrangler deploy
```

You'll get a URL like: `https://email-capture.your-subdomain.workers.dev`

### 6. Add custom domain (optional)

In Cloudflare dashboard → Workers → email-capture → Triggers → Custom Domains:
- `api.ship-faster.ai/capture`

### 7. Update the tools

In each `free-tools/*/index.html`, replace the localStorage email handler with a fetch to your endpoint:

```javascript
async function handleEmail(e) {
  e.preventDefault();
  const email = e.target.querySelector('input').value;
  const tool = 'skill-scorer'; // Change per tool

  try {
    await fetch('https://api.ship-faster.ai/capture', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email,
        tool,
        score: window._lastResult?.score || window._lastResult?.totalScore,
        transcript_length: document.getElementById('transcript')?.value.length,
        file_size: document.getElementById('specInput')?.value.length,
      }),
    });
  } catch (e) {
    // Fail silently — don't break UX if backend is down
    console.error('Capture failed:', e);
  }

  e.target.innerHTML = '<div style="color: var(--green); font-weight: 600; padding: 12px;">✓ Check your email for the full report!</div>';
}
```

## Storage & Pricing

- **Cloudflare Workers free tier**: 100K requests/day — covers ~50K email captures/day
- **Cloudflare KV free tier**: 100K reads/day, 1K writes/day, 1GB storage
- **Resend free tier**: 3K emails/month, 100/day
- **Loops free tier**: 1K contacts

For 1K-10K email captures/month with welcome emails, you stay in free tiers.

## Schema (stored in KV)

Each capture stored at `capture:<id>`:
```json
{
  "id": "skill-scorer-1717500000000-abc123",
  "email": "user@example.com",
  "tool": "skill-scorer",
  "score": 87,
  "timestamp": "2026-06-05T12:00:00Z",
  "user_agent": "Mozilla/5.0...",
  "referer": "https://news.ycombinator.com/"
}
```

Index at `email:<email>`:
```json
[
  { "tool": "skill-scorer", "timestamp": "...", "score": 87 },
  { "tool": "call-analyzer", "timestamp": "...", "score": 72 }
]
```

## Drip Sequence Integration

For the welcome email + 5-email drip, use Resend Audiences or Loops:

### Option A: Resend Audiences
```javascript
// In sendWelcomeEmail, also add to audience:
await fetch('https://api.resend.com/audiences/' + env.RESEND_AUDIENCE_ID + '/contacts', {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${apiKey}`, 'Content-Type': 'application/json' },
  body: JSON.stringify({ email, first_name: '', unsubscribed: false }),
});
```

Then in Resend dashboard, set up a 5-email drip triggered on audience add.

### Option B: Loops (recommended for simplicity)
Loops has built-in drip sequences. Tag the contact with the tool name, set up a sequence triggered by the tag.

### Option C: ConvertKit
Best for content creators. Tag with tool source, set up sequences.

## Real-time Slack Notifications

To get a ping in #leads every time someone enters their email:

1. Create Slack webhook: https://api.slack.com/messaging/webhooks
2. `wrangler secret put SLACK_WEBHOOK_URL`
3. Paste the webhook URL
4. You'll get a notification like:
   ```
   🎯 New free tool lead: user@example.com
   Tool: skill-scorer
   Score: 87
   Time: 2026-06-05T12:00:00Z
   ```

## Analytics

To track which tools convert best, add UTM params to the email form's source:

```javascript
// In each tool's handleEmail:
const utm = new URLSearchParams(window.location.search);
const source = utm.get('utm_source') || 'direct';
const campaign = utm.get('utm_campaign') || 'organic';

body: JSON.stringify({
  email, tool, score,
  utm: { source, campaign, medium: utm.get('utm_medium') }
})
```

Then in your analytics dashboard, you can attribute conversions to specific channels.
