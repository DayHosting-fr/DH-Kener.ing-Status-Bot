"""Commandes de modération du serveur DayHosting."""

import logging
import re
from datetime import datetime, timedelta, timezone

import disnake
from disnake.ext import commands, tasks

from utils.config import cfg
from utils.database import Database
from utils.journal import journaliser


SUPPORT = "https://dayhosting.fr/portail/tickets"
PERMISSIONS_ACTION = {
    "avertir": "manage_messages",
    "muet": "moderate_members",
    "parler": "moderate_members",
    "expulser": "kick_members",
    "bannir": "ban_members",
}
SANCTIONS_TEMPORAIRES = """CREATE TABLE IF NOT EXISTS bans_temporaires (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id VARCHAR(64) NOT NULL,
    user_id VARCHAR(64) NOT NULL,
    sanction_id INT NOT NULL,
    expires_at DATETIME NOT NULL
)"""
Database.register_tables(SANCTIONS_TEMPORAIRES)
SIGNALEMENTS = """CREATE TABLE IF NOT EXISTS signalements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guild_id VARCHAR(64) NOT NULL,
    membre_id VARCHAR(64) NOT NULL,
    signale_par VARCHAR(64) NOT NULL,
    salon_id VARCHAR(64),
    message_id VARCHAR(64),
    contenu TEXT,
    lien VARCHAR(255),
    motif VARCHAR(255),
    rapport_salon_id VARCHAR(64),
    rapport_message_id VARCHAR(64),
    etat VARCHAR(16) DEFAULT 'ouvert',
    traite_par VARCHAR(64),
    traitement TEXT,
    cree_le DATETIME DEFAULT CURRENT_TIMESTAMP,
    traite_le DATETIME
)"""
Database.register_tables(SIGNALEMENTS)


def sanctions_predefinies():
    return cfg("MODERATION.PREDEFINIES", [
        {"libelle": "Insultes", "type": "avertir", "duree": None},
        {"libelle": "Spam", "type": "muet", "duree": "1h"},
        {"libelle": "Publicité", "type": "muet", "duree": "1j"},
        {"libelle": "Contenu choquant", "type": "bannir", "duree": None},
    ])


async def autocomplete_predefinies(inter, saisie):
    debut = (saisie or "").casefold()
    return [
        disnake.OptionChoice(name=entree["libelle"], value=entree["libelle"])
        for entree in sanctions_predefinies()
        if debut in entree["libelle"].casefold()
    ][:25]


def predefinie(libelle):
    return next((entree for entree in sanctions_predefinies() if entree["libelle"].casefold() == (libelle or "").casefold()), None)


def autorise_action(permissions, action):
    return a_permission(permissions, PERMISSIONS_ACTION.get(action, "manage_messages"))


def a_permission(permissions, permission):
    return bool(getattr(permissions, permission, False))


def parser_duree(valeur: str, maximum_jours: int = 28) -> timedelta:
    """Accepte une durée compacte, par exemple 10m, 2h ou 3j."""
    correspondance = re.fullmatch(r"\s*(\d+)\s*([smhj])\s*", valeur.lower())
    if not correspondance:
        raise ValueError("Durée invalide. Formats acceptés : 10m, 2h, 3j.")
    nombre = int(correspondance.group(1))
    unite = correspondance.group(2)
    secondes = nombre * {"s": 1, "m": 60, "h": 3600, "j": 86400}[unite]
    if nombre < 1 or secondes > maximum_jours * 86400:
        raise ValueError(f"La durée doit être comprise entre 1 seconde et {maximum_jours} jours.")
    return timedelta(seconds=secondes)


def hierarchie_valide(moderateur, cible, bot_membre=None) -> tuple[bool, str]:
    """Applique les exclusions Discord et la hiérarchie des rôles."""
    if cible.id == moderateur.id:
        return False, "Vous ne pouvez pas agir sur vous-même."
    if getattr(cible, "bot", False):
        return False, "Vous ne pouvez pas agir sur un bot."
    if cible.id == getattr(cible.guild, "owner_id", None):
        return False, "Vous ne pouvez pas agir sur le propriétaire du serveur."
    if cible.top_role >= moderateur.top_role:
        return False, "Votre rôle doit être au-dessus de celui de la cible."
    if bot_membre and cible.top_role >= bot_membre.top_role:
        return False, "Le rôle du bot doit être au-dessus de celui de la cible."
    return True, ""


