import json
import aiohttp
import asyncio
import time
import disnake
from disnake.ext import commands, tasks
from datetime import datetime, timezone
import traceback
from utils.database import Database

with open("config.json", encoding="utf-8") as f:
    configs = json.load(f)

EXCLUDED_CATEGORIES = configs.get("EXCLUDED_CATEGORIES", [])
API_URL = configs["KENER_API_URL"]
API_KEY = configs["KENER_API_KEY"]
CHANNEL_ID = configs["CHANNEL_ID"]
HEADERS = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

class KenerEmbed(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.channel = None
        self.message = None
        self.session = None

    def cog_unload(self):
        if self.session and not self.session.closed:
            asyncio.create_task(self.session.close())

    async def cog_load(self):
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=10)
            self.session = aiohttp.ClientSession(headers=HEADERS, timeout=timeout)
        
        self.channel = self.bot.get_channel(int(CHANNEL_ID))
        if self.channel:
            try:
                import os
                if os.path.exists("message_id.txt"):
                    with open("message_id.txt", "r") as f:
                        msg_id = int(f.read().strip())
                        self.message = await self.channel.fetch_message(msg_id)
            except Exception as e:
                pass
            
            if not self.message:
                try:
                    embed = await self.create_embed()
                    self.message = await self.channel.send(embed=embed)
                    with open("message_id.txt", "w") as f:
                        f.write(str(self.message.id))
                except Exception as e:
                    pass

        if not self.auto_update.is_running():
            self.auto_update.start()

    @commands.Cog.listener()
    async def on_ready(self):
        await self.cog_load()

    async def fetch_data(self, endpoint, params=None):
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=10)
            self.session = aiohttp.ClientSession(headers=HEADERS, timeout=timeout)
            
        try:
            url = f"{API_URL}/api/v4/{endpoint}"
            async with self.session.get(url, params=params) as response:
                if response.status == 404:
                    return {}
                response.raise_for_status()
                return await response.json()
        except Exception as e:
            return {}

    async def fetch_latest_data_point(self, monitor_tag):
        now = int(time.time() // 60 * 60)
        for ts in [now, now - 60]:
            data = await self.fetch_data(f"monitors/{monitor_tag}/data/{ts}")
            if data and data.get("data"):
                return data.get("data")
        return None

    async def create_embed(self):
        embed = disnake.Embed(
            title=":satellite: État des serveurs",
            color=disnake.Color.blue(),
            timestamp=datetime.utcnow()
        )
        embed.set_author(name="DayHosting", icon_url=configs.get("AUTHOR_ICON"))
        embed.set_thumbnail(url=configs.get("THUMBNAIL_URL"))

        embed.description = ("Les statuts sur cette page sont actualisés toutes les 5 minutes. "
                             "\nUne version web est disponible [ici](https://status.dayhosting.fr)")

        data_pages = await self.fetch_data("pages")
        pages = data_pages.get("pages", [])

        if not pages:
            embed = disnake.Embed(
                title=":satellite: État des serveurs",
                description=("Une erreur est survenue lors de la récupération des pages de status, "
                             "merci de patienter quelques instants."),
                color=disnake.Color.red(),
                timestamp=datetime.utcnow()
            )
            return embed

        data_monitors = await self.fetch_data("monitors")
        monitors_list = data_monitors.get("monitors", [])
        monitor_map = {m["tag"]: m for m in monitors_list if "tag" in m}

        data_incidents = await self.fetch_data("incidents")
        incidents = data_incidents.get("incidents", [])

        monitor_incidents = {}
        for incident in incidents:
            impacted = incident.get("monitors", [])
            for mon_impact in impacted:
                tag = mon_impact.get("monitor_tag")
                if tag:
                    monitor_incidents.setdefault(tag, []).append(incident)

        monitor_tags = []
        for page in pages:
            if page.get("page_title") in EXCLUDED_CATEGORIES:
                continue
            for mon in page.get("monitors", []):
                tag = (mon.get("monitor_tag") or mon.get("tag")) if isinstance(mon, dict) else str(mon)
                if tag and tag not in monitor_tags:
                    monitor_tags.append(tag)
        
        data_points_results = await asyncio.gather(*[self.fetch_latest_data_point(tag) for tag in monitor_tags])
        real_time_status = {tag: dp.get("status") for tag, dp in zip(monitor_tags, data_points_results) if dp}

        for page in pages:
            page_title = page.get("page_title", "Sans titre")
            mons = page.get("monitors", [])
            
            if page_title in EXCLUDED_CATEGORIES:
                continue

            if not mons:
                continue
                
            field_value = ""
            for mon in mons:
                try:
                    if isinstance(mon, dict):
                        tag = mon.get("monitor_tag") or mon.get("tag")
                    else:
                        tag = str(mon)
                    
                    if not tag:
                        continue

                    mon_data = monitor_map.get(tag) or (mon if isinstance(mon, dict) else {})
                    name = mon_data.get("name") or tag
                    
                    status = real_time_status.get(tag) or mon_data.get("status") or "UP"
                    status = str(status).upper()
                    
                    icon = configs["STATUS_ICONS"].get(status, configs["STATUS_ICONS"].get("UNKNOWN", "❓"))

                    incident_msgs = ""
                    for inc in monitor_incidents.get(tag, []):
                        try:
                            if inc.get("state") == "RESOLVED" and inc.get("incident_type") != "MAINTENANCE":
                                continue
                            inc_type = inc.get("incident_type")
                            reason = inc.get("title", "Raison inconnue")
                            STATE = str(inc.get("state") or "Incident").upper()
                            
                            STATE_text = "Incident"
                            if STATE == "INVESTIGATING":
                                STATE_text = "⚠️ En cours d'investigation"
                            elif STATE == "IDENTIFIED":
                                STATE_text = "🔍 Identifié"
                            elif STATE == "MONITORING":
                                STATE_text = "👀 En cours de surveillance"
                            elif inc_type == "MAINTENANCE":
                                STATE_text = "🔧 En maintenance"

                            if STATE != "RESOLVED" or inc_type == "MAINTENANCE":
                                incident_msgs += f"\n   {STATE_text} - Raison : `{reason}`\n"
                                if inc_type == "MAINTENANCE":
                                    icon = configs["STATUS_ICONS"].get("MAINTENANCE", icon)
                        except Exception as e_inc:
                            pass
                    
                    field_value += f"{icon} - {name}{incident_msgs}\n"
                except Exception as e_mon:
                    pass

            if field_value:
                embed.add_field(name=page_title, value=field_value, inline=False)

        embed.add_field(
            name="Légende:",
            value=(
                "<a:dh_online_bot:1369989959150206986> - Serveur en ligne\n"
                "<a:dh_warning_bot:1369990072690020472> - Serveur en attente\n"
                "<a:dh_offline_bot:1369990018633830401> - Serveur hors ligne\n"
                "<a:dh_maintenance_bot:1369989917756624987> - Serveur en maintenance\n"
            ),
            inline=False
        )

        embed.set_footer(text="Dernière mise à jour automatique")
        return embed

    @tasks.loop(minutes=5)
    async def auto_update(self):
        try:
            if self.message:
                embed = await self.create_embed()
                await self.message.edit(embed=embed)
            else:
                await self.cog_load()
        except Exception as e:
            error_trace = traceback.format_exc()
            query = "INSERT INTO bot_crashes (error_type, error_message, stack_trace, cog_name) VALUES (%s, %s, %s, %s)"
            try:
                await Database.execute(query, ("TaskLoopError", str(e), error_trace, "KenerEmbed"))
            except:
                pass

    @commands.command(name="status_refresh")
    @commands.has_permissions(administrator=True)
    async def status_refresh(self, ctx):
        try:
            embed = await self.create_embed()
            if self.message:
                await self.message.edit(embed=embed)
                await ctx.send("✅ L'embed de statut a été actualisé avec succès !", delete_after=10)
            else:
                await self.cog_load()
                if self.message:
                    await ctx.send("⚠️ Le message était manquant mais a été recréé et actualisé.", delete_after=10)
                else:
                    await ctx.send("❌ Impossible de trouver ou de créer le message de statut.", delete_after=10)
        except Exception as e:
            await ctx.send(f"❌ Une erreur est survenue : {e}", delete_after=10)
        finally:
            try:
                await ctx.message.delete()
            except:
                pass

    @auto_update.before_loop
    async def before_auto(self):
        await self.bot.wait_until_ready()

def setup(bot: commands.Bot):
    bot.add_cog(KenerEmbed(bot))
    print("KenerEmbed cog loaded.")

def teardown(bot: commands.Bot):
    bot.remove_cog("KenerEmbed")
    print("KenerEmbed cog unloaded.")
