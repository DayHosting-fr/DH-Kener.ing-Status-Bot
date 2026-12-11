#!/usr/bin/env python3
"""Client du Rédacteur pour le panel des publications Discord (API /api/agent).

Le Rédacteur écrit ; il ne valide ni ne publie jamais. Seule l'équipe valide dans le panel.

    python outils/redacteur.py a-faire            # publications à rédiger (idée, retouches demandées)
    python outils/redacteur.py a-faire --ids      # seulement les numéros (pour la routine)
    python outils/redacteur.py verifier brouillon.json
    python outils/redacteur.py brouillon 12 brouillon.json
    python outils/redacteur.py newsletter newsletter.json [--date 2026-12-14] [--heure 18:00]
    python outils/redacteur.py semaine            # date du prochain lundi et numéro de semaine
    python outils/redacteur.py calendrier         # déjà prévu ou parti : pas de doublon

Réglages : DH_PANEL_URL (adresse du panel) et DH_JETON_AGENT (PANEL.JETON_AGENT du bot), dans
l'environnement ou dans outils/redacteur/.env (ignoré par git). Bibliothèque standard seulement.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ICI = Path(__file__).resolve().parent
try:
    PARIS = ZoneInfo("Europe/Paris")
except ZoneInfoNotFoundError:  # Windows sans le paquet tzdata : l'heure locale de la machine (Paris chez DayHosting)
    PARIS = datetime.now().astimezone().tzinfo
LIMITES = {"titre": 120, "texte": 2500, "bandeau.etiquette": 24, "bandeau.titre": 40, "bandeau.sous_titre": 70, "note_equipe": 600}
TOTAL = 3800


def reglages() -> tuple[str, str]:
    fichier = ICI / "redacteur" / ".env"
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                cle, valeur = ligne.split("=", 1)
                os.environ.setdefault(cle.strip(), valeur.strip())
    url = os.environ.get("DH_PANEL_URL", "").rstrip("/")
    jeton = os.environ.get("DH_JETON_AGENT", "")
    if not url or not jeton:
        sys.exit("DH_PANEL_URL et DH_JETON_AGENT sont requis (environnement ou outils/redacteur/.env).")
    return url, jeton


def appel(methode: str, chemin: str, corps=None):
    url, jeton = reglages()
    donnees = json.dumps(corps, ensure_ascii=False).encode() if corps is not None else None
    requete = urllib.request.Request(url + chemin, data=donnees, method=methode,
                                     headers={"Authorization": "Bearer " + jeton, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            return json.load(reponse)
    except urllib.error.HTTPError as erreur:
        try:
            detail = json.load(erreur).get("detail")
        except (ValueError, AttributeError):
            detail = erreur.reason
        sys.exit(f"Panel : erreur {erreur.code} : {detail}")
    except urllib.error.URLError as erreur:
        sys.exit(f"Panel injoignable ({url}) : {erreur.reason}")


def problemes(contenu: dict) -> list[str]:
    """Les mêmes limites que le panel, plus les règles d'écriture de DayHosting."""
    erreurs = []
    if not isinstance(contenu, dict):
        return ["Le fichier doit contenir un objet JSON."]
    for chemin, maximum in LIMITES.items():
        valeur = contenu
        for morceau in chemin.split("."):
            valeur = valeur.get(morceau, "") if isinstance(valeur, dict) else ""
        if len(str(valeur or "")) > maximum:
            erreurs.append(f"{chemin} : {len(str(valeur))} caractères, {maximum} au plus.")
    if not str(contenu.get("titre", "")).strip():
        erreurs.append("titre manquant.")
    if not isinstance(contenu.get("bandeau"), dict) or not contenu["bandeau"].get("titre"):
        erreurs.append("bandeau.titre manquant (le bot dessine l'image à partir de ce texte).")
    total = len(str(contenu.get("titre", ""))) + len(str(contenu.get("texte", "")))
    for sujet in contenu.get("sujets", []):
        if sujet.get("garde") is not False:
            total += len(str(sujet.get("titre", ""))) + len(str(sujet.get("texte", "")))
        if sujet.get("url") and not str(sujet["url"]).startswith(("http://", "https://")):
            erreurs.append(f"Lien de sujet invalide : {sujet['url']}")
    for champ in contenu.get("champs", []):
        total += len(str(champ.get("nom", ""))) + len(str(champ.get("valeur", "")))
    for bouton in contenu.get("boutons", []):
        total += len(str(bouton.get("description") or bouton.get("libelle", "")))
        if not str(bouton.get("url", "")).startswith(("http://", "https://")):
            erreurs.append(f"Lien de bouton invalide : {bouton.get('url')}")
    if total > TOTAL:
        erreurs.append(f"Message trop long : {total} caractères, {TOTAL} au plus.")
    if not contenu.get("sources"):
        erreurs.append("sources vides : chaque fait doit venir d'une source vérifiée.")
    texte = json.dumps(contenu, ensure_ascii=False)
    for signe in ("—", "–"):
        if signe in texte:
            erreurs.append(f"Tiret long « {signe} » interdit : remplacer par une virgule, deux-points ou une phrase.")
    return erreurs


