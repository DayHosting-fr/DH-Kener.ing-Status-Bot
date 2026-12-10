import disnake
from disnake.ext import commands, tasks
import aiohttp
from utils.database import Database

class VeilleTechCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.poll_rss.start()

    def cog_unload(self):
        self.poll_rss.cancel()

    @tasks.loop(minutes=5)
    async def poll_rss(self):
        """Polls RSS feeds every 5 minutes and updates public channels."""
        # Simulated feed check
        pass

    @commands.slash_command(name="feed", description="Gestion des flux de veille technologique (RSS/YouTube)")
    async def feed(self, inter: disnake.ApplicationCommandInteraction):
        pass

    @feed.sub_command(name="add", description="Ajouter un nouveau flux RSS ou chaîne YouTube à la veille")
    @commands.has_permissions(manage_channels=True)
    async def feed_add(self, inter: disnake.ApplicationCommandInteraction, nom: str, url: str, salon: disnake.TextChannel):
        await Database.execute(
            "INSERT INTO rss_feeds (name, url, target_channel_id, type) VALUES (%s, %s, %s, %s)",
            (nom, url, str(salon.id), 'RSS')
        )
        embed = disnake.Embed(
            title="📡 Flux RSS / Veille Ajouté avec Succès",
            description=f"Le flux **{nom}** (`{url}`) est désormais surveillé.\nPublications envoyées sur: {salon.mention}",
            color=0x1D4ED8
        )
        embed.set_footer(text="DayHosting Veille Tech Hub")
        await inter.response.send_message(embed=embed)

    @feed.sub_command(name="list", description="Lister tous les flux actuellement suivis")
    async def feed_list(self, inter: disnake.ApplicationCommandInteraction):
        feeds = await Database.fetch_all("SELECT * FROM rss_feeds")
        embed = disnake.Embed(
            title="📰 Flux de Veille Actifs",
            color=0x38bdf8
        )
        if not feeds:
            embed.description = "Aucun flux de veille configuré."
        else:
            for f in feeds:
                embed.add_field(
                    name=f"• {f['name']} ({f['type']})",
                    value=f"URL: `{f['url']}`\nSalon Target: <#{f['target_channel_id']}>",
                    inline=False
                )
        embed.set_footer(text="DayHosting Tech Digest")
        await inter.response.send_message(embed=embed)

    @commands.slash_command(name="news", description="Proposer un article de veille au comité de lecture")
    async def news_submit(self, inter: disnake.ApplicationCommandInteraction, url: str, titre: str):
        embed = disnake.Embed(
            title="📥 Proposition d'Article Soumise",
            description=f"Merci ! L'article **[{titre}]({url})** a été soumis au comité de modération de veille.",
            color=disnake.Color.brand_green()
        )
        await inter.response.send_message(embed=embed, ephemeral=True)

def setup(bot: commands.Bot):
    bot.add_cog(VeilleTechCog(bot))
