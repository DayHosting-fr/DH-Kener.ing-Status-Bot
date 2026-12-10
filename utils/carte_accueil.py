"""Rendu local de la carte d'accueil, sans dépendance Discord."""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


LARGEUR, HAUTEUR = 1100, 360
CREME = "#fff1e7"
ORANGE = "#c6460f"


def _police(taille: int, gras: bool = False, titre: bool = True):
    assets = Path(__file__).resolve().parents[1] / "assets" / "fonts"
    noms = ["BricolageGrotesque-Bold.ttf", "BricolageGrotesque-Regular.ttf"] if titre else ["InstrumentSans-Regular.ttf"]
    for nom in noms:
        chemin = assets / nom
        if chemin.exists():
            return ImageFont.truetype(str(chemin), taille)
    for nom in ("arialbd.ttf", "DejaVuSans-Bold.ttf") if gras else ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            pass
    return ImageFont.load_default()


def _avatar_circulaire(avatar: bytes | None, pseudo: str) -> Image.Image:
    taille = 220
    if avatar:
        try:
            image = Image.open(BytesIO(avatar)).convert("RGBA")
            cote = min(image.size)
            gauche = (image.width - cote) // 2
            haut = (image.height - cote) // 2
            image = image.crop((gauche, haut, gauche + cote, haut + cote)).resize((taille, taille))
        except (OSError, ValueError):
            image = None
    else:
        image = None
    if image is None:
        image = Image.new("RGBA", (taille, taille), ORANGE)
        dessin = ImageDraw.Draw(image)
        initiale = (pseudo.strip() or "?")[0].upper()
        police = _police(104, gras=True)
        boite = dessin.textbbox((0, 0), initiale, font=police)
        dessin.text(((taille - (boite[2] - boite[0])) / 2, (taille - (boite[3] - boite[1])) / 2 - boite[1]), initiale,
                    fill=CREME, font=police)
    masque = Image.new("L", (taille, taille), 0)
    ImageDraw.Draw(masque).ellipse((0, 0, taille - 1, taille - 1), fill=255)
    image.putalpha(masque)
    return image


def rendre_carte_accueil(avatar: bytes | None, pseudo: str) -> bytes:
    """Rend une carte PNG 1100x360 à partir d'octets d'avatar et d'un pseudo."""
    image = Image.new("RGBA", (LARGEUR, HAUTEUR), CREME)
    image.alpha_composite(_avatar_circulaire(avatar, pseudo), (70, 70))
    dessin = ImageDraw.Draw(image)
    dessin.text((350, 78), "Bienvenue", fill=ORANGE, font=_police(82, gras=True))
    dessin.text((355, 184), "sur le serveur Discord", fill="#5b3426", font=_police(35, titre=False))
    dessin.text((355, 235), "DayHosting.fr", fill=ORANGE, font=_police(47, gras=True))
    sortie = BytesIO()
    image.convert("RGB").save(sortie, format="PNG")
    return sortie.getvalue()
