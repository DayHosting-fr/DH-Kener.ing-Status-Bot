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
        assert modifiee["etat"] == "validee"  # l'équipe garde sa validation en corrigeant
        assert (await publications.modifier(identifiant, {"titre": "Version agent"}, "agent"))["etat"] == "a_valider"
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


def test_dates_retouches_refus_et_remise(tmp_path, monkeypatch):
    _base_sqlite(tmp_path, monkeypatch)
    contenu = {"titre": "Annonce", "texte": "Texte", "couleur": "#c6460f"}
    demain = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()

    async def scenario():
        with pytest.raises(HTTPException) as passe:
            await publications.creer("annonce", "idee", "1", date_prevue=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
        assert passe.value.status_code == 409
        sans_date = await publications.creer("annonce", "", "1", etat="a_valider", contenu=contenu)
        with pytest.raises(HTTPException) as erreur:
            await publications.valider(sans_date, None, "2")
        assert erreur.value.status_code == 400
        identifiant = await publications.creer("annonce", "idee", "1", etat="a_valider", contenu=contenu, date_prevue=demain)
        assert (await publications.valider(identifiant, None, "2"))["etat"] == "validee"
        assert (await publications.retoucher(identifiant, "Plus court", "2"))["etat"] == "a_rediger"
        assert [r["texte"] for r in await publications.retouches_ouvertes(identifiant)] == ["Plus court"]
        await publications.fermer_retouches(identifiant)
        assert await publications.retouches_ouvertes(identifiant) == []
        await Database.execute("UPDATE publications SET etat = 'a_valider' WHERE id = %s", (identifiant,))
        refusee = await publications.refuser(identifiant, "2", "Déjà annoncé")
        assert refusee["etat"] == "refusee" and refusee["motif"] == "Déjà annoncé"
        assert (await publications.remettre(identifiant, "2"))["etat"] == "a_valider"
        liste = await publications.liste_complete(lambda i: f"nom-{i}")
        ligne = next(l for l in liste if l["id"] == identifiant)
        assert ligne["contenu"]["titre"] == "Annonce" and ligne["auteur"] == "nom-1"
        assert {"remise", "refus", "retouche", "validation", "creation"} <= {h["quoi"] for h in ligne["historique"]}

    asyncio.run(scenario())


def test_bandeau_et_sujets_dans_le_message(tmp_path, monkeypatch):
    from utils import banniere_publication
    monkeypatch.setattr(banniere_publication, "MEDIAS", tmp_path)
    image = banniere_publication.dessiner("Minecraft", "Un titre très long qui doit tenir sur deux lignes au plus dans le bandeau", "Sous-titre")
    assert image.size == (1100, 423)
    contenu = {"titre": "La semaine n° 51", "texte": "Intro", "bandeau": {"etiquette": "Newsletter", "titre": "La semaine", "sous_titre": "x"},
               "sujets": [{"titre": "Gardé", "texte": "a", "url": "https://minecraft.wiki"}, {"titre": "Retiré", "texte": "b", "garde": False}]}
    _, _, fichier, carte = construire({"contenu_json": publications.serialiser(contenu)})
    assert fichier is not None and fichier.filename.startswith("bandeau-")
    texte = str(carte.to_component_dict())
    assert "Gardé" in texte and "Retiré" not in texte and "https://minecraft.wiki" in texte
    with pytest.raises(HTTPException):
        publications.serialiser({"sujets": [{"titre": "x", "url": "javascript:alert(1)"}]})


def test_limites_et_client_redacteur():
    from outils.redacteur import problemes, prochain_lundi
    from datetime import date
    with pytest.raises(HTTPException):
        publications.serialiser({"titre": "x" * 121})
    with pytest.raises(HTTPException):
        publications.serialiser({"titre": "x", "sujets": [{"titre": "y", "texte": "z" * 300}] * 8, "texte": "t" * 2500})
    bon = {"titre": "La semaine n° 51", "texte": "Intro.", "bandeau": {"titre": "La semaine"}, "sources": ["https://minecraft.wiki"],
           "sujets": [{"titre": "Minecraft", "texte": "Sorti.", "url": "https://minecraft.wiki"}]}
    assert problemes(bon) == []
    mauvais = dict(bon, texte="Sorti — enfin", sources=[])
    assert any("Tiret" in p for p in problemes(mauvais)) and any("sources" in p for p in problemes(mauvais))
    assert prochain_lundi(date(2026, 12, 10)) == date(2026, 12, 14)
    assert prochain_lundi(date(2026, 12, 14)) == date(2026, 12, 21)