def lire(fichier: str) -> dict:
    contenu = json.loads(Path(fichier).read_text(encoding="utf-8"))
    erreurs = problemes(contenu)
    if erreurs:
        sys.exit("Brouillon refusé avant envoi :\n- " + "\n- ".join(erreurs))
    return contenu


def prochain_lundi(depuis: date | None = None) -> date:
    jour = depuis or datetime.now(PARIS).date()
    return jour + timedelta(days=(7 - jour.weekday()) % 7 or 7)


def iso_paris(jour: str, heure: str) -> str:
    return datetime.fromisoformat(f"{jour}T{heure}").replace(tzinfo=PARIS).isoformat()


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")  # les refus passent par sys.exit, donc par stderr
    parseur = argparse.ArgumentParser(description="Client du Rédacteur (panel des publications Discord)")
    sous = parseur.add_subparsers(dest="commande", required=True)
    a_faire = sous.add_parser("a-faire")
    a_faire.add_argument("--ids", action="store_true")
    verifier = sous.add_parser("verifier")
    verifier.add_argument("fichier")
    brouillon = sous.add_parser("brouillon")
    brouillon.add_argument("id", type=int)
    brouillon.add_argument("fichier")
    newsletter = sous.add_parser("newsletter")
    newsletter.add_argument("fichier")
    newsletter.add_argument("--date", help="AAAA-MM-JJ, prochain lundi par défaut")
    newsletter.add_argument("--heure", default="18:00")
    sous.add_parser("semaine")
    sous.add_parser("calendrier")
    args = parseur.parse_args(argv)

    if args.commande == "a-faire":
        lignes = appel("GET", "/api/agent/publications")
        if args.ids:
            # Une ligne par travail ; une retouche nouvelle change la ligne, la routine se réveille.
            for ligne in lignes:
                print(ligne["id"], len(ligne.get("retouches", [])))
            return
        for ligne in lignes:
            print(json.dumps({k: ligne.get(k) for k in ("id", "type", "titre", "idee", "date_prevue", "contenu_json", "retouches")},
                             ensure_ascii=False, default=str))
        if not lignes:
            print("Rien à rédiger.")
    elif args.commande == "verifier":
        lire(args.fichier)
        print("Brouillon conforme.")
    elif args.commande == "brouillon":
        contenu = lire(args.fichier)
        resultat = appel("POST", f"/api/agent/publications/{args.id}/brouillon", {"titre": contenu["titre"], "contenu": contenu})
        print(f"Brouillon n° {args.id} envoyé, état : {resultat.get('etat')}.")
    elif args.commande == "newsletter":
        contenu = lire(args.fichier)
        jour = args.date or prochain_lundi().isoformat()
        resultat = appel("POST", "/api/agent/newsletters", {"titre": contenu["titre"], "contenu": contenu,
                                                           "date_prevue": iso_paris(jour, args.heure)})
        print(f"Newsletter n° {resultat.get('id')} déposée pour le {jour} à {args.heure}, état : {resultat.get('etat')}.")
    elif args.commande == "calendrier":
        for ligne in appel("GET", "/api/agent/calendrier"):
            print(json.dumps(ligne, ensure_ascii=False, default=str))
    elif args.commande == "semaine":
        lundi = prochain_lundi()
        print(json.dumps({"lundi": lundi.isoformat(), "numero": lundi.isocalendar().week}))


if __name__ == "__main__":
    main()
