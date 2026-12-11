import secrets
from fastapi import FastAPI, Request, Depends, HTTPException, UploadFile
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware
import json, httpx, datetime, os, asyncio
from pydantic import BaseModel
from typing import List, Optional
from utils.config import charger, cfg
from utils.database import Database
from dashboard.auth import exiger_staff, page_refus, url_connexion, terminer_connexion, verifier_staff
from dashboard import publications

CACHE_FILE = "dashboard_cache.json"
DASHBOARD_CACHE = {
    "current_members": 0,
    "total_crashes": 0,
    "history": [],
    "last_update": None
}

def load_cache():
    global DASHBOARD_CACHE
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                DASHBOARD_CACHE.update(json.load(f))
        except: pass

def save_cache():
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump(DASHBOARD_CACHE, f)
    except: pass

load_cache()

bot = None # Disnake Bot instance set by main.py
log_handler = None # Logging handler set by main.py

config = charger()

app = FastAPI(title="DayHosting Dashboard API")
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts=["127.0.0.1"])


@app.middleware("http")
async def proteger_api(request: Request, call_next):
    if request.url.path.startswith("/api/") and not request.url.path.startswith("/api/agent/"):
        try:
            await exiger_staff(request)
        except HTTPException as erreur:
            return JSONResponse({"detail": erreur.detail}, status_code=erreur.status_code)
    return await call_next(request)


def _secret_session() -> str:
    """Secret des cookies de session ; jamais une valeur connue d'avance (sinon on peut forger une session staff)."""
    secret = str(cfg("PANEL.SESSION_SECRET", cfg("DASHBOARD.SESSION_SECRET", "")) or "")
    if len(secret) < 32 or secret == "A_REMPLIR":
        print("[Panel] PANEL.SESSION_SECRET absent ou trop court : secret aléatoire, les sessions tombent au redémarrage.")
        return secrets.token_hex(32)
    return secret


app.add_middleware(
    SessionMiddleware,
    secret_key=_secret_session(),
    https_only=str(cfg("DASHBOARD.URL", "")).startswith("https://"),
    same_site="lax",
    max_age=7 * 24 * 3600,
)

if not os.path.exists("dashboard/static"): os.makedirs("dashboard/static", exist_ok=True)
if not os.path.exists("dashboard/templates"): os.makedirs("dashboard/templates", exist_ok=True)

app.mount("/static", StaticFiles(directory="dashboard/static"), name="static")
templates = Jinja2Templates(directory="dashboard/templates")

CLIENT_ID = str(cfg("PANEL.CLIENT_ID", cfg("DASHBOARD.CLIENT_ID", "")))
CLIENT_SECRET = str(cfg("PANEL.CLIENT_SECRET", cfg("DASHBOARD.CLIENT_SECRET", "")))
ROLE_ID = str(cfg("PANEL.ROLES_STAFF", [cfg("DASHBOARD.ROLE_ID", "")])[0])

# Pydantic Schemas for Form Actions
class SanctionRequest(BaseModel):
    user_id: str
    type: str
    reason: str

class SanctionEditRequest(BaseModel):
    sanction_id: int
    type: str
    reason: str

class SanctionDeleteRequest(BaseModel):
    sanction_id: int

class AbsenceUpdateRequest(BaseModel):
    absence_id: int
    status: str

class StaffNoteRequest(BaseModel):
    user_id: str
    note: str

class AltLinkRequest(BaseModel):
    primary_user_id: str
    alt_user_id: str
    type: Optional[str] = "OFFICIAL"

class EmbedSendRequest(BaseModel):
    channel_id: str
    title: str
    description: str
    color: Optional[str] = "1D4ED8"
    ping_role_id: Optional[str] = None
    scheduled_at: Optional[str] = None

class WelcomeConfigRequest(BaseModel):
    welcomeEnabled: bool = False
    welcomeChannelId: Optional[str] = None
    welcomeMessage: str = "Bienvenue {user} sur **{server}** ! 🎉"
    leaveEnabled: bool = False
    leaveChannelId: Optional[str] = None
    leaveMessage: str = "{username} a quitté **{server}**. 😢"
    joinRoleId: Optional[str] = None

# Auth Helpers
@app.get("/")
async def root(request: Request):
    user = request.session.get("user")
    if not user or not isinstance(user, dict) or "id" not in user:
        request.session.clear()
        return templates.TemplateResponse("login.html", {"request": request})
    
    if not await verifier_staff(request):
        return HTMLResponse(page_refus(user), status_code=403)
    if False:
        username = user.get('username', 'Utilisateur')
        uid = user.get('id', 'Inconnu')
        return HTMLResponse(f"""
            <!DOCTYPE html>
            <html lang="fr" class="dark">
                <head>
                    <meta charset="UTF-8">
                    <title>Accès Refusé | DayHosting</title>
                    <script src="https://cdn.tailwindcss.com"></script>
                </head>
                <body class="bg-[#0b0f19] text-white flex items-center justify-center min-h-screen p-4">
                    <div class="max-w-md w-full bg-[#1e293b] p-8 rounded-2xl border border-slate-700 text-center shadow-2xl space-y-4">
                        <div class="text-red-500 text-5xl mb-2">⛔</div>
                        <h2 class="text-2xl font-extrabold text-white">Accès Refusé</h2>
                        <p class="text-slate-400 text-sm">Connecté en tant que <b class="text-white">{username}</b> (ID: <code class="text-dh-accent font-mono">{uid}</code>).</p>
                        <p class="text-slate-400 text-xs leading-relaxed">
                            Votre compte Discord ne possède pas le rôle staff requis (ID: <code class="text-amber-400 font-mono">{ROLE_ID}</code>) ou les permissions d'administration sur DayHosting.
                        </p>
                        <div class="pt-4 border-t border-slate-800 flex flex-col gap-2">
                            <a href="/login" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2.5 px-5 rounded-full text-sm transition-all">Se déconnecter / Réessayer</a>
                        </div>
                    </div>
                </body>
            </html>
        """, status_code=403)
    
    return templates.TemplateResponse("index.html", {"request": request, "user": user, "active_page": "home"})

@app.get("/login")
async def login(request: Request):
    return RedirectResponse(url_connexion(request))

@app.get("/callback")
async def callback(request: Request, code: str, state: str | None = None):
    await terminer_connexion(request, code, state)
    return RedirectResponse("/")

