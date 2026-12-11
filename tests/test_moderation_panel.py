"""Modération depuis le panel : vraies actions Discord, erreurs lisibles, casier, signalements."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import disnake
import pytest

from cogs.moderation import SANCTIONS_TEMPORAIRES, SIGNALEMENTS
from dashboard import moderation as mod
from utils.database import Database

GUILD_ID = 833439085950664714
TOUT = dict(manage_messages=True, moderate_members=True, kick_members=True, ban_members=True)


class Entree:
    def __init__(self, user, reason):
        self.user, self.reason = user, reason


class FausseGuilde:
    def __init__(self):
        self.id = GUILD_ID
        self.owner_id = 1
        self.me = SimpleNamespace(top_role=50)
        self.membres = {}
        self.bannis = {}
        self.appels = []
        self.refus = None

    @property
    def members(self):
        return list(self.membres.values())

    def get_member(self, i):
        return self.membres.get(int(i))

    def get_channel(self, i):
        return None

    def bans(self, limit=None):
        async def it():
            for user_id, (raison, user) in list(self.bannis.items()):
                yield Entree(user, raison)
        return it()

    async def ban(self, cible, reason=None, delete_message_days=0):
        if self.refus:
            raise self.refus
        self.appels.append(("ban", cible.id, delete_message_days))
        membre = self.membres.pop(cible.id, None)
        self.bannis[cible.id] = (reason, membre or utilisateur(cible.id, "inconnu"))

    async def unban(self, cible, reason=None):
        if cible.id not in self.bannis:
            raise disnake.NotFound(SimpleNamespace(status=404, reason="Not Found"), {"message": "Unknown Ban", "code": 10026})
        self.appels.append(("unban", cible.id))
        del self.bannis[cible.id]


def utilisateur(i, pseudo):
    return SimpleNamespace(id=i, name=pseudo, display_name=pseudo, bot=False, created_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
                           display_avatar=SimpleNamespace(url=f"https://cdn/{i}.png"))


def membre(guild, i, pseudo, top_role=1, permissions=None):
    m = utilisateur(i, pseudo)
    m.guild = guild
    m.top_role = top_role
    m.joined_at = datetime(2026, 12, 1, tzinfo=timezone.utc)
    m.current_timeout = None
    m.roles = [SimpleNamespace(id=0, name="@everyone", color=SimpleNamespace(value=0))]
    m.guild_permissions = SimpleNamespace(**(permissions or {k: False for k in TOUT}))
    m.mps = []

    async def timeout(until=None, reason=None):
        guild.appels.append(("timeout", i, until))
        m.current_timeout = until

    async def kick(reason=None):
        guild.appels.append(("kick", i))
        guild.membres.pop(i, None)

    async def send(texte):
        m.mps.append(texte)
        guild.appels.append(("mp", i))

    m.timeout, m.kick, m.send = timeout, kick, send
    guild.membres[i] = m
    return m


@pytest.fixture
async def monde(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "mod.sqlite"))
    await Database.init_db()
    await Database.ensure_tables(SANCTIONS_TEMPORAIRES, SIGNALEMENTS)
    mod.oublier_bans()
    guild = FausseGuilde()
    theo = membre(guild, 10, "theo", top_role=70, permissions=TOUT)
    stagiaire = membre(guild, 11, "stagiaire", top_role=30, permissions=dict(TOUT, ban_members=False, kick_members=False))
    kraken = membre(guild, 20, "kraken")
    hugo = membre(guild, 21, "hugo", top_role=60)
    bot = SimpleNamespace(is_ready=lambda: True, get_guild=lambda i: guild, user=SimpleNamespace(id=99), get_user=lambda i: None,
                          get_channel=lambda i: None)

    async def fetch_user(i):
        raise disnake.NotFound(SimpleNamespace(status=404, reason="Not Found"), {"message": "Unknown User", "code": 10013})

    bot.fetch_user = fetch_user

    async def rien(*a, **k):
        return None

    monkeypatch.setattr(mod, "journaliser", rien)
    return SimpleNamespace(guild=guild, bot=bot, theo=theo, stagiaire=stagiaire, kraken=kraken, hugo=hugo)


async def casier(i):
    return await Database.fetch_all("SELECT * FROM sanctions WHERE user_id = %s ORDER BY id", (str(i),))


async def test_ban_temporaire_reel_puis_annuler_debannit(monde):
    r = await mod.agir(monde.bot, 10, "20", "bannir", "Arnaque au Nitro gratuit", duree="7j", jours_messages=1, mp=True)
    assert r["ok"] and "banni pour 7j" in r["message"]
    assert [a[0] for a in monde.guild.appels] == ["mp", "ban"]
    assert ("ban", 20, 1) in monde.guild.appels
    lignes = await casier(20)
    assert lignes[-1]["type"] == "BANNIR" and lignes[-1]["active"] == 1
    temp = await Database.fetch_all("SELECT * FROM bans_temporaires")
    assert len(temp) == 1 and temp[0]["sanction_id"] == r["sanction_id"]

    a = await mod.annuler(monde.bot, 10, r["sanction_id"], "Annulé depuis le panel")
    assert "débanni" in a["message"]
    assert ("unban", 20) in monde.guild.appels
    assert (await casier(20))[-1]["active"] == 0
    assert await Database.fetch_all("SELECT * FROM bans_temporaires") == []
    with pytest.raises(mod.ErreurMod) as deja:
        await mod.annuler(monde.bot, 10, r["sanction_id"], "")
    assert deja.value.statut == 409


async def test_role_au_dessus_du_bot_erreur_exacte_et_casier_intact(monde):
    with pytest.raises(mod.ErreurMod) as erreur:
        await mod.agir(monde.bot, 10, "21", "muet", "Spam", duree="1h")
    assert erreur.value.statut == 403
    assert "hugo" in erreur.value.message and "au-dessus" in erreur.value.message
    assert await casier(21) == [] and monde.guild.appels == []


async def test_refus_discord_jamais_de_faux_applique(monde):
    monde.guild.refus = disnake.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), {"message": "Missing Permissions", "code": 50013})
    with pytest.raises(mod.ErreurMod) as erreur:
        await mod.agir(monde.bot, 10, "20", "bannir", "Pub", mp=False)
    assert erreur.value.statut == 403 and "Discord refuse" in erreur.value.message
    assert await casier(20) == []


async def test_permission_discord_du_moderateur_respectee(monde):
    with pytest.raises(mod.ErreurMod) as erreur:
        await mod.agir(monde.bot, 11, "20", "bannir", "Pub")
    assert erreur.value.statut == 403 and "bannir des membres" in erreur.value.message
    with pytest.raises(mod.ErreurMod) as inconnu:
        await mod.agir(monde.bot, 555, "20", "avertir", "x")
    assert inconnu.value.statut == 403


async def test_muet_avec_duree_puis_lever(monde):
    with pytest.raises(mod.ErreurMod) as sans:
        await mod.agir(monde.bot, 10, "20", "muet", "Spam")
    assert sans.value.statut == 400
    with pytest.raises(mod.ErreurMod) as trop:
        await mod.agir(monde.bot, 10, "20", "muet", "Spam", duree="40j")
    assert trop.value.statut == 400
    r = await mod.agir(monde.bot, 10, "20", "muet", "Spam", duree="1h", mp=False)
    assert "muet pour 1h" in r["message"]
    fin = monde.kraken.current_timeout
    assert timedelta(minutes=59) < fin - datetime.now(timezone.utc) <= timedelta(hours=1)
    assert (await mod.liste_muets(monde.bot))[0]["id"] == "20"
    r = await mod.agir(monde.bot, 10, "20", "lever", "Erreur", mp=False)
    assert monde.kraken.current_timeout is None
    types = [(l["type"], l["active"]) for l in await casier(20)]
    assert types == [("MUET", 0), ("PARLER", 1)]


async def test_debannir_par_identifiant_et_erreur_si_pas_banni(monde):
    banni = utilisateur(30, "noxfr")
    monde.guild.bannis[30] = ("Publicité", banni)
    fiche = await mod.fiche(monde.bot, "30", 10)
    assert fiche["present"] is False and fiche["ban"]["raison"] == "Publicité"
    assert fiche["peut"]["debannir"]["ok"] and not fiche["peut"]["muet"]["ok"]
    assert "plus sur le serveur" in fiche["peut"]["muet"]["raison"]
    await mod.agir(monde.bot, 10, "30", "debannir", "Fin de peine")
    assert 30 not in monde.guild.bannis
    with pytest.raises(mod.ErreurMod) as erreur:
        await mod.agir(monde.bot, 10, "30", "debannir", "Encore")
    assert erreur.value.statut == 409


async def test_signalement_classe_par_la_sanction_et_fiche_complete(monde):
    message = SimpleNamespace(author=monde.kraken, channel=SimpleNamespace(id=5), id=777, content="free nitro ici", jump_url="https://discord.com/x")
    from cogs.moderation import enregistrer_signalement
    sid = await enregistrer_signalement(GUILD_ID, message, 11)
    assert (await mod.resume(monde.bot))["a_traiter"] == 1
    await mod.ajouter_note(monde.bot, 10, "20", "Déjà vu sur un autre serveur")
    fiche = await mod.fiche(monde.bot, "20", 10)
    assert [s["id"] for s in fiche["signalements"]] == [sid]
    assert {e["type"] for e in fiche["chronologie"]} == {"note", "signalement", "arrivee"}
    await mod.agir(monde.bot, 10, "20", "avertir", "Arnaque", mp=True, signalement_id=sid)
    assert monde.kraken.mps and "avertissement" in monde.kraken.mps[0]
    assert await mod.signalements_ouverts(monde.bot) == []
    journal = await mod.journal(monde.bot)
    assert journal[0]["action"] == "Averti" and journal[0]["auteur"] == "theo"


async def test_recherche_par_pseudo_et_identifiant(monde):
    noms = [m["pseudo"] for m in await mod.chercher(monde.bot, "kra")]
    assert noms == ["kraken"]
    assert (await mod.chercher(monde.bot, "20"))[0]["present"] is True
    assert await mod.chercher(monde.bot, "123") == []
    with pytest.raises(mod.ErreurMod) as erreur:
        await mod.fiche(monde.bot, "123", 10)
    assert erreur.value.statut == 404


async def test_bot_hors_ligne_dit_pourquoi(monde):
    monde.bot.is_ready = lambda: False
    with pytest.raises(mod.ErreurMod) as erreur:
        await mod.chercher(monde.bot, "")
    assert erreur.value.statut == 503 and "hors ligne" in erreur.value.message


async def test_annuler_demande_les_memes_droits_que_sanctionner(monde):
    r = await mod.agir(monde.bot, 10, "20", "bannir", "Pub", mp=False)
    with pytest.raises(mod.ErreurMod) as sans_droit:
        await mod.annuler(monde.bot, 11, r["sanction_id"], "")
    assert sans_droit.value.statut == 403 and "bannir des membres" in sans_droit.value.message
    from cogs.moderation import enregistrer_sanction
    sur_soi = await enregistrer_sanction(GUILD_ID, 11, 10, "AVERTIR", "x")
    with pytest.raises(mod.ErreurMod) as soi:
        await mod.annuler(monde.bot, 11, sur_soi, "")
    assert soi.value.statut == 403
    sur_hugo = await enregistrer_sanction(GUILD_ID, 21, 10, "AVERTIR", "x")
    with pytest.raises(mod.ErreurMod) as dessus:
        await mod.annuler(monde.bot, 11, sur_hugo, "")
    assert dessus.value.statut == 403 and "au-dessus" in dessus.value.message
    assert (await casier(20))[-1]["active"] == 1
