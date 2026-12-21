import { timingSafeEqual } from 'node:crypto';
import { configuration } from '../lib/config.mjs';

export default async function chat(req, res) {
  res.setHeader('Cache-Control','private, no-store');
  res.setHeader('X-Content-Type-Options','nosniff');
  const fail = status => res.status(status).json({ error:status });
  if (req.method !== 'POST') return fail(405);
  const v = configuration();
  const key = process.env.BIRD_API_KEY, secret = process.env.BIRD_AGENT_ACCESS;
  if (!v || !key?.trim() || !/^[a-zA-Z0-9_-]{24,128}$/.test(secret || '') || secret === key) return fail(503);
  const auth = Buffer.from(req.headers.authorization || '');
  const want = Buffer.from('Bearer ' + secret);
  if (auth.length !== want.length || !timingSafeEqual(auth,want)) return fail(401);
  if (!/^application\/json(?:\s*;|$)/i.test(req.headers['content-type'] || '')) return fail(415);
  let question;
  try { question = req.body?.question; } catch { return fail(400); }
  if (typeof question !== 'string' || !question.trim() || question.length > 6000) return fail(400);
  try {
    const response = await fetch('https://www.askbird.io/api/v1/run', {
      method:'POST', redirect:'error', signal:AbortSignal.timeout(105000),
      headers:{Authorization:'Bearer ' + key,'Content-Type':'application/json'},
      body:JSON.stringify({
        instructions:v.instructions, reasoning:v.reasoning, lang:v.lang, stream:false,
        messages:[{role:'user',content:question.trim()}],
        tools:{web:v.web,code:false,office:false,charts:false}
      })
    });
    if (!response.ok) return fail(response.status === 429 ? 429 : 502);
    const reply = await response.json();
    const text = reply?.answer?.text;
    if (typeof text !== 'string' || !text.trim()) return fail(502);
    const sources = [];
    for (const item of (Array.isArray(reply.sources) ? reply.sources : []).slice(0,8)) {
      try {
        const u = new URL(item.url);
        if (u.protocol === 'https:' && !u.username && !u.password) sources.push(u.href);
      } catch {}
    }
    return res.status(200).json({text, complete:reply.status === 'completed', sources});
  } catch (e) { return fail(e?.name === 'TimeoutError' ? 504 : 502); }
}
