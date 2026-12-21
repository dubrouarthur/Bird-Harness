export function configuration(env = process.env) {
  try {
    const v = JSON.parse(env.BIRD_AGENT_CONFIG);
    if (!v || typeof v.name !== 'string' || !v.name.trim() || v.name.length > 120 ||
        typeof v.instructions !== 'string' || !v.instructions.trim() || [...v.instructions].length > 4000 ||
        !['fr', 'en'].includes(v.lang) || !['auto','colibri','hirondelle','faucon','chouette','albatros'].includes(v.reasoning) ||
        typeof v.tools?.web !== 'boolean') return null;
    let parent = "'none'";
    if (v.parent) {
      const u = new URL(v.parent);
      if (u.protocol !== 'https:' || u.origin !== v.parent || !/^https:\/\/[a-z0-9.-]+(:[0-9]+)?$/.test(u.origin)) return null;
      parent = u.origin;
    }
    return { name:v.name, instructions:v.instructions, lang:v.lang, reasoning:v.reasoning, web:v.tools.web, parent };
  } catch { return null; }
}
