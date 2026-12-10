import disnake
from disnake.ext import commands
from utils.database import Database

class ModerationCasierCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command(name="sanction", description="Appliquer une sanction disciplinaire à un membre")
    @commands.has_permissions(manage_messages=True)
    async def sanction(
        self, 
        inter: disnake.ApplicationCommandInteraction, 
        membre: disnake.Member, 
        type_sanction: str = commands.Param(choices=["WARN", "TIMEOUT", "KICK", "BAN"]), 
        raison: str = "Violation du règlement"
    ):
        await Database.execute(
            "INSERT INTO sanctions (user_id, guild_id, moderator_id, type, reason) VALUES (%s, %s, %s, %s, %s)",
            (str(membre.id), str(inter.guild.id), str(inter.author.id), type_sanction, raison)
        )

        if type_sanction == "KICK":
            await membre.kick(reason=raison)
        elif type_sanction == "BAN":
            await membre.ban(reason=raison)

        embed = disnake.Embed(
            title="🛡️ Sanction Appliquée avec Succès",
            description=f"Le membre {membre.mention} (`{membre.id}`) a reçu la sanction **{type_sanction}**.",
            color=disnake.Color.red() if type_sanction in ["KICK", "BAN"] else disnake.Color.amber()
        )
        embed.add_field(name="Raison", value=raison, inline=False)
        embed.add_field(name="Modérateur", value=inter.author.mention, inline=True)
        embed.set_footer(text="DayHosting Judicial Moderation")
        await inter.response.send_message(embed=embed)

    @commands.slash_command(name="casier", description="Consulter le casier judiciaire complet d'un utilisateur")
    @commands.has_permissions(manage_messages=True)
    async def casier(self, inter: disnake.ApplicationCommandInteraction, membre: disnake.Member):
        rows = await Database.fetch_all(
            "SELECT * FROM sanctions WHERE user_id = %s ORDER BY timestamp DESC",
            (str(membre.id),)
        )

        embed = disnake.Embed(
            title=f"📋 Fiche & Casier Judiciaire - {membre.display_name}",
            color=0x1D4ED8
        )
        embed.set_thumbnail(url=membre.display_avatar.url)

        if not rows:
            embed.description = "✅ Aucun antécédent judiciaire ni sanction enregistrée."
        else:
            embed.description = f"**Total de {len(rows)} sanction(s) enregistrée(s) :**"
            for r in rows[:10]:
                embed.add_field(
                    name=f"[{r['type']}] - Date: {r['timestamp']}",
                    value=f"Raison: `{r['reason']}`\nModérateur ID: <@{r['moderator_id']}>",
                    inline=False
                )
        embed.set_footer(text="DayHosting Security & Moderation Log")
        await inter.response.send_message(embed=embed)

def setup(bot: commands.Bot):
    bot.add_cog(ModerationCasierCog(bot))
