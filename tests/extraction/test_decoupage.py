import random

import pytest

from extraction import decouper, normaliser
from extraction.decoupage import ent

CONTRAT = """CONTRAT DE PRESTATION DE SERVICES
Entre la société Alpha Fictive et Camille Exemple, il est convenu ce qui suit.
Article 1 - Objet ........ 1
Article 2 - Durée ........ 2
Article 1er - Objet
Le prestataire réalise :
1. Un site vitrine
2. Une documentation
Article 2 - Durée
Le contrat dure douze mois.
Article 3 - Prix
Le prix est majoré de
1.5 % par mois de retard. Il est régi par
Article 1215 du Code civil.
Article 4 - Pénalités
4.1 Retard de paiement. Tout retard est facturé.
4.2 Retard de livraison. Le plafond est de 10 %.
Article 5 - Résiliation
Préavis de trente jours.
Article 6 - Responsabilité
Le plafond est celui prévu à l'
Article 2 et rien de plus.
Il s'applique aussi à
Article 3
sans exception.
Article 7 - Confidentialité
Les parties gardent le secret.
Article 8 - Droit applicable
Le droit français s'applique.
Fait à Mulhouse, le 3 mars 2026
Le client Le prestataire
Annexe 1 - Cahier des charges
Le site compte cinq pages."""

EXEMPLE = """Article 1 - Objet
Le prestataire réalise une mission de développement informatique pour le client.

Article 7 - Durée et reconduction
Le contrat est conclu pour une durée de douze mois, renouvelé par tacite reconduction.

Article 9 - Pénalités
Tout retard de paiement entraîne une pénalité de 20 % par mois de retard.

Article 11 - Responsabilité
La responsabilité du prestataire est limitée aux sommes versées."""


def sans_espaces(t):
    return "".join(t.split())


def verifier(texte):
    clauses = decouper(texte)
    t = normaliser(texte)
    assert all(t[c["debut"]:c["fin"]] == c["texte"] for c in clauses)
    assert sans_espaces("".join(c["texte"] for c in clauses)) == sans_espaces(t)
    assert [c["id"] for c in clauses] == list(range(1, len(clauses) + 1))
    assert all(0 < len(c["titre"]) <= 120 for c in clauses)
    return clauses


def numeros(texte):
    return [c["numero"] for c in verifier(texte)]


def test_contrat_complet():
    clauses = verifier(CONTRAT)
    assert [(c["type"], c["numero"]) for c in clauses] == [
        ("preambule", None), ("clause", "1"), ("clause", "2"), ("clause", "3"),
        ("clause", "4.1"), ("clause", "4.2"), ("clause", "5"), ("clause", "6"),
        ("clause", "7"), ("clause", "8"), ("signature", None), ("annexe", "1")]
    assert clauses[4]["titre"] == "Article 4 - Pénalités > 4.1 Retard de paiement"
    assert clauses[4]["texte"].startswith("Article 4 - Pénalités\n4.1 Retard")
    assert clauses[5]["titre"] == "Article 4 - Pénalités > 4.2 Retard de livraison"


def test_titre_suivi_d_une_ligne_vide():
    clauses = verifier("Article 7 - Durée\n\nLe contrat dure un an.")
    assert len(clauses) == 1
    assert clauses[0]["numero"] == "7"


def test_exemple_de_l_interface():
    assert numeros(EXEMPLE) == ["1", "7", "9", "11"]


def test_articles_dans_le_desordre():
    assert numeros("Article 7 - Durée\nUn an.\n\nArticle 9 - Prix\nCent.\n\n"
                   "Article 1 - Objet\nUn site.") == ["7", "9", "1"]


@pytest.mark.parametrize("ligne", [
    "Article 1215 du Code civil.",
    "Article L. 441-10 du Code de commerce.",
    "Article 2 du présent contrat.",
    "Article 2, qui fixe la durée.",
    "Article 2 prévoit une durée.",
    "1.5 % par mois.",
    "1.5 fois le prix.",
    "Annexe 1 du présent contrat.",
])
def test_faux_titres(ligne):
    texte = f"Article 1 - Objet\nLe texte renvoie ici\n{ligne}\nArticle 3 - Prix\nCent euros."
    assert numeros(texte) == ["1", "3"]


@pytest.mark.parametrize("ligne, numero", [
    ("ARTICLE II - DURÉE", "2"), ("Article 2 : Durée", "2"), ("Art. 2 Durée", "2"),
    ("Article 2", "2"), ("Article n° 2 – Durée", "2"), ("ARTICLE 2. DURÉE", "2"),
])
def test_formes_de_titres(ligne, numero):
    assert numeros(f"ARTICLE PREMIER - Objet\nUn site.\n{ligne}\nUn an.") == ["1", numero]


def test_article_sur_une_seule_longue_ligne():
    long = "Le client paie le prix convenu dans les trente jours. " * 5
    clauses = verifier(f"Article 1 - Objet. {long}\nArticle 2 - Prix. {long}")
    assert [c["numero"] for c in clauses] == ["1", "2"]
    assert clauses[0]["titre"] == "Article 1 - Objet."


def test_numerotation_nue():
    texte = ("1. Objet\nUn site.\n2. Prix\n2.1 Montant\nCent euros.\n2.2 Paiement\n"
             "Trente jours.\n3. Durée\nUn an.")
    assert numeros(texte) == ["1", "2.1", "2.2", "3"]


def test_sous_article_sans_article_parent():
    clauses = verifier("Article 1 - Objet\nUn site.\nArticle 2.1 - Prix\nCent.\nArticle 2.2 - Délai\nUn mois.")
    assert [c["numero"] for c in clauses] == ["1", "2.1", "2.2"]
    assert clauses[1]["titre"] == "Article 2.1 - Prix"


def test_liste_d_annexes_dans_un_article():
    texte = ("Article 1 - Documents\nLe contrat comprend :\nAnnexe 1 - Devis\nAnnexe 2 - Planning\n"
             "Article 2 - Prix\nCent euros.")
    assert numeros(texte) == ["1", "2"]


def test_repli_majuscules():
    clauses = verifier("OBJET DU CONTRAT\nUn site.\n\nPRIX\n\nCent euros.")
    assert [c["titre"] for c in clauses] == ["OBJET DU CONTRAT", "PRIX"]


def test_repli_paragraphes():
    assert len(verifier("Un site est livré.\n\nLe prix est de cent euros.")) == 2


def test_texte_sans_structure():
    clauses = verifier("Une seule phrase sans structure.")
    assert len(clauses) == 1
    assert clauses[0]["type"] == "clause"


@pytest.mark.parametrize("texte", ["", "  \n \n"])
def test_texte_vide(texte):
    assert decouper(texte) == []


@pytest.mark.parametrize("romain, attendu", [("IV", 4), ("IX", 9), ("XIV", 14), ("XL", 40), ("1er", 1)])
def test_ent(romain, attendu):
    assert ent(romain) == attendu


def test_aucun_texte_perdu_sur_des_lignes_melangees():
    lignes = CONTRAT.split("\n") + ["", "", "4.1", "Article 5", "PRIX", "Annexe", "recon-", "duction"]
    hasard = random.Random(0)
    for _ in range(500):
        verifier("\n".join(hasard.choices(lignes, k=hasard.randint(1, 25))))
