import re


def decouper(texte: str) -> list[dict]:
    # découpage provisoire repris de core.py : une clause par paragraphe
    clauses = []
    for bloc in re.split(r"\n\s*\n", texte.strip()):
        bloc = bloc.strip()
        if not bloc:
            continue
        titre = bloc.splitlines()[0][:70]
        clauses.append({"id": len(clauses) + 1, "titre": titre, "texte": bloc})
    return clauses