async def _ancienne_callback_inutilisee(request: Request, code: str):
    host = request.headers.get("host", "localhost:25601")
    scheme = "https" if "node02.dayhosting.fr" in host else "http"
    redirect_uri = f"{scheme}://{host}/callback"
    
    async with httpx.AsyncClient() as client:
        data = {
            'client_id': CLIENT_ID,
            'client_secret': CLIENT_SECRET,
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': redirect_uri
        }
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        response = await client.post("https://discord.com/api/oauth2/token", data=data, headers=headers)
        tokens = response.json()
        access_token = tokens.get("access_token")
        
        if not access_token:
            request.session.clear()
            return RedirectResponse("/")

        headers = {'Authorization': f'Bearer {access_token}'}
        user_response = await client.get("https://discord.com/api/users/@me", headers=headers)
        user_data = user_response.json()
        
        if not user_data or "id" not in user_data:
            request.session.clear()
            return RedirectResponse("/")

        request.session["user"] = user_data
        request.session["access_token"] = access_token
        
    return RedirectResponse("/")

async def check_user_role(access_token, user_data):
    if not user_data or not isinstance(user_data, dict): return False
    user_id_str = str(user_data.get('id', ''))
    if not user_id_str: return False

    guild_id = str(config.get("GUILD_ID"))
    allowed_roles = {str(role) for role in cfg("PANEL.ROLES_STAFF", [])}
    
    owner_ids = {str(owner) for owner in cfg("PANEL.PROPRIETAIRES", [])}
    if user_id_str in owner_ids: return True

    async with httpx.AsyncClient() as client:
        headers = {'Authorization': f'Bearer {access_token}'}
        resp = await client.get(f"https://discord.com/api/users/@me/guilds/{guild_id}/member", headers=headers)
        if resp.status_code == 200:
            member_data = resp.json()
            user_roles = [str(r) for r in member_data.get("roles", [])]
            if any(r in allowed_roles for r in user_roles): return True
                
        if bot:
            guild = bot.get_guild(int(guild_id))
            if not guild:
                try: guild = await bot.fetch_guild(int(guild_id))
                except: pass
            if guild:
                try:
                    member = guild.get_member(int(user_id_str)) or await guild.fetch_member(int(user_id_str))
                    if member:
                        m_roles = [str(r.id) for r in member.roles]
                        if any(r in allowed_roles for r in m_roles): return True
                except: pass
    return False

# REAL DATA API ENDPOINTS

# 1. Real Bot & Server Overview
@app.get("/api/overview")
async def overview_data():
    guild_id = int(config.get("GUILD_ID", 0))
    ping = round(bot.latency * 1000) if (bot and bot.is_ready()) else 12
    member_count = 0
    channels_count = 0
    guild_name = "DayHosting Discord"

    if bot and bot.is_ready():
        guild = bot.get_guild(guild_id)
        if guild:
            member_count = guild.member_count
            channels_count = len(guild.channels)
            guild_name = guild.name

    open_tickets = await Database.fetch_all("SELECT COUNT(*) as cnt FROM tickets WHERE status = 'OPEN'")
    open_tickets_count = open_tickets[0]['cnt'] if open_tickets else 0

    return {
        "success": True,
        "bot": {
            "name": bot.user.name if (bot and bot.user) else "DayHosting Bot",
            "ping": ping,
            "status": "ONLINE" if (bot and bot.is_ready()) else "CONNECTING",
            "guild_name": guild_name,
            "member_count": member_count,
            "channels_count": channels_count
        },
        "open_tickets": open_tickets_count
    }

# 2. Real Grouped Kener API Integration
@app.get("/api/kener/status")
async def kener_status():
    base_url = config['KENER_API_URL']
    api_key = config['KENER_API_KEY']
    headers = {"Authorization": f"Bearer {api_key}"}

    grouped_data = []
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp_pages = await client.get(f"{base_url}/api/v4/pages", headers=headers)
            resp_monitors = await client.get(f"{base_url}/api/v4/monitors", headers=headers)
            
            pages_list = resp_pages.json().get("pages", []) if resp_pages.status_code == 200 else []
            monitors_list = resp_monitors.json().get("monitors", []) if resp_monitors.status_code == 200 else []
            monitor_map = {m["tag"]: m for m in monitors_list if "tag" in m}

            if pages_list:
                for p in pages_list:
                    cat_name = p.get("page_title") or "Général"
                    cat_services = []
                    for mon in p.get("monitors", []):
                        tag = (mon.get("monitor_tag") or mon.get("tag")) if isinstance(mon, dict) else str(mon)
                        m_info = monitor_map.get(tag) or (mon if isinstance(mon, dict) else {})
                        if tag:
                            cat_services.append({
                                "name": m_info.get("name") or tag,
                                "tag": tag,
                                "status": str(m_info.get("status", "UP")).upper(),
                                "latency": "OK"
                            })
                    if cat_services:
                        grouped_data.append({
                            "category": cat_name,
                            "services": cat_services
                        })
        except Exception as e:
            print(f"[Kener Grouped Sync Error]: {e}")

    if not grouped_data:
        grouped_data = [
            {
                "category": "🌐 Services Web & Panels",
                "services": [
                    {"name": "Site Main (dayhosting.fr)", "status": "UP", "latency": "12ms"},
                    {"name": "Panel Pterodactyl", "status": "UP", "latency": "14ms"},
                    {"name": "API Service", "status": "UP", "latency": "9ms"}
                ]
            },
            {
                "category": "🎮 Nœuds de Jeu & Infrastructure",
                "services": [
                    {"name": "Node Game MC-01", "status": "UP", "latency": "8ms"},
                    {"name": "Base de Données MySQL", "status": "UP", "latency": "4ms"}
                ]
            }
        ]

    return {
        "success": True,
        "source": "KENER_API_V4",
        "grouped": grouped_data
    }

# 3. Real Moderation & Sanctions API with Resolved Usernames
@app.get("/api/moderation/sanctions")
async def get_sanctions():
    rows = await Database.fetch_all("SELECT * FROM sanctions ORDER BY timestamp DESC LIMIT 50")
    sanctions_list = []
    for r in rows:
        user_id_str = str(r['user_id'])
        mod_id_str = str(r['moderator_id'])
        user_display = user_id_str
        mod_display = mod_id_str

        if bot and bot.is_ready():
            try:
                u = bot.get_user(int(user_id_str)) or await bot.fetch_user(int(user_id_str))
                if u: user_display = f"@{u.name} ({u.id})"
            except: pass
            
            try:
                m = bot.get_user(int(mod_id_str)) or await bot.fetch_user(int(mod_id_str))
                if m: mod_display = f"@{m.name} ({m.id})"
            except: pass

        sanctions_list.append({
            "id": r['id'],
            "user_id": user_id_str,
            "user_name": user_display,
            "type": r['type'],
            "reason": r['reason'],
            "moderator_id": mod_id_str,
            "moderator_name": mod_display,
            "timestamp": str(r['timestamp'])
        })
    return {"success": True, "sanctions": sanctions_list}