def _valeur_ligne(row, nom, index=0, defaut=None):
    if row is None:
        return defaut
    return row.get(nom, defaut) if isinstance(row, dict) else (row[index] if len(row) > index else defaut)


async def enregistrer_sanction(guild_id, membre_id, moderateur_id, type_sanction, raison, duree=None):
    raison_complete = f"{raison} (durée : {duree})" if duree else raison
    return await Database.insert(
        "INSERT INTO sanctions (user_id, guild_id, moderator_id, type, reason) VALUES (%s, %s, %s, %s, %s)",
        (str(membre_id), str(guild_id), str(moderateur_id), type_sanction, raison_complete),
    )


async def enregistrer_signalement(guild_id, message, signale_par, rapport=None, motif="") -> int:
    """Appelé par le clic droit « Signaler » sur Discord."""
    return await Database.insert(
        "INSERT INTO signalements (guild_id, membre_id, signale_par, salon_id, message_id, contenu, lien, motif, rapport_salon_id, rapport_message_id) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (str(guild_id), str(message.author.id), str(signale_par), str(message.channel.id), str(message.id), (message.content or "")[:4000],
         message.jump_url, motif[:255], str(rapport.channel.id) if rapport else None, str(rapport.id) if rapport else None),
    )


async def classer_par_rapport(rapport_message_id, traite_par, traitement):
    """Un signalement traité depuis les boutons Discord est aussi classé dans le panel."""
    await Database.execute("UPDATE signalements SET etat = 'classe', traite_par = %s, traitement = %s, traite_le = %s WHERE rapport_message_id = %s AND etat = 'ouvert'",
                           (str(traite_par), traitement[:500], datetime.now(timezone.utc).replace(tzinfo=None), str(rapport_message_id)))


async def retirer_boutons_rapport(bot, ligne):
    """Le message du salon des signalements perd ses boutons : le signalement est traité ailleurs."""
    try:
        salon = bot.get_channel(int(ligne.get("rapport_salon_id") or 0))
        if salon:
            message = await salon.fetch_message(int(ligne.get("rapport_message_id") or 0))
            await message.edit(view=None)
    except (disnake.HTTPException, TypeError, ValueError):
        pass


class MotifModal(disnake.ui.Modal):
    def __init__(self, cog, action, cible, demande_duree=False):
        self.cog, self.action, self.cible = cog, action, cible
        composants = [disnake.ui.TextInput(label="Raison", custom_id="raison", max_length=500)]
        if demande_duree:
            composants.append(disnake.ui.TextInput(
                label="Durée (ex. 10m, 2h, 3j)", custom_id="duree", max_length=8, required=action != "bannir"
            ))
        super().__init__(title="Motif de la sanction", custom_id=f"moderation:{action}:{cible.id}", components=composants)

    async def callback(self, inter):
        raison = inter.text_values["raison"].strip()
        duree = inter.text_values.get("duree")
        if not raison:
            return await inter.response.send_message("La raison est obligatoire.", ephemeral=True)
        resultat = await self.cog.appliquer_action(inter, self.cible, self.action, raison, duree)
        if not inter.response.is_done():
            await inter.response.send_message(resultat, ephemeral=True)


