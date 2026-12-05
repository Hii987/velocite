"""Porte de qualité : refuse un modèle dont les métriques sont sous les seuils de params.yaml.

Usage : python src/quality_gate.py   -> code de sortie 1 si le modèle est refusé
"""
import json
import sys

import yaml


def verifier(metrics, seuils):
    """Renvoie la liste des problèmes (vide si le modèle passe la porte)."""
    problemes = []
    if metrics["roc_auc"] < seuils["min_roc_auc"]:
        problemes.append(f"ROC AUC {metrics['roc_auc']} < {seuils['min_roc_auc']}")
    if metrics["f1"] < seuils["min_f1"]:
        problemes.append(f"F1 {metrics['f1']} < {seuils['min_f1']}")
    return problemes


if __name__ == "__main__":
    with open("params.yaml") as f:
        seuils = yaml.safe_load(f)["quality"]
    with open("metrics.json") as f:
        metrics = json.load(f)
    problemes = verifier(metrics, seuils)
    if problemes:
        print("MODÈLE REFUSÉ :", " ; ".join(problemes))
        sys.exit(1)
    print(f"Modèle accepté : ROC AUC {metrics['roc_auc']} >= {seuils['min_roc_auc']}, "
          f"F1 {metrics['f1']} >= {seuils['min_f1']}")