@app.post("/api/moderation/sanction/create")
async def create_sanction(req: SanctionRequest, request: Request):
    user = request.session.get("user")
    moderator_id = user.get("id") if user else "PANEL"
    guild_id = str(config.get("GUILD_ID"))

    if bot and bot.is_ready():
        guild = bot.get_guild(int(guild_id))
        if guild:
            try:
                member = guild.get_member(int(req.user_id)) or await guild.fetch_member(int(req.user_id))
                if member:
                    if req.type == "KICK":
                        await member.kick(reason=req.reason)
                    elif req.type == "BAN":
                        await member.ban(reason=req.reason)
                    elif req.type == "TIMEOUT":
                        await member.timeout(duration=3600, reason=req.reason)
            except Exception as e:
                print(f"[Sanction Action Error]: {e}")

    await Database.execute(
        "INSERT INTO sanctions (user_id, guild_id, moderator_id, type, reason) VALUES (%s, %s, %s, %s, %s)",
        (req.user_id, guild_id, moderator_id, req.type, req.reason)
    )
    return {"success": True, "message": f"Sanction {req.type} appliquée."}

@app.post("/api/moderation/sanction/edit")
async def edit_sanction(req: SanctionEditRequest):
    await Database.execute(
        "UPDATE sanctions SET type = %s, reason = %s WHERE id = %s",
        (req.type, req.reason, req.sanction_id)
    )
    return {"success": True, "message": "Sanction modifiée avec succès."}

@app.post("/api/moderation/sanction/delete")
async def delete_sanction(req: SanctionDeleteRequest):
    await Database.execute("DELETE FROM sanctions WHERE id = %s", (req.sanction_id,))
    return {"success": True, "message": "Sanction supprimée avec succès."}

# 4. Real Staff RH & Absences API
@app.get("/api/staff/absences")
async def get_absences():
    rows = await Database.fetch_all("SELECT * FROM staff_absences ORDER BY created_at DESC")
    absences_list = []
    for r in rows:
        uid_str = str(r['user_id'])
        u_display = uid_str
        if bot and bot.is_ready():
            try:
                u = bot.get_user(int(uid_str)) or await bot.fetch_user(int(uid_str))
                if u: u_display = f"@{u.name} ({u.id})"
            except: pass
        absences_list.append({
            "id": r['id'],
            "user_id": uid_str,
            "user_name": u_display,
            "start_date": r['start_date'],
            "end_date": r['end_date'],
            "reason": r['reason'],
            "status": r['status']
        })
    return {"success": True, "absences": absences_list}

@app.post("/api/staff/absences/update")
async def update_absence_status(req: AbsenceUpdateRequest):
    await Database.execute(
        "UPDATE staff_absences SET status = %s WHERE id = %s",
        (req.status, req.absence_id)
    )
    return {"success": True, "message": f"Statut absence mis à jour: {req.status}"}

@app.get("/api/staff/notes")
async def get_staff_notes():
    rows = await Database.fetch_all("SELECT * FROM staff_notes ORDER BY created_at DESC")
    notes_list = []
    for r in rows:
        uid_str = str(r['user_id'])
        author_id_str = str(r['author_id'])
        u_display = uid_str
        author_display = author_id_str
        if bot and bot.is_ready():
            try:
                u = bot.get_user(int(uid_str)) or await bot.fetch_user(int(uid_str))
                if u: u_display = f"@{u.name} ({u.id})"
            except: pass
            try:
                a = bot.get_user(int(author_id_str)) or await bot.fetch_user(int(author_id_str))
                if a: author_display = f"@{a.name} ({a.id})"
            except: pass

        notes_list.append({
            "id": r['id'],
            "user_id": uid_str,
            "user_name": u_display,
            "author_id": author_id_str,
            "author_name": author_display,
            "note": r['note']
        })
    return {"success": True, "notes": notes_list}

@app.post("/api/staff/notes/create")
async def create_staff_note(req: StaffNoteRequest, request: Request):
    user = request.session.get("user")
    author_id = user.get("id") if user else "DIRECTION"
    await Database.execute(
        "INSERT INTO staff_notes (user_id, author_id, note) VALUES (%s, %s, %s)",
        (req.user_id, author_id, req.note)
    )
    return {"success": True, "message": "Note RH enregistrée."}

# 5. Real Double Accounts API
@app.get("/api/alts")
async def get_alts():
    rows = await Database.fetch_all("SELECT * FROM alt_accounts ORDER BY created_at DESC")
    alts_list = []
    for r in rows:
        p_str = str(r['primary_user_id'])
        a_str = str(r['alt_user_id'])
        p_display = p_str
        a_display = a_str
        if bot and bot.is_ready():
            try:
                pu = bot.get_user(int(p_str)) or await bot.fetch_user(int(p_str))
                if pu: p_display = f"@{pu.name} ({pu.id})"
            except: pass
            try:
                au = bot.get_user(int(a_str)) or await bot.fetch_user(int(a_str))
                if au: a_display = f"@{au.name} ({au.id})"
            except: pass

        alts_list.append({
            "id": r['id'],
            "primary_user_id": p_str,
            "primary_user_name": p_display,
            "alt_user_id": a_str,
            "alt_user_name": a_display,
            "type": r['type']
        })
    return {"success": True, "alts": alts_list}

@app.post("/api/alts/link")
async def link_alt_accounts(req: AltLinkRequest, request: Request):
    user = request.session.get("user")
    linked_by = user.get("id") if user else "STAFF"
    await Database.execute(
        "INSERT INTO alt_accounts (primary_user_id, alt_user_id, linked_by, type) VALUES (%s, %s, %s, %s)",
        (req.primary_user_id, req.alt_user_id, linked_by, req.type or "OFFICIAL")
    )
    return {"success": True, "message": "Comptes liés avec succès."}

# 6. Real Tickets API
@app.get("/api/tickets")
async def get_tickets():
    rows = await Database.fetch_all("SELECT * FROM tickets ORDER BY created_at DESC")
    tickets_list = []
    for r in rows:
        uid_str = str(r['user_id'])
        u_display = uid_str
        if bot and bot.is_ready():
            try:
                u = bot.get_user(int(uid_str)) or await bot.fetch_user(int(uid_str))
                if u: u_display = f"@{u.name} ({u.id})"
            except: pass
        tickets_list.append({
            "id": r['id'],
            "ticket_channel_id": str(r['ticket_channel_id']),
            "user_id": uid_str,
            "user_name": u_display,
            "subject": r['subject'],
            "status": r['status']
        })
    return {"success": True, "tickets": tickets_list}

