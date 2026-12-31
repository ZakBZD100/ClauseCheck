import re
from dataclasses import dataclass

from .nettoyage import normaliser

MAJ = "A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒ"
TITRE_MAX = 120

# Article 3 - Prix, ARTICLE IV - DURÉE, Article 1er
NIV1 = re.compile(
    r"^(?:ARTICLE|Article|Art\.)\s+(?:[Nn]°\s*)?"
    r"(?P<num>\d{1,3}|[IVXL]{1,6}|[Pp]remier|PREMIER|1er|1ER)"
    r"(?![.,]?\d)(?!\w)\s*(?P<sep>[.:)–—-]?)\s*(?P<titre>.*)$")

# 3. Obligations du client
NIV1_NU = re.compile(
    rf"^(?P<num>\d{{1,2}})\s*[.)–—-]\s*(?P<titre>[{MAJ}][^.;]{{2,80}})$")

# 3.1 Pénalités, Article 3.2 - Révision
NIV2 = re.compile(
    r"^(?:(?:ARTICLE|Article|Art\.)\s+)?(?P<num>\d{1,2}\.\d{1,2})"
    r"(?![.\d])\s*[.:)–—-]?\s+(?P<titre>[^\W\d_].*)$")

ANNEXE = re.compile(
    rf"^(?:ANNEXE|Annexe)(?:\s+(?:[Nn]°\s*)?(?P<num>\d{{1,2}}|[IVX]{{1,4}}|[A-Z])(?!\w))?"
    rf"\s*(?:$|[.:–—-]\s*\S.{{0,100}}$|(?=[{MAJ}]).{{1,100}}$)")
SIGNATURE = re.compile(r"^(?:Fait|FAIT)\s+(?:à|À|A|en|EN)\s")

# Un titre qui commence ainsi est un renvoi : « Article 7 du présent contrat »
RENVOI = re.compile(
    r"^(?:[,;)]|(?:du|de|des|et|ou|à|au|aux|ainsi|qui|est|sont|ne|ci-\w+)\b)", re.I)
SOMMAIRE = re.compile(r"(?:\.\s?){4,}\s*\d+$")
FIN_PHRASE = re.compile(r"[.;:!?»)]$")
TITRE_NET = re.compile(rf"^(?:ARTICLE|Article|Art\.)\s+(?:[Nn]°\s*)?\S+\s*[.:)–—-]\s*[{MAJ}]")
SUSPENS = re.compile(
    r"(?:,|\b(?:l'|d'|à|au|aux|de|du|des|et|ou|par|les|le|la|cet|présent|selon|voir))$", re.I)

ROMAINS = {"I": 1, "V": 5, "X": 10, "L": 50}


@dataclass
class Repere:
    debut: int
    ligne: str
    type: str = "clause"
    numero: str | None = None
    niveau: int = 1


def ent(num):
    """Convertit « 4 », « IV », « premier » ou « 1er » en entier."""
    if num.isdigit():
        return int(num)
    if num.lower() in ("premier", "1er"):
        return 1
    valeurs = [ROMAINS[x] for x in num]
    return sum(-v if v < max(valeurs[i:]) else v for i, v in enumerate(valeurs))


def finit_phrase(ligne):
    return ligne == "" or bool(FIN_PHRASE.search(ligne))


def reperer(ligne, precedente, dernier, sous, style):
    """Renvoie (niveau, numero, article, sous_article) si la ligne est un titre, sinon None."""
    m = NIV2.match(ligne)
    if m and not RENVOI.match(m["titre"]) and not SUSPENS.search(precedente):
        a, b = map(int, m["num"].split("."))
        majuscule = not m["titre"][0].islower()
        apres_phrase = finit_phrase(precedente)
        if a == dernier and b > sous and (majuscule or apres_phrase):
            return 2, m["num"], a, b
        # « 4.1 » sans ligne « Article 4 » au-dessus
        if a == (dernier or 0) + 1 and b == 1 and majuscule and apres_phrase:
            return 2, m["num"], a, b

    m = NIV1.match(ligne)
    if m and not RENVOI.match(m["titre"]):
        titre = m["titre"]
        # « Article L. 441-10 du Code de commerce »
        code = m["num"][0] in ROMAINS and titre[:1].isdigit()
        # « Article 8 prévoit que... »
        verbe = not m["sep"] and titre[:1].islower() and precedente != ""
        if not code and not verbe:
            n = ent(m["num"])
            suite = dernier is None or dernier < n <= dernier + 3
            if (TITRE_NET.match(ligne) or finit_phrase(precedente)
                    or (suite and len(titre) <= TITRE_MAX and not SUSPENS.search(precedente))):
                return 1, str(n), n, 0

    m = NIV1_NU.match(ligne)
    if m and style != "article":
        n = int(m["num"])
        if dernier is None or dernier < n <= dernier + 3:
            return 1, str(n), n, 0
    return None


def lire_lignes(texte):
    """Renvoie les couples (position, ligne)."""
    lignes, position = [], 0
    for ligne in texte.split("\n"):
        lignes.append((position, ligne))
        position += len(ligne) + 1
    return lignes


