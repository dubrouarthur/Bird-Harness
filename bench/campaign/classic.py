"""Small paired panel of upstream Terminal-Bench tasks, not an official leaderboard."""
from pathlib import Path
from math import comb
from expansion import audit
from evolution import read, summarize, matrix

HERE = Path(__file__).parent
CLOCK = {"cancel-async-tasks": 900, "constraints-scheduling": 1200, "sparql-university": 900, "sqlite-db-truncate": 900}


def compare(a, b):
    for series in (a, b):
        audit(series, "full")
        if len(series) != len(CLOCK) or {r["task"] for r in series} != CLOCK.keys():
            raise ValueError("use all four preregistered tasks")
        for r in series:
            if (r["model"], r["effort"], r["protocol"], r["attempt"]) != (
                    "Qwen4-35B-A3B", "high", "local-task-clock-fp-unknown", "1"):
                raise ValueError("trial setting changed")
            if float(r["seconds"]) > CLOCK[r["task"]] or r["stop"] != "answer":
                raise ValueError("check deadline evidence before scoring")
    if a[0]["candidate"] == b[0]["candidate"]:
        raise ValueError("duplicate candidate")
    old, new = (summarize(rows, list(CLOCK)) for rows in (a,b))
    gains = sorted(set(new["wins"]) - set(old["wins"]))
    losses = sorted(set(old["wins"]) - set(new["wins"]))
    n = len(gains) + len(losses)
    p = min(1., 2 * sum(comb(n,k) for k in range(min(len(gains),len(losses))+1)) / 2**n)
    return dict(before=old, after=new, gains=gains, losses=losses, p=p)


def plot(r):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="300" viewBox="0 0 800 300" role="img" aria-labelledby="title desc">',
           '<title id="title">Bird · Terminal-Bench 2.1 · Qwen4-35B-A3B</title>',
           '<desc id="desc">Quatre tâches locales, un essai pour chaque version. Les résultats détaillés suivent dans le tableau.</desc>',
           '<rect width="800" height="300" rx="14" fill="#f3f6fa"/>',
           '<g fill="#132c49" font-family="system-ui, sans-serif">',
           '<text x="24" y="35" font-size="21" font-weight="700">Terminal-Bench 2.1 · Qwen4-35B-A3B</text>',
           '<text x="24" y="61" font-size="15">Essais locaux · 4 tâches identiques · 1 essai par version</text>']
    col = ['#435c83', '#006859']
    for i, key in enumerate(("before", "after")):
        m = r[key]
        y = 93 + 84*i
        svg += [f'<text x="24" y="{y+24}" font-size="20" font-weight="700">#{26+i}</text>']
        for j,t in enumerate(CLOCK):
            x = 95 + j*98
            passed = t in m['wins']
            fill = col[i] if passed else "#dce3ee"
            fg = "#ffffff" if passed else "#364d68"
            svg += [f'<rect x="{x}" y="{y}" width="91" height="38" rx="6" fill="{fill}"/>',
                    f'<text x="{x+45}" y="{y+25}" text-anchor="middle" fill="{fg}" font-size="15">{"Réussi" if passed else "Échec"}</text>']
        svg += [f'<text x="510" y="{y+24}" font-size="21" font-weight="700">{m["passed"]} / 4</text>',
                f'<text x="601" y="{y+24}" font-size="16">{m["usd_with_reserves"]:.5f} USD</text>']
    for j, label in enumerate(["Async", "Planning", "SPARQL", "SQLite"]):
        svg += [f'<text x="{140+j*98}" y="154" text-anchor="middle" font-size="14">{label}</text>']
    svg += ['<text x="24" y="264" font-size="15">Coût total par série. Aucun classement officiel. Quantification non confirmée.</text>',
            '</g></svg>']
    (HERE/"classic.svg").write_text("\n".join(svg)+"\n")


def report():
    r = compare(read("paired26.csv"),read("paired27.csv"))
    plot(r)
    print(matrix(r,("#26","#27")))
    for name in ("before","after"):
        print(name,r[name])
    print("Gains",r["gains"],"Reculs",r["losses"],"p",r["p"])


if __name__ == "__main__":
    report()