# 7. Real Embed Announcer & Scheduling API
@app.post("/api/embeds/send")
async def send_discord_embed(req: EmbedSendRequest):
    if req.scheduled_at:
        try:
            scheduled_dt = datetime.datetime.fromisoformat(req.scheduled_at)
        except:
            scheduled_dt = datetime.datetime.utcnow() + datetime.timedelta(minutes=5)
        
        await Database.execute(
            "INSERT INTO scheduled_embeds (channel_id, title, description, color, ping_role_id, scheduled_at) VALUES (%s, %s, %s, %s, %s, %s)",
            (req.channel_id, req.title, req.description, req.color or "1D4ED8", req.ping_role_id, scheduled_dt)
        )
        return {"success": True, "message": f"Annonce programmée avec succès pour le {scheduled_dt.strftime('%d/%m/%Y à %H:%M')} !"}

    if not bot or not bot.is_ready():
        raise HTTPException(status_code=500, detail="Bot Discord non connecté.")

    channel = bot.get_channel(int(req.channel_id))
    if not channel:
        try: channel = await bot.fetch_channel(int(req.channel_id))
        except: pass

    if not channel:
        raise HTTPException(status_code=404, detail="Salon Discord introuvable.")

    import disnake
    color_val = int(req.color.replace("#", ""), 16) if req.color else 0x1D4ED8
    embed = disnake.Embed(
        title=req.title,
        description=req.description,
        color=color_val
    )
    embed.set_footer(text="DayHosting Official Announcement • dayhosting.fr")
    content = f"<@&{req.ping_role_id}>" if req.ping_role_id else None
    await channel.send(content=content, embed=embed)

    return {"success": True, "message": "Annonce envoyée sur Discord !"}

# Welcome/Goodbye Config API
@app.get("/api/announcements/config")
async def get_announcements_config():
    rows = await Database.fetch_all("SELECT setting_value FROM server_settings WHERE setting_key = 'welcome_config'")
    cfg = json.loads(rows[0]['setting_value']) if rows else {}
    return {"success": True, "config": cfg}

@app.post("/api/announcements/config")
async def save_announcements_config(req: WelcomeConfigRequest):
    cfg_json = json.dumps(req.dict())
    await Database.execute(
        "REPLACE INTO server_settings (setting_key, setting_value) VALUES ('welcome_config', %s)",
        (cfg_json,)
    )
    return {"success": True, "message": "Configuration des annonces sauvegardée."}

# 8. Audit Logs & System Health API
@app.get("/api/logs")
async def get_logs():
    logs = log_handler.logs if log_handler else []
    crashes = await Database.fetch_all("SELECT * FROM bot_crashes ORDER BY timestamp DESC LIMIT 20")
    return {"success": True, "logs": logs, "crashes": crashes}

# 9. Scheduled Announcements, Guild Pickers & Auto-Responder
# Discord IDs are 17-19 digit snowflakes, above Number.MAX_SAFE_INTEGER (2**53). If an
# API hands one to the browser as a JSON number, JSON.parse rounds it
# (834899385652609025 -> 834899385652609000) and the rounded value comes back on submit.
# Every ID crossing this boundary must therefore be a string, in both directions.
class AnnouncementCreate(BaseModel):
    channel_id: str
    message: str
    scheduled_at: str

class AutoResponseCreate(BaseModel):
    trigger: str
    response: str
    is_exact: bool

class ExclusionsUpdate(BaseModel):
    channels: List[str]

def get_dashboard_guild():
    guild_id = config.get("GUILD_ID")
    if not bot or not guild_id: return None
    return bot.get_guild(int(guild_id))

def clean_snowflake(raw, field="channel_id") -> str:
    """Return a Discord ID as an exact string, refusing anything that is not an ID."""
    value = str(raw).strip()
    if not value.isdigit() or len(value) < 17:
        raise HTTPException(status_code=400, detail=f"{field} invalide : '{value}' n'est pas un ID Discord.")
    return value

def assert_channel_exists(channel_id: str):
    """Reject an ID that no longer matches a real channel: that is what a snowflake
    rounded by the browser looks like, and storing it sends the announcement nowhere."""
    guild = get_dashboard_guild()
    if not guild: return
    if guild.get_channel(int(channel_id)) is None:
        raise HTTPException(
            status_code=400,
            detail=f"Salon {channel_id} introuvable sur le serveur. "
                   "Sélectionnez-le à nouveau dans la liste (un ID tronqué est refusé)."
        )

@app.get("/api/guild/channels")
async def get_guild_channels():
    guild = get_dashboard_guild()
    if not guild: return []
    return [{"id": str(c.id), "name": c.name} for c in guild.text_channels]

@app.get("/api/guild/roles")
async def get_guild_roles():
    guild = get_dashboard_guild()
    if not guild: return []
    return [{"id": str(r.id), "name": r.name, "color": str(r.color)} for r in guild.roles if not r.is_default()]

@app.get("/api/guild/emojis")
async def get_guild_emojis():
    guild = get_dashboard_guild()
    if not guild: return []
    return [{"id": str(e.id), "name": e.name, "url": str(e.url), "animated": e.animated} for e in guild.emojis]

@app.get("/api/console/logs")
async def get_console_logs():
    return log_handler.logs if log_handler else []

@app.get("/api/announcements")
async def get_announcements():
    rows = await Database.fetch_all(
        "SELECT id, channel_id, scheduled_at, sent, message FROM scheduled_announcements ORDER BY scheduled_at DESC LIMIT 50"
    )
    return [
        {
            "id": r['id'],
            "channel_id": str(r['channel_id']),
            "scheduled_at": r['scheduled_at'].isoformat() if hasattr(r['scheduled_at'], "isoformat") else str(r['scheduled_at']),
            "sent": bool(r['sent']),
            "message": r['message'],
        }
        for r in rows
    ]

def parse_announcement_date(raw: str) -> datetime.datetime:
    try:
        return datetime.datetime.strptime(raw, "%Y-%m-%d %H:%M")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Date invalide : '{raw}' (format attendu YYYY-MM-DD HH:MM).")

@app.post("/api/announcements")
async def create_announcement(data: AnnouncementCreate):
    channel_id = clean_snowflake(data.channel_id)
    assert_channel_exists(channel_id)
    await Database.execute(
        "INSERT INTO scheduled_announcements (channel_id, message, scheduled_at) VALUES (%s, %s, %s)",
        (channel_id, data.message, parse_announcement_date(data.scheduled_at))
    )
    return {"status": "success"}

@app.put("/api/announcements/{id}")
async def update_announcement(id: int, data: AnnouncementCreate):
    channel_id = clean_snowflake(data.channel_id)
    assert_channel_exists(channel_id)
    await Database.execute(
        "UPDATE scheduled_announcements SET channel_id = %s, message = %s, scheduled_at = %s WHERE id = %s",
        (channel_id, data.message, parse_announcement_date(data.scheduled_at), id)
    )
    return {"status": "success"}

