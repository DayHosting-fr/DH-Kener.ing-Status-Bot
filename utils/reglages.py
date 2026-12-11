"""Réglages du bot modifiables depuis le panel, sans redémarrage.

Chaque module liste ses champs et la clé de configuration qu'ils remplacent. Le panel ne peut écrire que
ces clés : jamais un jeton, un mot de passe ou une clé d'API. Les valeurs sont rangées dans la table
server_settings (clé « cfg:SECTION.CLE », valeur JSON) puis posées par-dessus config.json.
"""
import json
from datetime import datetime, timezone

from utils.config import appliquer_surcharges, cfg
from utils.database import Database

PREFIXE = "cfg:"
PREFIXE_META = "cfgmeta:"
TYPES_LOGS = ("automod", "moderation", "membres", "messages", "roles", "salons")
TYPES_MOTIF = ("avertir", "muet", "expulser", "bannir")
ACTIVITES = (("watching", "Regarde"), ("playing", "Joue à"), ("listening", "Écoute"), ("competing", "Participe à"))


def champ(cle, libelle, type_, chemin, aide="", **options):
    return {"cle": cle, "libelle": libelle, "type": type_, "chemin": chemin, "aide": aide, **options}


MODULES = [
    {"cle": "accueil", "nom": "Accueil", "icone": "hand", "section": "ACCUEIL", "peut_couper": True,
     "resume": "Message et rôles pour chaque nouveau membre",
     "champs": [
         champ("salon", "Salon de bienvenue", "salon", "ACCUEIL.SALON_ID", "La carte de bienvenue y est publiée."),
         champ("roles", "Rôles donnés à l'arrivée", "roles", "ACCUEIL.ROLES", "Le rôle du bot doit être au-dessus."),
         champ("reglement", "Salon du règlement cité", "salon", "ACCUEIL.REGLEMENT_SALON_ID"),
         champ("depart", "Annoncer les départs", "bool", "ACCUEIL.MESSAGE_DEPART", "Un court message quand un membre quitte le serveur."),
     ]},
    {"cle": "route", "nom": "Route de l'Infini", "icone": "infinity", "section": "ROUTE_INFINI", "peut_couper": True,
     "resume": "Le jeu où l'on compte ensemble",
     "champs": [
         champ("salon", "Salon du jeu", "salon", "ROUTE_INFINI.SALON_ID"),
         champ("depart", "Nombre de départ", "entier", "ROUTE_INFINI.DEPART", "Utilisé pour la première partie et après une remise à zéro.", min=0, max=1000000),
         champ("discussion", "Accepter un texte après le nombre", "bool", "ROUTE_INFINI.AUTORISER_DISCUSSION", "Par exemple « 128 on y est presque »."),
         champ("remise", "Repartir du départ après une erreur", "bool", "ROUTE_INFINI.REMISE_A_ZERO"),
         champ("exemptes", "Rôles jamais sanctionnés", "roles", "ROUTE_INFINI.ROLES_EXEMPTS", "Leurs messages restent, le compteur ne bouge pas."),
     ]},
    {"cle": "automod", "nom": "Automod", "icone": "shield", "section": "AUTOMOD", "peut_couper": True,
     "resume": "Mots interdits, invitations, mentions et spam",
     "champs": [
         champ("mots", "Mots et liens interdits", "liste_texte", "AUTOMOD.MOTS", "Le message est supprimé et l'auteur averti. Les invitations Discord sont toujours bloquées.", max=200),
         champ("mentions", "Mentions au maximum par message", "entier", "AUTOMOD.MENTIONS_MAX", min=1, max=50),
         champ("spam_messages", "Messages avant le spam", "entier", "AUTOMOD.SPAM_MESSAGES", min=2, max=30),
         champ("spam_secondes", "En combien de secondes", "entier", "AUTOMOD.SPAM_SECONDES", min=1, max=60),
         champ("salons_exemptes", "Salons ignorés", "salons", "AUTOMOD.SALONS_EXEMPTS"),
         champ("roles_exemptes", "Rôles ignorés", "roles", "AUTOMOD.ROLES_EXEMPTS", "L'équipe avec la permission de gérer les messages est toujours ignorée."),
     ]},
    {"cle": "logs", "nom": "Logs", "icone": "scroll-text", "section": "LOGS", "peut_couper": True,
     "resume": "Ce qui est noté dans les salons de l'équipe",
     "champs": [
         champ("types", "Salon de chaque type de log", "logs", "LOGS.SALONS", "Un type sans salon utilise le salon de logs par défaut."),
         champ("ignores", "Salons non surveillés", "salons", "LOGS.SALONS_IGNORES", "Messages modifiés ou supprimés non notés."),
     ]},
    {"cle": "moderation", "nom": "Modération", "icone": "gavel", "section": "MODERATION", "peut_couper": False,
     "resume": "Sanctions, MP aux membres et signalements",
     "champs": [
         champ("mp", "Prévenir le membre en MP", "bool", "MODERATION.MP", "Valeur par défaut, modifiable à chaque sanction."),
         champ("signalements", "Salon des signalements", "salon", "MODERATION.SALON_SIGNALEMENTS", "Le clic droit « Signaler » y envoie le message."),
         champ("predefinies", "Motifs prédéfinis", "motifs", "MODERATION.PREDEFINIES", max=25),
     ]},
    {"cle": "reglement", "nom": "Règlement", "icone": "book-open", "section": "REGLEMENT", "peut_couper": False,
     "resume": "La carte du règlement et ses liens",
     "champs": [
         champ("salon", "Salon du règlement", "salon", "REGLEMENT.SALON_ID"),
         champ("partage", "Salon de partage cité", "salon", "REGLEMENT.SALON_PARTAGE"),
         champ("entraide", "Salon d'entraide cité", "salon", "REGLEMENT.SALON_ENTRAIDE"),
     ]},
    {"cle": "etat", "nom": "État des services", "icone": "activity", "section": "ETAT", "peut_couper": True,
     "resume": "Statut en direct depuis status.dayhosting.fr",
     "champs": [
         champ("salon", "Salon de l'état des services", "salon", "ETAT.SALON_ID"),
         champ("role", "Rôle prévenu en cas d'incident", "role", "ETAT.ROLE_ALERTES"),
         champ("exclues", "Catégories Kener masquées", "liste_texte", "ETAT.EXCLUDED_CATEGORIES", max=50),
     ]},
    {"cle": "publications", "nom": "Publications", "icone": "megaphone", "section": "PUBLICATIONS", "peut_couper": True,
     "resume": "Salons des annonces et de la newsletter",
     "champs": [
         champ("annonces", "Salon des annonces", "salon", "PUBLICATIONS.SALON_ANNONCES_ID"),
         champ("newsletter", "Salon de la newsletter", "salon", "PUBLICATIONS.SALON_NEWSLETTER_ID", "Vide : la newsletter part dans le salon des annonces."),
         champ("role", "Rôle mentionné", "role", "PUBLICATIONS.ROLE_PING_ID"),
     ]},
    {"cle": "bot", "nom": "Profil du bot", "icone": "bot", "section": "", "peut_couper": False,
     "resume": "Statut affiché sous le nom du bot",
     "champs": [
         champ("type", "Type d'activité", "choix", "ACTIVITY_TYPE", choix=[{"valeur": v, "libelle": l} for v, l in ACTIVITES]),
         champ("activite", "Texte de l'activité", "texte", "ACTIVITY_NAME", max=128),
     ]},
]
PAR_CLE = {module["cle"]: module for module in MODULES}
CHEMINS_AUTORISES = {c["chemin"] for m in MODULES for c in m["champs"]} | {f"{m['section']}.ACTIF" for m in MODULES if m["peut_couper"]}
DEFAUTS = {"ACTIVITY_TYPE": "watching", "ACTIVITY_NAME": "Surveille DayHosting", "MODERATION.MP": True,
           "AUTOMOD.MENTIONS_MAX": 5, "AUTOMOD.SPAM_MESSAGES": 5, "AUTOMOD.SPAM_SECONDES": 5, "ROUTE_INFINI.DEPART": 32,
           "ROUTE_INFINI.AUTORISER_DISCUSSION": True}


