import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from cogs.etat_services import COULEURS, ETAT_TABLES, EtatServices, construire_embed_etat
from utils.database import Database


DATA = Path(__file__).parent / "donnees" / "kener"


def snapshot(status="DEGRADED"):
    pages = json.loads((DATA / "pages.json").read_text())
    monitors = json.loads((DATA / "monitors.json").read_text())
    monitors["monitors"][1]["status"] = status
    return {**pages, **monitors, "points": {}}


def test_embed_titres_et_couleurs_pour_tous_les_etats():
    normal = construire_embed_etat(snapshot("UP"))
    assert normal.title == "Tous les services fonctionnent"
    assert normal.colour.value == COULEURS["vert"]
    unique = construire_embed_etat(snapshot("DEGRADED"))
    assert unique.title.startswith("1 service perturbé")
    assert unique.colour.value == COULEURS["orange"]
    multiple = snapshot("DOWN")
    multiple["monitors"].append({"tag": "node-03", "name": "Node 03", "status": "DOWN"})
    multiple["pages"][0]["monitors"].append({"monitor_tag": "node-03"})
    embed = construire_embed_etat(multiple)
    assert embed.title == "2 services perturbés"
    assert embed.colour.value == COULEURS["rouge"]
    normal_snapshot = snapshot("UP")
    normal_snapshot["incidents"] = [{"incident_type": "MAINTENANCE", "state": "IN_PROGRESS"}]
    maintenance = construire_embed_etat(normal_snapshot)
    assert maintenance.title == "Maintenance en cours"
    assert maintenance.colour.value == COULEURS["bleu"]


class Client:
    def __init__(self, values):
        self.values = iter(values)

    async def snapshot(self):
        return next(self.values)

    async def close(self):
        pass


class Message:
    def __init__(self, identifier=7):
        self.id, self.edits = identifier, 0

    async def edit(self, **_):
        self.edits += 1


class Thread:
    def __init__(self, identifier):
        self.id, self.messages, self.archived = identifier, [], False

    async def send(self, message):
        self.messages.append(message)

    async def edit(self, **kwargs):
        self.archived = kwargs.get("archived", self.archived)


class IncidentMessage(Message):
    def __init__(self, identifier, bot):
        super().__init__(identifier)
        self.bot, self.thread = bot, None

    async def create_thread(self, name):
        self.thread = Thread(self.id + 100)
        self.bot.channels[self.thread.id] = self.thread
        return self.thread


class Salon:
    id = 8
    guild = SimpleNamespace(id=9, get_role=lambda _id: None, roles=[SimpleNamespace(name="🚨 • Incident", mention="<@&5>")])

    def __init__(self):
        self.message = None

    async def fetch_message(self, _):
        return self.message

    async def send(self, **_):
        self.message = Message()
        return self.message


class Bot:
    def __init__(self, salon):
        self.salon, self.channels, self.user = salon, {}, None

    def get_channel(self, _):
        return self.channels.get(_) or self.salon

    def add_view(self, _):
        pass

    def get_user(self, _):
        return self.user


def test_pas_d_edition_sans_changement_et_kener_garde_l_etat(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "etat.sqlite"))
    salon = Salon()

    async def scenario():
        cog = EtatServices(Bot(salon), Client([snapshot("UP"), snapshot("UP"), None]))
        await Database.ensure_tables(*ETAT_TABLES)
        assert await cog.rafraichir_etat()
        assert await cog.rafraichir_etat()
        assert salon.message.edits == 0
        assert await cog.rafraichir_etat()
        assert cog._indisponible_depuis is not None

    asyncio.run(scenario())


class IncidentSalon:
    id = 8
    guild = SimpleNamespace(id=9, get_role=lambda _id: None, roles=[SimpleNamespace(name="🚨 • Incident", mention="<@&5>")])

    def __init__(self, bot):
        self.bot, self.messages = bot, {}

    async def send(self, **_):
        message = IncidentMessage(50 + len(self.messages), self.bot)
        self.messages[message.id] = message
        return message

    async def fetch_message(self, identifier):
        return self.messages[identifier]


def test_incident_persistant_fil_et_resolution(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "incidents.sqlite"))
    bot = Bot(None)
    salon = IncidentSalon(bot)
    bot.salon = salon
    initial = json.loads((DATA / "incidents.json").read_text())["incidents"][0]

    async def scenario():
        await Database.ensure_tables(*ETAT_TABLES)
        cog = EtatServices(bot, Client([]))
        await cog.synchroniser_incidents(salon, [initial])
        assert len(salon.messages) == 1
        card = next(iter(salon.messages.values()))
        assert card.thread is not None

        redemarre = EtatServices(bot, Client([]))
        await redemarre.synchroniser_incidents(salon, [initial])
        assert len(salon.messages) == 1

        update = json.loads(json.dumps(initial))
        update["updates"].append({"created_at": "2026-12-10T10:10:00Z", "message": "Correctif déployé."})
        await redemarre.synchroniser_incidents(salon, [update])
        assert card.thread.messages == ["Correctif déployé."]

        update["state"] = "RESOLVED"
        await redemarre.synchroniser_incidents(salon, [update])
        assert card.thread.archived is True
        assert card.thread.messages[-1] == "Incident résolu."

    asyncio.run(scenario())


def test_rappel_maintenance_n_est_envoye_qu_une_fois(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "rappels.sqlite"))
    bot = Bot(Salon())
    bot.user = SimpleNamespace(messages=[])

    async def send(message):
        bot.user.messages.append(message)

    bot.user.send = send

    async def scenario():
        await Database.ensure_tables(*ETAT_TABLES)
        cog = EtatServices(bot, Client([]))
        incident = {"id": "maintenance-1", "title": "Mise à jour", "scheduled_start": int(__import__("time").time()) + 3600}
        cog._dernier_snapshot = {"incidents": [incident]}
        await Database.execute("INSERT INTO etat_rappels (incident_id, user_id) VALUES (%s, %s)", ("maintenance-1", "1"))
        await cog.envoyer_rappels()
        await cog.envoyer_rappels()
        assert len(bot.user.messages) == 1

    asyncio.run(scenario())


async def test_role_incident_repris_par_nom_puis_cree_une_seule_fois():
    from types import SimpleNamespace
    from cogs.etat_services import role_incident

    crees = []

    class Guilde:
        roles = []

        def get_role(self, _id):
            return None

        async def create_role(self, **kwargs):
            role = SimpleNamespace(name=kwargs["name"], mention="<@&99>")
            crees.append(kwargs)
            self.roles.append(role)
            return role

    guilde = Guilde()
    premier = await role_incident(guilde)
    second = await role_incident(guilde)
    assert premier is second and premier.name == "🚨 • Incident"
    assert len(crees) == 1 and crees[0]["mentionable"] is False
