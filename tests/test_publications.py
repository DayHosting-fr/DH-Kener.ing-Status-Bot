import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from cogs.publications import traiter_publications
from dashboard import publications
from utils.database import Database
from utils.message_publication import construire


def _base_sqlite(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "publications.sqlite"))


def test_transitions_publication_et_rendu_components_v2(tmp_path, monkeypatch):
    _base_sqlite(tmp_path, monkeypatch)

    async def scenario():
        identifiant = await publications.creer("annonce", "Une idee", "12")
        with pytest.raises(HTTPException):
            await publications.valider(identifiant, datetime.now(timezone.utc).isoformat(), "12")
        contenu = {"titre": "Nouveaute", "texte": "Texte", "champs": [], "boutons": [], "couleur": "#c6460f"}
        await publications.modifier(identifiant, {"contenu": contenu}, "12")
        await Database.execute("UPDATE publications SET etat = 'a_valider' WHERE id = %s", (identifiant,))
        validee = await publications.valider(identifiant, datetime.now(timezone.utc).isoformat(), "13")
        assert validee["etat"] == "validee"
        modifiee = await publications.modifier(identifiant, {"titre": "Titre corrige"}, "13")
        assert modifiee["etat"] == "a_valider"
        _, embed, fichier, carte = construire(modifiee)
        assert embed is None and fichier is None
        assert carte.to_component_dict()["type"] == 17

    asyncio.run(scenario())


def test_cog_ne_publie_que_les_publications_validees_a_l_heure(tmp_path, monkeypatch):
    _base_sqlite(tmp_path, monkeypatch)

    class Salon:
        def __init__(self):
            self.envois = []

        async def send(self, **kwargs):
            self.envois.append(kwargs)
            return SimpleNamespace(id=987)

    salon = Salon()
    bot = SimpleNamespace(get_channel=lambda _identifiant: salon)

    async def scenario():
        contenu = {"titre": "Annonce", "texte": "Publication", "champs": [], "boutons": [], "couleur": "#c6460f"}
        validee = await publications.creer("annonce", "", "1", etat="a_valider", contenu=contenu)
        await publications.valider(validee, (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), "2")
        attente = await publications.creer("annonce", "", "1", etat="a_valider", contenu=contenu)
        await publications.valider(attente, (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat(), "2")
        brouillon = await publications.creer("annonce", "", "1", etat="a_rediger", contenu=contenu)
        await traiter_publications(bot)
        assert len(salon.envois) == 1
        assert salon.envois[0]["flags"].is_components_v2
        assert (await publications.publication(validee))["etat"] == "publiee"
        assert (await publications.publication(attente))["etat"] == "validee"
        assert (await publications.publication(brouillon))["etat"] == "a_rediger"

    asyncio.run(scenario())
