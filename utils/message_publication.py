"""Rendu unique des publications, partage par le panel et le bot."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

import disnake

from utils.banniere_publication import fichier_bandeau


RACINE = Path(__file__).resolve().parents[1]
MEDIAS = RACINE / "data" / "medias"


def _contenu(publication: dict) -> dict:
    valeur = publication.get("contenu_json") or {}
    return json.loads(valeur) if isinstance(valeur, str) else valeur


def construire(publication: dict):
    donnees = _contenu(publication)
    couleur = str(donnees.get("couleur", "#c6460f")).lstrip("#")
    try:
        couleur_int = int(couleur, 16)
    except ValueError:
        couleur_int = 0xC6460F
    composants = []
    fichier = None
    image = donnees.get("image")
    chemin = None
    if image:
        chemin = (MEDIAS / Path(str(image)).name).resolve()
        if chemin.parent != MEDIAS.resolve() or not chemin.is_file():
            chemin = None
    elif isinstance(donnees.get("bandeau"), dict) and donnees["bandeau"].get("titre"):
        chemin = fichier_bandeau(donnees["bandeau"])
    if chemin:
        fichier = disnake.File(chemin, filename=chemin.name)
        composants.append(disnake.ui.MediaGallery(disnake.MediaGalleryItem(f"attachment://{chemin.name}")))
    titre = donnees.get("titre") or publication.get("titre") or "DayHosting"
    texte = donnees.get("texte") or ""
    composants.append(disnake.ui.TextDisplay(f"## {titre}\n{texte}"))
    for sujet in donnees.get("sujets", []):
        if sujet.get("garde") is False:
            continue
        composants.append(disnake.ui.Separator())
        bloc = disnake.ui.TextDisplay(f"**{sujet.get('titre', '')}**\n{sujet.get('texte', '')}")
        url = str(sujet.get("url") or "")
        if urlparse(url).scheme in {"http", "https"}:
            composants.append(disnake.ui.Section(bloc, accessory=disnake.ui.Button(style=disnake.ButtonStyle.link, label="Lire", url=url)))
        else:
            composants.append(bloc)
    if donnees.get("champs"):
        composants.append(disnake.ui.Separator())
    for champ in donnees.get("champs", []):
        composants.append(disnake.ui.TextDisplay(f"**{champ.get('nom', '')}**\n{champ.get('valeur', '')}"))
    if donnees.get("boutons"):
        composants.append(disnake.ui.Separator())
    for bouton in donnees.get("boutons", []):
        url = str(bouton.get("url", ""))
        if urlparse(url).scheme in {"http", "https"}:
            composants.append(disnake.ui.Section(
                disnake.ui.TextDisplay(str(bouton.get("description") or bouton.get("libelle", "Lien"))),
                accessory=disnake.ui.Button(style=disnake.ButtonStyle.link,
                                             label=str(bouton.get("libelle", "Suivre"))[:80], url=url),
            ))
    composants.append(disnake.ui.Separator())
    composants.append(disnake.ui.Section(
        disnake.ui.TextDisplay("Une idée de sujet ? On lit tout."),
        accessory=disnake.ui.Button(style=disnake.ButtonStyle.secondary, label="Proposer un sujet",
                                     custom_id="publication:idee"),
    ))
    if publication.get("role_ping_id"):
        composants.insert(0, disnake.ui.TextDisplay(f"<@&{publication['role_ping_id']}>"))
    carte = disnake.ui.Container(*composants, accent_colour=disnake.Colour(couleur_int))
    return None, None, fichier, carte
