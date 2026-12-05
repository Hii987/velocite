#!/usr/bin/env bash
# Chaîne complète VéloCité : données -> préparation -> entraînement -> évaluation -> porte de qualité.
# Usage (depuis la racine du projet, environnement Python activé) : ./run.sh
set -euo pipefail
cd "$(dirname "$0")"

echo "== 1/5 Contrôle des données (md5)"
python src/check_data.py

echo "== 2/5 Préparation"
python src/prepare.py

echo "== 3/5 Entraînement"
python src/train.py

echo "== 4/5 Évaluation"
python src/evaluate.py

echo "== 5/5 Porte de qualité"
python src/quality_gate.py

echo "== Terminé : modèle accepté (models/model.pkl, metrics.json)"
