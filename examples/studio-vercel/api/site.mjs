import { configuration } from '../lib/config.mjs';
export default function site(req,res) {
  const cfg=configuration(), fr=cfg?.lang !== 'en';
  const tr=(a,b)=>fr?a:b;
  res.setHeader('Content-Type','text/html; charset=utf-8');
  res.setHeader('Cache-Control','private, no-store');
  res.setHeader('Referrer-Policy','no-referrer');
  res.setHeader('Content-Security-Policy',"default-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'; frame-ancestors "+(cfg?.parent||"'none'"));
  if (!cfg) return res.status(503).send('Configure BIRD_AGENT_CONFIG in Vercel.');
  const title=cfg.name.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  res.status(200).send(`<!doctype html><html lang="${cfg.lang}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title>
<link rel="stylesheet" href="/agent.css"><script src="/agent.js" defer></script>
<main><header><span>Bird Studio</span><h1>${title}</h1></header>
<form><label>${tr("Code d’accès","Access code")}<input id="access" required type="password" maxlength="128" autocomplete="off"></label>
<label>${tr("Votre question","Your question")}<textarea id="question" rows="4" maxlength="6000" required></textarea></label>
<div><small>${tr("Chaque question est indépendante et envoyée à Bird.","Each question is sent separately to Bird.")}</small>
<button type="submit">${tr("Envoyer","Send")}</button></div></form>
<section aria-live="polite"><p id="status"></p><article></article><ul></ul></section></main></html>`);
}
