import pytest

from extraction import normaliser


@pytest.mark.parametrize("brut, attendu", [
    ("recon-\nduction", "reconduction"),
    ("non-\nconcurrence", "non-concurrence"),
    ("Sous-\ntraitance", "Sous-traitance"),
    ("celui-\nci", "celui-ci"),
    ("c'est-\nà-dire", "c'est-à-dire"),
    ("Saint-\nDenis", "Saint-\nDenis"),
    ("l\u2019article\u00a03\u202f%", "l'article 3 %"),
    ("a\r\nb\rc", "a\nb\nc"),
    ("a\n \n\n\nb", "a\n\nb"),
    ("e\u0301te\u0301", "été"),
    ("", ""),
])
def test_normaliser(brut, attendu):
    assert normaliser(brut) == attendu
    assert normaliser(attendu) == attendu


def test_normaliser_deux_fois():
    brut = "\ufeff Titre \r\n\r\n\r\n\r\nrecon-  \r\nduc-\r\ntion\t e\u00ad\u0301 non-\nconcur-\nrence \f fin"
    assert normaliser(normaliser(brut)) == normaliser(brut)
