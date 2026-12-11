"""Client local de l'API Kener.

Toutes les erreurs sont converties en ``None`` afin que le salon Discord garde
son dernier etat plutot que d'afficher une erreur technique.
"""
import asyncio
import time

import aiohttp


class KenerClient:
    def __init__(self, base_url, api_key="", session=None):
        self.base_url = str(base_url or "").rstrip("/")
        self.api_key = api_key or ""
        self.session = session
        self._owns_session = session is None

    async def _session(self):
        if self.session is None or self.session.closed:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            self.session = aiohttp.ClientSession(
                headers=headers, timeout=aiohttp.ClientTimeout(total=10)
            )
            self._owns_session = True
        return self.session

    async def close(self):
        if self._owns_session and self.session and not self.session.closed:
            await self.session.close()

    async def get(self, endpoint):
        """Rend le JSON de Kener ou ``None``, sans laisser remonter d'erreur."""
        if not self.base_url:
            return None
        try:
            session = await self._session()
            async with session.get(f"{self.base_url}/api/v4/{endpoint}") as response:
                if response.status >= 400:
                    return None
                return await response.json()
        except Exception:
            return None

    async def latest_monitor_data(self, tag):
        now = int(time.time() // 60 * 60)
        for timestamp in (now, now - 60):
            data = await self.get(f"monitors/{tag}/data/{timestamp}")
            points = data.get("data") if isinstance(data, dict) else None
            if points:
                return points[-1] if isinstance(points, list) else points
        return None

    async def snapshot(self):
        """Charge une photographie complete ou ``None`` si Kener est indisponible."""
        pages, monitors, incidents = await asyncio.gather(
            self.get("pages"), self.get("monitors"), self.get("incidents")
        )
        if not all(isinstance(value, dict) for value in (pages, monitors, incidents)):
            return None
        monitor_list = monitors.get("monitors", [])
        points = await asyncio.gather(*[
            self.latest_monitor_data(monitor.get("tag"))
            for monitor in monitor_list if monitor.get("tag")
        ])
        return {
            "pages": pages.get("pages", []),
            "monitors": monitor_list,
            "points": {
                monitor["tag"]: point
                for monitor, point in zip(
                    [monitor for monitor in monitor_list if monitor.get("tag")], points
                ) if point
            },
            "incidents": incidents.get("incidents", []),
        }
