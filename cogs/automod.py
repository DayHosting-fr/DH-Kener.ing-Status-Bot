"""Auto-modération locale : mots, invitations, mentions et spam."""
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import re
import time
import unicodedata

from disnake.ext import commands

from utils.config import cfg, module_actif
from utils.database import Database
from utils.journal import journaliser


INVITATION_DISCORD = re.compile(r"(?:https?://)?(?:www\.)?discord(?:\.gg/|\.com/invite/)[\w-]+", re.IGNORECASE)


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(caractere for caractere in texte if unicodedata.category(caractere) != "Mn")


def contient_mot_interdit(texte: str, mots) -> str | None:
    contenu = normaliser(texte)
    for mot in mots or []:
        mot_normalise = normaliser(str(mot)).strip()
        if mot_normalise and re.search(rf"(?<!\w){re.escape(mot_normalise)}(?!\w)", contenu):
            return str(mot)
    return None


def _ids(chemin):
    valeurs = cfg(chemin, []) or []
    if not isinstance(valeurs, (list, tuple)):
        valeurs = [valeurs]
    return {int(valeur) for valeur in valeurs if str(valeur).isdigit()}


class AutomodCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.messages = defaultdict(deque)

    def exempte(self, message):
        auteur = message.author
        if message.guild is None or auteur.bot or getattr(getattr(auteur, "guild_permissions", None), "manage_messages", False):
            return True
        if getattr(message.channel, "id", 0) in _ids("AUTOMOD.SALONS_EXEMPTS"):
            return True
        return any(getattr(role, "id", 0) in _ids("AUTOMOD.ROLES_EXEMPTS") for role in getattr(auteur, "roles", []))

    def raison(self, message):
        mot = contient_mot_interdit(message.content or "", cfg("AUTOMOD.MOTS", []))
        if mot:
            return f"Vocabulaire interdit : {mot}"
        if INVITATION_DISCORD.search(message.content or ""):
            return "Invitation Discord interdite"
        if len(getattr(message, "mentions", [])) > int(cfg("AUTOMOD.MENTIONS_MAX", 5)):
            return "Mentions excessives"
        maintenant = time.monotonic()
        historique = self.messages[(getattr(message.guild, "id", 0), message.author.id)]
        secondes = float(cfg("AUTOMOD.SPAM_SECONDES", 5))
        while historique and historique[0] < maintenant - secondes:
            historique.popleft()
        historique.append(maintenant)
        if len(historique) > int(cfg("AUTOMOD.SPAM_MESSAGES", 5)):
            return "Spam de messages"
        return None

    async def avertissements_recents(self, membre, guild_id):
        lignes = await Database.fetch_all(
            "SELECT timestamp FROM sanctions WHERE user_id = %s AND guild_id = %s AND type = %s",
            (str(membre.id), str(guild_id), "AUTO_WARN"),
        )
        limite = datetime.now(timezone.utc) - timedelta(days=1)
        total = 0
        for ligne in lignes:
            valeur = ligne.get("timestamp")
            try:
                date = datetime.fromisoformat(str(valeur).replace("Z", "+00:00"))
                date = date.replace(tzinfo=timezone.utc) if date.tzinfo is None else date
                total += date >= limite
            except (TypeError, ValueError):
                total += 1
        return total

    async def appliquer(self, message, raison):
        try:
            await message.delete()
        except Exception:
            pass
        bot_id = getattr(getattr(self.bot, "user", None), "id", 0)
        await Database.insert(
            "INSERT INTO sanctions (user_id, guild_id, moderator_id, type, reason) VALUES (%s, %s, %s, %s, %s)",
            (str(message.author.id), str(message.guild.id), str(bot_id), "AUTO_WARN", raison),
        )
        avertissements = await self.avertissements_recents(message.author, message.guild.id)
        if avertissements >= 3:
            try:
                await message.author.timeout(duration=timedelta(minutes=10), reason="3 avertissements automatiques en 24 h")
            except Exception:
                pass
        await journaliser(self.bot, "automod", "Auto-modération", raison, [
            ("Membre", message.author.mention),
            ("Avertissements sur 24 h", avertissements),
        ], auteur=message.author)

    @commands.Cog.listener()
    async def on_message(self, message):
        if not module_actif("AUTOMOD") or self.exempte(message):
            return
        raison = self.raison(message)
        if raison:
            await self.appliquer(message, raison)


def setup(bot):
    bot.add_cog(AutomodCog(bot))
