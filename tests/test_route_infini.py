from types import SimpleNamespace

import pytest

from cogs.route_infini import RouteInfiniCog


class FauxSalon:
    id = 1448220049612472450

    def __init__(self):
        self.messages = []

    async def send(self, texte, delete_after):
        self.messages.append((texte, delete_after))
        return texte


class FauxMessage:
    def __init__(self, contenu):
        self.author = SimpleNamespace(id=42, bot=False, roles=[])
        self.channel = FauxSalon()
        self.content = contenu
        self.supprime = False
        self.reactions = []

    async def delete(self):
        self.supprime = True

    async def add_reaction(self, emoji):
        self.reactions.append(emoji)


@pytest.mark.asyncio
async def test_route_accepte_le_nombre_suivant(monkeypatch):
    cog = RouteInfiniCog(SimpleNamespace())
    sauvegardes = []

    async def etat(_):
        return 32, "41", 32

    async def sauvegarder(*args):
        sauvegardes.append(args)

    monkeypatch.setattr(cog, "etat", etat)
    monkeypatch.setattr(cog, "sauvegarder", sauvegarder)
    message = FauxMessage("33 avec du texte")
    await cog.on_message(message)

    assert sauvegardes == [(1448220049612472450, 33, 42, 33)]
    assert message.reactions == ["✅"]


@pytest.mark.asyncio
async def test_route_supprime_un_nombre_invalide(monkeypatch):
    cog = RouteInfiniCog(SimpleNamespace())

    async def etat(_):
        return 32, "41", 32

    monkeypatch.setattr(cog, "etat", etat)
    message = FauxMessage("35")
    await cog.on_message(message)

    assert message.supprime is True
    assert message.channel.messages[0][1] == 5


@pytest.mark.asyncio
async def test_route_animateur_jamais_sanctionne(monkeypatch):
    cog = RouteInfiniCog(SimpleNamespace())

    async def etat(_):
        return 32, "41", 32

    monkeypatch.setattr(cog, "etat", etat)
    monkeypatch.setattr(cog, "exempte", lambda membre: True)
    message = FauxMessage("bravo tout le monde")
    await cog.on_message(message)

    assert message.supprime is False
    assert message.channel.messages == []


@pytest.mark.asyncio
async def test_route_deux_memes_nombres_en_meme_temps(monkeypatch, tmp_path):
    import asyncio
    from utils.database import Database
    from cogs.route_infini import TABLE_ROUTE

    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "route.sqlite"))
    await Database.ensure_tables(TABLE_ROUTE)
    cog = RouteInfiniCog(SimpleNamespace())
    salon = FauxSalon()
    premier, second = FauxMessage("33"), FauxMessage("33")
    premier.channel = second.channel = salon
    second.author = SimpleNamespace(id=43, bot=False, roles=[])

    await asyncio.gather(cog.on_message(premier), cog.on_message(second))

    assert sorted([premier.supprime, second.supprime]) == [False, True]
    dernier, _, _ = await cog.etat(salon.id)
    assert dernier == 33
