"""Offline appendix. Costs for missing verdicts stay outside competitive totals."""

from .summary import ARMS, LABELS, PROFILES, compare, frozen, metrics, totals


def render(d):
    sections = []
    for p, title in (
        ("git8", "Git · 8 192 jetons"),
        ("git4", "Git · 4 096 jetons"),
        ("local", "Python sans Git"),
    ):
        sections += [
            "## " + title,
            "",
            "| Version | Réussis sur les essais communs | Appels | Inférence USD |",
            "|---|---:|---:|---:|",
        ]
        for h, rs in compare(d, p).items():
            if rs:
                w, n, c, u = totals(rs)
                sections.append(
                    f"| {LABELS[ARMS.index(h)]} | {w}/{n} | {c} | {u:.5f} |"
                )
        sections += ["", "### Même comparaison avec H117 et H155 seuls", ""]
        for h, rs in compare(d, p, ("117", "155")).items():
            if rs:
                w, n, c, u = totals(rs)
                sections.append(f"- H{h} · {w}/{n} · {c} appels · {u:.5f} USD")
        if p == "git8":
            for ref in ("117", "155"):
                sections += ["", f"### Même comparaison avec H{ref} et H156 seuls", ""]
                for h, rs in compare(d, p, (ref, "156")).items():
                    if rs:
                        w, n, c, u = totals(rs)
                        sections.append(f"- H{h} · {w}/{n} · {c} appels · {u:.5f} USD")
        sections += ["", "### Registre complet du profil", ""]
        if p == "local":
            sections += [
                "Les 90 mesures antérieures sont dans [le premier registre](../ovh154/trials.csv). Seuls les nouveaux essais figurent ci-dessous.",
                "",
            ]
        sections += [
            "| Version | Notés | Sans verdict | Appels sans verdict | USD sans verdict | Sorties à la limite | Réparations au 2ᵉ appel |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for h in PROFILES[p][1]:
            rs = [row for key, row in d.items() if key[0] == p and key[2] == h]
            missing = [r for r in rs if r["verdict"] == "ungraded"]
            c, u = metrics(missing)
            end = sum(int(r["length_finishes"]) for r in rs)
            repair = (
                sum(int(r["repair_second"]) for r in rs)
                if all(r["repair_second"] for r in rs)
                else "—"
            )
            sections.append(
                f"| {LABELS[ARMS.index(h)]} | {len(rs) - len(missing)}/{len(rs)} | {len(missing)} | {c} | {u:.5f} | {end} | {repair} |"
            )
        sections += [
            "",
            "| Exercice | "
            + " | ".join(LABELS[ARMS.index(h)] for h in PROFILES[p][1])
            + " |",
            "|---|" + "---:|" * len(PROFILES[p][1]),
        ]
        for name in PROFILES[p][0]:
            for i in range(1, PROFILES[p][2] + 1):
                cells = []
                for h in PROFILES[p][1]:
                    r = d[p, name, h, i]
                    status = {"pass": "✓", "fail": "×", "ungraded": "?"}[r["verdict"]]
                    cells.append(f"{status} {r['calls_metered']}")
                sections.append(
                    f"| {name}"
                    + (f" ({i})" if p == "local" else "")
                    + " | "
                    + " | ".join(cells)
                    + " |"
                )
        sections.append("")
    return "\n".join(
        [
            "# Essais internes OVH · verdicts et compteurs",
            "",
            "✓ indique une livraison acceptée, × un échec vérifié et ? une absence de verdict. Le nombre associé est le nombre d’appels mesurés. Le comparateur mini* est adapté de mini-swe-agent 2.4.6. Les réparations sont des demandes locales du contrôleur. Les coûts sont des estimations hors hébergement.",
            "",
            *sections,
        ]
    )


if __name__ == "__main__":
    print(render(frozen()), end="")
