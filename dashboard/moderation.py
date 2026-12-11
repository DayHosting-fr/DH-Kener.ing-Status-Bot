"""Modération depuis le panel : fiches, sanctions réelles sur Discord, casier, notes, signalements.

Chaque action passe par Discord d'abord ; le casier n'est écrit que si Discord a accepté.
Les erreurs remontent en ErreurMod(statut, message lisible) et la page les affiche telles quelles.
"""
import time
from datetime import datetime, timedelta, timezone

import disnake

from cogs.moderation import (PERMISSIONS_ACTION, SUPPORT, enregistrer_sanction, hierarchie_valide, parser_duree,
                             retirer_boutons_rapport, sanctions_predefinies)
from utils.config import cfg
from utils.database import Database
from utils.journal import journaliser


ACTIONS = ("avertir", "muet", "lever", "expulser", "bannir", "debannir")
TYPE_SANCTION = {"avertir": "AVERTIR", "muet": "MUET", "lever": "PARLER", "expulser": "EXPULSER", "bannir": "BANNIR", "debannir": "DEBANNIR"}
TITRES = {"AVERTIR": "Averti", "MUET": "Rendu muet", "PARLER": "Muet levé", "EXPULSER": "Expulsé", "BANNIR": "Banni",
          "DEBANNIR": "Débanni", "AUTO_WARN": "Averti par l'automod", "KICK": "Expulsé", "BAN": "Banni", "TIMEOUT": "Rendu muet"}
NON_ANNULABLES = ("PARLER", "DEBANNIR")
PERMISSION_LIBELLE = {"manage_messages": "gérer les messages", "moderate_members": "exclure temporairement des membres",
                      "kick_members": "expulser des membres", "ban_members": "bannir des membres"}


class ErreurMod(Exception):
    def __init__(self, statut: int, message: str):
        super().__init__(message)
        self.statut = statut
        self.message = message


# ---------------------------------------------------------------- outils

def iso(valeur):
    """Date Discord ou de la base (naïve = UTC) en ISO 8601 UTC."""
    if valeur in (None, ""):
        return None
    if isinstance(valeur, str):
        try:
            valeur = datetime.fromisoformat(valeur.replace("Z", "+00:00"))
        except ValueError:
            return None
    if valeur.tzinfo is None:
        valeur = valeur.replace(tzinfo=timezone.utc)
    return valeur.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def maintenant():
    return datetime.now(timezone.utc)


def guilde(bot):
    if bot is None or not bot.is_ready():
        raise ErreurMod(503, "Le bot est hors ligne : la modération depuis le panel est indisponible.")
    guild = bot.get_guild(int(cfg("GUILD_ID", 0) or 0))
    if guild is None:
        raise ErreurMod(503, "Le bot ne voit pas le serveur DayHosting.")
    return guild


def identifiant(valeur) -> int:
    try:
        nombre = int(str(valeur).strip())
    except (TypeError, ValueError):
        raise ErreurMod(400, "Identifiant Discord invalide.")
    if nombre <= 0:
        raise ErreurMod(400, "Identifiant Discord invalide.")
    return nombre


def moderateur(guild, user_id) -> disnake.Member:
    membre = guild.get_member(int(user_id))
    if membre is None:
        raise ErreurMod(403, "Tu n'es pas membre du serveur Discord : action impossible.")
    return membre


def nom(bot, guild, user_id) -> str:
    if user_id in (None, ""):
        return ""
    if bot is not None and getattr(bot, "user", None) and str(user_id) == str(bot.user.id):
        return "Automod"
    try:
        membre = guild.get_member(int(user_id)) if guild else None
    except (TypeError, ValueError):
        return str(user_id)
    if membre:
        return membre.display_name
    utilisateur = bot.get_user(int(user_id)) if bot else None
    if utilisateur is None and int(user_id) in _bans["ids"]:
        utilisateur = _bans["ids"][int(user_id)][1]
    return utilisateur.name if utilisateur else str(user_id)