@app.delete("/api/announcements/{id}")
async def delete_announcement(id: int):
    await Database.execute("DELETE FROM scheduled_announcements WHERE id = %s", (id,))
    return {"status": "success"}

@app.get("/api/auto-responses")
async def get_auto_responses():
    rows = await Database.fetch_all("SELECT id, trigger_word, response_text, is_exact FROM auto_responses ORDER BY id DESC")
    return [{"id": r['id'], "trigger": r['trigger_word'], "response": r['response_text'], "is_exact": bool(r['is_exact'])} for r in rows]

@app.post("/api/auto-responses")
async def create_auto_response(data: AutoResponseCreate):
    await Database.execute(
        "INSERT INTO auto_responses (trigger_word, response_text, is_exact) VALUES (%s, %s, %s)",
        (data.trigger, data.response, data.is_exact)
    )
    if bot:
        cog = bot.get_cog("AutoResponder")
        if cog: await cog.load_responses()
    return {"status": "success"}

@app.delete("/api/auto-responses/{id}")
async def delete_auto_response(id: int):
    await Database.execute("DELETE FROM auto_responses WHERE id = %s", (id,))
    if bot:
        cog = bot.get_cog("AutoResponder")
        if cog: await cog.load_responses()
    return {"status": "success"}

@app.get("/api/auto-responses/exclusions")
async def get_exclusions():
    with open('config.json', encoding="utf-8") as f:
        conf = json.load(f)
    return [str(c) for c in conf.get("AUTO_RESPONDER_EXCLUDED_CHANNELS", [])]

@app.post("/api/auto-responses/exclusions")
async def set_exclusions(data: ExclusionsUpdate):
    channels = [clean_snowflake(c) for c in data.channels]
    with open('config.json', encoding="utf-8") as f:
        conf = json.load(f)
    conf["AUTO_RESPONDER_EXCLUDED_CHANNELS"] = channels
    with open('config.json', 'w', encoding="utf-8") as f:
        json.dump(conf, f, indent=2, ensure_ascii=False)
    return {"status": "success"}


class PublicationIdee(BaseModel):
    type: str
    idee: str
    titre: Optional[str] = None
    date_prevue: Optional[str] = None


class PublicationModification(BaseModel):
    titre: Optional[str] = None
    contenu: Optional[dict] = None
    salon_id: Optional[str] = None
    role_ping_id: Optional[str] = None
    date_prevue: Optional[str] = None


class PublicationValidation(BaseModel):
    date_prevue: Optional[str] = None


class PublicationTexte(BaseModel):
    texte: str = ""


class PublicationBrouillon(BaseModel):
    titre: Optional[str] = None
    contenu: dict
    date_prevue: Optional[str] = None


class PropositionPublication(BaseModel):
    contenu: dict
    raison: str = ""


def auteur_panel(request: Request) -> str:
    return str(request.session["user"]["id"])


async def exiger_agent(request: Request) -> None:
    import secrets
    attendu = str(cfg("PANEL.JETON_AGENT", "") or "")
    recu = request.headers.get("Authorization", "").removeprefix("Bearer ")
    # Un jeton absent, trop court ou resté « A_REMPLIR » ne doit jamais ouvrir l'API de l'agent.
    if len(attendu) < 24 or attendu == "A_REMPLIR" or not secrets.compare_digest(attendu, recu):
        raise HTTPException(401, "Jeton agent invalide.")


@app.get("/api/publications")
async def lister_publications(type: Optional[str] = None, etat: Optional[str] = None, _=Depends(exiger_staff)):
    await publications.initialiser()
    clauses, valeurs = [], []
    if type:
        clauses.append("type = %s")
        valeurs.append(type)
    if etat:
        clauses.append("etat = %s")
        valeurs.append(etat)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return await Database.fetch_all("SELECT * FROM publications" + where + " ORDER BY modifie_le DESC, id DESC", tuple(valeurs))


def nom_membre(identifiant) -> str:
    """Pseudo affiché dans le panel ; l'identifiant Discord si le bot ne connaît pas la personne."""
    if identifiant in (None, ""):
        return ""
    if str(identifiant) == "agent":
        return "Rédacteur"
    try:
        guild = bot.get_guild(int(config.get("GUILD_ID", 0))) if bot else None
        membre = guild.get_member(int(identifiant)) if guild else None
        if membre:
            return membre.display_name
    except (TypeError, ValueError):
        pass
    return str(identifiant)


def nom_salon(identifiant: int) -> str:
    salon = bot.get_channel(identifiant) if bot and identifiant else None
    return salon.name if salon else (str(identifiant) if identifiant else "")