def est_annexe(textes, i):
    if not ANNEXE.match(textes[i]) or SOMMAIRE.search(textes[i]):
        return False
    avant = next((t for t in reversed(textes[:i]) if t), "")
    apres = next((t for t in textes[i + 1:] if t), "")
    # plusieurs annexes à la suite : c'est une liste, pas un début d'annexe
    if ANNEXE.match(avant) or ANNEXE.match(apres):
        return False
    return not avant.endswith(":") and not (textes[i - 1:i] and SUSPENS.search(textes[i - 1]))


def trouver_reperes(lignes):
    textes = [ligne for _, ligne in lignes]
    precedentes = [""] + textes[:-1]
    article = any(NIV1.match(l) and not SOMMAIRE.search(l) and reperer(l, p, None, 0, "article")
                  for l, p in zip(textes, precedentes))
    style = "article" if article else "numero"

    reperes, dernier, sous = [], None, 0
    for i, (debut, ligne) in enumerate(lignes):
        if not ligne or SOMMAIRE.search(ligne):
            continue
        if est_annexe(textes, i):
            reperes.append(Repere(debut, ligne, "annexe", ANNEXE.match(ligne)["num"]))
            dernier, sous = None, 0
        elif SIGNATURE.match(ligne) and not SUSPENS.search(precedentes[i]):
            reperes.append(Repere(debut, ligne, "signature"))
        else:
            titre = reperer(ligne, precedentes[i], dernier, sous, style)
            if titre:
                niveau, numero, dernier, sous = titre
                reperes.append(Repere(debut, ligne, "clause", numero, niveau))
    return reperes


def est_titre_majuscules(ligne):
    lettres = [x for x in ligne if x.isalpha()]
    return (len(ligne) <= 80 and len(lettres) >= 4 and ligne == ligne.upper()
            and not ligne.endswith("."))


def reperes_sans_numeros(lignes, reperes):
    """Repli : titres en majuscules, à défaut paragraphes."""
    articles = [r for r in reperes if r.type == "clause"]
    autres = [r for r in reperes if r.type != "clause"]
    pris = {r.debut for r in autres}

    titres, avant = [], ""
    for debut, ligne in lignes:
        if not ligne:
            continue
        if est_titre_majuscules(ligne) and not est_titre_majuscules(avant) and debut not in pris:
            titres.append(Repere(debut, ligne))
        avant = ligne
    if len(titres) < 2:
        if articles:
            return reperes
        titres = [Repere(debut, ligne) for i, (debut, ligne) in enumerate(lignes)
                  if ligne and (i == 0 or lignes[i - 1][1] == "") and debut not in pris]
    return sorted(titres + autres, key=lambda r: r.debut)


def raccourcir(titre):
    if len(titre) <= TITRE_MAX:
        return titre
    phrase = re.match(rf".{{3,{TITRE_MAX - 1}}}?[^\W\d_]{{2}}\.(?= )", titre)
    if phrase:
        return phrase[0]
    return titre[:TITRE_MAX - 1].rstrip() + "…"


def titre_sous_article(ligne, parent):
    # « 4.1 Retard de paiement. Tout retard... » : on garde la première phrase
    court = re.split(r"(?<=[^\W\d_]{2})\.(?:\s|$)", ligne, maxsplit=1)[0]
    if parent:
        court = parent.rstrip(" .:") + " > " + court
    return raccourcir(court)


def decouper(texte: str) -> list[dict]:
    """Découpe un contrat en clauses, sans perdre de texte."""
    t = normaliser(texte)
    if not t:
        return []
    lignes = lire_lignes(t)
    reperes = trouver_reperes(lignes)
    if sum(r.type == "clause" for r in reperes) < 2:
        reperes = reperes_sans_numeros(lignes, reperes)
    if not reperes or reperes[0].debut > 0:
        type_debut = "preambule" if reperes else "clause"
        reperes.insert(0, Repere(0, lignes[0][1], type_debut, niveau=0))

    clauses, parent, debut_joint = [], "", None
    for i, r in enumerate(reperes):
        suivant = reperes[i + 1] if i + 1 < len(reperes) else None
        fin = suivant.debut if suivant else len(t)
        debut = r.debut if debut_joint is None else debut_joint
        debut_joint = None
        contenu = t[debut:fin].rstrip()

        if r.niveau == 2:
            titre = titre_sous_article(r.ligne, parent)
        else:
            titre = raccourcir(r.ligne)
            parent = titre if r.type == "clause" and r.numero else ""
            # article réduit à son titre : on le joint à son premier sous-article
            if parent and contenu == r.ligne == titre and suivant and suivant.niveau == 2:
                debut_joint = debut
                continue

        clauses.append({
            "id": len(clauses) + 1, "titre": titre, "texte": contenu,
            "numero": r.numero, "type": r.type,
            "debut": debut, "fin": debut + len(contenu),
        })
        # « 5.1 » sans « Article 5 » ne doit pas hériter du titre de l'article 4
        if suivant and suivant.niveau == 2 and r.numero \
                and suivant.numero.split(".")[0] != r.numero.split(".")[0]:
            parent = ""
    return clauses
