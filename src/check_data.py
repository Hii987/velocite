"""Vérifie l'empreinte md5 de data/raw/releves.csv (attendue dans params.yaml).

En Python (hashlib) : marche pareil sur Mac, Linux, Windows et dans la CI.
Usage : python src/check_data.py   -> code de sortie 1 si les données ont changé
"""
import hashlib
import sys

import yaml


def md5_fichier(chemin):
    h = hashlib.md5()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(65536), b""):
            h.update(bloc)
    return h.hexdigest()


if __name__ == "__main__":
    with open("params.yaml") as f:
        params = yaml.safe_load(f)["data"]
    obtenu = md5_fichier(params["releves"])
    if obtenu != params["md5"]:
        print(f"ERREUR : md5 de {params['releves']} = {obtenu}, attendu {params['md5']}")
        sys.exit(1)
    print(f"Données OK : {params['releves']} md5 {obtenu}")
