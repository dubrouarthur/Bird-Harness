"""Offline comparison of closed Qwen trials. Run from bench/campaign with -m round34.report."""
import argparse
import csv
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

from next24 import compare
from next24.compare import fmt

HERE = Path(__file__).parent
TB, REPO = "terminal", "repository-local"
SYMBOLS = {"pass": "✓", "fail": "×", "infra": "I", "interrupted": "B", "not_run": "Ø"}
SCORED = {"pass", "fail"}


def validate(rows):
    slots = {i: (t, a, TB if b == compare.prices.TB else REPO) for i, b, t, a in compare.allocation()}
    seen = set()
    for r in rows:
        i = int(r["slot"])
        if i in seen or slots.get(i) != (r["task"], int(r["attempt"]), r["panel"]):
            raise ValueError("Unexpected or duplicate schedule entry")
        seen.add(i)
        v = r["verdict"]
        calls = int(r["calls"])
        if (v not in SYMBOLS or (calls == 0) != (v == "not_run") or
                v in SCORED and (r["stop"] == "budget" or r["archived_verdict"] == "infra")):
            raise ValueError("Inconsistent closed verdict")
        for key in ("calls", "prompt_tokens", "output_tokens", "seconds", "reserve_usd", "usd_with_reserves"):
            x = D(r[key])
            if (not x.is_finite() or x < 0 or
                    key in ("reserve_usd", "usd_with_reserves") and x * 10**9 % 1 or
                    key in ("prompt_tokens", "output_tokens", "calls") and not r[key].isdecimal()):
                raise ValueError("Invalid trial amount")
        if D(r["reserve_usd"]) > D(r["usd_with_reserves"]):
            raise ValueError("Reservation exceeds total")
        if r["panel"] == REPO and v in SCORED:
            if r["delivered"] not in ("True", "False"):
                raise ValueError("Missing delivery verdict")
            for k in ("public", "contract"):
                n, total = int(r[k + "_passed"]), int(r[k + "_total"])
                if not 0 <= n <= total or total <= 0 or v == "pass" and (n < total or r["delivered"] != "True"):
                    raise ValueError("Inconsistent repository checks")


def bucket(rows):
    return {(r["task"], int(r["attempt"])): r for r in rows}


def trio(pool, task):
    return [pool[task, i] for i in (1, 2, 3) if (task, i) in pool]


def symbols(pool, task):
    return " ".join(SYMBOLS[pool[task, i]["verdict"]] if (task, i) in pool else "·" for i in (1, 2, 3))


def paired(previous, current, names):
    return [t for t in names if all(len(group) == 3 and all(r["verdict"] in SCORED for r in group)
                                   for group in (trio(previous, t), trio(current, t)))]


def wins(rows):
    return sum(r["verdict"] == "pass" for r in rows)


def costs(rows):
    total = sum((D(r["usd_with_reserves"]) for r in rows), D(0))
    reserve = sum((D(r.get("reserve_usd", 0)) for r in rows), D(0))
    return total - reserve, reserve, total


def metrics(rows):
    n = len(rows)
    counts = Counter(r["task"] for r in rows if r["verdict"] == "pass")
    result = dict(passes=wins(rows), pass_all3=D(sum(k == 3 for k in counts.values())) * 3 / n,
                  calls_per_trial=sum(D(r["calls"]) for r in rows) / n,
                  agent_s_per_trial=sum(D(r["seconds"]) for r in rows) / n)
    try:
        usd = compare.sensitivity(rows)[1]
    except ValueError:
        return result  # Never substitute local charges for simulated public prices.
    if usd > 0:
        result["hlb_usd_per_trial"] = usd / n
        if result["passes"]:
            result["hlb_usd_per_pass"] = usd / result["passes"]
    return result


