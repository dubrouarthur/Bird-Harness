# Essais internes OVH · verdicts et compteurs

✓ indique une livraison acceptée, × un échec vérifié et ? une absence de verdict. Le nombre associé est le nombre d’appels mesurés. Le comparateur mini* est adapté de mini-swe-agent 2.4.6. Les réparations sont des demandes locales du contrôleur. Les coûts sont des estimations hors hébergement.

## Git · 8 192 jetons

| Version | Réussis sur les essais communs | Appels | Inférence USD |
|---|---:|---:|---:|
| H117 | 4/6 | 120 | 0.29036 |
| H154 | 4/6 | 103 | 0.25850 |
| H155 | 4/6 | 62 | 0.16667 |
| H156 | 4/6 | 74 | 0.23996 |
| mini* | 5/6 | 55 | 0.23269 |

### Même comparaison avec H117 et H155 seuls

- H117 · 4/7 · 147 appels · 0.37180 USD
- H155 · 4/7 · 67 appels · 0.19090 USD

### Même comparaison avec H117 et H156 seuls

- H117 · 5/8 · 164 appels · 0.39994 USD
- H156 · 5/8 · 108 appels · 0.33681 USD

### Même comparaison avec H155 et H156 seuls

- H155 · 4/7 · 67 appels · 0.19090 USD
- H156 · 4/7 · 92 appels · 0.30477 USD

### Registre complet du profil

| Version | Notés | Sans verdict | Appels sans verdict | USD sans verdict | Sorties à la limite | Réparations au 2ᵉ appel |
|---|---:|---:|---:|---:|---:|---:|
| H117 | 8/8 | 0 | 0 | 0.00000 | 5 | 8 |
| H154 | 7/8 | 1 | 32 | 0.12906 | 8 | 8 |
| H155 | 7/8 | 1 | 32 | 0.08902 | 6 | 2 |
| H156 | 8/8 | 0 | 0 | 0.00000 | 5 | 0 |
| mini* | 8/8 | 0 | 0 | 0.00000 | 8 | — |

| Exercice | H117 | H154 | H155 | H156 | mini* |
|---|---:|---:|---:|---:|---:|
| savepoints | ✓ 26 | ✓ 20 | ✓ 18 | ✓ 16 | ✓ 6 |
| transfers | × 8 | × 8 | × 4 | × 4 | × 5 |
| wallclock | × 27 | ? 32 | × 5 | × 18 | ✓ 13 |
| ruleset | ✓ 28 | ✓ 18 | ✓ 15 | ✓ 17 | ✓ 12 |
| bridges | ✓ 24 | ✓ 27 | ✓ 10 | ✓ 10 | ✓ 7 |
| fare | ✓ 29 | ✓ 22 | ✓ 11 | ✓ 23 | ✓ 12 |
| roster | × 5 | × 8 | × 4 | × 4 | ✓ 13 |
| alarms | ✓ 17 | ✓ 25 | ? 32 | ✓ 16 | ✓ 7 |

## Git · 4 096 jetons

| Version | Réussis sur les essais communs | Appels | Inférence USD |
|---|---:|---:|---:|
| H117 | 0/4 | 39 | 0.09653 |
| H154 | 1/4 | 41 | 0.08339 |
| H155 | 0/4 | 26 | 0.07783 |
| mini* | 1/4 | 26 | 0.09136 |

### Même comparaison avec H117 et H155 seuls

- H117 · 0/4 · 39 appels · 0.09653 USD
- H155 · 0/4 · 26 appels · 0.07783 USD

### Registre complet du profil

| Version | Notés | Sans verdict | Appels sans verdict | USD sans verdict | Sorties à la limite | Réparations au 2ᵉ appel |
|---|---:|---:|---:|---:|---:|---:|
| H117 | 4/8 | 4 | 88 | 0.17174 | 7 | 8 |
| H154 | 5/8 | 3 | 66 | 0.12234 | 6 | 8 |
| H155 | 6/8 | 2 | 44 | 0.10553 | 9 | 0 |
| mini* | 8/8 | 0 | 0 | 0.00000 | 14 | — |

| Exercice | H117 | H154 | H155 | mini* |
|---|---:|---:|---:|---:|
| savepoints | ? 22 | ✓ 21 | ? 22 | ✓ 7 |
| transfers | × 5 | × 8 | × 4 | × 5 |
| wallclock | × 21 | × 8 | × 14 | × 5 |
| ruleset | ? 22 | ? 22 | ✓ 11 | ✓ 20 |
| bridges | ? 22 | ? 22 | ✓ 17 | ✓ 7 |
| fare | × 6 | × 8 | × 4 | ✓ 11 |
| roster | × 7 | ✓ 17 | × 4 | × 5 |
| alarms | ? 22 | ? 22 | ? 22 | ✓ 7 |

## Python sans Git

| Version | Réussis sur les essais communs | Appels | Inférence USD |
|---|---:|---:|---:|
| H117 | 29/30 | 250 | 0.33992 |
| H154 | 30/30 | 224 | 0.29667 |
| H155 | 30/30 | 220 | 0.28406 |
| mini* | 29/30 | 168 | 0.20055 |

### Même comparaison avec H117 et H155 seuls

- H117 · 29/30 · 250 appels · 0.33992 USD
- H155 · 30/30 · 220 appels · 0.28406 USD

### Registre complet du profil

Les 90 mesures antérieures sont dans [le premier registre](../ovh154/trials.csv). Seuls les nouveaux essais figurent ci-dessous.

| Version | Notés | Sans verdict | Appels sans verdict | USD sans verdict | Sorties à la limite | Réparations au 2ᵉ appel |
|---|---:|---:|---:|---:|---:|---:|
| H155 | 30/30 | 0 | 0 | 0.00000 | 1 | — |

| Exercice | H155 |
|---|---:|
| periods (1) | ✓ 6 |
| periods (2) | ✓ 9 |
| periods (3) | ✓ 6 |
| ledger (1) | ✓ 5 |
| ledger (2) | ✓ 5 |
| ledger (3) | ✓ 5 |
| discovery (1) | ✓ 9 |
| discovery (2) | ✓ 5 |
| discovery (3) | ✓ 7 |
| quota (1) | ✓ 6 |
| quota (2) | ✓ 7 |
| quota (3) | ✓ 7 |
| windows (1) | ✓ 6 |
| windows (2) | ✓ 9 |
| windows (3) | ✓ 6 |
| records (1) | ✓ 21 |
| records (2) | ✓ 5 |
| records (3) | ✓ 10 |
| rewrite (1) | ✓ 5 |
| rewrite (2) | ✓ 5 |
| rewrite (3) | ✓ 9 |
| ttl (1) | ✓ 5 |
| ttl (2) | ✓ 14 |
| ttl (3) | ✓ 9 |
| graph (1) | ✓ 6 |
| graph (2) | ✓ 6 |
| graph (3) | ✓ 12 |
| cursor (1) | ✓ 5 |
| cursor (2) | ✓ 5 |
| cursor (3) | ✓ 5 |
