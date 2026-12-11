"""Envoi differe des publications validees par le panel."""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

import disnake
from disnake.ext import commands, tasks

from dashboard.publications import initialiser
from dashboard.publications import creer
from utils.config import cfg_id, module_actif
from utils.database import Database
from utils.message_publication import construire


async def traiter_publications(bot) -> None:
    await initialiser()
    maintenant = datetime.now(timezone.utc).replace(tzinfo=None)
    lignes = await Database.fetch_all(
        "SELECT * FROM publications WHERE etat = 'validee' AND date_prevue <= %s AND essais < 3", (maintenant,)
    )
    for ligne in lignes:
        try:
            salon_id = int(ligne.get("salon_id")
                           or (ligne.get("type") == "newsletter" and cfg_id("PUBLICATIONS.SALON_NEWSLETTER_ID"))
                           or cfg_id("PUBLICATIONS.SALON_ANNONCES_ID", 836215977452109834))
            salon = bot.get_channel(salon_id) or await bot.fetch_channel(salon_id)
            contenu, embed, fichier, carte = construire(ligne)
            message = await salon.send(content=contenu, embed=embed, file=fichier, components=[carte],
                                       flags=disnake.MessageFlags(is_components_v2=True))
            await Database.execute("UPDATE publications SET etat = 'publiee', message_id = %s, erreur = NULL WHERE id = %s AND etat = 'validee'",
                                   (str(message.id), ligne["id"]))
        except Exception as erreur:
            await Database.execute("UPDATE publications SET essais = essais + 1, erreur = %s WHERE id = %s AND etat = 'validee'",
                                   (str(erreur)[:1000], ligne["id"]))


class Publications(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.derniere_idee = {}
        self.verifier_publications.start()

    def cog_unload(self):
        self.verifier_publications.cancel()

    @tasks.loop(minutes=1)
    async def verifier_publications(self):
        if not module_actif("PUBLICATIONS"):
            return
        try:
            await traiter_publications(self.bot)
        except Exception:
            logging.exception("[Publications] boucle en échec")

    @verifier_publications.before_loop
    async def attendre_bot(self):
        # Sans ça, les essais partent avant la connexion et une publication validée échoue 3 fois pour rien.
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_button_click(self, inter):
        if inter.component.custom_id != "publication:idee":
            return
        await inter.response.send_modal(disnake.ui.Modal(
            title="Proposer un sujet", custom_id="publication:idee:modal",
            components=[disnake.ui.TextInput(label="Votre idée", custom_id="idee", style=disnake.TextInputStyle.paragraph,
                                              max_length=1500)],
        ))

    @commands.Cog.listener()
    async def on_modal_submit(self, inter):
        if inter.custom_id != "publication:idee:modal":
            return
        # Une idée par membre toutes les 10 minutes : le panel ne doit pas se remplir de spam.
        if time.monotonic() - self.derniere_idee.get(inter.author.id, -1e9) < 600:
            return await inter.response.send_message("Merci ! Vous pourrez proposer une autre idée dans quelques minutes.", ephemeral=True)
        self.derniere_idee[inter.author.id] = time.monotonic()
        await creer("annonce", inter.text_values["idee"], str(inter.author.id), etat="idee")
        await inter.response.send_message("Merci, votre idée a été transmise à l'équipe.", ephemeral=True)


def setup(bot):
    bot.add_cog(Publications(bot))
