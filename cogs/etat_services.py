"""Salon Discord vivant pour l'etat public Kener."""
import asyncio
import logging
import json
import time
from datetime import datetime, timezone

import disnake
from disnake.ext import commands, tasks

from utils.config import cfg, cfg_id, module_actif
from utils.database import Database
from utils.kener import KenerClient


ETAT_TABLES = (
    """CREATE TABLE IF NOT EXISTS etat_messages (
        guild_id VARCHAR(64) NOT NULL, channel_id VARCHAR(64) NOT NULL,
        message_id VARCHAR(64) NOT NULL, PRIMARY KEY (guild_id, channel_id)
    );""",
    """CREATE TABLE IF NOT EXISTS etat_incidents (
        incident_id VARCHAR(255) NOT NULL, guild_id VARCHAR(64) NOT NULL,
        message_id VARCHAR(64), thread_id VARCHAR(64), incident_type VARCHAR(32),
        derniere_mise_a_jour TEXT, resolved INT DEFAULT 0,
        PRIMARY KEY (incident_id, guild_id)
    );""",
    """CREATE TABLE IF NOT EXISTS etat_rappels (
        incident_id VARCHAR(255) NOT NULL, user_id VARCHAR(64) NOT NULL,
        sent INT DEFAULT 0, PRIMARY KEY (incident_id, user_id)
    );""",
)
Database.register_tables(*ETAT_TABLES)

COULEURS = {"vert": 0x23A55A, "orange": 0xF0B232, "rouge": 0xF23F43, "bleu": 0x5865F2}
STATUTS_OK = {"UP", "ACTIVE", "OPERATIONAL", "OK"}
STATUTS_MAINTENANCE = {"MAINTENANCE", "UNDER_MAINTENANCE"}


def _etat_config(nom, defaut=None):
    return cfg(f"ETAT.{nom}", cfg(nom, defaut))


def _tag(monitor):
    return str(monitor.get("monitor_tag") or monitor.get("tag") or "")


def _services(snapshot):
    monitors = {_tag(monitor): monitor for monitor in snapshot.get("monitors", [])}
    points = snapshot.get("points", {})
    excluded = set(_etat_config("EXCLUDED_CATEGORIES", []))
    for page in snapshot.get("pages", []):
        title = page.get("page_title") or page.get("title") or "Services"
        if title in excluded:
            continue
        services = []
        for raw_monitor in page.get("monitors", []):
            tag = _tag(raw_monitor) if isinstance(raw_monitor, dict) else str(raw_monitor)
            monitor = monitors.get(tag, raw_monitor if isinstance(raw_monitor, dict) else {})
            point = points.get(tag) or {}
            status = str(point.get("status") or monitor.get("status") or "UNKNOWN").upper()
            services.append((monitor.get("name") or monitor.get("monitor_name") or tag, status))
        if services:
            yield title, services


def construire_embed_etat(snapshot, indisponible_depuis=None, mis_a_jour=None):
    """Construit l'embed pur, testable sans connexion Discord."""
    icons = _etat_config("STATUS_ICONS", {}) or {}
    pages = list(_services(snapshot))
    statuses = [status for _, services in pages for _, status in services]
    maintenance = any(status in STATUTS_MAINTENANCE for status in statuses) or any(
        _incident_type(incident) == "MAINTENANCE" and not _is_resolved(incident)
        for incident in snapshot.get("incidents", [])
    )
    perturbes = sum(status not in STATUTS_OK and status not in STATUTS_MAINTENANCE for status in statuses)
    if maintenance:
        title, color = "Maintenance en cours", COULEURS["bleu"]
    elif perturbes == 0:
        title, color = "Tous les services fonctionnent", COULEURS["vert"]
    elif perturbes == 1:
        title, color = "1 service perturbé, les autres fonctionnent", COULEURS["orange"]
    else:
        title, color = f"{perturbes} services perturbés", COULEURS["rouge"]
    lignes = []
    for page, services in pages:
        lignes.append(f"**{page}**")
        lignes.extend(f"{icons.get(status, icons.get('UNKNOWN', '❔'))} {name}" for name, status in services)
    lignes.append(f"Mis à jour <t:{int(mis_a_jour or time.time())}:R>. Historique complet sur status.dayhosting.fr")
    if indisponible_depuis:
        lignes.append(f"Page de statut injoignable depuis <t:{int(indisponible_depuis)}:R>")
    return disnake.Embed(title=title, description="\n".join(lignes), color=color)