class ErreurReglage(ValueError):
    def __init__(self, message, champ=None):
        super().__init__(message)
        self.champ = champ


_meta: dict = {}


async def charger_surcharges() -> dict:
    """Lit les réglages du panel en base et les applique. À appeler au démarrage."""
    lignes = await Database.fetch_all(
        "SELECT setting_key, setting_value FROM server_settings WHERE setting_key LIKE %s OR setting_key LIKE %s",
        (PREFIXE + "%", PREFIXE_META + "%"),
    )
    surcharges = {}
    for ligne in lignes:
        cle, valeur = ligne["setting_key"], ligne["setting_value"]
        try:
            valeur = json.loads(valeur)
        except (TypeError, ValueError):
            continue
        if cle.startswith(PREFIXE_META):
            _meta[cle[len(PREFIXE_META):]] = valeur
        elif cle[len(PREFIXE):] in CHEMINS_AUTORISES:
            surcharges[cle[len(PREFIXE):]] = valeur
    appliquer_surcharges(surcharges)
    return surcharges


def _id_texte(valeur):
    try:
        nombre = int(valeur or 0)
    except (TypeError, ValueError):
        return None
    return str(nombre) if nombre > 0 else None


def _liste(valeur):
    if valeur in (None, ""):
        return []
    return list(valeur) if isinstance(valeur, (list, tuple)) else [valeur]


