import pytest

from extraction import DocumentExtrait, ExtractionErreur, decouper


def test_decouper_garde_le_format_attendu():
    clauses = decouper("Article 1 - Objet\nUne mission.\n\nArticle 2 - Prix\nCent euros.")
    assert [c["id"] for c in clauses] == [1, 2]
    assert clauses[0]["titre"] == "Article 1 - Objet"
    assert clauses[1]["texte"] == "Article 2 - Prix\nCent euros."


def test_decouper_texte_vide():
    assert decouper("") == []


def test_document_extrait_par_defaut():
    doc = DocumentExtrait("texte")
    assert doc.nb_pages is None
    assert doc.avertissements == []


def test_extraction_erreur():
    with pytest.raises(ExtractionErreur) as info:
        raise ExtractionErreur("PDF_SCANNE", 422, "Ce PDF est un scan.")
    assert info.value.code == "PDF_SCANNE"
    assert info.value.statut == 422
    assert str(info.value) == info.value.message