def positions(data, names, old, new):
    pool = compare.numbers(data, names)
    a, b = metrics(old), metrics(new)
    entries = [*pool.values(), a, b]
    if all("hlb_usd_per_trial" in r for r in entries):
        high = max(r["passes"] for r in entries)
        low = min(r["hlb_usd_per_trial"] for r in entries)
        for r in entries:
            r["relative"] = 70 * D(r["passes"]) / high + 30 * low / r["hlb_usd_per_trial"]
    lines = ["| Mesure | 33 | Position | 34 | Position | Meilleure référence |",
             "|---|---:|---:|---:|---:|---|"]
    for key, label, digits, direction in (
        ("passes", f"Réussites sur {len(old)}", 0, 1), ("pass_all3", "Tâches à 3/3", 1, 1),
        ("hlb_usd_per_trial", "USD simulés/essai", 5, -1), ("hlb_usd_per_pass", "USD simulés/réussite", 5, -1),
        ("relative", "Indice simulé 70/30", 2, 1), ("calls_per_trial", "Appels/essai", 1, -1),
        ("agent_s_per_trial", "Secondes/essai", 1, -1)):
        def show(v):
            return fmt(100*v, digits) + " %" if key == "pass_all3" else fmt(v, digits)

        references = {h: r[key] for h, r in pool.items() if r.get(key) is not None}
        if not references or key not in a and key not in b:
            continue
        best = max(references.values(), key=lambda x: direction*x)
        leaders = sorted(compare.DISPLAY[h] for h, v in references.items() if v == best)
        row = [label]
        for result in (a, b):
            if key not in result:
                row += ["—", "—"]
                continue
            x = result[key]
            rank = 1 + sum(direction*(v-x) > 0 for v in references.values())
            tie = "=" if x in references.values() else ""
            row += [show(x), f"{tie}{rank}/{1+len(references)}"]
        lines.append("| " + " | ".join(row + [show(best) + " · " + ", ".join(leaders)]) + " |")
    return lines


