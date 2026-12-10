"""Stockage et regles de cycle de vie des annonces et newsletters."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
from urllib.parse import urlparse

from fastapi import HTTPException, UploadFile

from utils.database import Database


TABLES = (
    """CREATE TABLE IF NOT EXISTS publications (
        id INT AUTO_INCREMENT PRIMARY KEY, type VARCHAR(16) NOT NULL, etat VARCHAR(16) NOT NULL,
        titre VARCHAR(255), idee TEXT, contenu_json TEXT, salon_id VARCHAR(64), role_ping_id VARCHAR(64),
        date_prevue DATETIME, cree_par VARCHAR(64), modifie_le DATETIME DEFAULT CURRENT_TIMESTAMP,
        valide_par VARCHAR(64), message_id VARCHAR(64), erreur TEXT, essais INT DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS publications_historique (
        id INT AUTO_INCREMENT PRIMARY KEY, publication_id INT NOT NULL, qui VARCHAR(64),
        quand DATETIME DEFAULT CURRENT_TIMESTAMP, quoi VARCHAR(64), ancien_contenu TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS publications_propositions (
        id INT AUTO_INCREMENT PRIMARY KEY, publication_id INT NOT NULL, contenu_propose TEXT NOT NULL,
        raison TEXT, etat VARCHAR(16) NOT NULL DEFAULT 'ouverte', cree_par VARCHAR(64), cree_le DATETIME DEFAULT CURRENT_TIMESTAMP
    )""",
)
Database.register_tables(*TABLES)

ETATS = {"idee", "a_rediger", "a_valider", "validee", "publiee", "refusee"}
TYPES = {"annonce", "newsletter"}
MEDIAS = Path(__file__).resolve().parents[1] / "data" / "medias"


async def initialiser() -> None:
    await Database.ensure_tables(*TABLES)


def contenu_valide(contenu: dict) -> dict:
    if not isinstance(contenu, dict):
        raise HTTPException(400, "Contenu invalide.")
    champs = contenu.get("champs", [])
    boutons = contenu.get("boutons", [])
    if not isinstance(champs, list) or not isinstance(boutons, list):
        raise HTTPException(400, "Champs ou boutons invalides.")
    for bouton in boutons:
        if not isinstance(bouton, dict) or urlparse(str(bouton.get("url", ""))).scheme not in {"http", "https"}:
            raise HTTPException(400, "Lien de bouton invalide.")
    couleur = str(contenu.get("couleur", "#c6460f"))
    if not couleur.startswith("#") or len(couleur) != 7:
        raise HTTPException(400, "Couleur invalide.")
    try:
        int(couleur[1:], 16)
    except ValueError as erreur:
        raise HTTPException(400, "Couleur invalide.") from erreur
    return contenu


def serialiser(contenu: dict) -> str:
    return json.dumps(contenu_valide(contenu), ensure_ascii=False)


async def historique(publication_id: int, qui: str, quoi: str, ancien_contenu=None) -> None:
    await Database.insert("INSERT INTO publications_historique (publication_id, qui, quoi, ancien_contenu) VALUES (%s, %s, %s, %s)",
                          (publication_id, qui, quoi, json.dumps(ancien_contenu, ensure_ascii=False) if ancien_contenu else None))


async def publication(identifiant: int) -> dict:
    await initialiser()
    resultat = await Database.fetch_one("SELECT * FROM publications WHERE id = %s", (identifiant,))
    if not resultat:
        raise HTTPException(404, "Publication introuvable.")
    return resultat


async def creer(typ: str, idee: str, auteur: str, etat="a_rediger", contenu=None, titre=None) -> int:
    if typ not in TYPES or etat not in ETATS:
        raise HTTPException(400, "Type ou etat invalide.")
    await initialiser()
    identifiant = await Database.insert(
        "INSERT INTO publications (type, etat, titre, idee, contenu_json, cree_par) VALUES (%s, %s, %s, %s, %s, %s)",
        (typ, etat, titre, idee, serialiser(contenu) if contenu else None, auteur),
    )
    await historique(identifiant, auteur, "creation")
    return identifiant


async def modifier(identifiant: int, donnees: dict, auteur: str) -> dict:
    actuelle = await publication(identifiant)
    contenu = donnees.get("contenu")
    ancien = actuelle.get("contenu_json")
    nouvel_etat = "a_valider" if actuelle["etat"] == "validee" else actuelle["etat"]
    await Database.execute(
        "UPDATE publications SET titre = %s, contenu_json = %s, salon_id = %s, role_ping_id = %s, etat = %s, modifie_le = %s WHERE id = %s",
        (donnees.get("titre", actuelle.get("titre")), serialiser(contenu) if contenu is not None else ancien,
         donnees.get("salon_id", actuelle.get("salon_id")), donnees.get("role_ping_id", actuelle.get("role_ping_id")),
         nouvel_etat, datetime.now(timezone.utc).replace(tzinfo=None), identifiant),
    )
    await historique(identifiant, auteur, "modification", ancien)
    return await publication(identifiant)


async def valider(identifiant: int, date_prevue: str, auteur: str) -> dict:
    actuelle = await publication(identifiant)
    if actuelle["etat"] != "a_valider":
        raise HTTPException(409, "Seule une publication a valider peut etre validee.")
    try:
        date = datetime.fromisoformat(date_prevue.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None)
    except (AttributeError, ValueError) as erreur:
        raise HTTPException(400, "Date UTC obligatoire et invalide.") from erreur
    await Database.execute("UPDATE publications SET etat = 'validee', date_prevue = %s, valide_par = %s, essais = 0, erreur = NULL WHERE id = %s",
                           (date, auteur, identifiant))
    await historique(identifiant, auteur, "validation")
    return await publication(identifiant)


async def refuser(identifiant: int, auteur: str) -> dict:
    actuelle = await publication(identifiant)
    if actuelle["etat"] in {"publiee", "refusee"}:
        raise HTTPException(409, "Cette publication ne peut pas etre refusee.")
    await Database.execute("UPDATE publications SET etat = 'refusee' WHERE id = %s", (identifiant,))
    await historique(identifiant, auteur, "refus")
    return await publication(identifiant)


async def televerser_image(image: UploadFile) -> str:
    donnees = await image.read()
    if len(donnees) > 5 * 1024 * 1024 or not donnees.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(400, "Image PNG invalide ou trop lourde.")
    MEDIAS.mkdir(parents=True, exist_ok=True)
    nom = f"{secrets.token_hex(16)}.png"
    (MEDIAS / nom).write_bytes(donnees)
    return nom