def _incident_id(incident):
    return str(incident.get("id") or incident.get("_id") or incident.get("incident_id") or "")


def _incident_type(incident):
    return str(incident.get("incident_type") or incident.get("type") or "INCIDENT").upper()


def _is_resolved(incident):
    return str(incident.get("state") or incident.get("status") or "").upper() in {"RESOLVED", "COMPLETED", "FINISHED"}


def _updates(incident):
    values = incident.get("updates") or incident.get("incident_updates") or incident.get("history") or []
    return values if isinstance(values, list) else []


def _update_key(incident):
    return json.dumps(_updates(incident), sort_keys=True, default=str)


def _date_timestamp(value):
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        try:
            return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
        except ValueError:
            return None
    return None


def construire_embed_incident(incident):
    maintenance = _incident_type(incident) == "MAINTENANCE"
    resolved = _is_resolved(incident)
    title = incident.get("title") or "Incident en cours"
    if maintenance:
        state = str(incident.get("state") or incident.get("status") or "").upper()
        prefix = "Maintenance terminée" if resolved else ("Maintenance en cours" if state in {"IN_PROGRESS", "ACTIVE", "STARTED"} else "Maintenance prévue")
        color = COULEURS["vert"] if resolved else COULEURS["bleu"]
    else:
        prefix = f"Résolu : {title}" if resolved else title
        severity = str(incident.get("severity") or incident.get("impact_level") or "").upper()
        color = COULEURS["vert"] if resolved else (COULEURS["rouge"] if severity in {"CRITICAL", "HIGH"} else COULEURS["orange"])
    embed = disnake.Embed(title=f"{prefix}: {title}" if maintenance else prefix, color=color)
    impact = incident.get("impact") or incident.get("description") or "Information en cours de collecte."
    embed.add_field(name="Impact", value=str(impact)[:1024], inline=False)
    start = _date_timestamp(incident.get("started_at") or incident.get("created_at"))
    if start:
        embed.add_field(name="Depuis", value=f"<t:{start}:F> (<t:{start}:R>)", inline=False)
    if maintenance:
        end = _date_timestamp(incident.get("ends_at") or incident.get("scheduled_end"))
        if end:
            embed.add_field(name="Fin prévue", value=f"<t:{end}:F> (<t:{end}:R>)", inline=False)
        services = incident.get("monitors") or incident.get("services") or []
        names = [str(item.get("name") or item.get("monitor_tag") or item) if isinstance(item, dict) else str(item) for item in services]
        embed.add_field(name="Services touchés", value=", ".join(names)[:1024] or "Non précisés", inline=False)
    updates = _updates(incident)[-5:]
    if updates:
        chronology = []
        for update in updates:
            stamp = _date_timestamp(update.get("created_at") or update.get("date"))
            message = update.get("message") or update.get("content") or update.get("description") or "Mise à jour"
            chronology.append(f"{'<t:%s:t> ' % stamp if stamp else ''}{message}")
        embed.add_field(name="Chronologie", value="\n".join(chronology)[:1024], inline=False)
    return embed


async def role_incident(guild):
    """Rôle prévenu à chaque incident : par id (ETAT.ROLE_ALERTES), sinon par nom, sinon le bot le crée une fois.

    Rien n'est créé tant que le bot n'est pas lancé par Nicolas.
    """
    if guild is None:
        return None
    role = guild.get_role(cfg_id("ETAT.ROLE_ALERTES"))
    if role:
        return role
    nom = str(_etat_config("NOM_ROLE_ALERTES", "🚨 • Incident"))
    role = disnake.utils.get(guild.roles, name=nom)
    if role:
        return role
    try:
        return await guild.create_role(name=nom, mentionable=False, reason="Rôle des alertes d'incident (bouton du salon état des services)")
    except disnake.HTTPException:
        logging.exception("[Etat] création du rôle %s impossible", nom)
        return None


