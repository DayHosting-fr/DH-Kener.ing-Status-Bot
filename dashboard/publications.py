"""Stockage et règles de cycle de vie des annonces et newsletters.

États : idee (proposée par un membre ou l'équipe) -> a_rediger (le Rédacteur travaille) -> a_valider
-> validee (part seule à date_prevue) -> publiee ; refusee à tout moment avant publication.
Une modification de l'équipe garde la validation ; seule celle de l'agent la retire.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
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
        valide_par VARCHAR(64), message_id VARCHAR(64), erreur TEXT, essais INT DEFAULT 0, motif TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS publications_historique (
        id INT AUTO_INCREMENT PRIMARY KEY, publication_id INT NOT NULL, qui VARCHAR(64),
        quand DATETIME DEFAULT CURRENT_TIMESTAMP, quoi VARCHAR(64), ancien_contenu TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS publications_propositions (
        id INT AUTO_INCREMENT PRIMARY KEY, publication_id INT NOT NULL, contenu_propose TEXT NOT NULL,
        raison TEXT, etat VARCHAR(16) NOT NULL DEFAULT 'ouverte', cree_par VARCHAR(64), cree_le DATETIME DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS publications_retouches (
        id INT AUTO_INCREMENT PRIMARY KEY, publication_id INT NOT NULL, texte TEXT NOT NULL,
        statut VARCHAR(16) NOT NULL DEFAULT 'ouverte', cree_par VARCHAR(64), cree_le DATETIME DEFAULT CURRENT_TIMESTAMP
    )""",
)
Database.register_tables(*TABLES)

ETATS = {"idee", "a_rediger", "a_valider", "validee", "publiee", "refusee"}
TYPES = {"annonce", "newsletter"}
MEDIAS = Path(__file__).resolve().parents[1] / "data" / "medias"
TOLERANCE_PASSE = timedelta(minutes=5)  # une date à peine passée part tout de suite ; au-delà, c'est une erreur


async def initialiser() -> None:
    await Database.ensure_tables(*TABLES)


def _maintenant() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _lien_ok(url) -> bool:
    return urlparse(str(url or "")).scheme in {"http", "https"}


LIMITES = {"titre": 120, "texte": 2500, "bandeau.etiquette": 24, "bandeau.titre": 40, "bandeau.sous_titre": 70, "note_equipe": 600}
LIMITE_TOTALE = 3800  # Discord refuse un message Components V2 de plus de 4000 caractères de texte


def _texte_total(contenu: dict) -> int:
    total = len(str(contenu.get("titre", ""))) + len(str(contenu.get("texte", "")))
    for sujet in contenu.get("sujets", []):
        if isinstance(sujet, dict) and sujet.get("garde") is not False:
            total += len(str(sujet.get("titre", ""))) + len(str(sujet.get("texte", "")))
    for champ in contenu.get("champs", []):
        if isinstance(champ, dict):
            total += len(str(champ.get("nom", ""))) + len(str(champ.get("valeur", "")))
    for bouton in contenu.get("boutons", []):
        if isinstance(bouton, dict):
            total += len(str(bouton.get("description") or bouton.get("libelle", "")))
    return total


def contenu_valide(contenu: dict) -> dict:
    if not isinstance(contenu, dict):
        raise HTTPException(400, "Contenu invalide.")
    for chemin, maximum in LIMITES.items():
        valeur = contenu
        for morceau in chemin.split("."):
            valeur = valeur.get(morceau, "") if isinstance(valeur, dict) else ""
        if len(str(valeur or "")) > maximum:
            raise HTTPException(400, f"Texte trop long ({chemin} : {maximum} caractères au plus).")
    if len(contenu.get("sujets", []) or []) > 8 or len(contenu.get("boutons", []) or []) > 5 or len(contenu.get("champs", []) or []) > 8:
        raise HTTPException(400, "Trop de blocs : 8 sujets, 8 champs et 5 boutons au plus.")
    if _texte_total(contenu) > LIMITE_TOTALE:
        raise HTTPException(400, f"Message trop long pour Discord ({LIMITE_TOTALE} caractères au plus).")
    for cle in ("champs", "boutons", "sujets", "sources"):
        if not isinstance(contenu.get(cle, []), list):
            raise HTTPException(400, f"Liste {cle} invalide.")
    for bouton in contenu.get("boutons", []):
        if not isinstance(bouton, dict) or not _lien_ok(bouton.get("url")):
            raise HTTPException(400, "Lien de bouton invalide.")
    for sujet in contenu.get("sujets", []):
        if not isinstance(sujet, dict) or (sujet.get("url") and not _lien_ok(sujet["url"])):
            raise HTTPException(400, "Sujet de newsletter invalide.")
    bandeau = contenu.get("bandeau")
    if bandeau is not None and (not isinstance(bandeau, dict) or not all(isinstance(v, str) for v in bandeau.values())):
        raise HTTPException(400, "Bandeau invalide.")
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