def report(rows):
    validate(rows)
    data, groups = compare.inputs()
    names = groups[compare.prices.TB]
    original = compare.local33()
    previous = bucket([dict(r, verdict="interrupted") if r["stop"] == "budget" else r for r in original])
    current = bucket(rows)
    names_ok = paired(previous, current, names)
    old, new = ([r for t in names_ok for r in trio(pool, t)] for pool in (previous, current))
    lines = ["# Bird 34 · Qwen4‑35B‑A3B · effort élevé", "",
             f"**{len(rows)}/72 créneaux documentés.** Deux panels locaux distincts. "
             "Aucun rang officiel de Bird sur Harness Hub.", "", "## Terminal-Bench 2.1 · tâches communes", ""]
    if new:
        n = len(new)
        deltas = [wins(trio(current, t)) - wins(trio(previous, t)) for t in names_ok]
        delta = wins(new) - wins(old)
        change = f"{100*delta/n:+.1f}".replace(".", ",")
        lines += [f"**{len(names_ok)}/12 tâches comparables. Bird 33 obtient {wins(old)}/{n}, Bird 34 obtient "
                  f"{wins(new)}/{n} ({change} points).** "
                  f"En hausse sur {sum(v>0 for v in deltas)}, en baisse sur {sum(v<0 for v in deltas)}, "
                  f"inchangé sur {deltas.count(0)}.", "", *positions(data, names_ok, old, new), "",
                  "![Tâches et appels comparés](paired.svg)", "",
                  "Chaque position insère une version de Bird parmi les 25 références sur ces seules tâches. "
                  "Le signe = indique une égalité exacte. Le coût par réussite exclut les harnais sans réussite. "
                  "L’indice commun rapporte la résolution au maximum (70 %) et le coût minimal par essai au coût "
                  "de chacun (30 %) sur les 25 références et les deux versions de Bird.", "",
                  "Les coûts simulés utilisent les [tarifs du classement](../next24/comparison.md) et le cache "
                  "reconstitué à partir des reçus Pearl. Une réserve ou un reçu incompatible empêche la simulation "
                  "pour la version concernée et le calcul de l’indice commun.", ""]
    else:
        lines += ["Aucune tâche avec trois verdicts admissibles de chaque côté.", ""]
    lines += [f"Le score historique de Bird 33 reste {wins(original)}/36. Ses arrêts pour budget, archivés en échecs, "
              "sont ici des interruptions comme pour Bird 34. Une seule interruption, absence ou erreur technique "
              "écarte la tâche entière des deux côtés. Un essai vérifié à l’échéance conserve le verdict du vérificateur. "
              "Un blocage de l’agent reste un échec si le vérificateur le constate.", "",
              "✓ réussite · × échec · B budget · I infrastructure · Ø aucun appel soldé · « · » créneau absent. "
              "Les trois symboles de chaque série suivent l’ordre des essais.", "",
              "| Tâche | 33 | 34 | Écart en réussites |", "|---|---|---|---:|"]
    for t in names:
        delta = wins(trio(current, t)) - wins(trio(previous, t))
        change = (f"{delta:+d}" if delta else "0") if t in names_ok else "—"
        lines.append(f"| `{t}` | {symbols(previous,t)} | {symbols(current,t)} | {change} |")
    lines += ["", "## Dépôts · contrôles locaux sur des tâches DeepSWE 1.1", "",
              "Pour un dépôt, la comparaison Git porte sur la base et le dernier commit. Les modifications "
              "non commitées sont absentes du patch évalué. Une différence vide ne dit pas si le travail est "
              "resté dans les fichiers ou si aucune modification n’a été effectuée. [Tests du mécanisme](delivery/README.md)", "",
              "Les trois dernières colonnes comptent les essais notés avec livraison Git, tous les tests publics "
              "réussis et tous les contrôles locaux réussis, respectivement. Ces contrôles ne reproduisent pas "
              "le vérificateur officiel. Aucune comparaison avec les scores DeepSWE publics.", "",
              "| Tâche | 34 | Livré | Public | Contrat |", "|---|---|---:|---:|---:|"]
    for t in groups[compare.prices.SWE]:
        valid = [r for r in trio(current, t) if r["verdict"] in SCORED]
        ns = [sum(r["delivered"] == "True" for r in valid)]
        ns += [sum(r[k+"_passed"] == r[k+"_total"] for r in valid) for k in ("public", "contract")]
        parts = [f"{v}/{len(valid)}" if valid else "—" for v in ns]
        lines.append(f"| `{t}` | {symbols(current,t)} | " + " | ".join(parts) + " |")
    lines += ["", "## Couverture et coûts réels en USD", "",
              "| Série | Lignes | Réussis/notés | B | I | Ø | Soldé | Réservé | Avec réserves |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for label, subset in [("34 · Terminal", [r for r in rows if r["panel"] == TB]),
                          ("34 · Dépôts", [r for r in rows if r["panel"] == REPO]),
                          ("33 · Terminal comparable", old), ("34 · Terminal comparable", new)]:
        c = Counter(r["verdict"] for r in subset)
        score = f"{c['pass']}/{c['pass']+c['fail']}" if c["pass"]+c["fail"] else "—"
        lines.append(f"| {label} | {len(subset)} | {score} | {c['interrupted']} | {c['infra']} | "
                     f"{c['not_run']} | " + " | ".join(fmt(x,9) for x in costs(subset)) + " |")
    paid, reserve, total = costs(rows)
    lines += ["", f"**34 · lignes exportées uniquement.** {fmt(paid,9)} USD soldés et {fmt(reserve,9)} USD "
              f"réservés, soit {fmt(total,9)} USD avec réserves. Les coûts incluent les incidents et les interruptions. "
              "Les deux dernières lignes isolent des sous-ensembles et ne s’ajoutent pas au total.", "",
              "Candidat de recherche `1008e8046746bdd778e06d4099cea7c63a7c39f7` · Qwen4‑35B‑A3B FP8 "
              "sur Pearl Research via Hugging Face. Le correcteur Terminal utilise les consignes et les tests publics "
              "épinglés dans une image locale allégée. La seconde vague prend uniquement des emplacements encore "
              "vierges. Le fichier répertorie les appels dont le plafond de sortie a été abaissé lors de la "
              "réservation sous les anciennes règles de coût. Les colonnes de commandes et d’écritures comptent "
              "les propositions et ne garantissent pas leur exécution.", "",
              "Ne retenir que les tâches complètes peut favoriser les tâches courtes. L’échantillon est restreint, la réservation "
              "des appels a changé, les machines, la route et les chronomètres diffèrent de Harbor. Ces écarts "
              "descriptifs ne démontrent ni gain causal ni avantage de vitesse.", "",
              "[Essais 33](../twelve/trials.csv) · [Essais 34](trials.csv) · [Plan](../next24/schedule.csv) · "
              "[Références 0.1.19](../next24/pricing/task_metrics.csv) · [Calcul](report.py)", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=HERE / "trials.csv")
    parser.add_argument("--output", type=Path, default=HERE / "report.md")
    args = parser.parse_args()
    with args.input.open(encoding="utf-8", newline="") as stream:
        page = report(list(csv.DictReader(stream)))
    args.output.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
