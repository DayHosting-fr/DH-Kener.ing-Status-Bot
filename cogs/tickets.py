import html
import io

import disnake
from disnake.ext import commands
from utils.database import Database

class TicketButtonView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @disnake.ui.button(label="Ouvrir un Ticket de Support", style=disnake.ButtonStyle.primary, custom_id="dh_open_ticket", emoji="🎫")
    async def open_ticket(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        guild = inter.guild
        category = disnake.utils.get(guild.categories, name="Tickets") or guild.categories[0]
        
        # Create ticket channel
        overwrites = {
            guild.default_role: disnake.PermissionOverwrite(read_messages=False),
            inter.author: disnake.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: disnake.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }
        
        channel = await guild.create_text_channel(
            name=f"ticket-{inter.author.name}",
            category=category,
            overwrites=overwrites
        )

        await Database.execute(
            "INSERT INTO tickets (ticket_channel_id, guild_id, user_id, subject, status) VALUES (%s, %s, %s, %s, %s)",
            (str(channel.id), str(guild.id), str(inter.author.id), "Demande d'assistance général", "OPEN")
        )

        embed = disnake.Embed(
            title="🛠️ DayHosting Support Ticket",
            description=f"Bonjour {inter.author.mention},\n\nUn membre de l'équipe de support DayHosting va prendre en charge votre demande très rapidement.\nDécrivez votre problème en détail ci-dessous.",
            color=0x1D4ED8
        )
        embed.set_footer(text="DayHosting Support Client - dayhosting.fr")
        
        await channel.send(embed=embed, view=TicketControlView())
        await inter.response.send_message(f"Votre ticket a été créé avec succès: {channel.mention}", ephemeral=True)

def est_staff(membre) -> bool:
    return bool(getattr(membre, "guild_permissions", None) and membre.guild_permissions.manage_messages)


class TicketControlView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @disnake.ui.button(label="Prendre en charge (Claim)", style=disnake.ButtonStyle.success, custom_id="dh_claim_ticket", emoji="🖐️")
    async def claim_ticket(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        if not est_staff(inter.author):
            return await inter.response.send_message("Réservé à l'équipe.", ephemeral=True)
        await Database.execute(
            "UPDATE tickets SET claimed_by = %s WHERE ticket_channel_id = %s",
            (str(inter.author.id), str(inter.channel.id))
        )
        button.disabled = True
        await inter.response.edit_message(view=self)
        await inter.channel.send(f"✅ Ticket pris en charge par {inter.author.mention}.")

    @disnake.ui.button(label="Fermer le Ticket", style=disnake.ButtonStyle.danger, custom_id="dh_close_ticket", emoji="🔒")
    async def close_ticket(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        ticket = await Database.fetch_one("SELECT user_id FROM tickets WHERE ticket_channel_id = %s", (str(inter.channel.id),))
        auteur_du_ticket = ticket and str(ticket.get("user_id")) == str(inter.author.id)
        if not (est_staff(inter.author) or auteur_du_ticket):
            return await inter.response.send_message("Seuls l'équipe et l'auteur du ticket peuvent le fermer.", ephemeral=True)
        await inter.response.send_message("🔒 Fermeture du ticket et génération de la transcription HTML...")
        # Mark closed in DB
        await Database.execute(
            "UPDATE tickets SET status = 'CLOSED', closed_at = CURRENT_TIMESTAMP WHERE ticket_channel_id = %s",
            (str(inter.channel.id),)
        )
        await inter.channel.delete(reason="Ticket fermé")

class TicketsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command(name="ticket", description="Commandes d'administration des tickets")
    @commands.has_permissions(administrator=True)
    async def ticket_panel(self, inter: disnake.ApplicationCommandInteraction):
        embed = disnake.Embed(
            title="🎫 Centre d'Assistance & Support DayHosting",
            description="Besoin d'aide pour votre hébergement web, votre serveur de jeu ou une question commerciale ?\nCliquez sur le bouton ci-dessous pour ouvrir un ticket privé avec notre équipe.",
            color=0x0284c7
        )
        embed.set_thumbnail(url="https://dayhosting.fr/src/img/dh_icons/logo.png")
        embed.set_footer(text="DayHosting - Support Client & Technique")
        await inter.channel.send(embed=embed, view=TicketButtonView())
        await inter.response.send_message("Embed de tickets publié avec succès !", ephemeral=True)

    @commands.slash_command(name="transcript", description="Générer une transcription propre du salon actuel", default_member_permissions=disnake.Permissions(manage_messages=True))
    @commands.has_permissions(manage_messages=True)
    async def transcript(self, inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer(ephemeral=True)
        messages = await inter.channel.history(limit=200, oldest_first=True).flatten()
        
        html_lines = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>Transcript Ticket</title><style>body{background:#0b0f19;color:#fff;font-family:sans-serif;padding:20px;}.msg{background:#1e293b;margin:8px 0;padding:10px;border-radius:8px;}.author{color:#38bdf8;font-weight:bold;}.time{color:#94a3b8;font-size:0.8em;}</style></head><body>"]
        html_lines.append(f"<h2>Transcript du salon #{html.escape(inter.channel.name)}</h2><hr>")
        
        for msg in messages:
            html_lines.append(f"<div class='msg'><span class='author'>{html.escape(msg.author.display_name)}</span> <span class='time'>[{msg.created_at.strftime('%Y-%m-%d %H:%M')}]</span><br>{html.escape(msg.content)}</div>")
        
        html_lines.append("</body></html>")
        
        transcript_content = "\n".join(html_lines)
        file = disnake.File(fp=io.BytesIO(transcript_content.encode('utf-8')), filename=f"transcript-{inter.channel.name}.html")
        await inter.followup.send("📄 Voici la transcription de la conversation :", file=file)

def setup(bot: commands.Bot):
    bot.add_cog(TicketsCog(bot))
