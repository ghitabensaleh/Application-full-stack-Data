# tp6-agentique — Développement agentique (TP6)

Le TP6 met en place la démarche des features : instructions projet pour l'agent, templates,
skill et agents spécialisés, puis le flow complet sur une première feature, les avis.

Les fichiers lus par l'agent doivent rester là où il les cherche (`AGENTS.md` à la racine du
projet, `.github/` à la racine du dépôt) : ce dossier en donne le plan.

## Ce qui a été fait

| Étape | Résultat | Où |
|---|---|---|
| 0 | Instructions communes aux agents : stack, architecture, conventions, interdits | [`gearshare/AGENTS.md`](../../gearshare/AGENTS.md) |
| 1 | Templates du module, skill `fiche-feature` | [`docs/templates/`](../../gearshare/docs/templates), [`.github/skills/`](../../.github/skills) |
| 2 | Agents `planificateur` et `relecteur`, en lecture seule | [`.github/agents/`](../../.github/agents) |
| 3 et 4 | Fiche et plan de la feature avis, validés avant le code | [`features/avis/`](../../gearshare/docs/features/avis) |
| 5 | Implémentation pas à pas, revue, pull request | [`features/avis/revue.md`](../../gearshare/docs/features/avis/revue.md), [`prompts.md`](../../gearshare/docs/features/avis/prompts.md) |

Le même flow a ensuite servi pour deux autres features : [l'historique](../../gearshare/docs/features/historique)
et [la note de l'emprunteur](../../gearshare/docs/features/note-emprunteur). Le bilan est dans le
[retour d'expérience](../../gearshare/docs/retour-experience.md).

## Vérifier

```bash
cd gearshare
docker compose exec backend pytest tests/test_avis.py
```

Puis le parcours « Essayer en 5 minutes » du README principal.
