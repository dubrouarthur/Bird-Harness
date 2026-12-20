"""Plot same-slot first attempts. Exclude old network-mismatched slots and all repeats."""
from html import escape

from random20 import paired88 as p


def comparison():
    data = p.experiments()
    common = [i for i,t in sorted(p.PLAN.items()) if t["benchmark"] == "deep-swe" and t["attempt"] == "1"
              and i not in (12,18) and i in data[107] and i in data[114]]
    best = max(sum(public[i] for i in common) for public in p.REFERENCE.values())
    w, h = 990, 275 + 56*len(common)
    doc = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
           '<title>DeepSWE 1.1 · H107 and H114 · Paired first attempts</title>',
           '<rect width="100%" height="100%" fill="#F8FAFC" rx="14"/>',
           '<g font-family="system-ui, sans-serif" fill="#17253D" font-size="16">']
    def text(x,y,s,size=16,bold=400,color="#17253D"):
        doc.append(f'<text x="{x}" y="{y}" fill="{color}" font-weight="{bold}" font-size="{size}">{escape(s)}</text>')
    text(32,42,"DeepSWE 1.1 · Bird · Qwen4-35B-A3B",25,700)
    text(32,72,f"{len(common)} tâches communes · premiers essais · meilleur témoin public {best}/{len(common)} · hors classement officiel",17)
    for version,x,color in ((107,366,"#245BA7"),(114,675,"#007161")):
        total = sum(data[version][i]["reward"] for i in common)
        text(x,120,f"H{version}    {total}/{len(common)} résolues",21,700,color)
        a,b = (sum(data[version][i]["f2p_"+k] for i in common) for k in ("passed","total"))
        text(x,149,f"{a}/{b} nouveaux tests",16,500,color)
    text(32,148,"Nouveaux tests réussis",17,600)
    for j,i in enumerate(common):
        y = 191 + j*56
        title = p.PLAN[i]["task"].split("-")[0]
        if title=="python":
            title="python-statemachine"
        text(32,y,title,18,500)
        public = sum(h[i] for h in p.REFERENCE.values())
        text(32,y+20,f"{public}/25 témoins ont résolu la tâche",13,400,"#44546B")
        for version,x,color in ((107,366,"#245BA7"),(114,675,"#007161")):
            r = data[version][i]
            a, b = r["f2p_passed"], r["f2p_total"]
            doc.append(f'<rect x="{x}" y="{y-11}" width="165" height="13" rx="4" fill="#DAE2EB"/>')
            if a:
                doc.append(f'<rect x="{x}" y="{y-11}" width="{165*a/b:.2f}" height="13" rx="4" fill="{color}"/>')
            text(x+176,y,f"{a}/{b}",16,600,color)
            text(x,y+21,"Résolue" if r["reward"] else "Échec",14,500)
    text(32,h-45,"Les barres mesurent les tests du correctif. Seul le verdict de la tâche entière donne un point.",16,600)
    text(32,h-20,"Contrôleurs distincts · Bird via Pearl · témoins du Hub sur serveur FP8 · eicrud et ofetch exclus du duel",14)
    doc.append("</g></svg>")
    return "\n".join(doc)+"\n"


if __name__ == "__main__":
    print(comparison(), end="")
