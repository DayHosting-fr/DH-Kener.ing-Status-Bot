"""Authentification et autorisation du panel."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import escape
import secrets
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, Request

from utils.config import cfg


def uri_retour(request: Request) -> str:
    hote = request.headers.get("host", "localhost:25601")
    scheme = "https" if "node02.dayhosting.fr" in hote else "http"
    return f"{scheme}://{hote}/callback"


def url_connexion(request: Request) -> str:
    state = secrets.token_urlsafe(32)
    request.session["oauth_state"] = state
    params = {
        "client_id": str(cfg("PANEL.CLIENT_ID", cfg("DASHBOARD.CLIENT_ID", ""))),
        "redirect_uri": uri_retour(request),
        "response_type": "code",
        "scope": "identify guilds.members.read",
        "state": state,
    }
    return "https://discord.com/api/oauth2/authorize?" + urlencode(params)


async def terminer_connexion(request: Request, code: str, state: str | None) -> bool:
    attendu = request.session.pop("oauth_state", None)
    if not attendu or not state or not secrets.compare_digest(attendu, state):
        request.session.clear()
        return False
    donnees = {
        "client_id": str(cfg("PANEL.CLIENT_ID", cfg("DASHBOARD.CLIENT_ID", ""))),
        "client_secret": str(cfg("PANEL.CLIENT_SECRET", cfg("DASHBOARD.CLIENT_SECRET", ""))),
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": uri_retour(request),
    }
    async with httpx.AsyncClient() as client:
        reponse = await client.post("https://discord.com/api/oauth2/token", data=donnees,
                                    headers={"Content-Type": "application/x-www-form-urlencoded"})
        jeton = reponse.json().get("access_token")
        if not jeton:
            request.session.clear()
            return False
        utilisateur = (await client.get("https://discord.com/api/users/@me",
                                        headers={"Authorization": f"Bearer {jeton}"})).json()
    if not isinstance(utilisateur, dict) or not utilisateur.get("id"):
        request.session.clear()
        return False
    request.session["user"] = utilisateur
    request.session["access_token"] = jeton
    request.session.pop("staff_verifie_le", None)
    return True


def _ids(cle: str) -> set[str]:
    return {str(valeur) for valeur in (cfg(cle, []) or []) if str(valeur)}


async def verifier_staff(request: Request) -> bool:
    utilisateur = request.session.get("user")
    jeton = request.session.get("access_token")
    if not isinstance(utilisateur, dict) or not utilisateur.get("id") or not jeton:
        return False
    maintenant = datetime.now(timezone.utc)
    cache = request.session.get("staff_verifie_le")
    if cache:
        try:
            if maintenant - datetime.fromisoformat(cache) < timedelta(minutes=10):
                return bool(request.session.get("est_staff"))
        except ValueError:
            pass
    identifiant = str(utilisateur["id"])
    if identifiant in _ids("PANEL.PROPRIETAIRES"):
        est_staff = True
    else:
        guild_id = str(cfg("GUILD_ID", ""))
        try:
            async with httpx.AsyncClient() as client:
                reponse = await client.get(
                    f"https://discord.com/api/users/@me/guilds/{guild_id}/member",
                    headers={"Authorization": f"Bearer {jeton}"},
                )
            roles = {str(role) for role in reponse.json().get("roles", [])} if reponse.status_code == 200 else set()
            est_staff = bool(roles & _ids("PANEL.ROLES_STAFF"))
        except httpx.HTTPError:
            est_staff = False
    request.session["staff_verifie_le"] = maintenant.isoformat()
    request.session["est_staff"] = est_staff
    return est_staff


async def exiger_staff(request: Request) -> None:
    if not await verifier_staff(request):
        raise HTTPException(status_code=401, detail="Acces staff requis.")


def page_refus(utilisateur: dict) -> str:
    pseudo = escape(str(utilisateur.get("username", "Utilisateur")))
    identifiant = escape(str(utilisateur.get("id", "Inconnu")))
    return f"<h1>Acces refuse</h1><p>Connecte en tant que <b>{pseudo}</b> (ID: {identifiant}).</p>"
