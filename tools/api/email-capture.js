// Cloudflare Worker — Email capture backend for all 4 free tools
// Deploy: wrangler deploy
// Bind a KV namespace: EMAIL_CAPTURES
// Or use Resend to send welcome emails + add to drip sequence

export default {
  async fetch(request, env, ctx) {
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };

    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }

    if (request.method !== 'POST') {
      return new Response('Method not allowed', { status: 405, headers: corsHeaders });
    }

    try {
      const data = await request.json();
      const { email, tool, score, store_url, transcript_length, file_size } = data;

      // Validate email
      if (!email || !email.includes('@') || email.length < 5) {
        return new Response(JSON.stringify({ error: 'Invalid email' }), {
          status: 400,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }

      // Store in KV (or send to your DB)
      const captureId = `${tool}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      const capture = {
        id: captureId,
        email,
        tool,
        score: score || null,
        store_url: store_url || null,
        transcript_length: transcript_length || null,
        file_size: file_size || null,
        timestamp: new Date().toISOString(),
        user_agent: request.headers.get('User-Agent'),
        referer: request.headers.get('Referer'),
      };

      if (env.EMAIL_CAPTURES) {
        await env.EMAIL_CAPTURES.put(`capture:${captureId}`, JSON.stringify(capture));
        // Also maintain an index per email
        const existing = await env.EMAIL_CAPTURES.get(`email:${email}`);
        const list = existing ? JSON.parse(existing) : [];
        list.push({ tool, timestamp: capture.timestamp, score });
        await env.EMAIL_CAPTURES.put(`email:${email}`, JSON.stringify(list));
      }

      // Send to Resend (welcome email + drip sequence trigger)
      if (env.RESEND_API_KEY) {
        await sendWelcomeEmail(env.RESEND_API_KEY, email, tool, score);
      }

      // Optional: send to Loops for drip sequence
      if (env.LOOPS_API_KEY) {
        await sendToLoops(env.LOOPS_API_KEY, email, tool, score);
      }

      // Optional: send to Slack notification
      if (env.SLACK_WEBHOOK_URL) {
        await sendSlackNotification(env.SLACK_WEBHOOK_URL, capture);
      }

      return new Response(JSON.stringify({ ok: true, id: captureId }), {
        status: 200,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      });
    } catch (e) {
      return new Response(JSON.stringify({ error: e.message }), {
        status: 500,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      });
    }
  },
};

async function sendWelcomeEmail(apiKey, email, tool, score) {
  const toolNames = {
    'skill-scorer': 'Claude Skill Scorer',
    'mcp-generator': 'MCP Server Generator',
    'call-analyzer': 'Sales Call Analyzer',
    'shopify-audit': 'Shopify Store Audit',
  };
  const toolName = toolNames[tool] || tool;

  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${apiKey}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      from: 'ship_faster.ai <hello@ship-faster.ai>',
      to: email,
      subject: `Your ${toolName} results + the next step`,
      html: `
        <h1>Thanks for using the ${toolName}!</h1>
        <p>Your score: <strong>${score || 'N/A'}</strong></p>
        <p>Based on your results, I think you'd get a lot of value from the full bundle — 3 production Claude Code skills with real Python scripts, not just prompts.</p>
        <p><a href="https://ship-faster.ai/bundle">Get the bundle for $79 →</a></p>
        <p>— The ship_faster.ai team</p>
      `,
    }),
  });
  return res.ok;
}

async function sendToLoops(apiKey, email, tool, score) {
  await fetch('https://app.loops.so/api/v1/contacts/create', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${apiKey}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      email,
      source: `free-tool-${tool}`,
      userGroup: 'free-tool-users',
      // Custom fields for segmentation
      [`lastTool`]: tool,
      [`lastScore`]: score,
    }),
  });
}

async function sendSlackNotification(webhookUrl, capture) {
  await fetch(webhookUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text: `🎯 New free tool lead: ${capture.email}\nTool: ${capture.tool}\nScore: ${capture.score || 'N/A'}\nTime: ${capture.timestamp}`,
    }),
  });
}
