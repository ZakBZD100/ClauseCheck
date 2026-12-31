from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import core

app = FastAPI(title="ClauseCheck FR", version="0.1.0")

AVERTISSEMENT = ("ClauseCheck est un outil d'aide à la lecture. "
                 "Il ne remplace pas un avocat et ne constitue pas un avis juridique.")

MAX_OCTETS = 8 * 1024 * 1024


class Demande(BaseModel):
    texte: str


def analyser(texte):
    if not texte or not texte.strip():
        raise HTTPException(400, "texte vide")
    clauses = core.decouper(texte)
    tout = []
    for c in clauses:
        k = core.classer(c)
        e = core.expliquer(c, k["famille"])
        tout.append({**c, **k, **e})
    return {
        "nb_clauses": len(tout),
        "nb_alertes": len([x for x in tout if x["risque"] != "faible"]),
        "clauses": tout,
        "avertissement": AVERTISSEMENT,
    }


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/analyze")
def analyze(d: Demande):
    return analyser(d.texte)


@app.post("/analyze/fichier")
async def analyze_fichier(fichier: UploadFile = File(...)):
    data = await fichier.read()
    if len(data) > MAX_OCTETS:
        raise HTTPException(413, "fichier trop gros (8 Mo max)")
    nom = fichier.filename or ""
    if not (nom.lower().endswith(".pdf") or nom.lower().endswith(".txt")):
        raise HTTPException(400, "formats acceptés : pdf, txt")
    try:
        texte = core.extraire(nom, data)
    except Exception:
        raise HTTPException(400, "impossible de lire le pdf")
    if not texte or not texte.strip():
        raise HTTPException(422, "aucun texte extrait (pdf scanné ?)")
    return analyser(texte)


_dist = Path(__file__).parent / "frontend" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="front")
else:
    # dev sans build front : on garde l'ancienne page statique si presente
    _old = Path(__file__).parent / "static" / "index.html"
    if _old.is_file():
        @app.get("/", response_class=HTMLResponse)
        def home():
            return _old.read_text(encoding="utf-8")
