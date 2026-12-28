from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

import core

app = FastAPI(title="ClauseCheck FR")

class Demande(BaseModel):
    texte: str

@app.get("/", response_class=HTMLResponse)
def home():
    return Path("static/index.html").read_text(encoding="utf-8")

@app.post("/analyze")
def analyze(d: Demande):
    clauses = core.decouper(d.texte)
    tout = []
    for c in clauses:
        k = core.classer(c)
        e = core.expliquer(c,k["famille"])
        tout.append({**c, **k, **e})
    return {
        "nb_clauses": len(tout),
        "alertes": [x for x in tout if x["risque"]!="faible"],
        "clauses": tout,
        "avertissement": "Outil d'aide à la lecture, ne constitue pas un avis juridique.",
    }
