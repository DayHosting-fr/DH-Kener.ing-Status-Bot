from types import SimpleNamespace

from cogs.automod import AutomodCog, contient_mot_interdit, normaliser


def test_mot_interdit_ignore_casse_et_accents():
    assert normaliser("Éléphant") == "elephant"
    assert contient_mot_interdit("Un ÉLÉPHANT arrive", ["elephant"]) == "elephant"
    assert contient_mot_interdit("elephante", ["elephant"]) is None


def test_mentions_excessives(monkeypatch):
    valeurs = {"AUTOMOD.MOTS": [], "AUTOMOD.MENTIONS_MAX": 5, "AUTOMOD.SPAM_SECONDES": 5, "AUTOMOD.SPAM_MESSAGES": 5}
    monkeypatch.setattr("cogs.automod.cfg", lambda chemin, defaut=None: valeurs.get(chemin, defaut))
    cog = AutomodCog(SimpleNamespace())
    message = SimpleNamespace(content="bonjour", mentions=list(range(6)), guild=SimpleNamespace(id=1), author=SimpleNamespace(id=2))
    assert cog.raison(message) == "Mentions excessives"
