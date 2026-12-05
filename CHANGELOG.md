# Changelog

Toutes les versions de VéloCité. Métriques sur le même jeu de test (20 %, stratifié, graine 42).

## [1.0.0] - 2026-12-05

Première version « service » du prototype.

### Corrigé
- Métriques identiques à chaque exécution : graines de `params.yaml` lues par `prepare.py` et `train.py`.
- Versions des dépendances épinglées (`==`).
- API : `"meteo": "neige"`, `"heure": 25`, champ manquant ou inconnu → 422 au lieu de 500 / 200.
- Un seul encodage partagé entre l'entraînement et l'API.

### Ajouté
- Empreinte md5 des données, `run.sh`, porte de qualité (ROC AUC ≥ 0.80, F1 ≥ 0.50).
- Tests pytest (données, porte de qualité, API), CI GitHub Actions, Dockerfile et `compose.yaml`.
- `/health` renvoie la version.
- Bonus : ruff + pre-commit, Dependabot, image non-root, publication GHCR.

### Métriques
| Réglage | Accuracy | F1 | ROC AUC |
|---|---|---|---|
| `n_estimators: 200`, `max_depth: 8` | 0.7807 | 0.5874 | 0.8588 |
