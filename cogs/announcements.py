import disnake
from disnake.ext import commands, tasks
from utils.database import Database
import datetime
import json

class Announcements(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.check_announcements.start()

    def cog_unload(self):
        self.check_announcements.cancel()

    @tasks.loop(minutes=1)
    async def check_announcements(self):
        """Checks DB for pending announcements & scheduled embeds, sending them when due."""
        now = datetime.datetime.utcnow()
        
        # 1. Process scheduled_announcements
        try:
            query = "SELECT id, channel_id, message, embed_json FROM scheduled_announcements WHERE scheduled_at <= %s AND sent = 0"
            rows = await Database.fetch_all(query, (now,))
            for row in rows:
                ann_id = row['id']
                try:
                    channel_id = int(row['channel_id'])
                    channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
                    if channel:
                        embed = None
                        if row.get('embed_json'):
                            data = json.loads(row['embed_json'])
                            embed = disnake.Embed.from_dict(data)
                        await channel.send(content=row.get('message') or "", embed=embed)
                        await Database.execute("UPDATE scheduled_announcements SET sent = 1 WHERE id = %s", (ann_id,))
                except Exception as e:
                    print(f"[Announcement Dispatch Error #{ann_id}]: {e}")
        except Exception as e:
            pass

        # 2. Process scheduled_embeds from Web Panel
        try:
            query = "SELECT id, channel_id, title, description, color, ping_role_id FROM scheduled_embeds WHERE scheduled_at <= %s AND status = 'PENDING'"
            rows = await Database.fetch_all(query, (now,))
            for row in rows:
                emb_id = row['id']
                try:
                    channel_id = int(row['channel_id'])
                    channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
                    if channel:
                        color_val = int(str(row.get('color', '1D4ED8')).replace('#', ''), 16)
                        embed = disnake.Embed(
                            title=row['title'],
                            description=row['description'],
                            color=color_val
                        )
                        embed.set_footer(text="DayHosting Official Announcement • dayhosting.fr")
                        content = f"<@&{row['ping_role_id']}>" if row.get('ping_role_id') else ""
                        await channel.send(content=content, embed=embed)
                        await Database.execute("UPDATE scheduled_embeds SET status = 'SENT' WHERE id = %s", (emb_id,))
                except Exception as e:
                    print(f"[Scheduled Embed Dispatch Error #{emb_id}]: {e}")
        except Exception as e:
            pass

    @commands.Cog.listener()
    async def on_member_join(self, member: disnake.Member):
        """Sends automatic welcome message when a user joins."""
        try:
            setting = await Database.fetch_all("SELECT setting_value FROM server_settings WHERE setting_key = 'welcome_config'")
            if setting:
                cfg = json.loads(setting[0]['setting_value'])
                if cfg.get("welcomeEnabled") and cfg.get("welcomeChannelId"):
                    channel = self.bot.get_channel(int(cfg["welcomeChannelId"]))
                    if channel:
                        text = cfg.get("welcomeMessage", "Bienvenue {user} sur **{server}** ! 🎉").format(
                            user=member.mention,
                            username=member.name,
                            server=member.guild.name,
                            memberCount=member.guild.member_count
                        )
                        embed = disnake.Embed(
                            title=f"🎉 Bienvenue sur {member.guild.name} !",
                            description=text,
                            color=0x1D4ED8,
                            timestamp=datetime.datetime.utcnow()
                        )
                        embed.set_thumbnail(url=member.display_avatar.url)
                        embed.set_footer(text="DayHosting Community Hub")
                        await channel.send(embed=embed)
                        
                        if cfg.get("joinRoleId"):
                            role = member.guild.get_role(int(cfg["joinRoleId"]))
                            if role:
                                await member.add_roles(role)
        except Exception as e:
            print(f"[Welcome Event Error]: {e}")

    @commands.Cog.listener()
    async def on_member_remove(self, member: disnake.Member):
        """Sends automatic goodbye message when a user leaves."""
        try:
            setting = await Database.fetch_all("SELECT setting_value FROM server_settings WHERE setting_key = 'welcome_config'")
            if setting:
                cfg = json.loads(setting[0]['setting_value'])
                if cfg.get("leaveEnabled") and cfg.get("leaveChannelId"):
                    channel = self.bot.get_channel(int(cfg["leaveChannelId"]))
                    if channel:
                        text = cfg.get("leaveMessage", "{username} a quitté **{server}**. 😢").format(
                            user=member.mention,
                            username=member.name,
                            server=member.guild.name,
                            memberCount=member.guild.member_count
                        )
                        embed = disnake.Embed(
                            title="👋 Départ de la communauté",
                            description=text,
                            color=0x64748B,
                            timestamp=datetime.datetime.utcnow()
                        )
                        embed.set_footer(text="DayHosting Community Hub")
                        await channel.send(embed=embed)
        except Exception as e:
            print(f"[Goodbye Event Error]: {e}")

    @commands.slash_command(name="announce")
    async def announce(self, inter):
        pass

    @announce.sub_command(name="schedule", description="Programmer une annonce")
    async def schedule(
        self, 
        inter: disnake.ApplicationCommandInteraction, 
        channel: disnake.TextChannel, 
        message: str, 
        date_time: str,
        title: str = None,
        color: str = "1D4ED8"
    ):
        try:
            scheduled_at = datetime.datetime.strptime(date_time, "%Y-%m-%d %H:%M")
        except ValueError:
            return await inter.response.send_message("Format de date invalide. Utilisez YYYY-MM-DD HH:MM", ephemeral=True)

        embed_json = None
        if title:
            embed = disnake.Embed(title=title, description=message, color=int(color.replace('#',''), 16))
            embed_json = json.dumps(embed.to_dict())
            message = ""

        query = "INSERT INTO scheduled_announcements (channel_id, message, embed_json, scheduled_at) VALUES (%s, %s, %s, %s)"
        await Database.execute(query, (channel.id, message, embed_json, scheduled_at))
        
        await inter.response.send_message(f"Annonce programmée pour {date_time} dans {channel.mention}", ephemeral=True)

def setup(bot: commands.Bot):
    bot.add_cog(Announcements(bot))
    print("[Cog] Loaded: cogs.announcements")
