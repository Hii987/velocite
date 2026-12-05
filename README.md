# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

[![CI](https://github.com/Hii987/velocite/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Hii987/velocite/actions/workflows/ci.yml)

TP maison du cours MLOps (aivancity, PGE3). Réalisé par **Hii987**, seul (effectif de la classe impair),
avec l'aide de **Claude** (assistant IA d'Anthropic) en guise de binôme : code, relecture et fusion
des pull requests, documentation.
Le prototype d'un data scientist, qui « marchait sur son PC », devient un service
**versionné, reproductible, testé, intégré en continu, conteneurisé et étiqueté**.

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle
s'occupe d'une station bien réelle : celle de **Paris-Bercy, devant l'Accor Arena**
(12e). À la sortie d'un concert, des centaines de spectateurs cherchent un vélo
en même temps ; le week-end, Bercy Village et le parc de Bercy attirent du monde.
L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer à
l'avance un camion de vélos.

Le modèle est une forêt aléatoire (scikit-learn) servie par une API FastAPI :
`POST /predict` reçoit un relevé et renvoie le risque (0 à 1) que la station soit vide dans l'heure.

## Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).

- **Réel** : dates, vacances de la Toussaint (zone C), 1er et 11 Novembre, programmation
  de l'Accor Arena, météo heure par heure à Bercy (`meteo_bercy.csv`, Open-Meteo, licence CC BY 4.0).
- **Simulé** : le nombre de vélos et la cible (`src/generer_donnees.py` les recrée à l'identique).

| Colonne | Signification |
|---|---|
| `date_heure` | date et heure du relevé (heure de Paris) |
| `heure` | 0 à 23 |
| `jour_semaine` | `lundi` … `dimanche` |
| `vacances_scolaires` | 1 pendant les vacances de la Toussaint |
| `jour_ferie` | 1 le 1er et le 11 novembre |
| `meteo` | `soleil`, `nuageux` ou `pluie` |
| `temperature` | température de l'heure, en °C |
| `velos_dispo` | vélos présents au moment du relevé (0 à 35) |
| `evenement_arena` | `aucun`, `concert` ou `spectacle` (de 18 h à 23 h les soirs d'événement) |
| `evenement_nom` | nom de l'artiste ou du spectacle (vide sinon) |
| `vide_dans_1h` | **cible** : 1 si la station a été vide dans l'heure suivante |

## Structure

```
data/raw/                   données brutes (md5 vérifié par run.sh)
params.yaml                 tous les réglages : chemins, md5, graines, modèle, seuils de qualité
run.sh                      chaîne complète : md5 -> prepare -> train -> evaluate -> porte de qualité
src/check_data.py           contrôle de l'empreinte md5 (hashlib, marche partout)
src/prepare.py              encodage + découpage -> data/processed/
src/train.py                entraînement -> models/model.pkl
src/evaluate.py             évaluation -> metrics.json (versionné)
src/quality_gate.py         refuse un modèle sous les seuils
src/predict.py              encodage commun + prédiction sur un CSV
app/main.py                 API FastAPI (/health, /predict) avec validation des entrées
tests/                      pytest : données, porte de qualité, encodage, API
Dockerfile, compose.yaml    image python:3.12-slim (non-root) + healthcheck
.github/workflows/          CI (lint, run.sh, pytest, Docker) et publication GHCR
VERSION, CHANGELOG.md       version servie par /health, historique des versions
```

## Tout relancer depuis un poste neuf

Prérequis : Git, Python 3.12, Docker.

```bash
git clone https://github.com/Hii987/velocite.git
cd velocite
python3.12 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt    # versions épinglées (==)
./run.sh                           # md5, prepare, train, evaluate, porte de qualité
pytest                             # tests données, porte de qualité, API
docker compose up -d --build --wait
curl http://localhost:8000/health
```

Pour les développeurs (lint à chaque commit) :

```bash
pip install -r requirements-dev.txt
pre-commit install
```

Si le port 8000 est déjà pris : `PORT=8001 docker compose up -d --build --wait`.
Pour lancer une version précise de l'image : `VERSION=1.0.0 docker compose up -d`.

## Métriques obtenues et preuve de reproductibilité

Jeu de test : 20 % des relevés (269 lignes), découpage stratifié, graine 42.

| Version | Réglage | Accuracy | F1 | ROC AUC |
|---|---|---|---|---|
| 1.0.0 | `max_depth: 8` | 0.7807 | 0.5874 | 0.8588 |
| 1.1.0 | `max_depth: 4` | 0.7658 | 0.5882 | 0.8628 |

Deux `./run.sh` de suite donnent **exactement** les mêmes métriques, et `metrics.json`
(versionné) ne change pas : `git status` reste propre.

```
$ ./run.sh | grep accuracy
{'accuracy': 0.7658, 'f1': 0.5882, 'roc_auc': 0.8628}
$ ./run.sh | grep accuracy
{'accuracy': 0.7658, 'f1': 0.5882, 'roc_auc': 0.8628}
$ git status --short
$
```

La CI le vérifie aussi à chaque push : après `./run.sh`, l'étape
`git diff --exit-code metrics.json` échoue si les métriques ont bougé.

### Seuils de la porte de qualité (`params.yaml`, section `quality`)

| Seuil | Valeur | Justification |
|---|---|---|
| `min_roc_auc` | **0.80** | Un modèle au hasard a 0.5. Sur 10 découpages différents (graines 0 à 9), notre modèle varie de 0.82 à 0.92 (moyenne 0.88) : 0.80 est sous la variabilité normale, donc il ne refuse pas un bon modèle par malchance, mais il refuse un modèle nettement dégradé. |
| `min_f1` | **0.50** | La cible est déséquilibrée (20 % de « vide ») : l'accuracy seule serait trompeuse (prédire toujours « pas vide » donne 80 %). Prédire toujours « vide » donne F1 = 0.33. Sur 10 graines, notre F1 varie de 0.54 à 0.71 (moyenne 0.61) : 0.50 garantit qu'on détecte réellement une bonne part des stations vides sans trop de fausses alertes (chaque alerte = un camion envoyé). |

`run.sh` s'arrête (code de sortie 1, CI rouge, image Docker non construite) si l'un des deux
seuils n'est pas atteint.

## Intégration continue

Le workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) tourne à chaque push et à
chaque pull request :

1. **Lint** : `ruff check .`
2. **run.sh + pytest** : installation des versions épinglées, `./run.sh`, contrôle que
   `metrics.json` n'a pas changé, `pytest -v`
3. **Image Docker** : `docker compose up --build --wait` (attend `healthy`), puis `curl` sur
   `/health` et `/predict`

Le badge en haut de ce README affiche l'état du dernier passage sur `main`.

## Docker et API

```
$ docker compose ps
NAME                 IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
kit-velocite-api-1   velocite:1.0.0   "uvicorn app.main:ap…"   api       7 seconds ago   Up 6 seconds (healthy)   0.0.0.0:8001->8000/tcp, [::]:8001->8000/tcp

$ curl http://localhost:8001/health
{"status":"ok","version":"1.0.0"}
```

Sortie de concert, un mardi soir de pluie, 3 vélos restants :

```
$ curl -X POST http://localhost:8001/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.74,"vide_dans_1h":true}
HTTP 200
```

Le même relevé avec `"meteo": "neige"` est **refusé** (422, et plus 500) :

```
$ curl -X POST http://localhost:8001/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'","input":"neige","ctx":{"expected":"'soleil', 'nuageux' or 'pluie'"}}]}
HTTP 422
```

Et `"heure": 25` aussi :

```
{"detail":[{"type":"less_than_equal","loc":["body","heure"],"msg":"Input should be less than or equal to 23","input":25,"ctx":{"le":23}}]}
HTTP 422
```

## Deux versions : v1.0.0 et v1.1.0

La v1.1.0 change **un seul réglage** dans `params.yaml` : `max_depth` passe de 8 à 4
(détail et métriques avant / après dans [CHANGELOG.md](CHANGELOG.md)).

**La v1.1.0 est-elle meilleure ?** Un peu : ROC AUC +0.004 et F1 +0.001, pour 1,5 point
d'accuracy en moins ; sur 10 découpages différents, la profondeur 4 a aussi une ROC AUC moyenne plus
haute (0.885 contre 0.877) : des arbres moins profonds sur-apprennent moins sur 1075 lignes.
**La garderiez-vous en service ?** Oui : elle passe la porte de qualité, classe mieux les
risques (ROC AUC), détecte autant de stations vides (F1) et le modèle est plus simple ;
le gain reste faible, et on peut revenir à `velocite:1.0.0` en une commande.

Passer d'une version à l'autre (les deux images existent) :

```
$ VERSION=1.1.0 docker compose up -d --wait
 Container kit-velocite-api-1 Healthy
$ curl http://localhost:8001/health
{"status":"ok","version":"1.1.0"}
$ VERSION=1.0.0 docker compose up -d --wait   # retour en arrière
 Container kit-velocite-api-1 Healthy
$ curl http://localhost:8001/health
{"status":"ok","version":"1.0.0"}
$ docker images velocite
REPOSITORY   TAG       SIZE
velocite     1.1.0     697MB
velocite     1.0.0     702MB
```

## Défauts trouvés

| # | Défaut | Cause | Correction |
|---|---|---|---|
| 1 | Deux lancements de `prepare → train → evaluate` donnent des métriques différentes (ROC AUC 0.85 puis 0.89) | `train_test_split` sans `random_state` : le jeu de test change à chaque fois | `random_state=params["seed"]` lu dans `params.yaml` (`prepare.seed`) |
| 2 | Même cause, deuxième source de hasard | `RandomForestClassifier` sans `random_state` : les arbres changent à chaque fois | `random_state=params["seed"]` (`train.seed`) |
| 3 | Les graines de `params.yaml` existaient mais n'étaient **pas lues** | Le code ignorait `seed` | Graines lues par `prepare.py` et `train.py` |
| 4 | Le projet ne s'installera pas pareil dans six mois | `requirements.txt` sans versions : `pip` prend la dernière version de chaque paquet | Versions épinglées avec `==` (Python 3.12) |
| 5 | Rien ne garantit que les données sont celles attendues | Aucune empreinte des données | md5 de `releves.csv` dans `params.yaml`, vérifié par `src/check_data.py` (hashlib) au début de `run.sh` et par un test |
| 6 | Pas de chaîne unique : il fallait lancer 3 scripts à la main dans le bon ordre | Pas de script d'orchestration | `run.sh` (`set -euo pipefail`) enchaîne tout et s'arrête à la première erreur |
| 7 | On pouvait livrer un modèle moins bon sans s'en rendre compte | Aucun seuil de qualité, aucune vérification | Porte de qualité `src/quality_gate.py` (seuils ROC AUC et F1 dans `params.yaml`), appelée par `run.sh`, par la CI et au build Docker |
| 8 | `"meteo": "neige"` → **erreur 500** (`KeyError` dans l'encodage) | Champs de l'API typés `str` sans liste de valeurs autorisées | `Literal["soleil", "nuageux", "pluie"]` (idem jour, événement) → **422** |
| 9 | `"heure": 25` → **200** avec une prédiction absurde | `int` sans bornes | `Field(ge=0, le=23)` ; bornes aussi sur `velos_dispo` (0-35), `temperature`, 0/1 pour vacances et férié, champ inconnu refusé (`extra="forbid"`) → **422** |
| 10 | `/health` ne disait pas quelle version tourne | Aucune notion de version | Fichier `VERSION` lu par l'API, renvoyé par `/health` |
| 11 | L'encodage était écrit deux fois (`prepare.py` et `predict.py`) : risque d'écart entre entraînement et production | Code dupliqué | `prepare.py` réutilise `preparer()` de `predict.py` (une seule source) |
| 12 | Fichiers ouverts sans être fermés (`open(...)` sans `with`) | Style du prototype | `with open(...)` partout |
| 13 | Tests de l'API non écrits (2 tests `skipped`) et aucun test sur les données | Squelette fourni | `tests/test_api.py` complété (concert, neige, heure 25, champs manquants…), `tests/test_data.py`, `tests/test_quality_gate.py` |
| 14 | Pas de `.gitignore` : risque de versionner `.venv/`, `models/`, `data/processed/` | — | `.gitignore` ; ces artefacts sont recréés par `run.sh` |

## Bonus

| Bonus | À quoi il sert |
|---|---|
| **ruff + pre-commit** (`.pre-commit-config.yaml`, `ruff.toml`, job « Lint » de la CI) | ruff vérifie le style et détecte les erreurs (imports inutiles, variables non définies…). pre-commit le lance à chaque `git commit` : le code mal écrit est bloqué avant même d'arriver dans le dépôt. |
| **Dependabot** (`.github/dependabot.yml`) | Surveille chaque semaine `requirements.txt`, les actions GitHub et l'image Docker de base, et ouvre une pull request quand une nouvelle version sort (failles de sécurité). Les versions restent épinglées, mais on les met à jour volontairement, avec la CI pour vérifier. |
| **Image non-root** (`USER velocite` dans le `Dockerfile`) | Si l'API est compromise, l'attaquant n'est pas root dans le conteneur. Preuve : `docker compose exec api whoami` affiche `velocite`. |
| **Publication sur GHCR** (`.github/workflows/publish.yml`) | À chaque étiquette `v*`, l'image est construite et publiée sur `ghcr.io/hii987/velocite:<version>` avec le `GITHUB_TOKEN` automatique : n'importe quel serveur peut la tirer sans reconstruire. Visible dans l'onglet « Packages ». |

```
$ docker compose exec api whoami
velocite
```
