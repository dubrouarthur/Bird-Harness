"""Descriptive slot-matched comparisons of frozen draws, never impute a missing grade."""
from decimal import Decimal as D

from random20 import diagnostics, draw, results


def match(first, second, benchmark):
    def keyed(rows):
        if len({r["slot"] for r in rows}) != len(rows):
            raise ValueError("Repeated slot")
        return {r["slot"]: r for r in rows}
    left, right = keyed(first), keyed(second)
    pairs = []
    for key in sorted(left.keys() & right.keys(), key=int):
        a,b = left[key], right[key]
        if any(a[k] != b[k] for k in ("task", "benchmark", "attempt")):
            raise ValueError("Different draws cannot be paired")
        if a["benchmark"] == benchmark and {a["status"], b["status"]} <= {"pass","fail"}:
            pairs.append((a,b))
    return pairs


def movement(pairs):
    return tuple(sum((a["status"],b["status"]) == change for a,b in pairs)
                 for change in (("fail","pass"),("pass","fail"),("pass","pass"),("fail","fail")))


def report():
    series = [s for s,_ in results.entries()]
    if len(series) < 2:
        return []
    out = ["### Évolution à créneaux identiques", "",
           "Chaque paire compare la même tâche et le même numéro d’essai, sur deux exécutions indépendantes. "
           "Les créneaux sans double verdict restent exclus. Les essais courts arrivent souvent en premier. "
           "Les écarts provisoires peuvent donc changer, même de signe. Ces résultats ne mesurent pas à eux seuls "
           "l’effet d’une modification du code.", ""]
    for x,y in zip(series,series[1:]):
        old,new = (results.read(results.HERE/f"trials{s}.csv") for s in (x,y))
        missing = {r["slot"] for s,rows in ((x,old),(y,new)) for r in diagnostics.incidents(s,rows)
                   if r["replaced"] == "0" and D(r["reserved_usd"])}
        out.extend([f"| Bird {x} → {y} | Paires | Succès | Écart en points | Gagnés | Perdus | Appels | Minutes cumulées | Inférence USD |",
                    "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for bench in draw.SIZES:
            pairs = match(old,new,bench)
            n = len(pairs)
            if not n:
                out.append(f"| {bench} | 0 | — | — | — | — | — | — | — |")
                continue
            gain,loss,both,neither = movement(pairs)
            assert gain + loss + both + neither == n
            def totals(key, scale=1, digits=0):
                return " → ".join(f"{sum(D(r[key]) for r in side)/scale:.{digits}f}".replace(".",",")
                                  for side in zip(*pairs))
            money = "—" if any(r["slot"] in missing for r,_ in pairs) else totals("usd",1,4)
            pp = f"{100*(gain-loss)/n:+.2f}".replace(".",",") if gain != loss else "0,00"
            out.append(f"| {bench} | {n} | {both+loss}/{n} → {both+gain}/{n} | {pp} | {gain} | {loss} | "
                       f"{totals('calls')} | {totals('seconds',60,1)} | {money} |")
        out.extend(["","Les appels, les durées et l’inférence s’additionnent sur les seules paires affichées. "
                    "Une facture en attente masque les deux coûts de la ligne. Les incidents et l’hébergement "
                    "ne sont pas compris. Une durée moindre peut aussi indiquer un arrêt prématuré.", ""])
    return out


def brief(en, first, second, previous, current, pending):
    """One line per suite. Keep the base rate and the actual intersection visible."""
    tr = lambda a, b: a if en else b
    def price(rows):
        count = sum(r["status"] == "pass" for r in rows)
        if not count or any(r["slot"] in pending for r in rows):
            return "—"
        number = f"{sum(D(r['usd']) for r in rows)/count:.4f}"
        return number if en else number.replace(".", ",")

    lines = []
    for bench, name in zip(draw.SIZES, ["Terminal-Bench", "DeepSWE"], strict=True):
        pairs = match(previous, current, bench)
        if not pairs:
            continue
        n = len(pairs)
        gained, lost, retained, _ = movement(pairs)
        old, new = zip(*pairs)
        cost = "—" if any(r["slot"] in pending for r in old) else f"{price(old)} → {price(new)}"
        lines.append(f"| {name} | {retained+lost}/{n} → {retained+gained}/{n} | {gained} | {lost} | {cost} |")
    if not lines:
        return []
    return [
        tr(f"**Bird {first} → {second} on matched trials**", f"**Bird {first} → {second} à essais identiques**"), "",
        tr("| Suite | Solved | Gained | Lost | Inference USD per solve |",
           "| Banc | Réussis | Gagnés | Perdus | Inférence par réussite en USD |"),
        "|---|---:|---:|---:|---:|", *lines, "",
        tr("Same task and attempt number with two grades. Cost includes failed trials. Hosting and technical incidents are excluded. A dash means no success or an unsettled charge.",
           "Même tâche et même numéro d’essai, avec deux verdicts. Le coût inclut les échecs et exclut l’hébergement et les incidents. Un tiret indique zéro réussite ou une facture en attente."), "",
    ]


def latest(en):
    keys = [key for key, _ in results.entries()]
    if len(keys) < 2:
        return []
    x, y = keys[-2:]
    old, new = [results.read(results.HERE/f"trials{s}.csv") for s in (x,y)]
    pending = {r["slot"] for s,rows in ((x,old),(y,new)) for r in diagnostics.incidents(s,rows)
               if r["replaced"] == "0" and D(r["reserved_usd"])}
    return brief(en, x, y, old, new, pending)
