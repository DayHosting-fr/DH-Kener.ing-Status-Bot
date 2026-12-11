"""Réglages du bot depuis le panel : validation, écriture en base, effet immédiat, réinitialisation."""
import pytest

from utils import config as config_module
from utils import reglages
from utils.config import cfg, module_actif
from utils.database import Database


@pytest.fixture(autouse=True)
async def base(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "reglages.sqlite"))
    await Database.init_db()
    yield
    config_module.appliquer_surcharges({})


def valeurs(cle):
    module = reglages.PAR_CLE[cle]
    return dict(reglages.decrire(module)["valeurs"])


async def test_enregistrer_applique_sans_redemarrer_et_survit_au_rechargement():
    v = valeurs("accueil")
    v["salon"] = "123456789012345678"
    v["roles"] = ["111", "222", "111"]
    await reglages.enregistrer("accueil", False, v, "42")
    assert cfg("ACCUEIL.SALON_ID") == 123456789012345678
    assert cfg("ACCUEIL.ROLES") == [111, 222]
    assert not module_actif("ACCUEIL")
    config_module.appliquer_surcharges({})
    assert cfg("ACCUEIL.SALON_ID") == 833480901094670366
    await reglages.charger_surcharges()
    assert cfg("ACCUEIL.SALON_ID") == 123456789012345678
    decrit = reglages.decrire(reglages.PAR_CLE["accueil"])
    assert decrit["actif"] is False and decrit["modifie_par"] == "42"


async def test_reinitialiser_rend_la_main_au_fichier():
    v = valeurs("automod")
    v["mentions"] = 9
    await reglages.enregistrer("automod", True, v, "42")
    assert cfg("AUTOMOD.MENTIONS_MAX") == 9
    await reglages.reinitialiser("automod", "42")
    assert cfg("AUTOMOD.MENTIONS_MAX") == 5


@pytest.mark.parametrize("cle,champ,valeur", [
    ("automod", "mentions", 0),
    ("automod", "mentions", "beaucoup"),
    ("accueil", "salon", "abc"),
    ("accueil", "depart", "oui"),
    ("bot", "activite", ""),
    ("bot", "type", "danse"),
    ("moderation", "predefinies", [{"libelle": "Spam", "type": "muet", "duree": None}]),
    ("moderation", "predefinies", [{"libelle": "Spam", "type": "muet", "duree": "40j"}]),
    ("moderation", "predefinies", [{"libelle": "A", "type": "avertir"}, {"libelle": "a", "type": "avertir"}]),
])
async def test_valeur_fausse_refusee_avec_le_champ_et_rien_n_est_ecrit(cle, champ, valeur):
    v = valeurs(cle)
    v[champ] = valeur
    avant = dict(config_module.charger())
    with pytest.raises(reglages.ErreurReglage) as erreur:
        await reglages.enregistrer(cle, True, v, "42")
    assert erreur.value.champ == champ
    assert config_module.charger() == avant
    lignes = await Database.fetch_all("SELECT * FROM server_settings WHERE setting_key LIKE 'cfg:%'")
    assert lignes == []


async def test_salon_inconnu_du_serveur_refuse():
    v = valeurs("etat")
    v["salon"] = "999"
    with pytest.raises(reglages.ErreurReglage) as erreur:
        await reglages.enregistrer("etat", True, v, "42", salon_existe=lambda i: i != 999, role_existe=lambda i: True)
    assert "introuvable" in str(erreur.value) and erreur.value.champ == "salon"


async def test_aucun_secret_ni_cle_hors_liste_ne_peut_etre_ecrit():
    chemins = reglages.CHEMINS_AUTORISES
    assert not any(mot in chemin.upper() for chemin in chemins for mot in ("TOKEN", "PASS", "SECRET", "KEY", "JETON", "DATABASE"))
    await Database.execute("INSERT INTO server_settings (setting_key, setting_value) VALUES (%s, %s)", ("cfg:DISCORD_BOT_TOKEN", '"vole"'))
    await reglages.charger_surcharges()
    assert cfg("DISCORD_BOT_TOKEN") == "A_REMPLIR"


async def test_les_neuf_modules_se_decrivent_avec_des_valeurs_valides():
    assert len(reglages.MODULES) == 9
    for module in reglages.MODULES:
        decrit = reglages.decrire(module)
        assert set(decrit["valeurs"]) == {c["cle"] for c in decrit["champs"]}
        assert all("chemin" not in c for c in decrit["champs"])
        await reglages.enregistrer(module["cle"], True, decrit["valeurs"], "42")


async def test_module_coupe_ne_fait_plus_rien():
    from cogs.automod import AutomodCog as AutoModeration
    from types import SimpleNamespace
    v = valeurs("automod")
    await reglages.enregistrer("automod", False, v, "42")
    cog = AutoModeration.__new__(AutoModeration)
    appele = []
    cog.exempte = lambda message: appele.append(message) or True
    await AutoModeration.on_message(cog, SimpleNamespace(content="free nitro"))
    assert appele == []


def test_seul_gerer_le_serveur_modifie_et_aucun_role_dangereux():
    from types import SimpleNamespace
    from fastapi import HTTPException
    import dashboard.main as panel

    class Role:
        def __init__(self, i, nom, position, **droits):
            self.id, self.name, self.position, self.managed = i, nom, position, False
            self.permissions = SimpleNamespace(**droits)

        def is_default(self):
            return self.position == 0

        def __ge__(self, autre):
            return self.position >= autre.position

    roles = {1: Role(1, "Visiteur", 2), 2: Role(2, "Modo", 5, ban_members=True), 3: Role(3, "Chef", 9), 4: Role(4, "Équipe", 6)}
    editeur = SimpleNamespace(id=10, top_role=roles[4], guild_permissions=SimpleNamespace(manage_guild=True, administrator=False))
    modo = SimpleNamespace(id=11, top_role=roles[2], guild_permissions=SimpleNamespace(manage_guild=False, administrator=False))
    guild = SimpleNamespace(owner_id=1, get_role=roles.get, get_member={10: editeur, 11: modo}.get)
    verifier = panel._role_autorise(guild, editeur)
    assert verifier(1) is True
    assert "modération" in verifier(2)
    assert "au-dessus" in verifier(3)
    assert verifier(99) is False
    requete = lambda uid: SimpleNamespace(session={"user": {"id": str(uid)}})
    assert panel._editeur_reglages(requete(10), guild) is editeur
    for uid, statut in ((11, 403), (12, 403)):
        try:
            panel._editeur_reglages(requete(uid), guild)
            raise AssertionError("aurait dû refuser")
        except HTTPException as erreur:
            assert erreur.status_code == statut
