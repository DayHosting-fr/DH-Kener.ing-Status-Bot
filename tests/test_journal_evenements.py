from cogs.journal_evenements import tronquer


def test_tronquer_garde_une_longueur_raisonnable():
    assert tronquer("") == "(vide)"
    assert len(tronquer("x" * 1000)) == 900
    assert tronquer("x" * 1000).endswith("...")
