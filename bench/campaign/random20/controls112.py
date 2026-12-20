"""Cross-check raw verifier controls and the separate two-arm pilot."""

import json
import re
from pathlib import Path

if __package__:
    from . import calibrate111, net110, paired88
else:
    import calibrate111
    import net110
    import paired88

HERE = Path(__file__).parent


def measures(data):
    entries = {}
    for pair in data["controls"]:
        i = pair["slot"]
        if i not in calibrate111.TASKS or i in entries:
            raise ValueError("Unexpected control")
        if not re.fullmatch(r"[a-f0-9]{24}", pair["job"]):
            raise ValueError("Job identity")
        if pair["policy"] != net110.offline_policy():
            raise ValueError("Policy")
        for case in ("empty", "reference"):
            row = pair[case]
            if (row["slot"], row["case"]) != (i, case):
                raise ValueError("Control mismatch")
        fresh, existing = net110.validate_controls(pair["empty"], pair["reference"])
        if paired88.PLAN[i]["task"] != calibrate111.TASKS[i]:
            raise ValueError("Task mismatch")
        entries[i] = (
            f"| [{i} · {calibrate111.TASKS[i].split('-')[0]}](https://huggingface.co/jobs/adubrou/{pair['job']}) | 0/{fresh} | {fresh}/{fresh} | {existing}/{existing} |"
        )
    header = [
        (
            f"**{len(entries)}/11 tâches du tirage** avec deux témoins conformes sous la politique locale. "
            "Chaque ligne exige un échec du correctif vide, une réussite de la référence et tous les tests existants réussis dans les deux cas. "
            "Ces contrôles portent sur le vérificateur et son environnement. Ils ne mesurent pas la capacité du modèle à résoudre la tâche."
        ),
        "",
        "| Tâche et journal | Vide · nouveaux | Référence · nouveaux | Existants dans les deux cas |",
        "|---|---:|---:|---:|",
    ]
    return "\n".join(header + [entries[i] for i in sorted(entries)])


def pair_report(data):
    rows = data["go111"]
    if {r["arm"] for r in rows} != {"on", "off"} or len(rows) != 2:
        raise ValueError("Two arms required")
    text = [
        "| Continuité Qwen · Go | Nouveaux | Existants | Appels | Requêtes avec état | Durée (s) | Inférence (USD) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        label = "Activée" if row["arm"] == "on" else "Désactivée"
        linked = row["linked_requests"]
        if (row["arm"] == "on") != bool(linked) or not 0 <= linked <= row["calls"]:
            raise ValueError("Transport")
        if (row["v"], row["slot"], row["f2p_total"], row["p2p_total"]) != (
            111,
            19,
            20,
            17,
        ):
            raise ValueError("Wrong pilot")
        if row["reward"] != int((row["f2p_passed"], row["p2p_passed"]) == (20, 17)):
            raise ValueError("Verifier")
        seconds = f"{row['elapsed']:.2f}".replace(".", ",")
        usd = f"{row['nano'] / 1e9:.6f}".replace(".", ",")
        text.append(
            f"| [{label}](https://huggingface.co/jobs/adubrou/{row['job']}) | {row['f2p_passed']}/20 | {row['p2p_passed']}/17 | {row['calls']} | {linked} | {seconds} | {usd} |"
        )
    return "\n".join(text)


if __name__ == "__main__":
    raw = json.loads((HERE / "controls112.json").read_text())
    print(measures(raw))
    print()
    print(pair_report(raw))