def valeur_affichee(c):
    """Valeur actuelle d'un champ, au format du panel (identifiants en chaînes)."""
    brute = cfg(c["chemin"], DEFAUTS.get(c["chemin"]))
    type_ = c["type"]
    if type_ in ("salon", "role"):
        return _id_texte(brute)
    if type_ in ("salons", "roles"):
        return [i for i in (_id_texte(v) for v in _liste(brute)) if i]
    if type_ == "bool":
        return bool(brute)
    if type_ == "entier":
        try:
            return int(brute)
        except (TypeError, ValueError):
            return c.get("min", 0)
    if type_ == "liste_texte":
        return [str(v) for v in _liste(brute)]
    if type_ == "motifs":
        return [{"libelle": str(m.get("libelle", "")), "type": m.get("type", "avertir"), "duree": m.get("duree")}
                for m in _liste(brute) if isinstance(m, dict)]
    if type_ == "logs":
        brute = brute if isinstance(brute, dict) else {}
        return {t: _id_texte(brute.get(t)) for t in TYPES_LOGS}
    return "" if brute is None else str(brute)


def _verifier_id(valeur, c, existe, quoi):
    if valeur in (None, "", 0, "0"):
        return 0
    try:
        nombre = int(valeur)
    except (TypeError, ValueError):
        raise ErreurReglage(f"{c['libelle']} : identifiant invalide.", c["cle"])
    if nombre <= 0:
        raise ErreurReglage(f"{c['libelle']} : identifiant invalide.", c["cle"])
    verdict = existe(nombre) if existe is not None else True
    if isinstance(verdict, str):
        raise ErreurReglage(f"{c['libelle']} : {verdict}", c["cle"])
    if not verdict:
        raise ErreurReglage(f"{c['libelle']} : {quoi} introuvable sur le serveur.", c["cle"])
    return nombre