class EtatView(disnake.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog
        self.add_item(disnake.ui.Button(label="Page de statut", url="https://status.dayhosting.fr"))

    @disnake.ui.button(label="Me prévenir des incidents", style=disnake.ButtonStyle.secondary, custom_id="dh_etat_alertes")
    async def alertes(self, button, inter):
        role = await role_incident(inter.guild)
        if not role:
            return await inter.response.send_message("Le rôle d'alerte n'est pas configuré.", ephemeral=True)
        if role in inter.author.roles:
            await inter.author.remove_roles(role, reason="Alerte d'état désactivée")
            return await inter.response.send_message("Vous ne recevrez plus les alertes d'incident.", ephemeral=True)
        await inter.author.add_roles(role, reason="Alerte d'état activée")
        await inter.response.send_message("Vous recevrez les prochains incidents.", ephemeral=True)


class RappelMaintenanceView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @disnake.ui.button(label="Me rappeler 1 h avant", style=disnake.ButtonStyle.secondary, custom_id="dh_etat_rappel")
    async def rappel(self, button, inter):
        row = await Database.fetch_one("SELECT incident_id FROM etat_incidents WHERE message_id = %s", (str(inter.message.id),))
        if not row:
            return await inter.response.send_message("Maintenance introuvable.", ephemeral=True)
        exists = await Database.fetch_one(
            "SELECT incident_id FROM etat_rappels WHERE incident_id = %s AND user_id = %s",
            (row["incident_id"], str(inter.author.id)),
        )
        if not exists:
            await Database.execute(
                "INSERT INTO etat_rappels (incident_id, user_id) VALUES (%s, %s)",
                (row["incident_id"], str(inter.author.id)),
            )
        await inter.response.send_message("Rappel enregistré une heure avant la maintenance.", ephemeral=True)


class EtatServices(commands.Cog):
    def __init__(self, bot, client=None):
        self.bot = bot
        self.client = client or KenerClient(
            _etat_config("KENER_API_URL", ""), _etat_config("KENER_API_KEY", "")
        )
        self._dernier_snapshot = None
        self._signature = None
        self._snapshot_signature = None
        self._etat_mis_a_jour = None
        self._indisponible_depuis = None
        bot.add_view(EtatView(self))
        bot.add_view(RappelMaintenanceView())

    async def cog_load(self):
        await Database.ensure_tables(*ETAT_TABLES)
        if not self.rafraichissement.is_running():
            self.rafraichissement.start()
        if not self.rappels.is_running():
            self.rappels.start()

    def cog_unload(self):
        self.rafraichissement.cancel()
        self.rappels.cancel()
        asyncio.create_task(self.client.close())

    async def _salon(self):
        salon_id = cfg_id("ETAT.SALON_ID", cfg_id("CHANNEL_ID"))
        return self.bot.get_channel(salon_id) if salon_id else None

    async def _message_etat(self, salon):
        row = await Database.fetch_one("SELECT message_id FROM etat_messages WHERE channel_id = %s", (str(salon.id),))
        if row:
            try:
                return await salon.fetch_message(int(row["message_id"]))
            except disnake.NotFound:
                return None
            # Autre erreur Discord passagère : surtout ne pas reposter un second message d'état.
            except disnake.HTTPException:
                return False
        return None

    async def rafraichir_etat(self, force=False):
        salon = await self._salon()
        if not salon:
            return False
        snapshot = await self.client.snapshot()
        if snapshot is not None:
            snapshot_signature = json.dumps(snapshot, sort_keys=True, default=str)
            if snapshot_signature != self._snapshot_signature:
                self._etat_mis_a_jour = int(time.time())
                self._snapshot_signature = snapshot_signature
            self._dernier_snapshot = snapshot
            self._indisponible_depuis = None
        elif self._dernier_snapshot is None:
            return False
        else:
            self._indisponible_depuis = self._indisponible_depuis or int(time.time())
        embed = construire_embed_etat(self._dernier_snapshot, self._indisponible_depuis, self._etat_mis_a_jour)
        signature = json.dumps(embed.to_dict(), sort_keys=True, default=str)
        message = await self._message_etat(salon)
        if message is False:
            return False
        if message is None:
            message = await salon.send(embed=embed, view=EtatView(self))
            guild_id = str(getattr(salon.guild, "id", 0))
            saved = await Database.fetch_one(
                "SELECT message_id FROM etat_messages WHERE guild_id = %s AND channel_id = %s",
                (guild_id, str(salon.id)),
            )
            if saved:
                await Database.execute(
                    "UPDATE etat_messages SET message_id = %s WHERE guild_id = %s AND channel_id = %s",
                    (str(message.id), guild_id, str(salon.id)),
                )
            else:
                await Database.execute(
                    "INSERT INTO etat_messages (guild_id, channel_id, message_id) VALUES (%s, %s, %s)",
                    (guild_id, str(salon.id), str(message.id)),
                )
        elif force or signature != self._signature:
            await message.edit(embed=embed, view=EtatView(self))
        self._signature = signature
        if snapshot is not None:
            await self.synchroniser_incidents(salon, snapshot.get("incidents", []))
        return True

    async def synchroniser_incidents(self, salon, incidents):
        guild_id = str(getattr(salon.guild, "id", 0))
        for incident in incidents:
            incident_id = _incident_id(incident)
            if not incident_id:
                continue
            current_key = _update_key(incident)
            row = await Database.fetch_one("SELECT * FROM etat_incidents WHERE incident_id = %s AND guild_id = %s", (incident_id, guild_id))
            maintenance = _incident_type(incident) == "MAINTENANCE"
            view = RappelMaintenanceView() if maintenance and not _is_resolved(incident) else None
            if not row:
                if _is_resolved(incident):
                    continue
                role = None if maintenance else await role_incident(getattr(salon, "guild", None))
                content = role.mention if role else None
                message = await salon.send(content=content, embed=construire_embed_incident(incident), view=view)
                thread = None
                if not maintenance:
                    thread = await message.create_thread(name=f"Suivi : {(incident.get('title') or 'incident')[:80]}")
                await Database.execute(
                    "INSERT INTO etat_incidents (incident_id, guild_id, message_id, thread_id, incident_type, derniere_mise_a_jour, resolved) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (incident_id, guild_id, str(message.id), str(getattr(thread, "id", "")), _incident_type(incident), current_key, int(_is_resolved(incident))),
                )
                continue
            message = await salon.fetch_message(int(row["message_id"]))
            if row.get("derniere_mise_a_jour") != current_key:
                await message.edit(embed=construire_embed_incident(incident), view=view)
                if row.get("thread_id"):
                    thread = self.bot.get_channel(int(row["thread_id"]))
                    if thread:
                        last = _updates(incident)[-1] if _updates(incident) else {}
                        await thread.send(last.get("message") or last.get("content") or "Mise à jour de l'incident.")
                await Database.execute("UPDATE etat_incidents SET derniere_mise_a_jour = %s WHERE incident_id = %s AND guild_id = %s", (current_key, incident_id, guild_id))
            if _is_resolved(incident) and not row.get("resolved"):
                if row.get("thread_id"):
                    thread = self.bot.get_channel(int(row["thread_id"]))
                    if thread:
                        await thread.send("Incident résolu.")
                        await thread.edit(archived=True)
                await Database.execute("UPDATE etat_incidents SET resolved = 1 WHERE incident_id = %s AND guild_id = %s", (incident_id, guild_id))

    async def envoyer_rappels(self):
        if not self._dernier_snapshot:
            return
        incidents = {_incident_id(incident): incident for incident in self._dernier_snapshot.get("incidents", [])}
        for row in await Database.fetch_all("SELECT * FROM etat_rappels WHERE sent = 0"):
            incident = incidents.get(row["incident_id"])
            start = _date_timestamp(incident.get("started_at") or incident.get("scheduled_start")) if incident else None
            if not start or not (start - 3600 <= time.time() <= start):
                continue
            user = self.bot.get_user(int(row["user_id"]))
            if not user:
                continue
            try:
                await user.send(f"Rappel : la maintenance « {incident.get('title', 'prévue')} » commence dans une heure.")
            except disnake.HTTPException:
                continue
            await Database.execute("UPDATE etat_rappels SET sent = 1 WHERE incident_id = %s AND user_id = %s", (row["incident_id"], row["user_id"]))

    @tasks.loop(minutes=1)
    async def rafraichissement(self):
        # Une exception non attrapée arrêterait la boucle pour de bon.
        if not module_actif("ETAT"):
            return
        try:
            await self.rafraichir_etat()
        except Exception:
            logging.exception("[Etat] rafraîchissement en échec")

    @rafraichissement.before_loop
    async def avant_rafraichissement(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=1)
    async def rappels(self):
        if not module_actif("ETAT"):
            return
        try:
            await self.envoyer_rappels()
        except Exception:
            logging.exception("[Etat] rappels en échec")

    @rappels.before_loop
    async def avant_rappels(self):
        await self.bot.wait_until_ready()

    @commands.slash_command(name="etat", description="État des services DayHosting", default_member_permissions=disnake.Permissions(manage_guild=True))
    async def etat(self, inter):
        pass

    @etat.sub_command(name="rafraichir", description="Forcer l'actualisation de l'état")
    @commands.has_permissions(manage_guild=True)
    async def etat_rafraichir(self, inter):
        result = await self.rafraichir_etat(force=True)
        await inter.response.send_message("État actualisé." if result else "Kener est injoignable et aucun état n'est encore disponible.", ephemeral=True)


def setup(bot):
    bot.add_cog(EtatServices(bot))