def avatar(utilisateur):
    try:
        return utilisateur.display_avatar.url
    except AttributeError:
        return None


_bans = {"le": 0.0, "ids": {}}


async def bans(guild, frais=False) -> dict:
    """{id: raison} des bannis, gardé 60 s."""
    if frais or time.monotonic() - _bans["le"] > 60:
        ids = {}
        async for entree in guild.bans(limit=None):
            ids[entree.user.id] = (entree.reason, entree.user)
        _bans.update(le=time.monotonic(), ids=ids)
    return _bans["ids"]


def oublier_bans():
    _bans["le"] = 0.0


async def nb_signalements(guild) -> dict:
    lignes = await Database.fetch_all("SELECT membre_id FROM signalements WHERE guild_id = %s AND etat = 'ouvert'", (str(guild.id),))
    compte = {}
    for ligne in lignes:
        compte[str(ligne["membre_id"])] = compte.get(str(ligne["membre_id"]), 0) + 1
    return compte


def muet_jusqu_a(membre):
    fin = getattr(membre, "current_timeout", None)
    return iso(fin) if fin and fin > maintenant() else None


def court(utilisateur, present, banni, signalements):
    return {"id": str(utilisateur.id), "pseudo": utilisateur.name, "nom": getattr(utilisateur, "display_name", utilisateur.name),
            "avatar": avatar(utilisateur), "present": present, "muet_jusqu_a": muet_jusqu_a(utilisateur) if present else None,
            "banni": banni, "signalements": signalements.get(str(utilisateur.id), 0)}


# ---------------------------------------------------------------- lecture

