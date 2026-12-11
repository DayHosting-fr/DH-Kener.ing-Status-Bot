"""Range les rôles de notification sous un séparateur « Notifications ».

Par défaut : lecture seule, affiche seulement ce qui serait fait.
Avec --appliquer : crée ce qui manque (séparateur, rôle Incident) et déplace les rôles. À lancer seulement avec l'accord de Nicolas.

    python scripts/roles_notifications.py            # plan, aucune écriture
    python scripts/roles_notifications.py --appliquer
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.config import cfg  # noqa: E402

API = "https://discord.com/api/v10"
SEPARATEUR = "------------Notifications------------"
ROLES_NOTIFICATION = ["🔔 • Notification", str(cfg("ETAT.NOM_ROLE_ALERTES", "🚨 • Incident"))]
AVANT = "------------Bot------------"  # le groupe Notifications se place juste au-dessus de ce séparateur


def appel(methode, chemin, corps=None):
    entetes = {"Authorization": "Bot " + cfg("DISCORD_BOT_TOKEN", ""), "User-Agent": "DiscordBot (dayhosting, 1.0)",
               "Content-Type": "application/json", "X-Audit-Log-Reason": "Rangement des roles de notification"}
    donnees = json.dumps(corps).encode() if corps is not None else None
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + chemin, data=donnees, headers=entetes, method=methode)) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(float(json.load(e).get("retry_after", 1)) + 0.2)
                continue
            raise
    raise RuntimeError("Discord limite les appels, réessayer plus tard")


def plan(roles):
    """Ordre voulu (du haut vers le bas) des rôles concernés, à partir de la liste actuelle."""
    par_nom = {r["name"]: r for r in roles}
    manquants = [nom for nom in [SEPARATEUR] + ROLES_NOTIFICATION if nom not in par_nom]
    return par_nom, manquants


def main():
    appliquer = "--appliquer" in sys.argv
    guild = str(cfg("GUILD_ID"))
    roles = appel("GET", f"/guilds/{guild}/roles")
    par_nom, manquants = plan(roles)
    if AVANT not in par_nom:
        sys.exit(f"Séparateur de repère introuvable : {AVANT}")
    print("A créer :", ", ".join(manquants) or "rien")
    if appliquer:
        for nom in manquants:
            role = appel("POST", f"/guilds/{guild}/roles", {"name": nom, "mentionable": False, "permissions": "0"})
            print("Créé :", nom, role["id"])
        roles = appel("GET", f"/guilds/{guild}/roles")
        par_nom, _ = plan(roles)
    # Ordre actuel du haut vers le bas (par id : plusieurs rôles portent le même nom), groupe inséré au-dessus de AVANT.
    groupe = [par_nom[nom] for nom in [SEPARATEUR] + ROLES_NOTIFICATION if nom in par_nom]
    ids_groupe = {r["id"] for r in groupe}
    ordre = [r for r in sorted(roles, key=lambda r: -r["position"]) if r["id"] not in ids_groupe and r["name"] != "@everyone"]
    i = next(k for k, r in enumerate(ordre) if r["name"] == AVANT)
    final = ordre[:i] + groupe + ordre[i:]
    print("\nOrdre visé (haut vers bas) :")
    for r in final:
        print(("  > " if r["id"] in ids_groupe else "    ") + r["name"])
    # Le bot ne place aucun rôle au-dessus de son plus haut rôle : on vérifie avant d'écrire.
    moi = appel("GET", "/users/@me")["id"]
    ids_bot = set(appel("GET", f"/guilds/{guild}/members/{moi}")["roles"])
    plafond = max((r["position"] for r in roles if r["id"] in ids_bot), default=0)
    total = len(final)
    cibles = {r["id"]: total - k for k, r in enumerate(final)}
    trop_haut = [r["name"] for r in groupe if cibles[r["id"]] >= plafond]
    if trop_haut:
        print(f"\nImpossible pour le bot : son plus haut rôle est en position {plafond}, sous la place visée de",
              ", ".join(trop_haut) + ". Remonter d'abord le rôle du bot dans Discord.")
        return
    if not appliquer:
        print("\nLecture seule : rien n'a été modifié. Relancer avec --appliquer pour le faire.")
        return
    positions = [{"id": r["id"], "position": cibles[r["id"]]} for r in final
                 if not r.get("managed") and cibles[r["id"]] < plafond and cibles[r["id"]] != r["position"]]
    appel("PATCH", f"/guilds/{guild}/roles", positions)
    print("Rôles rangés.")


if __name__ == "__main__":
    main()
