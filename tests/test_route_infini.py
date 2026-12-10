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
