from dataclasses import dataclass, field


@dataclass
class DocumentExtrait:
    texte: str
    nb_pages: int | None = None  # None pour un TXT ou un DOCX
    avertissements: list[str] = field(default_factory=list)


class ExtractionErreur(Exception):
    def __init__(self, code: str, statut: int, message: str):
        super().__init__(message)
        self.code = code
        self.statut = statut  # statut HTTP proposé
        self.message = message  # phrase affichable à l'utilisateur