def lire_date(valeur, refuser_passe: bool = True) -> datetime:
    """Date ISO (avec fuseau) vers UTC naïf, comme en base."""
    try:
        date = datetime.fromisoformat(str(valeur).replace("Z", "+00:00"))
    except ValueError as erreur:
        raise HTTPException(400, "Date invalide.") from erreur
    if date.tzinfo is None:
        raise HTTPException(400, "Date sans fuseau horaire.")
    date = date.astimezone(timezone.utc).replace(tzinfo=None)
    if refuser_passe and date < _maintenant() - TOLERANCE_PASSE:
        raise HTTPException(409, "Cette date est déjà passée.")
    return date


async def historique(publication_id: int, qui: str, quoi: str, ancien_contenu=None) -> None:
    await Database.insert("INSERT INTO publications_historique (publication_id, qui, quoi, ancien_contenu) VALUES (%s, %s, %s, %s)",
                          (publication_id, qui, quoi, json.dumps(ancien_contenu, ensure_ascii=False) if ancien_contenu else None))


async def publication(identifiant: int) -> dict:
    await initialiser()
    resultat = await Database.fetch_one("SELECT * FROM publications WHERE id = %s", (identifiant,))
    if not resultat:
        raise HTTPException(404, "Publication introuvable.")
    return resultat


async def creer(typ: str, idee: str, auteur: str, etat="a_rediger", contenu=None, titre=None, date_prevue=None,
                role_ping_id=None) -> int:
    if typ not in TYPES or etat not in ETATS:
        raise HTTPException(400, "Type ou état invalide.")
    await initialiser()
    date = lire_date(date_prevue) if date_prevue else None
    identifiant = await Database.insert(
        "INSERT INTO publications (type, etat, titre, idee, contenu_json, cree_par, date_prevue, role_ping_id) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (typ, etat, titre, idee, serialiser(contenu) if contenu else None, auteur, date, role_ping_id or None),
    )
    await historique(identifiant, auteur, "creation")
    return identifiant


async def modifier(identifiant: int, donnees: dict, auteur: str) -> dict:
    actuelle = await publication(identifiant)
    if actuelle["etat"] == "publiee":
        raise HTTPException(409, "Une publication déjà partie ne se modifie plus.")
    contenu = donnees.get("contenu")
    ancien = actuelle.get("contenu_json")
    # L'équipe garde sa validation en corrigeant ; une modification de l'agent doit être revue.
    nouvel_etat = "a_valider" if actuelle["etat"] == "validee" and auteur == "agent" else actuelle["etat"]
    date = actuelle.get("date_prevue")
    if donnees.get("date_prevue"):
        date = lire_date(donnees["date_prevue"])
    await Database.execute(
        "UPDATE publications SET titre = %s, contenu_json = %s, salon_id = %s, role_ping_id = %s, etat = %s, date_prevue = %s, modifie_le = %s WHERE id = %s",
        (donnees.get("titre", actuelle.get("titre")), serialiser(contenu) if contenu is not None else ancien,
         donnees.get("salon_id", actuelle.get("salon_id")), donnees.get("role_ping_id", actuelle.get("role_ping_id")),
         nouvel_etat, date, _maintenant(), identifiant),
    )
    quoi = "date" if set(donnees) == {"date_prevue"} else "modification"
    await historique(identifiant, auteur, quoi, ancien if quoi == "modification" else None)
    return await publication(identifiant)


async def valider(identifiant: int, date_prevue: str | None, auteur: str) -> dict:
    actuelle = await publication(identifiant)
    if actuelle["etat"] != "a_valider":
        raise HTTPException(409, "Seule une publication à valider peut être validée.")
    if date_prevue:
        date = lire_date(date_prevue)
    elif actuelle.get("date_prevue"):
        date = actuelle["date_prevue"]
        if isinstance(date, str):
            date = datetime.fromisoformat(date)
        if date < _maintenant() - TOLERANCE_PASSE:
            raise HTTPException(409, "La date prévue est passée : choisis-en une autre avant de valider.")
    else:
        raise HTTPException(400, "Choisis une date avant de valider.")
    await Database.execute("UPDATE publications SET etat = 'validee', date_prevue = %s, valide_par = %s, essais = 0, erreur = NULL WHERE id = %s",
                           (date, auteur, identifiant))
    await historique(identifiant, auteur, "validation")
    return await publication(identifiant)