async def chercher(bot, q: str) -> list:
    guild = guilde(bot)
    q = (q or "").strip()
    bannis = await bans(guild)
    signal = await nb_signalements(guild)
    resultats = []
    if q.isdigit():
        membre = guild.get_member(int(q))
        if membre:
            resultats.append(court(membre, True, False, signal))
        else:
            utilisateur = bannis.get(int(q), (None, None))[1]
            if utilisateur is None:
                try:
                    utilisateur = await bot.fetch_user(int(q))
                except (disnake.NotFound, disnake.HTTPException):
                    utilisateur = None
            if utilisateur:
                resultats.append(court(utilisateur, False, int(q) in bannis, signal))
        return resultats
    if q:
        texte = q.casefold()
        for membre in guild.members:
            if membre.bot:
                continue
            noms = (membre.name, membre.display_name, getattr(membre, "global_name", None) or "")
            if any(texte in n.casefold() for n in noms):
                resultats.append(court(membre, True, False, signal))
        for raison, utilisateur in bannis.values():
            if texte in utilisateur.name.casefold():
                resultats.append(court(utilisateur, False, True, signal))
        resultats.sort(key=lambda m: (not m["pseudo"].casefold().startswith(texte), m["pseudo"].casefold()))
        return resultats[:25]
    vus = set()
    for membre_id in signal:
        membre = guild.get_member(int(membre_id))
        if membre:
            resultats.append(court(membre, True, False, signal))
            vus.add(membre.id)
    for membre in guild.members:
        if membre.id not in vus and muet_jusqu_a(membre):
            resultats.append(court(membre, True, False, signal))
            vus.add(membre.id)
    recents = sorted((m for m in guild.members if not m.bot and m.id not in vus),
                     key=lambda m: m.joined_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    resultats.extend(court(m, True, False, signal) for m in recents)
    return resultats[:25]


def permission(mod, action) -> dict:
    besoin = PERMISSIONS_ACTION.get({"lever": "parler", "debannir": "bannir", "note": "avertir"}.get(action, action), "manage_messages")
    if not getattr(mod.guild_permissions, besoin, False):
        return {"ok": False, "raison": f"Il te faut la permission Discord « {PERMISSION_LIBELLE.get(besoin, besoin)} »."}
    return {"ok": True, "raison": ""}


def droits(guild, mod, cible_membre, banni) -> dict:
    """Ce que le modérateur peut faire sur la cible, avec la raison quand c'est non."""
    peut = {}
    hierarchie = (True, "")
    if cible_membre is not None:
        hierarchie = hierarchie_valide(mod, cible_membre, guild.me)
        if not hierarchie[0] and "bot" in hierarchie[1] and "rôle" in hierarchie[1]:
            hierarchie = (False, f"Le bot ne peut pas sanctionner {cible_membre.display_name} : son rôle est au-dessus de celui du bot.")
    for action in ACTIONS + ("note",):
        etat = permission(mod, action)
        if etat["ok"]:
            if action in ("avertir", "muet", "lever", "expulser") and cible_membre is None:
                etat = {"ok": False, "raison": "Ce membre n'est plus sur le serveur."}
            elif action == "lever" and not muet_jusqu_a(cible_membre):
                etat = {"ok": False, "raison": "Ce membre n'est pas muet."}
            elif action == "bannir" and banni:
                etat = {"ok": False, "raison": "Ce membre est déjà banni."}
            elif action == "debannir" and not banni:
                etat = {"ok": False, "raison": "Ce membre n'est pas banni."}
            elif action not in ("debannir", "note") and cible_membre is not None and not hierarchie[0]:
                etat = {"ok": False, "raison": hierarchie[1]}
        peut[action] = etat
    return peut


def signalement_json(bot, guild, ligne) -> dict:
    salon = guild.get_channel(int(ligne["salon_id"])) if str(ligne.get("salon_id") or "").isdigit() else None
    return {"id": ligne["id"], "membre_id": str(ligne["membre_id"]), "pseudo": nom(bot, guild, ligne["membre_id"]),
            "signale_par": nom(bot, guild, ligne["signale_par"]), "salon_id": str(ligne.get("salon_id") or ""),
            "salon_nom": salon.name if salon else "", "message_id": str(ligne.get("message_id") or ""),
            "contenu": ligne.get("contenu") or "", "lien": ligne.get("lien") or "", "motif": ligne.get("motif") or "",
            "cree_le": iso(ligne.get("cree_le")), "etat": ligne.get("etat") or "ouvert"}


def _duree_de(raison: str):
    if raison and "(durée : " in raison:
        return raison.rsplit("(durée : ", 1)[1].split(")", 1)[0]
    return None


def _annulation(bot, guild, texte: str) -> str:
    """« 123 : erreur de cible » devient « Annulée par Théo : erreur de cible »."""
    if " : " not in texte:
        return ""
    auteur, raison = texte.split(" : ", 1)
    return f"Annulée par {nom(bot, guild, auteur.strip())} : {raison}"


def _raison_propre(raison: str) -> str:
    texte = (raison or "").split("\nAnnulée par ", 1)[0]
    return texte.rsplit(" (durée : ", 1)[0] if "(durée : " in texte else texte


async def fiche(bot, user_id, session_user_id) -> dict:
    guild = guilde(bot)
    mod = moderateur(guild, session_user_id)
    cible_id = identifiant(user_id)
    membre = guild.get_member(cible_id)
    bannis = await bans(guild)
    utilisateur = membre or bannis.get(cible_id, (None, None))[1]
    if utilisateur is None:
        try:
            utilisateur = await bot.fetch_user(cible_id)
        except disnake.NotFound:
            raise ErreurMod(404, "Aucun compte Discord avec cet identifiant.")
        except disnake.HTTPException:
            raise ErreurMod(502, "Discord ne répond pas, réessaie dans un instant.")
    banni = cible_id in bannis
    sanctions = await Database.fetch_all("SELECT * FROM sanctions WHERE user_id = %s AND guild_id = %s ORDER BY timestamp DESC, id DESC",
                                         (str(cible_id), str(guild.id)))
    notes = await Database.fetch_all("SELECT * FROM staff_notes WHERE user_id = %s ORDER BY created_at DESC, id DESC", (str(cible_id),))
    signal = await Database.fetch_all("SELECT * FROM signalements WHERE membre_id = %s AND guild_id = %s ORDER BY cree_le DESC, id DESC",
                                      (str(cible_id), str(guild.id)))
    chronologie = []
    for s in sanctions:
        type_ = str(s["type"]).upper()
        texte = s.get("reason") or ""
        annulation = texte.split("\nAnnulée par ", 1)[1] if "\nAnnulée par " in texte else ""
        chronologie.append({
            "type": "automod" if type_ == "AUTO_WARN" else "sanction", "date": iso(s.get("timestamp")),
            "titre": TITRES.get(type_, type_.capitalize()) + (f" {_duree_de(texte)}" if _duree_de(texte) else ""),
            "texte": _raison_propre(texte), "auteur": nom(bot, guild, s.get("moderator_id")), "sanction_id": s["id"],
            "active": bool(s.get("active", 1)), "annulable": bool(s.get("active", 1)) and type_ not in NON_ANNULABLES,
            "annulation": _annulation(bot, guild, annulation),
        })
    for n in notes:
        chronologie.append({"type": "note", "date": iso(n.get("created_at")), "titre": "Note de l'équipe", "texte": n.get("note") or "",
                            "auteur": nom(bot, guild, n.get("author_id")), "note_id": n["id"], "sanction_id": None, "active": None, "annulable": False})
    for s in signal:
        chronologie.append({"type": "signalement", "date": iso(s.get("cree_le")),
                            "titre": "Signalé" + (" (classé)" if s.get("etat") == "classe" else ""),
                            "texte": (s.get("motif") + " : " if s.get("motif") else "") + (s.get("contenu") or ""),
                            "auteur": nom(bot, guild, s.get("signale_par")), "sanction_id": None, "active": None, "annulable": False})
    if membre is not None and membre.joined_at:
        chronologie.append({"type": "arrivee", "date": iso(membre.joined_at), "titre": "Arrivée sur le serveur", "texte": "",
                            "auteur": "", "sanction_id": None, "active": None, "annulable": False})
    chronologie.sort(key=lambda e: e["date"] or "", reverse=True)
    ban = None
    if banni:
        fin = await Database.fetch_one("SELECT expires_at FROM bans_temporaires WHERE guild_id = %s AND user_id = %s", (str(guild.id), str(cible_id)))
        ban = {"raison": bannis[cible_id][0] or "", "fin": iso(fin["expires_at"]) if fin else None}
    return {
        "id": str(cible_id), "pseudo": utilisateur.name, "nom": getattr(utilisateur, "display_name", utilisateur.name),
        "avatar": avatar(utilisateur), "present": membre is not None, "bot": bool(getattr(utilisateur, "bot", False)),
        "cree_le": iso(utilisateur.created_at), "arrive_le": iso(membre.joined_at) if membre else None,
        "roles": [{"id": str(r.id), "nom": r.name, "couleur": str(r.color) if r.color.value else "#99aab5"} for r in reversed(membre.roles[1:])] if membre else [],
        "muet_jusqu_a": muet_jusqu_a(membre) if membre else None, "ban": ban,
        "peut": droits(guild, mod, membre, banni), "chronologie": chronologie,
        "signalements": [signalement_json(bot, guild, s) for s in signal if s.get("etat") == "ouvert"],
    }


async def liste_muets(bot) -> list:
    guild = guilde(bot)
    sortie = []
    for membre in guild.members:
        fin = muet_jusqu_a(membre)
        if not fin:
            continue
        derniere = await Database.fetch_one("SELECT id, reason FROM sanctions WHERE user_id = %s AND guild_id = %s AND type IN ('MUET', 'TIMEOUT', 'AUTO_WARN') AND active = 1 ORDER BY timestamp DESC, id DESC",
                                            (str(membre.id), str(guild.id)))
        sortie.append({"id": str(membre.id), "pseudo": membre.name, "avatar": avatar(membre), "fin": fin,
                       "raison": _raison_propre(derniere["reason"]) if derniere else "", "sanction_id": derniere["id"] if derniere else None})
    return sorted(sortie, key=lambda m: m["fin"])


async def liste_bans(bot) -> list:
    guild = guilde(bot)
    temporaires = {str(l["user_id"]): l for l in await Database.fetch_all("SELECT * FROM bans_temporaires WHERE guild_id = %s", (str(guild.id),))}
    sortie = []
    for user_id, (raison, utilisateur) in (await bans(guild, frais=True)).items():
        derniere = await Database.fetch_one("SELECT id FROM sanctions WHERE user_id = %s AND guild_id = %s AND type IN ('BANNIR', 'BAN') AND active = 1 ORDER BY timestamp DESC, id DESC",
                                            (str(user_id), str(guild.id)))
        temp = temporaires.get(str(user_id))
        sortie.append({"id": str(user_id), "pseudo": utilisateur.name, "avatar": avatar(utilisateur), "raison": raison or "",
                       "fin": iso(temp["expires_at"]) if temp else None, "sanction_id": derniere["id"] if derniere else None})
    return sorted(sortie, key=lambda b: (b["fin"] is None, b["fin"] or "", b["pseudo"].casefold()))


async def journal(bot, limite=100) -> list:
    guild = guilde(bot)
    lignes = await Database.fetch_all("SELECT * FROM sanctions WHERE guild_id = %s ORDER BY timestamp DESC, id DESC LIMIT %s",
                                      (str(guild.id), max(1, min(int(limite), 500))))
    return [{"date": iso(l.get("timestamp")), "auteur": nom(bot, guild, l.get("moderator_id")), "action": TITRES.get(str(l["type"]).upper(), l["type"]),
             "membre_id": str(l["user_id"]), "pseudo": nom(bot, guild, l["user_id"]), "raison": _raison_propre(l.get("reason") or ""),
             "duree": _duree_de(l.get("reason") or ""), "sanction_id": l["id"], "active": bool(l.get("active", 1))} for l in lignes]


async def signalements_ouverts(bot) -> list:
    guild = guilde(bot)
    lignes = await Database.fetch_all("SELECT * FROM signalements WHERE guild_id = %s AND etat = 'ouvert' ORDER BY cree_le DESC, id DESC", (str(guild.id),))
    return [signalement_json(bot, guild, l) for l in lignes]


async def resume(bot) -> dict:
    guild = guilde(bot)
    ouverts = await Database.fetch_all("SELECT id FROM signalements WHERE guild_id = %s AND etat = 'ouvert'", (str(guild.id),))
    return {"a_traiter": len(ouverts), "muets": sum(1 for m in guild.members if muet_jusqu_a(m)),
            "bans": len(await bans(guild)), "journal": await journal(bot, 10)}


def motifs() -> list:
    return [{"libelle": m.get("libelle", ""), "type": m.get("type", "avertir"), "duree": m.get("duree")} for m in sanctions_predefinies()]


# ---------------------------------------------------------------- actions

async def prevenir(utilisateur, action, raison, duree=None):
    """MP au membre ; un MP fermé n'empêche pas la sanction."""
    texte = f"Vous avez reçu une sanction sur DayHosting : **{action}**.\nRaison : {raison}"
    if duree:
        texte += f"\nDurée : {duree}"
    texte += f"\nContester : {SUPPORT}"
    try:
        await utilisateur.send(texte)
        return True
    except (disnake.Forbidden, disnake.HTTPException, AttributeError):
        return False


def _erreur_discord(exc) -> ErreurMod:
    if isinstance(exc, disnake.Forbidden):
        return ErreurMod(403, "Discord refuse : le bot n'a pas la permission, ou son rôle est sous celui du membre.")
    return ErreurMod(502, f"Discord a refusé l'action : {getattr(exc, 'text', '') or getattr(exc, 'status', 'erreur inconnue')}.")


async def agir(bot, session_user_id, membre_id, action, raison, duree=None, jours_messages=0, mp=None, signalement_id=None) -> dict:
    guild = guilde(bot)
    mod = moderateur(guild, session_user_id)
    if action not in ACTIONS:
        raise ErreurMod(400, "Action inconnue.")
    raison = (raison or "").strip()
    if not raison:
        raise ErreurMod(400, "La raison est obligatoire.")
    if len(raison) > 500:
        raise ErreurMod(400, "La raison fait 500 caractères au maximum.")
    try:
        jours_messages = int(jours_messages or 0)
    except (TypeError, ValueError):
        raise ErreurMod(400, "Jours de messages à supprimer : nombre attendu.")
    if not 0 <= jours_messages <= 7:
        raise ErreurMod(400, "Jours de messages à supprimer : entre 0 et 7.")
    mp = cfg("MODERATION.MP", True) if mp is None else bool(mp)
    cible_id = identifiant(membre_id)
    membre = guild.get_member(cible_id)
    banni = cible_id in await bans(guild, frais=action in ("bannir", "debannir"))
    etat = droits(guild, mod, membre, banni)[action]
    if not etat["ok"]:
        conflit = any(mot in etat["raison"] for mot in ("déjà", "n'est pas", "n'est plus"))
        raise ErreurMod(409 if conflit else 403, etat["raison"])

    expire, fin_muet = None, None
    if duree:
        try:
            delai = parser_duree(str(duree), maximum_jours=28 if action == "muet" else 3650)
        except ValueError as exc:
            raise ErreurMod(400, str(exc))
    if action == "muet":
        if not duree:
            raise ErreurMod(400, "Indique une durée pour le muet, par exemple 10m, 1h ou 1j.")
        fin_muet = maintenant() + delai
    if action == "bannir" and duree:
        expire = maintenant() + delai
    if action not in ("muet", "bannir"):
        duree = None

    raison_discord = f"{raison} (par {mod} depuis le panel)"[:512]
    mp_envoye = False
    try:
        if action in ("expulser", "bannir") and mp and membre is not None:
            mp_envoye = await prevenir(membre, "expulsion" if action == "expulser" else "bannissement", raison, duree)
        if action == "muet":
            await membre.timeout(until=fin_muet, reason=raison_discord)
        elif action == "lever":
            await membre.timeout(until=None, reason=raison_discord)
        elif action == "expulser":
            await membre.kick(reason=raison_discord)
        elif action == "bannir":
            await guild.ban(membre or disnake.Object(id=cible_id), reason=raison_discord, delete_message_days=jours_messages)
        elif action == "debannir":
            await guild.unban(disnake.Object(id=cible_id), reason=raison_discord)
    except disnake.NotFound:
        oublier_bans()
        raise ErreurMod(409, "Ce membre n'est pas banni." if action == "debannir" else "Ce membre n'est plus sur le serveur.")
    except disnake.HTTPException as exc:
        raise _erreur_discord(exc)
    if action in ("bannir", "debannir"):
        oublier_bans()

    sanction_id = await enregistrer_sanction(guild.id, cible_id, mod.id, TYPE_SANCTION[action], raison, duree)
    if action == "bannir" and expire:
        await Database.execute("DELETE FROM bans_temporaires WHERE guild_id = %s AND user_id = %s", (str(guild.id), str(cible_id)))
        await Database.insert("INSERT INTO bans_temporaires (guild_id, user_id, sanction_id, expires_at) VALUES (%s, %s, %s, %s)",
                              (str(guild.id), str(cible_id), sanction_id, expire.replace(tzinfo=None)))
    if action == "debannir":
        await Database.execute("DELETE FROM bans_temporaires WHERE guild_id = %s AND user_id = %s", (str(guild.id), str(cible_id)))
        await Database.execute("UPDATE sanctions SET active = 0 WHERE user_id = %s AND guild_id = %s AND type IN ('BANNIR', 'BAN') AND active = 1",
                               (str(cible_id), str(guild.id)))
    if action == "lever":
        await Database.execute("UPDATE sanctions SET active = 0 WHERE user_id = %s AND guild_id = %s AND type IN ('MUET', 'TIMEOUT') AND active = 1",
                               (str(cible_id), str(guild.id)))
    if action in ("avertir", "muet") and mp:
        mp_envoye = await prevenir(membre, "avertissement" if action == "avertir" else "muet", raison, duree)
    if signalement_id:
        await classer(bot, session_user_id, signalement_id, f"{TITRES[TYPE_SANCTION[action]]} : {raison}", silencieux=True)
    pseudo = membre.display_name if membre else nom(bot, guild, cible_id)
    await journaliser(bot, "moderation", f"Sanction : {action} (panel)", f"Cible : {pseudo} (`{cible_id}`)\nRaison : {raison}",
                      champs=[("Durée", duree)] if duree else [], auteur=mod)
    phrases = {"avertir": f"{pseudo} est averti.", "muet": f"{pseudo} est muet pour {duree}.", "lever": f"{pseudo} peut de nouveau parler.",
               "expulser": f"{pseudo} est expulsé.", "bannir": f"{pseudo} est banni" + (f" pour {duree}." if duree else " définitivement."),
               "debannir": f"{pseudo} est débanni."}
    message = phrases[action]
    if mp and action in ("avertir", "muet", "expulser", "bannir") and not mp_envoye and membre is not None:
        message += " Le MP n'a pas pu être envoyé (messages privés fermés)."
    return {"ok": True, "message": message, "sanction_id": sanction_id}


async def annuler(bot, session_user_id, sanction_id, raison) -> dict:
    guild = guilde(bot)
    mod = moderateur(guild, session_user_id)
    raison = (raison or "").strip() or "Annulé depuis le panel"
    ligne = await Database.fetch_one("SELECT * FROM sanctions WHERE id = %s AND guild_id = %s", (int(sanction_id), str(guild.id)))
    if not ligne:
        raise ErreurMod(404, "Sanction introuvable.")
    if not ligne.get("active", 1):
        raise ErreurMod(409, "Cette sanction est déjà annulée.")
    type_ = str(ligne["type"]).upper()
    if type_ in NON_ANNULABLES:
        raise ErreurMod(409, "Cette ligne du casier ne peut pas être annulée.")
    cible_id = int(ligne["user_id"])
    # Annuler demande les mêmes droits que sanctionner : permission Discord du type, pas sur soi, pas au-dessus de soi.
    action = {"AVERTIR": "avertir", "AUTO_WARN": "avertir", "MUET": "muet", "TIMEOUT": "muet", "EXPULSER": "expulser", "KICK": "expulser",
              "BANNIR": "bannir", "BAN": "bannir"}.get(type_, "bannir")
    if not permission(mod, action)["ok"]:
        raise ErreurMod(403, permission(mod, action)["raison"])
    if cible_id == mod.id:
        raise ErreurMod(403, "Tu ne peux pas annuler une sanction qui te concerne.")
    cible = guild.get_member(cible_id)
    if cible is not None and mod.id != guild.owner_id and cible.top_role >= mod.top_role:
        raise ErreurMod(403, "Ton rôle doit être au-dessus de celui du membre pour annuler sa sanction.")
    effet = ""
    try:
        if type_ in ("BANNIR", "BAN"):
            if not permission(mod, "bannir")["ok"]:
                raise ErreurMod(403, permission(mod, "bannir")["raison"])
            if cible_id in await bans(guild, frais=True):
                await guild.unban(disnake.Object(id=cible_id), reason=f"Sanction #{sanction_id} annulée : {raison}"[:512])
                effet = " Le membre est débanni."
            await Database.execute("DELETE FROM bans_temporaires WHERE sanction_id = %s", (int(sanction_id),))
            oublier_bans()
        elif type_ in ("MUET", "TIMEOUT"):
            membre = guild.get_member(cible_id)
            if membre is not None and muet_jusqu_a(membre):
                if not permission(mod, "muet")["ok"]:
                    raise ErreurMod(403, permission(mod, "muet")["raison"])
                await membre.timeout(until=None, reason=f"Sanction #{sanction_id} annulée : {raison}"[:512])
                effet = " Le muet est levé."
    except disnake.HTTPException as exc:
        raise _erreur_discord(exc)
    texte = f"{ligne.get('reason') or ''}\nAnnulée par {mod.id} : {raison}"[:2000]
    await Database.execute("UPDATE sanctions SET active = 0, reason = %s WHERE id = %s", (texte, int(sanction_id)))
    await journaliser(bot, "moderation", "Sanction annulée (panel)", f"#{sanction_id} ({TITRES.get(type_, type_)})\nRaison : {raison}", auteur=mod)
    return {"ok": True, "message": f"Sanction annulée.{effet}"}


async def ajouter_note(bot, session_user_id, membre_id, texte) -> dict:
    guild = guilde(bot)
    mod = moderateur(guild, session_user_id)
    if not permission(mod, "note")["ok"]:
        raise ErreurMod(403, permission(mod, "note")["raison"])
    texte = (texte or "").strip()
    if not texte:
        raise ErreurMod(400, "La note est vide.")
    if len(texte) > 1000:
        raise ErreurMod(400, "La note fait 1000 caractères au maximum.")
    cible_id = identifiant(membre_id)
    note_id = await Database.insert("INSERT INTO staff_notes (user_id, author_id, note) VALUES (%s, %s, %s)", (str(cible_id), str(mod.id), texte))
    await journaliser(bot, "moderation", "Note staff ajoutée (panel)", f"Membre : <@{cible_id}>\nNote : {texte}", auteur=mod)
    return {"ok": True, "id": note_id}


async def supprimer_note(bot, session_user_id, note_id) -> dict:
    guild = guilde(bot)
    mod = moderateur(guild, session_user_id)
    ligne = await Database.fetch_one("SELECT * FROM staff_notes WHERE id = %s", (int(note_id),))
    if not ligne:
        raise ErreurMod(404, "Note introuvable.")
    if str(ligne["author_id"]) != str(mod.id) and not mod.guild_permissions.ban_members:
        raise ErreurMod(403, "Seul l'auteur de la note, ou un membre qui peut bannir, peut la supprimer.")
    await Database.execute("DELETE FROM staff_notes WHERE id = %s", (int(note_id),))
    return {"ok": True}


async def classer(bot, session_user_id, signalement_id, raison="", silencieux=False) -> dict:
    guild = guilde(bot)
    mod = moderateur(guild, session_user_id)
    ligne = await Database.fetch_one("SELECT * FROM signalements WHERE id = %s AND guild_id = %s", (int(signalement_id), str(guild.id)))
    if not ligne:
        raise ErreurMod(404, "Signalement introuvable.")
    if ligne.get("etat") != "ouvert":
        if silencieux:
            return {"ok": True}
        raise ErreurMod(409, "Ce signalement est déjà traité.")
    traitement = (raison or "").strip()[:500] or "Classé sans suite"
    await Database.execute("UPDATE signalements SET etat = 'classe', traite_par = %s, traitement = %s, traite_le = %s WHERE id = %s",
                           (str(mod.id), traitement, maintenant().replace(tzinfo=None), int(signalement_id)))
    await retirer_boutons_rapport(bot, ligne)
    if not silencieux:
        await journaliser(bot, "moderation", "Signalement classé (panel)", f"#{signalement_id} : {traitement}", auteur=mod)
    return {"ok": True}
