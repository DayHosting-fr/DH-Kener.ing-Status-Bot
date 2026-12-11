"""Route de l'Infini : compteur persistant et indulgent."""
import asyncio
import re
from collections import defaultdict

import disnake
from disnake.ext import commands

from utils.config import cfg, cfg_id, module_actif
from utils.database import Database


TABLE_ROUTE = """CREATE TABLE IF NOT EXISTS route_infini (
    salon_id VARCHAR(64) PRIMARY KEY,
    dernier_nombre INT NOT NULL,
    dernier_auteur VARCHAR(64),
    record INT NOT NULL
);"""
Database.register_tables(TABLE_ROUTE)
NOMBRE_INITIAL = re.compile(r"^\s*(\d+)")


def _ids(chemin: str):
    valeurs = cfg(chemin, []) or []
    if not isinstance(valeurs, (list, tuple)):
        valeurs = [valeurs]
    return {int(valeur) for valeur in valeurs if str(valeur).isdigit()}


class RouteInfiniCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Un verrou par salon : deux membres qui postent le même nombre en même temps ne passent pas tous les deux.
        self.verrous = defaultdict(asyncio.Lock)

    async def etat(self, salon_id: int):
        ligne = await Database.fetch_one("SELECT dernier_nombre, dernier_auteur, record FROM route_infini WHERE salon_id = %s", (str(salon_id),))
        if ligne:
            return int(ligne["dernier_nombre"]), str(ligne.get("dernier_auteur") or ""), int(ligne["record"])
        depart = int(cfg("ROUTE_INFINI.DEPART", 32))
        return depart, "", depart

    async def sauvegarder(self, salon_id: int, nombre: int, auteur_id: int | None, record: int):
        await Database.execute("DELETE FROM route_infini WHERE salon_id = %s", (str(salon_id),))
        await Database.execute(
            "INSERT INTO route_infini (salon_id, dernier_nombre, dernier_auteur, record) VALUES (%s, %s, %s, %s)",
            (str(salon_id), nombre, str(auteur_id) if auteur_id is not None else None, record),
        )

    def exempte(self, membre):
        return any(getattr(role, "id", 0) in _ids("ROUTE_INFINI.ROLES_EXEMPTS") for role in getattr(membre, "roles", []))

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not module_actif("ROUTE_INFINI") or getattr(message.channel, "id", 0) != cfg_id("ROUTE_INFINI.SALON_ID"):
            return
        async with self.verrous[message.channel.id]:
            await self._traiter(message)

    async def _traiter(self, message):
        dernier, auteur, record = await self.etat(message.channel.id)
        match = NOMBRE_INITIAL.match(message.content or "")
        nombre = int(match.group(1)) if match else None
        discussion = cfg("ROUTE_INFINI.AUTORISER_DISCUSSION", True)
        valide = nombre == dernier + 1 and str(message.author.id) != auteur
        if match and not discussion and match.group(0).strip() != (message.content or "").strip():
            valide = False
        if not valide:
            # Les animateurs ne sont jamais sanctionnés : leur message reste, le compteur ne bouge pas.
            if self.exempte(message.author):
                return None
            try:
                await message.delete()
            except disnake.HTTPException:
                pass
            avertissement = await message.channel.send("Nombre invalide. La route continue sans remise à zéro.", delete_after=5)
            if cfg("ROUTE_INFINI.REMISE_A_ZERO", False):
                depart = int(cfg("ROUTE_INFINI.DEPART", 32))
                await self.sauvegarder(message.channel.id, depart, None, record)
            return avertissement
        record = max(record, nombre)
        await self.sauvegarder(message.channel.id, nombre, message.author.id, record)
        await message.add_reaction("✅")

    @commands.slash_command(name="route", description="Route de l'Infini")
    async def route(self, inter):
        pass

    @route.sub_command(name="etat", description="Affiche le nombre actuel et le record")
    async def route_etat(self, inter):
        dernier, _, record = await self.etat(inter.channel.id)
        await inter.response.send_message(f"Nombre actuel : **{dernier}**\nRecord : **{record}**", ephemeral=True)

    @route.sub_command(name="regler", description="Règle le nombre actuel de la Route de l'Infini")
    async def route_regler(self, inter, nombre: int):
        if not getattr(inter.author.guild_permissions, "manage_guild", False):
            await inter.response.send_message("Permission Gérer le serveur requise.", ephemeral=True)
            return
        _, _, record = await self.etat(inter.channel.id)
        await self.sauvegarder(inter.channel.id, nombre, None, max(record, nombre))
        await inter.response.send_message(f"Route réglée sur **{nombre}**.", ephemeral=True)


def setup(bot):
    bot.add_cog(RouteInfiniCog(bot))
