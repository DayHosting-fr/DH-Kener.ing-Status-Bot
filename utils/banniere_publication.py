"""Bandeau des annonces et newsletters (1100 x 423), dessiné à partir de trois textes.

Le panel montre le même bandeau en HTML ; mêmes proportions (en % de la largeur) des deux côtés.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[1]
ASSETS = RACINE / "assets"
MEDIAS = RACINE / "data" / "medias"
LARGEUR, HAUTEUR = 1100, 423
FOND, ORANGE, TITRE, SOUS, PILULE = "#24150d", "#c6460f", "#ffffff", "#e9d3c2", "#ffd9bd"
MARGE = round(LARGEUR * .07)
VERSION = "1"  # à changer si le dessin change, pour ne pas resservir d'anciens fichiers


def _police(nom: str, taille: int, graisse: int | None = None):
    try:
        police = ImageFont.truetype(str(ASSETS / "fonts" / nom), taille)
        if graisse:
            try:
                police.set_variation_by_axes([96, graisse, 100] if "Bricolage" in nom else [graisse])
            except (OSError, ValueError):
                pass
        return police
    except OSError:
        return ImageFont.load_default()


def _couper(dessin, texte: str, police, largeur: int) -> list[str]:
    lignes, ligne = [], ""
    for mot in texte.split():
        essai = (ligne + " " + mot).strip()
        if dessin.textlength(essai, font=police) <= largeur or not ligne:
            ligne = essai
        else:
            lignes.append(ligne)
            ligne = mot
    return lignes + ([ligne] if ligne else [])


def dessiner(etiquette: str, titre: str, sous_titre: str = "") -> Image.Image:
    image = Image.new("RGB", (LARGEUR, HAUTEUR), FOND)
    dessin = ImageDraw.Draw(image)
    utile = LARGEUR - 2 * MARGE
    # Titre : 81 px (7,4 %), réduit jusqu'à tenir sur deux lignes.
    taille = 81
    while True:
        police_titre = _police("BricolageGrotesque-Regular.ttf", taille, 700)
        lignes = _couper(dessin, titre.strip() or "DayHosting", police_titre, utile)
        if len(lignes) <= 2 or taille <= 44:
            break
        taille -= 6
    lignes = lignes[:2]
    police_pilule = _police("InstrumentSans-Regular.ttf", 29, 500)
    police_sous = _police("InstrumentSans-Regular.ttf", 35)
    ecart = round(LARGEUR * .02)
    h_logo, h_titre, h_sous = 60, round(taille * 1.02) * len(lignes), (44 if sous_titre.strip() else 0)
    hauteur_bloc = h_logo + ecart + h_titre + (ecart + h_sous if h_sous else 0)
    y = (HAUTEUR - round(LARGEUR * .022) - hauteur_bloc) // 2
    try:
        logo = Image.open(ASSETS / "logo-clair.png").convert("RGBA").resize((h_logo, h_logo))
        image.paste(logo, (MARGE, y), logo)
    except OSError:
        pass
    if etiquette.strip():
        x = MARGE + h_logo + ecart
        largeur_pilule = dessin.textlength(etiquette.strip(), font=police_pilule) + 44
        dessin.rounded_rectangle((x, y + 8, x + largeur_pilule, y + h_logo - 8), radius=24, outline="#8a6a55", width=2)
        dessin.text((x + 22, y + h_logo / 2), etiquette.strip(), font=police_pilule, fill=PILULE, anchor="lm")
    y += h_logo + ecart
    for ligne in lignes:
        dessin.text((MARGE, y), ligne, font=police_titre, fill=TITRE)
        y += round(taille * 1.02)
    if h_sous:
        dessin.text((MARGE, y + ecart), sous_titre.strip(), font=police_sous, fill=SOUS)
    dessin.rectangle((0, HAUTEUR - round(LARGEUR * .022), LARGEUR, HAUTEUR), fill=ORANGE)
    return image


def fichier_bandeau(bandeau: dict) -> Path:
    """PNG du bandeau dans data/medias, recalculé seulement si les textes changent."""
    etiquette, titre, sous = (str(bandeau.get(k, "")) for k in ("etiquette", "titre", "sous_titre"))
    empreinte = hashlib.sha1("\n".join((VERSION, etiquette, titre, sous)).encode()).hexdigest()[:20]
    chemin = MEDIAS / f"bandeau-{empreinte}.png"
    if not chemin.exists():
        MEDIAS.mkdir(parents=True, exist_ok=True)
        dessiner(etiquette, titre, sous).save(chemin, optimize=True)
    return chemin