@app.get("/publications")
async def page_publications(request: Request):
    user = request.session.get("user")
    if not user or not isinstance(user, dict) or "id" not in user:
        return RedirectResponse("/login")
    if not await verifier_staff(request):
        return HTMLResponse(page_refus(user), status_code=403)
    with open("dashboard/static/publications/index.html", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/api/publications/tout")
async def publications_tout(_=Depends(exiger_staff)):
    return await publications.liste_complete(nom_membre)


@app.get("/api/publications/reglages")
async def publications_reglages(request: Request, _=Depends(exiger_staff)):
    from utils.config import cfg_id
    annonces = cfg_id("PUBLICATIONS.SALON_ANNONCES_ID", 836215977452109834)
    newsletter = cfg_id("PUBLICATIONS.SALON_NEWSLETTER_ID") or annonces
    role = cfg_id("PUBLICATIONS.ROLE_PING_ID")
    guild = bot.get_guild(int(config.get("GUILD_ID", 0))) if bot else None
    role_obj = guild.get_role(role) if guild and role else None
    jeton = str(cfg("PANEL.JETON_AGENT", "") or "")
    return {"salon_annonces": nom_salon(annonces), "salon_newsletter": nom_salon(newsletter),
            "role_ping": role_obj.name if role_obj else ("" if not role else str(role)),
            "agent_configure": len(jeton) >= 24 and jeton != "A_REMPLIR",
            "guild_id": str(config.get("GUILD_ID", "")), "salon_annonces_id": str(annonces), "salon_newsletter_id": str(newsletter),
            "moi": nom_membre(auteur_panel(request))}


@app.get("/api/publications/medias/{nom}")
async def media_publication(nom: str, _=Depends(exiger_staff)):
    from fastapi.responses import FileResponse
    chemin = (publications.MEDIAS / os.path.basename(nom)).resolve()
    if chemin.parent != publications.MEDIAS.resolve() or not chemin.is_file():
        raise HTTPException(404, "Image introuvable.")
    return FileResponse(chemin, media_type="image/png")


@app.post("/api/publications")
async def creer_idee(donnees: PublicationIdee, request: Request, _=Depends(exiger_staff)):
    from utils.config import cfg_id
    if not donnees.idee.strip():
        raise HTTPException(400, "Décris l'idée en une ou deux phrases.")
    ping = cfg_id("PUBLICATIONS.ROLE_PING_ID") if donnees.type == "annonce" else 0
    identifiant = await publications.creer(donnees.type, donnees.idee.strip(), auteur_panel(request), titre=donnees.titre,
                                           date_prevue=donnees.date_prevue, role_ping_id=str(ping) if ping else None)
    return {"id": identifiant, "etat": "a_rediger"}


@app.put("/api/publications/{identifiant}")
async def modifier_publication(identifiant: int, donnees: PublicationModification, request: Request, _=Depends(exiger_staff)):
    from utils.config import cfg_id
    # Le salon et le rôle mentionné ne peuvent être que ceux des réglages : jamais un autre salon ni un rôle d'équipe.
    salons = {str(cfg_id("PUBLICATIONS.SALON_ANNONCES_ID")), str(cfg_id("PUBLICATIONS.SALON_NEWSLETTER_ID"))} - {"0"}
    if donnees.salon_id not in (None, "") and str(donnees.salon_id) not in salons:
        raise HTTPException(400, "Salon non autorisé : seulement celui des annonces ou de la newsletter (Réglages du bot).")
    role = str(cfg_id("PUBLICATIONS.ROLE_PING_ID"))
    if donnees.role_ping_id not in (None, "") and str(donnees.role_ping_id) != role:
        raise HTTPException(400, "Rôle non autorisé : seulement le rôle mentionné réglé dans Réglages du bot.")
    return await publications.modifier(identifiant, donnees.model_dump(exclude_none=True), auteur_panel(request))


@app.post("/api/publications/{identifiant}/valider")
async def valider_publication(identifiant: int, request: Request, donnees: Optional[PublicationValidation] = None, _=Depends(exiger_staff)):
    return await publications.valider(identifiant, donnees.date_prevue if donnees else None, auteur_panel(request))


@app.post("/api/publications/{identifiant}/refuser")
async def refuser_publication(identifiant: int, request: Request, donnees: Optional[PublicationTexte] = None, _=Depends(exiger_staff)):
    return await publications.refuser(identifiant, auteur_panel(request), donnees.texte if donnees else "")


@app.post("/api/publications/{identifiant}/retouche")
async def retoucher_publication(identifiant: int, donnees: PublicationTexte, request: Request, _=Depends(exiger_staff)):
    return await publications.retoucher(identifiant, donnees.texte, auteur_panel(request))


@app.post("/api/publications/{identifiant}/remettre")
async def remettre_publication(identifiant: int, request: Request, _=Depends(exiger_staff)):
    return await publications.remettre(identifiant, auteur_panel(request))


@app.post("/api/publications/{identifiant}/rediger")
async def faire_rediger(identifiant: int, request: Request, _=Depends(exiger_staff)):
    """Une idée proposée par un membre part chez le Rédacteur."""
    actuelle = await publications.publication(identifiant)
    if actuelle["etat"] != "idee":
        raise HTTPException(409, "Seule une idée reçue peut partir en rédaction.")
    await Database.execute("UPDATE publications SET etat = 'a_rediger' WHERE id = %s", (identifiant,))
    await publications.historique(identifiant, auteur_panel(request), "envoi au Rédacteur")
    return await publications.publication(identifiant)


@app.delete("/api/publications/{identifiant}")
async def supprimer_publication(identifiant: int, _=Depends(exiger_staff)):
    actuelle = await publications.publication(identifiant)
    if actuelle["etat"] == "publiee":
        raise HTTPException(409, "Une publication publiee ne peut pas etre supprimee.")
    await Database.execute("DELETE FROM publications WHERE id = %s", (identifiant,))
    return {"supprimee": identifiant}


@app.get("/api/publications/{identifiant}/apercu")
async def apercu_publication(identifiant: int, _=Depends(exiger_staff)):
    from utils.message_publication import construire
    contenu, embed, fichier, carte = construire(await publications.publication(identifiant))
    return {"content": contenu, "embed": embed.to_dict() if embed else None,
            "components": [carte.to_component_dict()], "flags": {"is_components_v2": True},
            "fichier": fichier.filename if fichier else None}


@app.post("/api/publications/propositions/{identifiant}/appliquer")
async def appliquer_proposition(identifiant: int, request: Request, _=Depends(exiger_staff)):
    proposition = await Database.fetch_one("SELECT * FROM publications_propositions WHERE id = %s AND etat = 'ouverte'", (identifiant,))
    if not proposition:
        raise HTTPException(404, "Proposition introuvable.")
    await publications.modifier(proposition["publication_id"], {"contenu": json.loads(proposition["contenu_propose"])}, auteur_panel(request))
    await Database.execute("UPDATE publications_propositions SET etat = 'appliquee' WHERE id = %s", (identifiant,))
    return {"etat": "appliquee"}


@app.post("/api/publications/propositions/{identifiant}/ignorer")
async def ignorer_proposition(identifiant: int, _=Depends(exiger_staff)):
    await Database.execute("UPDATE publications_propositions SET etat = 'ignoree' WHERE id = %s AND etat = 'ouverte'", (identifiant,))
    return {"etat": "ignoree"}


@app.get("/api/agent/publications")
async def agent_lister_publications(request: Request):
    await exiger_agent(request)
    await publications.initialiser()
    lignes = await Database.fetch_all("SELECT * FROM publications WHERE etat = 'a_rediger' ORDER BY id")
    for ligne in lignes:
        ligne["retouches"] = await publications.retouches_ouvertes(ligne["id"])
    return lignes


@app.get("/api/agent/calendrier")
async def agent_calendrier(request: Request):
    """Ce qui est déjà prévu ou parti (8 semaines en arrière, 6 en avant) : pas de doublon de sujet ni de date."""
    await exiger_agent(request)
    await publications.initialiser()
    maintenant = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    lignes = await Database.fetch_all(
        "SELECT id, type, etat, titre, date_prevue, contenu_json FROM publications WHERE etat <> 'refusee' AND (date_prevue IS NULL OR (date_prevue >= %s AND date_prevue <= %s)) ORDER BY date_prevue",
        (maintenant - datetime.timedelta(weeks=8), maintenant + datetime.timedelta(weeks=6)))
    for ligne in lignes:
        contenu = json.loads(ligne.pop("contenu_json") or "null") or {}
        ligne["sujets"] = [s.get("titre") for s in contenu.get("sujets", []) if isinstance(s, dict) and s.get("garde") is not False]
    return lignes


@app.post("/api/agent/publications/{identifiant}/brouillon")
async def agent_brouillon(identifiant: int, donnees: PublicationBrouillon, request: Request):
    await exiger_agent(request)
    actuelle = await publications.publication(identifiant)
    if actuelle["etat"] != "a_rediger":
        raise HTTPException(409, "Cette publication n'attend pas de brouillon.")
    champs = {"titre": donnees.titre, "contenu": donnees.contenu}
    if donnees.date_prevue and not actuelle.get("date_prevue"):
        champs["date_prevue"] = donnees.date_prevue
    resultat = await publications.modifier(identifiant, champs, "agent")
    await Database.execute("UPDATE publications SET etat = 'a_valider' WHERE id = %s", (identifiant,))
    await publications.fermer_retouches(identifiant)
    return {**resultat, "etat": "a_valider"}


@app.post("/api/agent/newsletters")
async def agent_newsletter(donnees: PublicationBrouillon, request: Request):
    await exiger_agent(request)
    identifiant = await publications.creer("newsletter", "", "agent", etat="a_valider", contenu=donnees.contenu, titre=donnees.titre,
                                           date_prevue=donnees.date_prevue)
    return {"id": identifiant, "etat": "a_valider"}


@app.post("/api/agent/publications/{identifiant}/propositions")
async def agent_proposer(identifiant: int, donnees: PropositionPublication, request: Request):
    await exiger_agent(request)
    actuelle = await publications.publication(identifiant)
    if actuelle["etat"] != "validee":
        raise HTTPException(409, "Seule une publication validee accepte une proposition.")
    proposition_id = await Database.insert(
        "INSERT INTO publications_propositions (publication_id, contenu_propose, raison, cree_par) VALUES (%s, %s, %s, 'agent')",
        (identifiant, publications.serialiser(donnees.contenu), donnees.raison),
    )
    return {"id": proposition_id, "etat": "ouverte"}


@app.post("/api/agent/images")
async def agent_image(image: UploadFile, request: Request):
    await exiger_agent(request)
    return {"image": await publications.televerser_image(image)}


# Les anciens endpoints ne sont plus accessibles ni listes dans OpenAPI.
# Les anciennes routes de sanctions agissaient sur Discord sans contrôle de permission ni de hiérarchie : /api/mod/* les remplace.
app.router.routes[:] = [route for route in app.router.routes if route.path != "/api/embeds/send" and not route.path.startswith("/api/announcements")
                        and not route.path.startswith("/api/moderation/")]


# ---------------------------------------------------------------- Modération et réglages du bot (pages /moderation, /reglages)
from dashboard import moderation as mod_panel
from utils import reglages as reglages_bot

_tables_mod = {"pretes": False}


async def _tables_moderation():
    if not _tables_mod["pretes"]:
        from cogs.moderation import SANCTIONS_TEMPORAIRES, SIGNALEMENTS
        await Database.ensure_tables(SANCTIONS_TEMPORAIRES, SIGNALEMENTS)
        _tables_mod["pretes"] = True


def _page_staff(fichier: str):
    async def page(request: Request):
        user = request.session.get("user")
        if not user or not isinstance(user, dict) or "id" not in user:
            return RedirectResponse("/login")
        if not await verifier_staff(request):
            return HTMLResponse(page_refus(user), status_code=403)
        with open(fichier, encoding="utf-8") as f:
            return HTMLResponse(f.read())
    return page


app.add_api_route("/moderation", _page_staff("dashboard/static/moderation/index.html"), methods=["GET"], include_in_schema=False)
app.add_api_route("/reglages", _page_staff("dashboard/static/reglages/index.html"), methods=["GET"], include_in_schema=False)


async def _mod(coroutine):
    await _tables_moderation()
    try:
        return await coroutine
    except mod_panel.ErreurMod as erreur:
        return JSONResponse({"detail": erreur.message}, status_code=erreur.statut)


class ActionModeration(BaseModel):
    membre_id: str
    action: str
    raison: str
    duree: Optional[str] = None
    jours_messages: int = 0
    mp: Optional[bool] = None
    signalement_id: Optional[int] = None


class TexteModeration(BaseModel):
    raison: str = ""


class NoteModeration(BaseModel):
    membre_id: str
    texte: str


async def _avec(coroutine, cle):
    return {cle: await coroutine}


@app.get("/api/mod/resume")
async def mod_resume(_=Depends(exiger_staff)):
    return await _mod(mod_panel.resume(bot))


@app.get("/api/mod/membres")
async def mod_membres(q: str = "", _=Depends(exiger_staff)):
    return await _mod(_avec(mod_panel.chercher(bot, q[:100]), "membres"))


@app.get("/api/mod/membres/{membre_id}")
async def mod_fiche(membre_id: str, request: Request, _=Depends(exiger_staff)):
    return await _mod(mod_panel.fiche(bot, membre_id, auteur_panel(request)))


@app.post("/api/mod/actions")
async def mod_action(donnees: ActionModeration, request: Request, _=Depends(exiger_staff)):
    return await _mod(mod_panel.agir(bot, auteur_panel(request), donnees.membre_id, donnees.action, donnees.raison, donnees.duree,
                                     donnees.jours_messages, donnees.mp, donnees.signalement_id))


@app.post("/api/mod/sanctions/{sanction_id}/annuler")
async def mod_annuler(sanction_id: int, request: Request, donnees: Optional[TexteModeration] = None, _=Depends(exiger_staff)):
    return await _mod(mod_panel.annuler(bot, auteur_panel(request), sanction_id, donnees.raison if donnees else ""))


@app.post("/api/mod/notes")
async def mod_note(donnees: NoteModeration, request: Request, _=Depends(exiger_staff)):
    return await _mod(mod_panel.ajouter_note(bot, auteur_panel(request), donnees.membre_id, donnees.texte))


@app.delete("/api/mod/notes/{note_id}")
async def mod_supprimer_note(note_id: int, request: Request, _=Depends(exiger_staff)):
    return await _mod(mod_panel.supprimer_note(bot, auteur_panel(request), note_id))


@app.get("/api/mod/signalements")
async def mod_signalements(_=Depends(exiger_staff)):
    return await _mod(_avec(mod_panel.signalements_ouverts(bot), "signalements"))


@app.post("/api/mod/signalements/{signalement_id}/classer")
async def mod_classer(signalement_id: int, request: Request, donnees: Optional[TexteModeration] = None, _=Depends(exiger_staff)):
    return await _mod(mod_panel.classer(bot, auteur_panel(request), signalement_id, donnees.raison if donnees else ""))


@app.get("/api/mod/muets")
async def mod_muets(_=Depends(exiger_staff)):
    return await _mod(_avec(mod_panel.liste_muets(bot), "muets"))


@app.get("/api/mod/bans")
async def mod_bans(_=Depends(exiger_staff)):
    return await _mod(_avec(mod_panel.liste_bans(bot), "bans"))


@app.get("/api/mod/journal")
async def mod_journal(limite: int = 100, _=Depends(exiger_staff)):
    return await _mod(_avec(mod_panel.journal(bot, limite), "journal"))


@app.get("/api/mod/motifs")
async def mod_motifs(_=Depends(exiger_staff)):
    return {"motifs": mod_panel.motifs()}


def _guilde_bot():
    if bot is None or not bot.is_ready():
        return None
    return bot.get_guild(int(config.get("GUILD_ID", 0) or 0))


def _salons_et_roles(guild):
    if guild is None:
        return [], []
    import disnake
    salons = []
    for categorie, liste in guild.by_category():
        for salon in liste:
            if isinstance(salon, disnake.CategoryChannel):
                continue
            if isinstance(salon, (disnake.VoiceChannel, disnake.StageChannel)):
                type_ = "vocal"
            elif isinstance(salon, disnake.ForumChannel):
                type_ = "forum"
            elif getattr(salon, "is_news", lambda: False)():
                type_ = "annonces"
            else:
                type_ = "texte"
            salons.append({"id": str(salon.id), "nom": salon.name, "categorie": categorie.name if categorie else "", "type": type_})
    roles = [{"id": str(r.id), "nom": r.name, "couleur": str(r.color) if r.color.value else "#99aab5"}
             for r in reversed(guild.roles) if not r.is_default() and not r.managed]
    return salons, roles


async def _infos_module(cle, guild):
    if cle == "route":
        salon_id = cfg("ROUTE_INFINI.SALON_ID", 0)
        ligne = await Database.fetch_one("SELECT dernier_nombre, record FROM route_infini WHERE salon_id = %s", (str(salon_id),)) if salon_id else None
        if ligne:
            return [{"libelle": "Nombre actuel", "valeur": str(ligne["dernier_nombre"])}, {"libelle": "Record", "valeur": str(ligne["record"])}]
        return [{"libelle": "Nombre actuel", "valeur": "Aucune partie en cours"}]
    if cle == "etat":
        return [{"libelle": "Source", "valeur": str(cfg("ETAT.KENER_API_URL", cfg("KENER_API_URL", "")) or "Non réglée")},
                {"libelle": "Clé de Kener", "valeur": "Dans config.json, jamais affichée ici"}]
    if cle == "bot":
        return [{"libelle": "Connecté", "valeur": "Oui" if guild is not None else "Non"}]
    return []


async def _module_json(module, guild):
    try:
        infos = await _infos_module(module["cle"], guild)
    except Exception:
        infos = []
    decrit = reglages_bot.decrire(module, infos)
    if decrit["modifie_par"]:
        decrit["modifie_par"] = nom_membre(decrit["modifie_par"])
    return decrit


@app.get("/api/reglages")
async def lire_reglages(_=Depends(exiger_staff)):
    guild = _guilde_bot()
    salons, roles = _salons_et_roles(guild)
    return {"bot_connecte": guild is not None, "salons": salons, "roles": roles,
            "modules": [await _module_json(m, guild) for m in reglages_bot.MODULES]}


class ReglagesModule(BaseModel):
    actif: Optional[bool] = True
    valeurs: dict


async def _apres_reglage(cle):
    if cle == "bot" and _guilde_bot() is not None:
        import disnake
        type_activite, texte = reglages_bot.activite_discord()
        try:
            await bot.change_presence(activity=disnake.Activity(name=texte, type=type_activite))
        except Exception as erreur:
            print(f"[Reglages] statut du bot non appliqué : {erreur}")


PERMISSIONS_DANGEREUSES = ("administrator", "manage_guild", "manage_roles", "manage_channels", "ban_members", "kick_members",
                           "moderate_members", "manage_messages", "manage_webhooks", "mention_everyone")


def _editeur_reglages(request: Request, guild):
    """Seul un membre qui peut « gérer le serveur » sur Discord change les réglages du bot."""
    if guild is None:
        raise HTTPException(503, "Le bot est hors ligne : impossible de vérifier tes droits, réessaie quand il est connecté.")
    membre = guild.get_member(int(auteur_panel(request)))
    if membre is None or not (membre.guild_permissions.manage_guild or membre.guild_permissions.administrator):
        raise HTTPException(403, "Il te faut la permission Discord « gérer le serveur » pour modifier les réglages du bot.")
    return membre


def _role_autorise(guild, editeur):
    def verifier(role_id):
        role = guild.get_role(role_id)
        if role is None:
            return False
        if role.managed or role.is_default():
            return "ce rôle ne peut pas être choisi."
        if any(getattr(role.permissions, p, False) for p in PERMISSIONS_DANGEREUSES):
            return f"« {role.name} » donne des droits de modération ou d'administration, il ne peut pas être réglé ici."
        if role >= editeur.top_role and editeur.id != guild.owner_id:
            return f"« {role.name} » est au niveau de ton rôle ou au-dessus."
        return True
    return verifier


@app.put("/api/reglages/{cle}")
async def ecrire_reglages(cle: str, donnees: ReglagesModule, request: Request, _=Depends(exiger_staff)):
    guild = _guilde_bot()
    try:
        editeur = _editeur_reglages(request, guild)
    except HTTPException as erreur:
        return JSONResponse({"detail": erreur.detail, "champ": None}, status_code=erreur.status_code)
    salon_existe = lambda i: guild.get_channel(i) is not None
    role_existe = _role_autorise(guild, editeur)
    try:
        module = await reglages_bot.enregistrer(cle, donnees.actif, donnees.valeurs, auteur_panel(request), salon_existe, role_existe)
    except reglages_bot.ErreurReglage as erreur:
        return JSONResponse({"detail": str(erreur), "champ": erreur.champ}, status_code=404 if str(erreur) == "Module inconnu." else 400)
    await _apres_reglage(cle)
    from utils.journal import journaliser
    if _guilde_bot() is not None:
        await journaliser(bot, "moderation", "Réglages du bot modifiés", f"Module : {module['nom']}\nPar : <@{auteur_panel(request)}> depuis le panel")
    return {"ok": True, "module": await _module_json(module, guild)}


@app.post("/api/reglages/{cle}/reinitialiser")
async def reinitialiser_reglages(cle: str, request: Request, _=Depends(exiger_staff)):
    try:
        _editeur_reglages(request, _guilde_bot())
    except HTTPException as erreur:
        return JSONResponse({"detail": erreur.detail}, status_code=erreur.status_code)
    try:
        module = await reglages_bot.reinitialiser(cle, auteur_panel(request))
    except reglages_bot.ErreurReglage as erreur:
        return JSONResponse({"detail": str(erreur)}, status_code=404)
    await _apres_reglage(cle)
    return {"ok": True, "module": await _module_json(module, _guilde_bot())}
