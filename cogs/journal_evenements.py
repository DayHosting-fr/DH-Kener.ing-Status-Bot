"""Journalisation des événements Discord hors actions explicites du bot."""
import disnake
from disnake.ext import commands

from utils.config import cfg
from utils.journal import journaliser


def tronquer(texte, limite=900):
    texte = texte or "(vide)"
    return texte if len(texte) <= limite else f"{texte[:limite - 3]}..."


class JournalEvenementsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def ignore(self, salon):
        ids = cfg("LOGS.SALONS_IGNORES", []) or []
        return str(getattr(salon, "id", "")) in {str(valeur) for valeur in ids}

    async def auteur_audit(self, guild, action, utilisateur):
        permissions = getattr(getattr(guild, "me", None), "guild_permissions", None)
        if not getattr(permissions, "view_audit_log", False):
            return "Action externe ou auteur inconnu"
        try:
            async for entree in guild.audit_logs(limit=5, action=action):
                if getattr(getattr(entree, "target", None), "id", None) == utilisateur.id:
                    return f"Action de {entree.user.mention}"
        except Exception:
            pass
        return "Action externe ou auteur inconnu"

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if getattr(message.author, "bot", False) or self.ignore(message.channel):
            return
        await journaliser(self.bot, "messages", "Message supprimé", f"Dans <#{message.channel.id}>", [
            ("Auteur", getattr(message.author, "mention", str(message.author))),
            ("Contenu", tronquer(message.content), False),
        ], auteur=message.author)

    @commands.Cog.listener()
    async def on_message_edit(self, avant, apres):
        if getattr(apres.author, "bot", False) or self.ignore(apres.channel) or avant.content == apres.content:
            return
        await journaliser(self.bot, "messages", "Message modifié", f"Dans <#{apres.channel.id}>", [
            ("Auteur", getattr(apres.author, "mention", str(apres.author))),
            ("Avant", tronquer(avant.content), False),
            ("Après", tronquer(apres.content), False),
        ], auteur=apres.author)

    @commands.Cog.listener()
    async def on_member_update(self, avant, apres):
        anciens = {role.id: role for role in getattr(avant, "roles", [])}
        nouveaux = {role.id: role for role in getattr(apres, "roles", [])}
        ajoutes = [role.mention for identifiant, role in nouveaux.items() if identifiant not in anciens]
        retires = [role.mention for identifiant, role in anciens.items() if identifiant not in nouveaux]
        if ajoutes or retires:
            champs = []
            if ajoutes:
                champs.append(("Rôles ajoutés", ", ".join(ajoutes), False))
            if retires:
                champs.append(("Rôles retirés", ", ".join(retires), False))
            await journaliser(self.bot, "roles", "Rôles modifiés", apres.mention, champs, auteur=apres)
        if getattr(avant, "display_name", None) != getattr(apres, "display_name", None):
            await journaliser(self.bot, "membres", "Pseudo modifié", apres.mention, [
                ("Avant", avant.display_name), ("Après", apres.display_name),
            ], auteur=apres)

    @commands.Cog.listener()
    async def on_guild_channel_create(self, salon):
        await journaliser(self.bot, "salons", "Salon créé", getattr(salon, "mention", salon.name))

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, salon):
        await journaliser(self.bot, "salons", "Salon supprimé", f"{salon.name} (`{salon.id}`)")

    @commands.Cog.listener()
    async def on_member_ban(self, guild, utilisateur):
        auteur = await self.auteur_audit(guild, disnake.AuditLogAction.ban, utilisateur)
        await journaliser(self.bot, "moderation", "Membre banni", f"{utilisateur} a été banni de {guild.name}. {auteur}")

    @commands.Cog.listener()
    async def on_member_unban(self, guild, utilisateur):
        auteur = await self.auteur_audit(guild, disnake.AuditLogAction.unban, utilisateur)
        await journaliser(self.bot, "moderation", "Membre débanni", f"{utilisateur} a été débanni de {guild.name}. {auteur}")


def setup(bot):
    bot.add_cog(JournalEvenementsCog(bot))
