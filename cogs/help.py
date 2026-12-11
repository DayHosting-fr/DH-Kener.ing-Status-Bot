import disnake
from disnake.ext import commands

class HelpCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def create_help_embed(self):
        embed = disnake.Embed(
            title="📖 DayHosting Bot - Catalogue des Commandes",
            description="Bienvenue sur l'assistant officiel DayHosting ! Voici la liste complète des commandes Slash et utilitaires disponibles :",
            color=0x1D4ED8
        )
        embed.set_thumbnail(url="https://dayhosting.fr/src/img/dh_icons/logo.png")

        embed.add_field(
            name="🛡️ Modération & Casier Judiciaire",
            value="`/sanction <membre> <type> <raison>` - Appliquer une sanction (warn, timeout, kick, ban)\n`/casier <membre>` - Afficher la fiche et le casier d'un membre",
            inline=False
        )

        embed.add_field(
            name="👥 RH Staff & Gestion du Personnel",
            value="`/absent <debut> <fin> <raison>` - Poser une demande d'absence staff\n`/demission <raison>` - Procédure de démission staff\n`/note <membre> <message>` - Ajouter une note confidentielle\n`/stats [membre]` - Statistiques de présence et productivité",
            inline=False
        )

        embed.add_field(
            name="🔑 Détection & Doubles Comptes",
            value="`/dc link <principal> <alt>` - Lier officiellement deux comptes\n`/dc list <membre>` - Lister les alt accounts d'un membre\n`/dc report <alt> <raison>` - Déclarer de bonne foi son second compte",
            inline=False
        )

        embed.add_field(
            name="🎫 Support Client & Tickets",
            value="`/ticket` - Publier l'embed d'ouverture de ticket support\n`/transcript` - Générer une transcription HTML propre du salon",
            inline=False
        )

        embed.add_field(
            name="📰 Veille Technologique & News",
            value="`/feed add <nom> <url> <salon>` - Ajouter un flux RSS ou chaîne YouTube\n`/feed list` - Lister les flux de veille enregistrés\n`/news submit <url> <titre>` - Proposer un article au comité de lecture",
            inline=False
        )

        embed.add_field(
            name="💻 Daily Algo & Code Police",
            value="`/dailyalgo` - Afficher et soumettre le défi d'algorithme du jour\n`/leaderboard` - Classement global du Daily Algo",
            inline=False
        )

        embed.set_footer(text="DayHosting Panel & Hub • dayhosting.fr")
        return embed

    @commands.command(name="help")
    async def help_text(self, ctx):
        """Command text !!help"""
        embed = self.create_help_embed()
        await ctx.send(embed=embed)

    @commands.slash_command(name="help", description="Afficher le menu d'aide dynamique et la liste des commandes")
    async def help_slash(self, inter: disnake.ApplicationCommandInteraction):
        embed = self.create_help_embed()
        await inter.response.send_message(embed=embed)

def setup(bot: commands.Bot):
    bot.add_cog(HelpCog(bot))
