from fastapi.testclient import TestClient

import main

c = TestClient(main.app)

CONTRAT = (
    "Article 7 - Durée\nLe contrat est renouvelé par tacite reconduction pour douze mois.\n\n"
    "Article 9 - Pénalités\nUne pénalité de 20 % par mois de retard est due.\n\n"
    "Article 1 - Objet\nLe prestataire développe une application."
)

CHAMPS = ["id", "titre", "texte", "famille", "risque", "confiance",
          "explication", "articles", "questions", "source_verifiee"]


def test_health():
    r = c.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_analyze_texte():
    r = c.post("/analyze", json={"texte": CONTRAT})
    assert r.status_code == 200
    d = r.json()
    assert d["nb_clauses"] == 3
    assert d["nb_alertes"] == 2
    assert d["avertissement"]
    for cl in d["clauses"]:
        for k in CHAMPS:
            assert k in cl
    eleve = [x for x in d["clauses"] if x["risque"] == "eleve"]
    assert len(eleve) == 1
    assert eleve[0]["famille"] == "reconduction_tacite"
    assert eleve[0]["articles"][0]["numero"] == "1215"


def test_analyze_texte_vide():
    r = c.post("/analyze", json={"texte": "   "})
    assert r.status_code == 400


def test_upload_txt():
    r = c.post("/analyze/fichier",
               files={"fichier": ("contrat.txt", CONTRAT.encode("utf-8"), "text/plain")})
    assert r.status_code == 200
    assert r.json()["nb_clauses"] == 3


def test_upload_ext_refusee():
    r = c.post("/analyze/fichier",
               files={"fichier": ("contrat.docx", b"PK\x03\x04", "application/octet-stream")})
    assert r.status_code == 400


def test_upload_vide():
    r = c.post("/analyze/fichier",
               files={"fichier": ("vide.txt", b"  \n ", "text/plain")})
    assert r.status_code == 422
