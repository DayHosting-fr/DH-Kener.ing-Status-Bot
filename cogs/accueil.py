"""Accueil des membres et carte de bienvenue DayHosting."""
from datetime import datetime, timezone
from io import BytesIO

import disnake
from disnake.ext import commands

from utils.carte_accueil import rendre_carte_accueil
from utils.config import cfg, cfg_id, module_actif
from utils.journal import journaliser


def _liste_ids(chemin: str, defaut=()):
    valeurs = cfg(chemin, list(defaut))
    if not isinstance(valeurs, (list, tuple)):
        valeurs = [valeurs]
    ids = []
    for valeur in valeurs:
        try:
            ids.append(int(valeur))
        except (TypeError, ValueError):
            continue
    return ids


class AccueilCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _avatar(self, membre):
        try:
            return await membre.display_avatar.read()
        except (AttributeError, disnake.HTTPException, OSError):
            return None

    @commands.Cog.listener()
    async def on_member_join(self, membre):
        if membre.bot or not module_actif("ACCUEIL"):
            return
        roles = [membre.guild.get_role(role_id) for role_id in _liste_ids("ACCUEIL.ROLES", (833439365773525062,))]
        roles = [role for role in roles if role is not None]
        if roles:
            try:
                await membre.add_roles(*roles, reason="Accueil automatique")
            except disnake.Forbidden:
                pass

        salon = self.bot.get_channel(cfg_id("ACCUEIL.SALON_ID"))
        if salon is not None:
            reglement = cfg_id("ACCUEIL.REGLEMENT_SALON_ID", 833482710042673152)
            embed = disnake.Embed(
                title="Ho ! Un nouveau membre !",
                description=f"• Bienvenue **{membre.display_name}** sur DayHosting\n• N'hésitez pas à aller voir notre <#{reglement}>",
                color=0xC6460F,
            )
            fichier = disnake.File(BytesIO(rendre_carte_accueil(await self._avatar(membre), membre.display_name)), "bienvenue.png")
            embed.set_image(url="attachment://bienvenue.png")
            await salon.send(embed=embed, file=fichier, allowed_mentions=disnake.AllowedMentions.none())

        age = datetime.now(timezone.utc) - membre.created_at
        alerte = " Attention : compte créé il y a moins de 7 jours." if age.days < 7 else ""
        await journaliser(self.bot, "membres", "Arrivée d'un membre", f"{membre.mention} a rejoint le serveur.{alerte}", [
            ("Âge du compte", f"{age.days} jour(s)"),
        ], auteur=membre)

    @commands.Cog.listener()
    async def on_member_remove(self, membre):
        if membre.bot or not module_actif("ACCUEIL"):
            return
        if cfg("ACCUEIL.MESSAGE_DEPART", False):
            salon = self.bot.get_channel(cfg_id("ACCUEIL.SALON_ID"))
            if salon is not None:
                await salon.send(f"{membre.display_name} a quitté le serveur.", allowed_mentions=disnake.AllowedMentions.none())
        age = datetime.now(timezone.utc) - membre.created_at
        await journaliser(self.bot, "membres", "Départ d'un membre", f"{membre} a quitté le serveur.", [
            ("Âge du compte", f"{age.days} jour(s)"),
        ], auteur=membre)


def setup(bot):
    bot.add_cog(AccueilCog(bot))
