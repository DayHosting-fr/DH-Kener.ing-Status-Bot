from io import BytesIO

from PIL import Image

from utils.carte_accueil import rendre_carte_accueil


def test_carte_accueil_a_la_taille_attendue_avec_repli_avatar():
    rendu = rendre_carte_accueil(None, "Nicolas")
    image = Image.open(BytesIO(rendu))
    assert image.size == (1100, 360)
    assert image.format == "PNG"


def test_carte_accueil_accepte_un_avatar_png():
    avatar = Image.new("RGB", (40, 60), "blue")
    sortie = BytesIO()
    avatar.save(sortie, format="PNG")
    assert len(rendre_carte_accueil(sortie.getvalue(), "Camille")) > 1000
