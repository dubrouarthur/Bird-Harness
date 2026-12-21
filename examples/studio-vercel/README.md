# Publish a Bird Studio agent on Vercel

Use **Studio → ⋯ → Deploy to Vercel** on a saved agent. Review its snapshot before copying it. Deploy this directory as a standalone Vercel project (Other, Node.js 22). The starter has no runtime dependencies. Run `npm test` to check the handlers offline.

| Vercel environment variable | Value |
|---|---|
| `BIRD_AGENT_CONFIG` | The reviewed JSON copied from Studio. The configuration is private to the server. |
| `BIRD_API_KEY` | A server-side Bird API key with access to the v1 API beta. Inference uses this key's credits. |
| `BIRD_AGENT_ACCESS` | A different, random visitor passcode. For example, generate it with `openssl rand -hex 24`. Give it only to authorized visitors. |

Keep these values out of Git, browsers' public configuration, URLs and embed markup. Redeploy to apply new values. Revoke access by rotating the passcode or removing the deployment. Apply Vercel rate limits and monitor spend before distributing access.

Open the deployed HTTPS URL directly. To embed, select **Website** in Studio and specify the exact HTTPS origin of the parent site before copying the JSON. Use the iframe snippet Studio generates with your deployment address. A missing parent blocks framing. Embedding does not remove the passcode.

Each text question is independent. The server forwards the instructions, language, reasoning level and optional web access. Tools are restricted to this subset. Attachments, private sources, Studio skills, MCP servers, conversations, credentials, code execution and Office writers stay outside the snapshot. Re-export saved changes explicitly. Avoid putting secrets in the instructions.