class InfoView(disnake.ui.View):
    def __init__(self, cog, membre):
        super().__init__(timeout=300)
        self.cog, self.membre = cog, membre

    @disnake.ui.button(label="Avertir", style=disnake.ButtonStyle.secondary)
    async def avertir(self, button, inter):
        await inter.response.send_modal(MotifModal(self.cog, "avertir", self.membre))

    @disnake.ui.button(label="Exclure temporairement", style=disnake.ButtonStyle.danger)
    async def timeout(self, button, inter):
        await inter.response.send_modal(MotifModal(self.cog, "muet", self.membre, True))

    @disnake.ui.button(label="Expulser", style=disnake.ButtonStyle.danger)
    async def kick(self, button, inter):
        await inter.response.send_modal(MotifModal(self.cog, "expulser", self.membre))

    @disnake.ui.button(label="Bannir", style=disnake.ButtonStyle.danger)
    async def ban(self, button, inter):
        await inter.response.send_modal(MotifModal(self.cog, "bannir", self.membre, True))

    @disnake.ui.button(label="Casier", style=disnake.ButtonStyle.primary)
    async def casier(self, button, inter):
        await self.cog.afficher_casier(inter, self.membre.id, ephemeral=True)

    @disnake.ui.button(label="Ajouter une note", style=disnake.ButtonStyle.secondary)
    async def note(self, button, inter):
        await inter.response.send_modal(NoteModal(self.cog, self.membre.id))


class NoteModal(disnake.ui.Modal):
    def __init__(self, cog, membre_id):
        self.cog, self.membre_id = cog, membre_id
        super().__init__(title="Note staff", custom_id=f"note:{membre_id}", components=[
            disnake.ui.TextInput(label="Note", custom_id="note", style=disnake.TextInputStyle.paragraph, max_length=1000)
        ])

    async def callback(self, inter):
        await self.cog.ajouter_note(inter, self.membre_id, inter.text_values["note"].strip())