def valider(c, valeur, salon_existe=None, role_existe=None):
    """Contrôle et convertit une valeur reçue du panel ; lève ErreurReglage avec le champ fautif."""
    type_, libelle = c["type"], c["libelle"]
    if type_ == "salon":
        return _verifier_id(valeur, c, salon_existe, "salon")
    if type_ == "role":
        return _verifier_id(valeur, c, role_existe, "rôle")
    if type_ in ("salons", "roles"):
        if not isinstance(valeur, list) or len(valeur) > 50:
            raise ErreurReglage(f"{libelle} : liste invalide.", c["cle"])
        existe, quoi = (salon_existe, "salon") if type_ == "salons" else (role_existe, "rôle")
        ids = [_verifier_id(v, c, existe, quoi) for v in valeur]
        return list(dict.fromkeys(i for i in ids if i))
    if type_ == "bool":
        if not isinstance(valeur, bool):
            raise ErreurReglage(f"{libelle} : oui ou non attendu.", c["cle"])
        return valeur
    if type_ == "entier":
        if isinstance(valeur, bool) or not isinstance(valeur, (int, float, str)):
            raise ErreurReglage(f"{libelle} : nombre attendu.", c["cle"])
        try:
            nombre = int(str(valeur).strip())
        except ValueError:
            raise ErreurReglage(f"{libelle} : nombre entier attendu.", c["cle"])
        if not c.get("min", nombre) <= nombre <= c.get("max", nombre):
            raise ErreurReglage(f"{libelle} : entre {c['min']} et {c['max']}.", c["cle"])
        return nombre
    if type_ == "texte":
        texte = str(valeur or "").strip()
        if not texte:
            raise ErreurReglage(f"{libelle} : ne peut pas être vide.", c["cle"])
        if len(texte) > c.get("max", 200):
            raise ErreurReglage(f"{libelle} : {c.get('max', 200)} caractères au maximum.", c["cle"])
        return texte
    if type_ == "choix":
        permis = [x["valeur"] for x in c["choix"]]
        if valeur not in permis:
            raise ErreurReglage(f"{libelle} : choix inconnu.", c["cle"])
        return valeur
    if type_ == "liste_texte":
        if not isinstance(valeur, list):
            raise ErreurReglage(f"{libelle} : liste attendue.", c["cle"])
        propres = list(dict.fromkeys(str(v).strip() for v in valeur if str(v).strip()))
        if len(propres) > c.get("max", 100) or any(len(v) > 100 for v in propres):
            raise ErreurReglage(f"{libelle} : {c.get('max', 100)} entrées de 100 caractères au maximum.", c["cle"])
        return propres
    if type_ == "motifs":
        if not isinstance(valeur, list) or len(valeur) > c.get("max", 25):
            raise ErreurReglage(f"{libelle} : {c.get('max', 25)} motifs au maximum.", c["cle"])
        from cogs.moderation import parser_duree
        motifs = []
        for m in valeur:
            if not isinstance(m, dict):
                raise ErreurReglage(f"{libelle} : motif invalide.", c["cle"])
            nom = str(m.get("libelle", "")).strip()
            sorte = m.get("type")
            duree = (str(m.get("duree") or "").strip() or None)
            if not nom or len(nom) > 80:
                raise ErreurReglage(f"{libelle} : chaque motif a un nom de 80 caractères au maximum.", c["cle"])
            if sorte not in TYPES_MOTIF:
                raise ErreurReglage(f"{libelle} : « {nom} » a une sanction inconnue.", c["cle"])
            if sorte == "muet" and not duree:
                raise ErreurReglage(f"{libelle} : « {nom} » est un muet, il lui faut une durée.", c["cle"])
            if sorte in ("avertir", "expulser"):
                duree = None
            if duree:
                try:
                    parser_duree(duree, maximum_jours=28 if sorte == "muet" else 3650)
                except ValueError as exc:
                    raise ErreurReglage(f"{libelle} : « {nom} » : {exc}", c["cle"])
            motifs.append({"libelle": nom, "type": sorte, "duree": duree})
        if len({m["libelle"].casefold() for m in motifs}) != len(motifs):
            raise ErreurReglage(f"{libelle} : deux motifs ont le même nom.", c["cle"])
        return motifs
    if type_ == "logs":
        if not isinstance(valeur, dict):
            raise ErreurReglage(f"{libelle} : objet attendu.", c["cle"])
        return {t: _verifier_id(valeur.get(t), c, salon_existe, "salon") for t in TYPES_LOGS}
    raise ErreurReglage(f"{libelle} : type inconnu.", c["cle"])


