"""Tests de la porte de qualité."""
import json
import os
import sys

import pytest
import yaml

sys.path.insert(0, "src")
from quality_gate import verifier  # noqa: E402

SEUILS = {"min_roc_auc": 0.80, "min_f1": 0.50}


def test_accepte_un_bon_modele():
    assert verifier({"roc_auc": 0.86, "f1": 0.59}, SEUILS) == []


@pytest.mark.parametrize("metrics", [
    {"roc_auc": 0.70, "f1": 0.59},   # AUC trop basse
    {"roc_auc": 0.86, "f1": 0.40},   # F1 trop bas
    {"roc_auc": 0.50, "f1": 0.00},   # modèle au hasard
])
def test_refuse_un_modele_moins_bon(metrics):
    assert verifier(metrics, SEUILS) != []


def test_seuils_definis_dans_params():
    with open("params.yaml") as f:
        seuils = yaml.safe_load(f)["quality"]
    assert 0.5 < seuils["min_roc_auc"] < 1
    assert 0 < seuils["min_f1"] < 1


@pytest.mark.skipif(not os.path.exists("metrics.json"), reason="lancer ./run.sh d'abord")
def test_modele_actuel_passe_la_porte():
    with open("params.yaml") as f:
        seuils = yaml.safe_load(f)["quality"]
    with open("metrics.json") as f:
        assert verifier(json.load(f), seuils) == []