class PagesCasier(disnake.ui.View):
    def __init__(self, lignes, membre_id):
        super().__init__(timeout=300)
        self.lignes, self.membre_id, self.page = lignes, membre_id, 0

    def embed(self):
        debut = self.page * 5
        selection = self.lignes[debut:debut + 5]
        embed = disnake.Embed(title=f"Casier de {self.membre_id}", color=0xC6460F)
        embed.description = "\n\n".join(
            f"**#{r['id']} · {r['type']} · {r.get('timestamp', 'date inconnue')}**\n{r.get('reason') or 'Aucune raison'} · {'active' if r.get('active', 1) else 'inactive'}"
            for r in selection
        ) or "Aucune sanction."
        embed.set_footer(text=f"Page {self.page + 1}/{max(1, (len(self.lignes) + 4) // 5)} · {len(self.lignes)} sanction(s)")
        return embed

    @disnake.ui.button(label="Précédent", style=disnake.ButtonStyle.secondary)
    async def precedent(self, button, inter):
        self.page = max(0, self.page - 1)
        await inter.response.edit_message(embed=self.embed(), view=self)

    @disnake.ui.button(label="Suivant", style=disnake.ButtonStyle.secondary)
    async def suivant(self, button, inter):
        self.page = min(max(0, (len(self.lignes) - 1) // 5), self.page + 1)
        await inter.response.edit_message(embed=self.embed(), view=self)


class SignalementView(disnake.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog

    async def source(self, inter):
        champs = {champ.name: champ.value for champ in inter.message.embeds[0].fields}
        channel_id = int(champs["Salon"].strip("<#>"))
        message_id = int(champs["Message"].strip("`"))
        salon = inter.guild.get_channel(channel_id)
        return await salon.fetch_message(message_id) if salon else None

    @disnake.ui.button(label="Supprimer le message", style=disnake.ButtonStyle.danger, custom_id="signalement:supprimer")
    async def supprimer(self, button, inter):
        if not inter.permissions.manage_messages:
            return await inter.response.send_message("Permission manage_messages requise.", ephemeral=True)
        message = await self.source(inter)
        if message:
            await message.delete(reason=f"Signalement traité par {inter.author}")
        await inter.response.send_message("Message supprimé et signalement classé.", ephemeral=True)
        await inter.message.edit(view=None)
        await classer_par_rapport(inter.message.id, inter.author.id, "Message supprimé")
        await journaliser(self.cog.bot, "moderation", "Signalement traité", f"Message supprimé par {inter.author}.", auteur=inter.author)

    @disnake.ui.button(label="Avertir l'auteur", style=disnake.ButtonStyle.primary, custom_id="signalement:avertir")
    async def avertir(self, button, inter):
        if not inter.permissions.manage_messages:
            return await inter.response.send_message("Permission manage_messages requise.", ephemeral=True)
        message = await self.source(inter)
        membre = inter.guild.get_member(message.author.id) if message else None
        if not membre:
            return await inter.response.send_message("L'auteur n'est plus membre du serveur.", ephemeral=True)
        ok, erreur = hierarchie_valide(inter.author, membre, inter.guild.me)
        if not ok:
            return await inter.response.send_message(erreur, ephemeral=True)
        await inter.response.send_modal(MotifModal(self.cog, "avertir", membre))

    @disnake.ui.button(label="Classer", style=disnake.ButtonStyle.secondary, custom_id="signalement:classer")
    async def classer(self, button, inter):
        if not inter.permissions.manage_messages:
            return await inter.response.send_message("Permission manage_messages requise.", ephemeral=True)
        await inter.response.send_message("Signalement classé.", ephemeral=True)
        await inter.message.edit(view=None)
        await classer_par_rapport(inter.message.id, inter.author.id, "Classé sans suite")
        await journaliser(self.cog.bot, "moderation", "Signalement classé", f"Classé par {inter.author}.", auteur=inter.author)


async def expirer_tempbans(bot):
    maintenant = datetime.now(timezone.utc).replace(tzinfo=None)
    lignes = await Database.fetch_all("SELECT * FROM bans_temporaires WHERE expires_at <= %s", (maintenant,))
    for ligne in lignes:
        guild = bot.get_guild(int(ligne["guild_id"]))
        if guild is None:
            continue
        try:
            await guild.unban(disnake.Object(id=int(ligne["user_id"])), reason="Fin du bannissement temporaire")
        except disnake.NotFound:
            pass
        except disnake.HTTPException:
            continue
        await Database.execute("DELETE FROM bans_temporaires WHERE id = %s", (ligne["id"],))
        await Database.execute("UPDATE sanctions SET active = 0 WHERE id = %s", (ligne["sanction_id"],))


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        await Database.ensure_tables(SANCTIONS_TEMPORAIRES, SIGNALEMENTS)
        self.verifier_tempbans.start()
        self.bot.add_view(SignalementView(self))

    def cog_unload(self):
        self.verifier_tempbans.cancel()

    @tasks.loop(minutes=1)
    async def verifier_tempbans(self):
        try:
            await expirer_tempbans(self.bot)
        except Exception:
            logging.exception("[Moderation] fin des bannissements temporaires en échec")

    @verifier_tempbans.before_loop
    async def attendre_bot(self):
        await self.bot.wait_until_ready()

    async def verifier_staff(self, inter, permission="manage_messages"):
        if not inter.guild or not a_permission(inter.permissions, permission):
            await inter.response.send_message(f"Permission {permission} requise sur un serveur.", ephemeral=True)
            return False
        return True

    async def verifier_cible(self, inter, cible):
        ok, raison = hierarchie_valide(inter.author, cible, inter.guild.me)
        if not ok:
            await inter.response.send_message(raison, ephemeral=True)
        return ok

    async def notifier_membre(self, membre, action, raison, duree=None):
        if not cfg("MODERATION.MP", True):
            return
        texte = f"Vous avez reçu une sanction sur DayHosting : **{action}**.\nRaison : {raison}"
        if duree:
            texte += f"\nDurée : {duree}"
        texte += f"\nContester : {SUPPORT}"
        try:
            await membre.send(texte)
        except (disnake.Forbidden, disnake.HTTPException):
            pass

    async def appliquer_action(self, inter, membre, action, raison, duree=None, jours_suppression=0):
        if not await self.verifier_staff(inter, PERMISSIONS_ACTION.get(action, "manage_messages")) or not await self.verifier_cible(inter, membre):
            return "Action refusée."
        preset = predefinie(raison)
        if preset and preset["type"] != action:
            return f"Cette raison prédéfinie correspond à /sanction {preset['type']}."
        if preset and not duree:
            duree = preset.get("duree")
        if not raison.strip():
            return "La raison est obligatoire."
        # Le MP part avant une expulsion ou un bannissement : après, le membre n'est plus joignable.
        if action in ("expulser", "bannir"):
            await self.notifier_membre(membre, action, raison, duree)
        try:
            expire = await self._executer(inter, membre, action, raison, duree, jours_suppression)
        except ValueError as exc:
            return str(exc)
        except disnake.Forbidden:
            return "Le bot n'a pas la permission Discord pour cette action."
        except disnake.HTTPException as exc:
            return f"Discord a refusé l'action : {exc.text or exc.status}."

        sanction_id = await enregistrer_sanction(inter.guild.id, membre.id, inter.author.id, action.upper(), raison, duree)
        if action == "bannir" and expire:
            await Database.insert(
                "INSERT INTO bans_temporaires (guild_id, user_id, sanction_id, expires_at) VALUES (%s, %s, %s, %s)",
                (str(inter.guild.id), str(membre.id), sanction_id, expire.replace(tzinfo=None)),
            )
        if action not in ("expulser", "bannir"):
            await self.notifier_membre(membre, action, raison, duree)
        await journaliser(self.bot, "moderation", f"Sanction : {action}", f"Cible : {membre} (`{membre.id}`)\nRaison : {raison}", champs=[("Durée", duree)] if duree else [], auteur=inter.author)
        return f"Action enregistrée : {action} pour {membre.mention}. Référence #{sanction_id}."

    async def _executer(self, inter, membre, action, raison, duree, jours_suppression):
        """Fait l'action sur Discord ; rend la date de fin pour une exclusion ou un bannissement temporaire."""
        expire = None
        if action == "muet":
            if not duree:
                raise ValueError("Indiquez une durée, par exemple 10m, 2h ou 3j.")
            expire = datetime.now(timezone.utc) + parser_duree(duree)
            await membre.timeout(until=expire, reason=raison)
        elif action == "parler":
            await membre.timeout(until=None, reason=raison)
        elif action == "expulser":
            await membre.kick(reason=raison)
        elif action == "bannir":
            if duree:
                expire = datetime.now(timezone.utc) + parser_duree(duree, maximum_jours=3650)
            await inter.guild.ban(membre, reason=raison, delete_message_days=jours_suppression)
        elif action != "avertir":
            raise ValueError("Action inconnue.")
        return expire

    async def afficher_casier(self, inter, membre_id, ephemeral=True):
        if not await self.verifier_staff(inter):
            return
        lignes = await Database.fetch_all("SELECT * FROM sanctions WHERE user_id = %s AND guild_id = %s ORDER BY timestamp DESC, id DESC", (str(membre_id), str(inter.guild.id)))
        view = PagesCasier(lignes, membre_id)
        await inter.response.send_message(embed=view.embed(), view=view, ephemeral=ephemeral)

    async def ajouter_note(self, inter, membre_id, texte):
        if not await self.verifier_staff(inter):
            return
        cible = inter.guild.get_member(int(membre_id))
        if not cible:
            return await inter.response.send_message("Membre introuvable sur ce serveur.", ephemeral=True)
        if not await self.verifier_cible(inter, cible):
            return
        if not texte:
            return await inter.response.send_message("La note est vide.", ephemeral=True)
        await Database.insert("INSERT INTO staff_notes (user_id, author_id, note) VALUES (%s, %s, %s)", (str(membre_id), str(inter.author.id), texte))
        await inter.response.send_message("Note ajoutée.", ephemeral=True)
        await journaliser(self.bot, "moderation", "Note staff ajoutée", f"Membre : <@{membre_id}>\nNote : {texte}", auteur=inter.author)

    async def fiche_membre(self, inter, membre):
        sanctions = await Database.fetch_all("SELECT * FROM sanctions WHERE user_id = %s AND guild_id = %s ORDER BY timestamp DESC, id DESC", (str(membre.id), str(inter.guild.id)))
        notes = await Database.fetch_all("SELECT * FROM staff_notes WHERE user_id = %s ORDER BY created_at DESC", (str(membre.id),))
        alts = await Database.fetch_all("SELECT * FROM alt_accounts WHERE primary_user_id = %s OR alt_user_id = %s", (str(membre.id), str(membre.id)))
        embed = disnake.Embed(title=f"Informations de {membre}", color=0xC6460F)
        embed.add_field(name="Pseudo", value=membre.mention, inline=True)
        embed.add_field(name="ID", value=str(membre.id), inline=True)
        embed.add_field(name="Compte créé", value=f"<t:{int(membre.created_at.timestamp())}:F>", inline=True)
        embed.add_field(name="Arrivée", value=f"<t:{int(membre.joined_at.timestamp())}:F>" if membre.joined_at else "Inconnue", inline=True)
        embed.add_field(name="Rôles", value=" ".join(role.mention for role in membre.roles[1:])[:1024] or "Aucun", inline=False)
        embed.add_field(name="Exclusion temporaire", value=f"Jusqu'au <t:{int(membre.current_timeout.timestamp())}:F>" if membre.current_timeout else "Non", inline=True)
        comptes = {}
        for sanction in sanctions:
            comptes[sanction["type"]] = comptes.get(sanction["type"], 0) + 1
        embed.add_field(name="Sanctions par type", value=" · ".join(f"{cle} : {valeur}" for cle, valeur in comptes.items()) or "Aucune", inline=False)
        embed.add_field(name="5 dernières sanctions", value="\n".join(f"#{s['id']} {s['type']} : {(s.get('reason') or '')[:120]}" for s in sanctions[:5]) or "Aucune", inline=False)
        embed.add_field(name="Notes staff", value="\n".join(f"• {(n['note'] or '')[:180]}" for n in notes[:5]) or "Aucune", inline=False)
        embed.add_field(name="Doubles comptes connus", value="\n".join(f"<@{r['primary_user_id']}> ↔ <@{r['alt_user_id']}> ({r['type']})" for r in alts[:10]) or "Aucun", inline=False)
        embed.set_thumbnail(url=membre.display_avatar.url)
        await inter.response.send_message(embed=embed, view=InfoView(self, membre), ephemeral=True)

    @commands.slash_command(name="info", description="Afficher la fiche de modération d'un membre", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def info(self, inter, membre: disnake.Member):
        # Lire une fiche ne demande pas d'être au-dessus du membre ; agir, si.
        if not await self.verifier_staff(inter):
            return
        await self.fiche_membre(inter, membre)

    @commands.slash_command(name="sanction", description="Gérer les sanctions", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def sanction(self, inter):
        pass

    @sanction.sub_command(name="avertir", description="Avertir un membre")
    async def sanction_avertir(self, inter, membre: disnake.Member, raison: str = commands.Param(description="Raison obligatoire", min_length=1, max_length=500, autocomplete=autocomplete_predefinies)):
        await self._commande_sanction(inter, membre, "avertir", raison)

    @sanction.sub_command(name="muet", description="Exclure temporairement un membre")
    async def sanction_muet(self, inter, membre: disnake.Member, raison: str = commands.Param(description="Raison obligatoire", min_length=1, max_length=500, autocomplete=autocomplete_predefinies), duree: str = None):
        await self._commande_sanction(inter, membre, "muet", raison, duree)

    @sanction.sub_command(name="parler", description="Retirer l'exclusion temporaire")
    async def sanction_parler(self, inter, membre: disnake.Member, raison: str = commands.Param(description="Raison obligatoire", min_length=1, max_length=500, autocomplete=autocomplete_predefinies)):
        await self._commande_sanction(inter, membre, "parler", raison)

    @sanction.sub_command(name="expulser", description="Expulser un membre")
    async def sanction_expulser(self, inter, membre: disnake.Member, raison: str = commands.Param(description="Raison obligatoire", min_length=1, max_length=500, autocomplete=autocomplete_predefinies)):
        await self._commande_sanction(inter, membre, "expulser", raison)

    @sanction.sub_command(name="bannir", description="Bannir un membre, éventuellement temporairement")
    async def sanction_bannir(self, inter, membre: disnake.Member, raison: str = commands.Param(description="Raison obligatoire", min_length=1, max_length=500, autocomplete=autocomplete_predefinies), duree: str = None, jours_suppression: int = commands.Param(default=0, ge=0, le=7)):
        await self._commande_sanction(inter, membre, "bannir", raison, duree, jours_suppression)

    @sanction.sub_command(name="debannir", description="Débannir un identifiant")
    async def sanction_debannir(self, inter, identifiant: str, raison: str = commands.Param(description="Raison obligatoire", min_length=1, max_length=500)):
        if not await self.verifier_staff(inter, "ban_members"):
            return
        try:
            user_id = int(identifiant)
            await inter.guild.unban(disnake.Object(id=user_id), reason=raison)
        except (ValueError, disnake.NotFound):
            return await inter.response.send_message("Identifiant invalide ou utilisateur non banni.", ephemeral=True)
        await Database.execute("DELETE FROM bans_temporaires WHERE guild_id = %s AND user_id = %s", (str(inter.guild.id), str(user_id)))
        await enregistrer_sanction(inter.guild.id, user_id, inter.author.id, "DEBANNIR", raison)
        await inter.response.send_message(f"Utilisateur `{user_id}` débanni.", ephemeral=True)
        await journaliser(self.bot, "moderation", "Débannissement", f"ID : {user_id}\nRaison : {raison}", auteur=inter.author)

    async def _commande_sanction(self, inter, membre, action, raison, duree=None, jours_suppression=0):
        resultat = await self.appliquer_action(inter, membre, action, raison, duree, jours_suppression)
        if not inter.response.is_done():
            await inter.response.send_message(resultat, ephemeral=True)

    @commands.slash_command(name="casier", description="Consulter ou modifier le casier staff", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def casier(self, inter):
        pass

    @casier.sub_command(name="membre", description="Consulter les sanctions d'un membre")
    async def casier_membre(self, inter, membre: disnake.Member):
        if not await self.verifier_staff(inter):
            return
        await self.afficher_casier(inter, membre.id)

    @casier.sub_command(name="retirer", description="Annuler une sanction par son identifiant")
    async def casier_retirer(self, inter, identifiant: int, raison: str = commands.Param(description="Raison de l'annulation", min_length=1, max_length=500)):
        if not await self.verifier_staff(inter):
            return
        sanction = await Database.fetch_one("SELECT * FROM sanctions WHERE id = %s AND guild_id = %s", (identifiant, str(inter.guild.id)))
        if not sanction:
            return await inter.response.send_message("Sanction introuvable.", ephemeral=True)
        raison_complete = f"{sanction.get('reason') or ''}\nAnnulée par {inter.author.id} : {raison}"[:2000]
        await Database.execute("UPDATE sanctions SET active = 0, reason = %s WHERE id = %s AND guild_id = %s", (raison_complete, identifiant, str(inter.guild.id)))
        await inter.response.send_message(f"Sanction #{identifiant} annulée : {raison}", ephemeral=True)
        await journaliser(self.bot, "moderation", "Sanction annulée", f"#{identifiant}\nRaison : {raison}", auteur=inter.author)

    @commands.slash_command(name="note", description="Ajouter une note staff à un membre", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def note(self, inter, membre: disnake.Member, texte: str = commands.Param(description="Note staff", min_length=1, max_length=1000)):
        if not await self.verifier_staff(inter) or not await self.verifier_cible(inter, membre):
            return
        await self.ajouter_note(inter, membre.id, texte)

    @commands.slash_command(name="purge", description="Supprimer jusqu'à 100 messages récents", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def purge(self, inter, nombre: int = commands.Param(ge=1, le=100), membre: disnake.Member = None):
        if not await self.verifier_staff(inter):
            return
        if membre and not await self.verifier_cible(inter, membre):
            return
        await inter.response.defer(ephemeral=True)
        def admissible(message):
            return message.created_at >= datetime.now(timezone.utc) - timedelta(days=14) and (membre is None or message.author.id == membre.id)
        supprimes = await inter.channel.purge(limit=nombre, check=admissible, bulk=True, reason=f"Purge par {inter.author}")
        await inter.followup.send(f"{len(supprimes)} message(s) supprimé(s).", ephemeral=True)
        await journaliser(self.bot, "moderation", "Purge", f"{len(supprimes)} message(s) dans {inter.channel.mention}.", auteur=inter.author)

    async def regler_salon(self, inter, verrouille, salon=None):
        if not await self.verifier_staff(inter, "manage_channels"):
            return
        salon = salon or inter.channel
        overwrite = salon.overwrites_for(inter.guild.default_role)
        overwrite.send_messages = False if verrouille else None
        await salon.set_permissions(inter.guild.default_role, overwrite=overwrite, reason=f"Réglage par {inter.author}")
        await inter.response.send_message(f"Salon {'verrouillé' if verrouille else 'déverrouillé'}.", ephemeral=True)
        await journaliser(self.bot, "moderation", "Salon verrouillé" if verrouille else "Salon déverrouillé", salon.mention, auteur=inter.author)

    @commands.slash_command(name="verrou", description="Verrouiller un salon", default_member_permissions=disnake.Permissions(manage_channels=True))
    async def verrou(self, inter, salon: disnake.TextChannel = None):
        await self.regler_salon(inter, True, salon)

    @commands.slash_command(name="deverrou", description="Déverrouiller un salon", default_member_permissions=disnake.Permissions(manage_channels=True))
    async def deverrou(self, inter, salon: disnake.TextChannel = None):
        await self.regler_salon(inter, False, salon)

    @commands.slash_command(name="lent", description="Régler le mode lent", default_member_permissions=disnake.Permissions(manage_channels=True))
    async def lent(self, inter, secondes: int = commands.Param(ge=0, le=21600)):
        if not await self.verifier_staff(inter, "manage_channels"):
            return
        await inter.channel.edit(slowmode_delay=secondes, reason=f"Réglage par {inter.author}")
        await inter.response.send_message(f"Mode lent réglé à {secondes} seconde(s).", ephemeral=True)
        await journaliser(self.bot, "moderation", "Mode lent modifié", f"{inter.channel.mention} : {secondes}s", auteur=inter.author)

    @commands.user_command(name="Infos", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def contexte_infos(self, inter, membre):
        if not await self.verifier_staff(inter):
            return
        cible = inter.guild.get_member(membre.id)
        if not cible:
            return await inter.response.send_message("Membre introuvable sur ce serveur.", ephemeral=True)
        await self.fiche_membre(inter, cible)

    @commands.user_command(name="Sanctionner", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def contexte_sanctionner(self, inter, membre):
        if not await self.verifier_staff(inter):
            return
        cible = inter.guild.get_member(membre.id)
        if not cible or not await self.verifier_cible(inter, cible):
            return
        await inter.response.send_message("Choisissez une action :", view=InfoView(self, cible), ephemeral=True)

    @commands.message_command(name="Signaler")
    async def contexte_signaler(self, inter, message):
        if not inter.guild:
            return await inter.response.send_message("Le signalement se fait depuis le serveur.", ephemeral=True)
        salon_id = int(cfg("MODERATION.SALON_SIGNALEMENTS", 0) or 0)
        salon = self.bot.get_channel(salon_id) if salon_id else None
        embed = disnake.Embed(title="Message signalé", description=(message.content or "[sans texte]")[:4000], color=0xC6460F)
        embed.add_field(name="Auteur", value=f"{message.author.mention} (`{message.author.id}`)")
        embed.add_field(name="Salon", value=message.channel.mention)
        embed.add_field(name="Message", value=f"`{message.id}`")
        embed.add_field(name="Lien", value=message.jump_url, inline=False)
        # Le signalement va dans la file « À traiter » du panel, et dans le salon de l'équipe s'il est réglé.
        rapport = await salon.send(embed=embed, view=SignalementView(self)) if salon else None
        await enregistrer_signalement(inter.guild.id, message, inter.author.id, rapport)
        await inter.response.send_message("Message transmis au staff.", ephemeral=True)
        await journaliser(self.bot, "moderation", "Message signalé", f"Auteur : {message.author} · Salon : {message.channel.mention}", auteur=inter.author)

    @commands.message_command(name="Sanctionner l'auteur", default_member_permissions=disnake.Permissions(manage_messages=True))
    async def contexte_sanctionner_auteur(self, inter, message):
        if not await self.verifier_staff(inter):
            return
        membre = inter.guild.get_member(message.author.id)
        if not membre or not await self.verifier_cible(inter, membre):
            return
        await inter.response.send_message("Choisissez une action :", view=InfoView(self, membre), ephemeral=True)


def setup(bot):
    bot.add_cog(Moderation(bot))
