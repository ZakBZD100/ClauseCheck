import re
import unicodedata

# « non-/concurrence » garde son trait d'union, « recon-/duction » le perd
PREFIXES = {"non", "sous", "vice", "mi", "demi", "quatre", "vingt", "soixante",
            "ci", "co", "contre", "peut", "après", "avant", "savoir"}
SUFFIXES = {"ci", "là", "il", "ils", "elle", "elles", "on", "même", "mêmes", "à"}

INVISIBLES = re.compile("[\u00ad\u200b\ufeff]")
ESPACES = re.compile(r"[^\S\n]+")
COUPURE = re.compile(r"([^\W\d_]+)-\n(?=([^\W\d_]+))")


def _recoller(m):
    avant, apres = m[1], m[2]
    if not apres[0].islower():
        return m[0]
    if avant.lower() in PREFIXES or apres in SUFFIXES:
        return avant + "-"
    return avant


def normaliser(texte: str) -> str:
    """Nettoie le texte. L'appliquer deux fois donne le même résultat."""
    texte = INVISIBLES.sub("", texte)
    texte = unicodedata.normalize("NFC", texte)
    texte = re.sub("\r\n?|[\f\v\x85\u2028\u2029]", "\n", texte)
    texte = texte.replace("\u2019", "'")
    texte = ESPACES.sub(" ", texte)  # insécables et tabulations comprises
    texte = "\n".join(ligne.strip() for ligne in texte.split("\n"))
    texte = COUPURE.sub(_recoller, texte)
    return re.sub(r"\n{3,}", "\n\n", texte).strip()
