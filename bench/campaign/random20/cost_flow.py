"""Separate graded repository work by what reached the fresh verifier."""
from decimal import Decimal as D


def groups(trials, checks, events):
    bins = {"Diff vide": [], "Diff non vide en échec": [], "Réussite": []}
    seen = set()
    unresolved = {e["slot"] for e in events if e["replaced"] == "0" and D(e["reserved_usd"])}
    for trial in trials:
        slot = trial["slot"]
        if slot in seen:
            raise ValueError("Duplicate attempt")
        seen.add(slot)
        if trial["benchmark"] != "deep-swe" or trial["status"] == "infra":
            continue
        full = int(checks[slot]["patch_bytes"])
        if full < 0 or trial["status"] not in {"pass", "fail"} or (not full and trial["status"] == "pass"):
            raise ValueError("Inconsistent repository receipt")
        group = ("Réussite" if trial["status"] == "pass" else
                 "Diff non vide en échec" if full else "Diff vide")
        bins[group].append(trial)
    selected = [r for rows in bins.values() for r in rows]
    if not selected:
        return []
    total = sum(D(r["usd"]) for r in selected)
    complete = total > 0 and not any(r["slot"] in unresolved for r in selected)
    result = []
    for label, rows in bins.items():
        amount = sum((D(r["usd"]) for r in rows), D(0))
        pending = any(r["slot"] in unresolved for r in rows)
        result.append((label, len(rows), sum(int(r["calls"]) for r in rows),
                       sum((D(r["seconds"]) for r in rows), D(0)),
                       None if pending else amount, amount/total if complete else None))
    return result


def report():
    from random20 import results, diagnostics

    out = ["### Où passe l’inférence sur DeepSWE ?", "",
           "Chaque série couvre ses essais notés, y compris les échecs. Les temps agent sont additionnés. "
           "Les montants excluent machines et incidents. Une réserve sur un essai noté masque son montant de "
           "groupe et toutes les parts de cette série. Les groupes n’indiquent pas ce qui aurait pu être économisé.",
           "", "| Bird | Résultat du vérificateur | Essais | Appels | Minutes | Inférence USD | Part des USD |",
           "|---|---|---:|---:|---:|---:|---:|"]
    for version, _ in results.entries():
        trials = results.read(results.HERE / f"trials{version}.csv")
        checks = diagnostics.read(version, trials)
        events = diagnostics.incidents(version, trials)
        for label, n, calls, secs, usd, share in groups(trials, checks, events):
            amount = f"{usd:.6f}" if usd is not None else "—"
            pct = f"{share*100:.1f} %" if share is not None else "—"
            out.append(f"| {version} | {label} | {n} | {calls} | {secs/60:.1f} | {amount} | {pct} |".replace(".", ","))
    return out + [""]
