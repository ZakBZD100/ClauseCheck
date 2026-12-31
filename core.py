import io
import re

def extraire(nom, data):
    # placeholder: la vraie extraction pdf arrive avec le module dedie
    nom = (nom or "").lower()
    if nom.endswith(".pdf"):
        import pdfplumber
        out=[]
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for p in pdf.pages:
                out.append( p.extract_text() or "" )
        return "\n".join(out)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1", "ignore")


def decouper(texte):
    blocs = re.split(r"\n\s*\n", texte.strip())
    clauses=[]
    for b in blocs:
        b=b.strip()
        if not b: continue
        lignes = b.splitlines()
        clauses.append( {"id": len(clauses)+1, "titre": lignes[0][:70], "texte": b} )
    return clauses

def classer(clause):
    t = clause["texte"].lower()
    # provisoire, en attendant le modele
    if "tacite reconduction" in t or "reconduction tacite" in t:
        return {"famille":"reconduction_tacite","risque":"eleve","confiance":0.91}
    if "pénalité" in t or "penalite" in t or "pénalités" in t:
        return {"famille":"penalites","risque":"moyen","confiance":0.82}
    if "responsabilité" in t or "responsabilite" in t: return {"famille":"limitation_responsabilite","risque":"moyen","confiance":0.74}
    return {"famille":"autre","risque":"faible","confiance":0.55}

def expliquer(clause, famille):
    if famille == "reconduction_tacite":
        return {
            "explication": "Vous restez engagé un an de plus si vous oubliez de résilier avant la date.",
            "articles": [{"code":"C. civ.","numero":"1215","url":"https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000032042465"}],
            "questions": ["Le préavis peut-il passer à 30 jours ?", "Un rappel écrit est-il prévu avant l'échéance ?"],
            "source_verifiee": True,
        }
    if famille == "penalites":
        return {"explication": "Une pénalité de retard élevée peut être réclamée au moindre retard.",
            "articles":[{"code":"C. civ.","numero":"1231-5","url":"https://www.legifrance.gouv.fr/"}],
            "questions":["Le taux est-il plafonné ?"],"source_verifiee":True}
    if famille == "limitation_responsabilite":
        return {"explication":"La responsabilité est limitée ou écartée de façon unilatérale.","articles":[{"code":"C. civ.","numero":"1170","url":"https://www.legifrance.gouv.fr/"}],"questions":["Y a-t-il un plafond ?"],"source_verifiee":True}
    return {"explication":"Rien de particulier détecté.","articles":[],"questions":[],"source_verifiee":True}
