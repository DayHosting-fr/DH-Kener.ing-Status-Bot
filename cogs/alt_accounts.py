import disnake
from disnake.ext import commands
from datetime import datetime, timezone
from utils.database import Database

class AltAccountsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.min_account_age_days = 7

    @commands.Cog.listener()
    async def on_member_join(self, member: disnake.Member):
        """Scans joining member account creation date to detect suspicious new accounts."""
        now = datetime.now(timezone.utc)
        created_at = member.created_at
        age_days = (now - created_at).days

        if age_days < self.min_account_age_days:
            # Find staff/alert channel
            alert_channel = disnake.utils.get(member.guild.text_channels, name="mod-logs") or member.guild.system_channel
            if alert_channel:
                embed = disnake.Embed(
                    title="⚠️ Alt Account / Compte Récent Détecté",
                    description=f"Le membre {member.mention} (`{member.id}`) vient de rejoindre le serveur.",
                    color=disnake.Color.amber()
                )
                embed.add_field(name="Âge du compte", value=f"**{age_days} jour(s)** (Créé le <t:{int(created_at.timestamp())}:F>)", inline=False)
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text="DayHosting Security Bot", icon_url="https://dayhosting.fr/src/img/dh_icons/logo.png")
                await alert_channel.send(embed=embed)

    @commands.slash_command(name="dc", description="Système de gestion et détection de doubles comptes")
    async def dc(self, inter: disnake.ApplicationCommandInteraction):
        pass

    @dc.sub_command(name="link", description="Lier officiellement deux comptes Discord (Staff)")
    @commands.has_permissions(manage_messages=True)
    async def dc_link(self, inter: disnake.ApplicationCommandInteraction, principal: disnake.Member, alt: disnake.Member, raison: str = "Liaison officielle"):
        await Database.execute(
            "INSERT INTO alt_accounts (primary_user_id, alt_user_id, linked_by, type) VALUES (%s, %s, %s, %s)",
            (str(principal.id), str(alt.id), str(inter.author.id), 'OFFICIAL')
        )
        embed = disnake.Embed(
            title="🔗 Double Compte Lié avec Succès",
            description=f"Le compte **{alt.mention}** a été répertorié comme alt officiel de **{principal.mention}**.",
            color=disnake.Color.brand_green()
        )
        embed.add_field(name="Raison", value=raison)
        embed.set_footer(text="DayHosting Staff Management")
        await inter.response.send_message(embed=embed, ephemeral=True)

    @dc.sub_command(name="list", description="Afficher la liste des alt accounts associés à un utilisateur")
    @commands.has_permissions(manage_messages=True)
    async def dc_list(self, inter: disnake.ApplicationCommandInteraction, membre: disnake.Member):
        rows = await Database.fetch_all(
            "SELECT * FROM alt_accounts WHERE primary_user_id = %s OR alt_user_id = %s",
            (str(membre.id), str(membre.id))
        )
        if not rows:
            return await inter.response.send_message(f"Aucun double compte enregistré pour {membre.mention}.", ephemeral=True)

        embed = disnake.Embed(
            title=f"🔎 Registre des Doubles Comptes - {membre.display_name}",
            color=0x1D4ED8
        )
        for r in rows:
            embed.add_field(
                name=f"Compte Primaire: {r['primary_user_id']}",
                value=f"Compte Lié: `{r['alt_user_id']}`\nLié par: <@{r['linked_by']}>\nDate: {r['created_at']}",
                inline=False
            )
        embed.set_footer(text="DayHosting Security Hub")
        await inter.response.send_message(embed=embed, ephemeral=True)

    @dc.sub_command(name="report", description="Déclarer de bonne foi votre propre second compte")
    async def dc_report(self, inter: disnake.ApplicationCommandInteraction, alt_member: disnake.Member, explication: str):
        await Database.execute(
            "INSERT INTO alt_accounts (primary_user_id, alt_user_id, linked_by, type) VALUES (%s, %s, %s, %s)",
            (str(inter.author.id), str(alt_member.id), str(inter.author.id), 'DECLARATION_VOLONTAIRE')
        )
        embed = disnake.Embed(
            title="📥 Déclaration de Double Compte Reçue",
            description="Merci pour votre déclaration de bonne foi. Le staff va vérifier ces informations.",
            color=0x38bdf8
        )
        embed.add_field(name="Compte Alt Déclaré", value=alt_member.mention, inline=True)
        embed.add_field(name="Explication", value=explication, inline=False)
        await inter.response.send_message(embed=embed, ephemeral=True)

def setup(bot: commands.Bot):
    bot.add_cog(AltAccountsCog(bot))