def actif(module) -> bool:
    return not module["peut_couper"] or cfg(f"{module['section']}.ACTIF", True) is not False


def decrire(module, infos=None) -> dict:
    meta = _meta.get(module["cle"], {})
    return {
        "cle": module["cle"], "nom": module["nom"], "resume": module["resume"], "icone": module["icone"],
        "actif": actif(module), "peut_couper": module["peut_couper"],
        "champs": [{k: v for k, v in c.items() if k != "chemin"} for c in module["champs"]],
        "valeurs": {c["cle"]: valeur_affichee(c) for c in module["champs"]},
        "infos": infos or [], "modifie_par": meta.get("par"), "modifie_le": meta.get("le"),
    }


async def _ecrire(cle, valeur):
    await Database.execute("DELETE FROM server_settings WHERE setting_key = %s", (cle,))
    await Database.execute("INSERT INTO server_settings (setting_key, setting_value) VALUES (%s, %s)", (cle, json.dumps(valeur)))


async def enregistrer(cle_module, est_actif, valeurs, auteur, salon_existe=None, role_existe=None) -> dict:
    """Valide tout le module puis l'écrit ; rien n'est écrit si un seul champ est faux."""
    module = PAR_CLE.get(cle_module)
    if module is None:
        raise ErreurReglage("Module inconnu.")
    if not isinstance(valeurs, dict):
        raise ErreurReglage("Valeurs invalides.")
    nouvelles = {}
    for c in module["champs"]:
        if c["cle"] not in valeurs:
            raise ErreurReglage(f"{c['libelle']} : valeur manquante.", c["cle"])
        nouvelles[c["chemin"]] = valider(c, valeurs[c["cle"]], salon_existe, role_existe)
    if module["peut_couper"]:
        if not isinstance(est_actif, bool):
            raise ErreurReglage("Actif : oui ou non attendu.")
        nouvelles[f"{module['section']}.ACTIF"] = est_actif
    for chemin, valeur in nouvelles.items():
        await _ecrire(PREFIXE + chemin, valeur)
    meta = {"par": str(auteur), "le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    await _ecrire(PREFIXE_META + cle_module, meta)
    await charger_surcharges()
    return module


async def reinitialiser(cle_module, auteur) -> dict:
    """Efface les réglages du panel pour ce module : les valeurs de config.json reprennent la main."""
    module = PAR_CLE.get(cle_module)
    if module is None:
        raise ErreurReglage("Module inconnu.")
    chemins = [c["chemin"] for c in module["champs"]] + ([f"{module['section']}.ACTIF"] if module["peut_couper"] else [])
    for chemin in chemins:
        await Database.execute("DELETE FROM server_settings WHERE setting_key = %s", (PREFIXE + chemin,))
    await _ecrire(PREFIXE_META + cle_module, {"par": str(auteur), "le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    await charger_surcharges()
    return module


def activite_discord():
    """(type disnake, texte) de l'activité du bot selon les réglages."""
    import disnake
    types = {"watching": disnake.ActivityType.watching, "playing": disnake.ActivityType.playing,
             "listening": disnake.ActivityType.listening, "competing": disnake.ActivityType.competing}
    return types.get(cfg("ACTIVITY_TYPE", "watching"), disnake.ActivityType.watching), str(cfg("ACTIVITY_NAME", "Surveille DayHosting"))


__all__ = ["MODULES", "PAR_CLE", "ErreurReglage", "charger_surcharges", "decrire", "enregistrer", "reinitialiser",
           "activite_discord"]
