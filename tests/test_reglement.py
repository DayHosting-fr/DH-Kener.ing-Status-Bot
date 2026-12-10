import os
from datetime import datetime, timezone

from cogs.reglement import BANNIERE, charger_contenu, construire


async def test_reglement_tient_dans_les_limites_discord():
    embed, vue = construire(charger_contenu(), datetime(2026, 12, 10, tzinfo=timezone.utc))
    assert len(embed.fields) <= 25
    assert all(len(champ.value) <= 1024 for champ in embed.fields)
    assert len(embed) <= 6000
    assert embed.footer.text == "DayHosting.fr, mis à jour le 10/12/2026"
    assert embed.image.url == "attachment://reglement.png"
    assert [b.url for b in vue.children] == ["https://dayhosting.fr/portail/tickets", "https://dayhosting.fr"]
    assert os.path.exists(BANNIERE)


async def test_reglement_sans_tiret_long_ni_accolade_restante():
    embed, _ = construire(charger_contenu())
    texte = embed.description + "".join(champ.name + champ.value for champ in embed.fields)
    assert "—" not in texte and "–" not in texte
    assert "{" not in texte and "}" not in texte
