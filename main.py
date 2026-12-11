import disnake, os, json, traceback, asyncio, logging
from disnake.ext import commands, tasks
from utils.database import Database
from datetime import datetime, timedelta
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

# Setup Logging for Dashboard
class DashboardLogHandler(logging.Handler):
    def __init__(self, capacity=100):
        super().__init__()
        self.capacity = capacity
        self.logs = []

    def emit(self, record):
        log_entry = self.format(record)
        self.logs.append({
            "timestamp": datetime.now().isoformat(),
            "level": record.levelname,
            "message": log_entry
        })
        if len(self.logs) > self.capacity:
            self.logs.pop(0)

log_handler = DashboardLogHandler()
log_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
logging.getLogger().addHandler(log_handler)
logging.getLogger().setLevel(logging.INFO)

intents = disnake.Intents.all()

from utils.config import charger
configs = charger()

activity = disnake.Activity(
    name=configs.get("ACTIVITY_NAME", "Surveille DayHosting"),
    type=disnake.ActivityType.watching
)

guild_id = configs.get("GUILD_ID")
test_guilds = [int(guild_id)] if guild_id else []

bot = commands.Bot(
    command_prefix=configs.get("COMMAND_PREFIX", "!!"),
    intents=intents,
    activity=activity,
    test_guilds=test_guilds,
    # Jamais de @everyone ou @here venu d'un texte extérieur (Kener, agent, membre).
    allowed_mentions=disnake.AllowedMentions(everyone=False, users=True, roles=True, replied_user=False),
)
bot.help_command = None

async def load_cogs():
    for filename in os.listdir('./cogs'):
        if filename.endswith('.py'):
            try:
                bot.load_extension(f'cogs.{filename[:-3]}')
                print(f"[Cog] Loaded: cogs.{filename[:-3]}")
            except Exception as e:
                print(f"[Cog] Failed to load {filename}: {e}")

@tasks.loop(minutes=5)
async def monitor_cogs():
    for filename in os.listdir('./cogs'):
        if filename.endswith('.py'):
            cog_name = f'cogs.{filename[:-3]}'
            if cog_name not in bot.extensions:
                try:
                    bot.load_extension(cog_name)
                    print(f"Auto-recovered cog: {cog_name}")
                except Exception as e:
                    print(f"Failed to auto-recover cog {cog_name}: {e}")

@bot.event
async def on_ready():
    print("=======================================================")
    print(f"[Bot] DayHosting Bot is READY! Logged in as {bot.user}")
    print(f"[Bot] Guild ID target: {guild_id}")
    print(f"[Bot] Slash Commands Registered ({len(bot.slash_commands)}):")
    for cmd in bot.slash_commands:
        print(f"  -> /{cmd.name}: {cmd.description}")
    print("=======================================================")
    if not monitor_cogs.is_running():
        monitor_cogs.start()
    from utils.reglages import activite_discord
    type_activite, texte = activite_discord()
    await bot.change_presence(activity=disnake.Activity(name=texte, type=type_activite))

def generate_self_signed_cert(cert_path="cert.pem", key_path="key.pem"):
    key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "FR"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Paris"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "Paris"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "DayHosting"),
        x509.NameAttribute(NameOID.COMMON_NAME, "dayhosting.fr"),
    ])
    cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.utcnow()
    ).not_valid_after(
        datetime.utcnow() + timedelta(days=365)
    ).add_extension(
        x509.SubjectAlternativeName([x509.DNSName("localhost")]),
        critical=False,
    ).sign(key, hashes.SHA256())

    with open(key_path, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))
    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(
            encoding=serialization.Encoding.PEM
        ))
    print(f"SSL Certificates generated: {cert_path}, {key_path}")

async def run_bot():
    token = configs.get("DISCORD_BOT_TOKEN", "")
    # DH_NO_DISCORD=1 : panel seul, aucune connexion à Discord (dev, tests, agents).
    if os.environ.get("DH_NO_DISCORD") or not token or "xxxxxxxxxx" in token or token == "A_REMPLIR":
        print("\n[Bot] Note: No Discord token configured in 'config.json'.")
        print("[Dashboard] Running standalone in preview mode for DayHosting DA.\n")
        return
    try:
        await bot.start(token)
    except disnake.errors.LoginFailure:
        print("\n[Bot] Invalid Discord token in config.json. Dashboard remains accessible.\n")

async def main():
    await Database.init_db()
    # Réglages modifiés depuis le panel : posés par-dessus config.json avant le chargement des cogs.
    from utils import reglages
    await reglages.charger_surcharges()
    await load_cogs()

    from dashboard.main import app as dashboard_app
    import dashboard.main as dashboard_module
    dashboard_module.bot = bot
    dashboard_module.log_handler = log_handler
    import uvicorn
    
    ssl_cert = "cert.pem"
    ssl_key = "key.pem"
    
    if not os.path.exists(ssl_cert) or not os.path.exists(ssl_key):
        generate_self_signed_cert(ssl_cert, ssl_key)
        
    print("=======================================================")
    print("DayHosting Dashboard & Bot Hub Engine Initialized")
    print(f"Panel Dashboard URL: http://localhost:{configs['DASHBOARD']['PORT']}")
    print("=======================================================")

    config_uvicorn = uvicorn.Config(
        dashboard_app, 
        host="0.0.0.0", 
        port=configs['DASHBOARD']['PORT'], 
        log_level="info"
    )
    server = uvicorn.Server(config_uvicorn)
    
    await asyncio.gather(
        server.serve(),
        run_bot()
    )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
