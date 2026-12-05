"""Tests sur les données brutes : format, valeurs autorisées, empreinte."""
import sys

import pandas as pd
import pytest
import yaml

sys.path.insert(0, "src")
from check_data import md5_fichier  # noqa: E402
from predict import EVENEMENT, JOURS, METEO  # noqa: E402

with open("params.yaml") as f:
    PARAMS = yaml.safe_load(f)


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(PARAMS["data"]["releves"])


def test_md5_conforme_a_params():
    assert md5_fichier(PARAMS["data"]["releves"]) == PARAMS["data"]["md5"]


def test_un_releve_par_heure(df):
    assert len(df) == 1344                      # 56 jours x 24 heures
    assert df["date_heure"].is_unique


def test_colonnes_attendues(df):
    attendues = {"date_heure", "heure", "jour_semaine", "vacances_scolaires", "jour_ferie",
                 "meteo", "temperature", "velos_dispo", "evenement_arena", "evenement_nom",
                 "vide_dans_1h"}
    assert set(df.columns) == attendues


def test_pas_de_valeur_manquante_hors_nom_evenement(df):
    assert df.drop(columns=["evenement_nom"]).notna().all().all()


def test_valeurs_autorisees(df):
    assert df["heure"].between(0, 23).all()
    assert df["velos_dispo"].between(0, 35).all()
    assert set(df["meteo"]) <= set(METEO)
    assert set(df["jour_semaine"]) <= set(JOURS)
    assert set(df["evenement_arena"]) <= set(EVENEMENT)
    for col in ["vacances_scolaires", "jour_ferie", "vide_dans_1h"]:
        assert set(df[col]) <= {0, 1}


def test_cible_pas_trop_desequilibree(df):
    assert 0.05 < df["vide_dans_1h"].mean() < 0.5
