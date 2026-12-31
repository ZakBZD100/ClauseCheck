# ClauseCheck FR

Analyse de contrats pour TPE et freelances, ancrée dans le droit français.

L'application surligne les clauses risquées d'un contrat, les explique simplement et cite un article vérifié.

## Lancer

Docker (un seul conteneur) :

```bash
docker compose up --build
```

Ou en local :

```bash
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
uvicorn main:app --reload
```

Ouvrir http://127.0.0.1:8000. Pour développer le front avec rechargement : `npm run dev` dans `frontend/` (Vite proxyfie `/analyze` vers le port 8000).

## Endpoints

- `POST /analyze` — corps JSON `{"texte": "..."}`
- `POST /analyze/fichier` — multipart champ `fichier`, PDF ou TXT, 8 Mo max
- `GET /api/health`

## Structure

```
main.py       API FastAPI et service du front construit
core.py       extraire / decouper / classer / expliquer
frontend/     React + Vite (sources dans src/, build dans dist/)
tests/        pytest
Dockerfile    build multi-etapes node -> python
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Workflow git

- `main` reste stable : la démo doit toujours tourner.
- Une branche `feature/*` par fonctionnalité.
- Pull request + revue avant toute fusion sur `main`.
- Un changement qui casse les contrats de démo est corrigé avant merge.

## Chaîne de traitement

```
extraction -> découpage -> classification -> recherche -> explication -> contrôle des citations
```

Les interfaces : `decouper(texte)`, `classer(clause)`, `expliquer(clause, famille)`.

## Format d'une alerte

```json
{
  "id": 7,
  "titre": "Article 7 - Durée",
  "texte": "Le contrat est renouvelé par tacite reconduction...",
  "famille": "reconduction_tacite",
  "risque": "eleve",
  "confiance": 0.93,
  "explication": "Vous restez engagé un an de plus si...",
  "articles": [{"code": "C. civ.", "numero": "1215", "url": "..."}],
  "questions": ["Le préavis peut-il passer à 30 jours ?"],
  "source_verifiee": true
}
```

Champs : `id`, `titre`, `texte`, `famille`, `risque`, `confiance`, `explication`, `articles`, `questions`, `source_verifiee`.

## Règles

- Aucun contrat n'est enregistré (traitement en mémoire).
- Avertissement légal visible : l'outil n'est pas un avis juridique.
- Toute citation absente de l'index est supprimée et l'alerte marquée « non sourcée ».
- Jeu d'évaluation figé, jamais utilisé pour l'entraînement.
- 3 contrats de test doivent passer de bout en bout sans erreur.