async def refuser(identifiant: int, auteur: str, motif: str = "") -> dict:
    actuelle = await publication(identifiant)
    if actuelle["etat"] in {"publiee", "refusee"}:
        raise HTTPException(409, "Cette publication ne peut pas être refusée.")
    await Database.execute("UPDATE publications SET etat = 'refusee', motif = %s WHERE id = %s", (motif.strip()[:1000] or None, identifiant))
    await historique(identifiant, auteur, "refus")
    return await publication(identifiant)


async def retoucher(identifiant: int, texte: str, auteur: str) -> dict:
    """Consigne pour le Rédacteur : le brouillon repasse en rédaction."""
    actuelle = await publication(identifiant)
    if actuelle["etat"] not in {"a_valider", "validee"}:
        raise HTTPException(409, "Seul un brouillon prêt peut recevoir une retouche.")
    if not texte.strip():
        raise HTTPException(400, "Écris ce qu'il faut changer.")
    await Database.insert("INSERT INTO publications_retouches (publication_id, texte, cree_par) VALUES (%s, %s, %s)",
                          (identifiant, texte.strip()[:2000], auteur))
    await Database.execute("UPDATE publications SET etat = 'a_rediger' WHERE id = %s", (identifiant,))
    await historique(identifiant, auteur, "retouche")
    return await publication(identifiant)


async def remettre(identifiant: int, auteur: str) -> dict:
    """Retire une validation, ou reprend une publication refusée."""
    actuelle = await publication(identifiant)
    if actuelle["etat"] not in {"validee", "refusee"}:
        raise HTTPException(409, "Rien à remettre pour cette publication.")
    etat = "a_valider" if actuelle.get("contenu_json") else "a_rediger"
    await Database.execute("UPDATE publications SET etat = %s, motif = NULL WHERE id = %s", (etat, identifiant))
    await historique(identifiant, auteur, "remise")
    return await publication(identifiant)


async def retouches_ouvertes(identifiant: int) -> list[dict]:
    return await Database.fetch_all("SELECT id, texte, cree_par, cree_le FROM publications_retouches WHERE publication_id = %s AND statut = 'ouverte' ORDER BY id",
                                    (identifiant,))


async def fermer_retouches(identifiant: int) -> None:
    await Database.execute("UPDATE publications_retouches SET statut = 'faite' WHERE publication_id = %s AND statut = 'ouverte'", (identifiant,))


async def liste_complete(nommer=lambda identifiant: identifiant) -> list[dict]:
    """Tout ce que le panel affiche : publications, contenu décodé, retouches ouvertes, historique."""
    await initialiser()
    lignes = await Database.fetch_all("SELECT * FROM publications ORDER BY COALESCE(date_prevue, modifie_le), id")
    historiques = await Database.fetch_all("SELECT publication_id, qui, quand, quoi FROM publications_historique ORDER BY id DESC")
    retouches = await Database.fetch_all("SELECT publication_id, texte, cree_par, cree_le FROM publications_retouches WHERE statut = 'ouverte' ORDER BY id")
    par_id = {ligne["id"]: ligne for ligne in lignes}
    for ligne in lignes:
        ligne["contenu"] = json.loads(ligne.pop("contenu_json") or "null")
        ligne["auteur"] = nommer(ligne.get("cree_par"))
        ligne["historique"], ligne["retouches"] = [], []
    for h in historiques:
        if h["publication_id"] in par_id and len(par_id[h["publication_id"]]["historique"]) < 20:
            par_id[h["publication_id"]]["historique"].append({"qui": nommer(h["qui"]), "quoi": h["quoi"], "quand": h["quand"]})
    for r in retouches:
        if r["publication_id"] in par_id:
            par_id[r["publication_id"]]["retouches"].append({"texte": r["texte"], "qui": nommer(r["cree_par"]), "quand": r["cree_le"]})
    return lignes


async def televerser_image(image: UploadFile) -> str:
    donnees = await image.read()
    if len(donnees) > 5 * 1024 * 1024 or not donnees.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(400, "Image PNG invalide ou trop lourde.")
    MEDIAS.mkdir(parents=True, exist_ok=True)
    nom = f"{secrets.token_hex(16)}.png"
    (MEDIAS / nom).write_bytes(donnees)
    return nom
