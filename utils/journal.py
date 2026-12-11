"""Journal du serveur : un seul salon de logs, une couleur par catégorie.

Usage depuis n'importe quel cog :
    from utils.journal import journaliser
    await journaliser(bot, "moderation", titre="Bannissement", description="...", champs=[("Membre", "<@1>")])
"""
from datetime import datetime, timezone

import disnake

from utils.config import cfg_id, module_actif

COULEURS = {
    "moderation": 0xC6460F,   # orange DayHosting
    "automod": 0xC10006,      # rouge
    "membres": 0x007B31,      # vert
    "messages": 0x626E80,     # gris
    "roles": 0x973900,
    "salons": 0x313E50,
    "systeme": 0x0A0F1D,
}


def salon_logs(bot, categorie: str):
    """Salon propre à la catégorie (LOGS.SALONS.<categorie>) sinon salon commun (LOGS.SALON_ID)."""
    salon_id = cfg_id(f"LOGS.SALONS.{categorie}") or cfg_id("LOGS.SALON_ID")
    return bot.get_channel(salon_id) if salon_id else None


async def journaliser(bot, categorie: str, titre: str, description: str = "", champs=None, auteur=None):
    if not module_actif("LOGS"):
        return None
    salon = salon_logs(bot, categorie)
    if salon is None:
        return None
    embed = disnake.Embed(
        title=titre,
        description=description or None,
        color=COULEURS.get(categorie, 0x626E80),
        timestamp=datetime.now(timezone.utc),
    )
    for nom, valeur, *aligne in champs or []:
        embed.add_field(name=nom, value=str(valeur)[:1024] or "-", inline=aligne[0] if aligne else True)
    if auteur is not None:
        embed.set_author(name=str(auteur), icon_url=getattr(getattr(auteur, "display_avatar", None), "url", None))
    embed.set_footer(text=categorie.capitalize())
    try:
        return await salon.send(embed=embed, allowed_mentions=disnake.AllowedMentions.none())
    except disnake.HTTPException:
        return None
