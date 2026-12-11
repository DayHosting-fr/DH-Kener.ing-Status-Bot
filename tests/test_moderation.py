import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from cogs.moderation import (
    SANCTIONS_TEMPORAIRES,
    PERMISSIONS_ACTION,
    autorise_action,
    enregistrer_sanction,
    expirer_tempbans,
    hierarchie_valide,
    parser_duree,
)
from utils.database import Database


@pytest.mark.parametrize("texte,secondes", [("10m", 600), ("2h", 7200), ("3j", 259200), (" 5 s ", 5)])
def test_parser_duree(texte, secondes):
    assert parser_duree(texte).total_seconds() == secondes


@pytest.mark.parametrize("texte", ["", "0m", "28j1s", "1w", "10 minutes"])
def test_parser_duree_refuse_formats_invalides_ou_trop_longs(texte):
    with pytest.raises(ValueError):
        parser_duree(texte)


def test_hierarchie_refuse_soi_bot_proprietaire_et_role_superieur():
    guild = SimpleNamespace(owner_id=9)
    moderateur = SimpleNamespace(id=1, top_role=5)
    bot = SimpleNamespace(top_role=8)

    def cible(id, top_role, bot_membre=False):
        return SimpleNamespace(id=id, top_role=top_role, bot=bot_membre, guild=guild)

    assert hierarchie_valide(moderateur, cible(2, 3), bot) == (True, "")
    assert not hierarchie_valide(moderateur, cible(1, 1), bot)[0]
    assert not hierarchie_valide(moderateur, cible(2, 1, True), bot)[0]
    assert not hierarchie_valide(moderateur, cible(9, 1), bot)[0]
    assert not hierarchie_valide(moderateur, cible(2, 5), bot)[0]
    assert not hierarchie_valide(moderateur, cible(2, 8), bot)[0]


@pytest.mark.parametrize("action,permission", PERMISSIONS_ACTION.items())
def test_refuse_chaque_action_sans_permission_discord(action, permission):
    droits = SimpleNamespace(**{permission: False})
    assert not autorise_action(droits, action)
    droits = SimpleNamespace(**{permission: True})
    assert autorise_action(droits, action)


@pytest.mark.parametrize("action,permission", PERMISSIONS_ACTION.items())
def test_refus_bot_side_sans_permission_n_appelle_pas_la_cible(action, permission):
    from cogs.moderation import Moderation

    class Reponse:
        def __init__(self):
            self.messages = []

        async def send_message(self, contenu, ephemeral=False):
            self.messages.append((contenu, ephemeral))

        def is_done(self):
            return bool(self.messages)

    class Cible:
        id = 5
        mention = "<@5>"

        async def timeout(self, *args, **kwargs):
            raise AssertionError("la cible ne doit pas être modifiée")

        async def kick(self, *args, **kwargs):
            raise AssertionError("la cible ne doit pas être modifiée")

    inter = SimpleNamespace(
        guild=SimpleNamespace(),
        permissions=SimpleNamespace(**{permission: False}),
        response=Reponse(),
    )

    async def scenario():
        result = await Moderation(SimpleNamespace()).appliquer_action(inter, Cible(), action, "Test", "10m")
        assert result == "Action refusée."
        assert inter.response.messages and inter.response.messages[0][1] is True

    asyncio.run(scenario())


def test_enregistre_sanction_et_expire_tempban(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "moderation.sqlite"))

    class FauxGuild:
        def __init__(self):
            self.debannis = []

        async def unban(self, utilisateur, reason=None):
            self.debannis.append((utilisateur.id, reason))

    guild = FauxGuild()
    bot = SimpleNamespace(get_guild=lambda guild_id: guild if guild_id == 44 else None)

    async def scenario():
        await Database.execute("CREATE TABLE sanctions (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, guild_id TEXT, moderator_id TEXT, type TEXT, reason TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP, active INT DEFAULT 1)")
        await Database.ensure_tables(SANCTIONS_TEMPORAIRES)
        sanction_id = await enregistrer_sanction(44, 55, 66, "AVERTIR", "Spam")
        assert sanction_id == 1
        row = await Database.fetch_one("SELECT * FROM sanctions WHERE id = %s", (sanction_id,))
        assert row["user_id"] == "55"
        assert row["reason"] == "Spam"

        await Database.insert(
            "INSERT INTO bans_temporaires (guild_id, user_id, sanction_id, expires_at) VALUES (%s, %s, %s, %s)",
            ("44", "55", sanction_id, datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1)),
        )
        await expirer_tempbans(bot)
        assert [user_id for user_id, _ in guild.debannis] == [55]
        assert await Database.fetch_all("SELECT * FROM bans_temporaires") == []
        sanction = await Database.fetch_one("SELECT active FROM sanctions WHERE id = %s", (sanction_id,))
        assert sanction["active"] == 0

    asyncio.run(scenario())


def _scenario_bannissement(ban_leve=None):
    """Modérateur autorisé, cible sous lui ; rend (cog, inter, ordre des appels)."""
    from cogs.moderation import Moderation

    ordre = []

    class Role:
        def __init__(self, pos):
            self.pos = pos

        def __ge__(self, autre):
            return self.pos >= autre.pos

    class Cible:
        id, bot, mention = 5, False, "<@5>"
        top_role = Role(1)
        guild = SimpleNamespace(owner_id=1)

        async def send(self, texte):
            ordre.append("mp")

    async def ban(membre, **kwargs):
        if ban_leve:
            raise ban_leve
        ordre.append("ban")

    guild = SimpleNamespace(id=9, me=SimpleNamespace(top_role=Role(10)), ban=ban)
    inter = SimpleNamespace(guild=guild, author=SimpleNamespace(id=2, top_role=Role(5), mention="<@2>"),
                            permissions=SimpleNamespace(ban_members=True), response=SimpleNamespace(is_done=lambda: False))
    return Moderation(SimpleNamespace(get_channel=lambda _id: None)), inter, Cible(), ordre


def test_bannir_envoie_le_mp_avant_le_bannissement(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "ban.sqlite"))
    cog, inter, cible, ordre = _scenario_bannissement()

    async def scenario():
        await Database.init_db()
        resultat = await cog.appliquer_action(inter, cible, "bannir", "Contenu choquant")
        assert resultat.startswith("Action enregistrée")

    asyncio.run(scenario())
    assert ordre == ["mp", "ban"]


def test_refus_discord_rend_un_message_lisible(tmp_path, monkeypatch):
    import disnake

    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "ban2.sqlite"))
    refus = disnake.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), {"message": "Missing Permissions", "code": 50013})
    cog, inter, cible, _ = _scenario_bannissement(ban_leve=refus)

    async def scenario():
        await Database.init_db()
        return await cog.appliquer_action(inter, cible, "bannir", "Raison libre")

    assert asyncio.run(scenario()) == "Le bot n'a pas la permission Discord pour cette action."
