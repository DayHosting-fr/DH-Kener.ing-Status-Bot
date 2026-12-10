"""Règlement du serveur (option A : une seule carte, une partie par bloc, bannière en bas).

Le texte vit dans contenus/reglement.json ; /reglement publier pose le message ou le met à jour.
"""
import json
import os
from datetime import datetime, timezone

import disnake
from disnake.ext import commands

from utils.config import cfg_id
from utils.database import Database

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENU = os.path.join(RACINE, "contenus", "reglement.json")
BANNIERE = os.path.join(RACINE, "assets", "bannieres", "reglement.png")

TABLE = """CREATE TABLE IF NOT EXISTS reglement_message (
    salon_id VARCHAR(64) PRIMARY KEY,
    message_id VARCHAR(64) NOT NULL
);"""
Database.register_tables(TABLE)


def _salon(chemin: str, repli: str) -> str:
    salon_id = cfg_id(chemin)
    return f"<#{salon_id}>" if salon_id else repli


def construire(contenu: dict, maintenant: datetime | None = None):
    """Rend (embed, vue) à partir du contenu JSON ; sans appel à Discord, donc testable."""
    remplacements = {
        "salon_partage": _salon("REGLEMENT.SALON_PARTAGE", "le salon partage"),
        "salon_entraide": _salon("REGLEMENT.SALON_ENTRAIDE", "l'entraide"),
    }
    date = (maintenant or datetime.now(timezone.utc)).strftime("%d/%m/%Y")
    embed = disnake.Embed(title=contenu["titre"], description=contenu.get("intro"), color=0xC6460F)
    for partie in contenu["parties"]:
        embed.add_field(name=partie["nom"], value=partie["texte"].format(**remplacements)[:1024], inline=False)
    embed.set_image(url="attachment://reglement.png")
    embed.set_footer(text=f"DayHosting.fr, mis à jour le {date}")
    vue = disnake.ui.View(timeout=None)
    for bouton in contenu.get("boutons", []):
        vue.add_item(disnake.ui.Button(label=bouton["libelle"], url=bouton["url"], style=disnake.ButtonStyle.link))
    return embed, vue


def charger_contenu() -> dict:
    with open(CONTENU, encoding="utf-8") as f:
        return json.load(f)


class Reglement(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.slash_command(name="reglement", description="Règlement du serveur",
                            default_member_permissions=disnake.Permissions(manage_guild=True))
    async def reglement(self, inter):
        pass

    @reglement.sub_command(name="publier", description="Publie le règlement, ou met à jour le message déjà posté")
    async def publier(self, inter):
        if not inter.permissions.manage_guild:
            return await inter.response.send_message("Permission Gérer le serveur requise.", ephemeral=True)
        salon = self.bot.get_channel(cfg_id("REGLEMENT.SALON_ID", 833482710042673152))
        if salon is None:
            return await inter.response.send_message("Salon du règlement introuvable.", ephemeral=True)
        await inter.response.defer(ephemeral=True)
        embed, vue = construire(charger_contenu())
        fichier = disnake.File(BANNIERE, filename="reglement.png")
        ligne = await Database.fetch_one("SELECT message_id FROM reglement_message WHERE salon_id = %s", (str(salon.id),))
        if ligne:
            try:
                message = await salon.fetch_message(int(ligne["message_id"]))
                await message.edit(embed=embed, view=vue, attachments=[], files=[fichier])
                return await inter.followup.send("Règlement mis à jour.", ephemeral=True)
            except disnake.NotFound:
                pass
        message = await salon.send(embed=embed, view=vue, file=fichier)
        await Database.execute("DELETE FROM reglement_message WHERE salon_id = %s", (str(salon.id),))
        await Database.execute("INSERT INTO reglement_message (salon_id, message_id) VALUES (%s, %s)", (str(salon.id), str(message.id)))
        await inter.followup.send(f"Règlement publié : {message.jump_url}", ephemeral=True)


def setup(bot):
    bot.add_cog(Reglement(bot))
