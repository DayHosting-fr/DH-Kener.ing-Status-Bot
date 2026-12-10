import asyncio

from utils.kener import KenerClient


class Reponse:
    def __init__(self, status, payload):
        self.status, self.payload = status, payload

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False

    async def json(self):
        return self.payload


class Session:
    closed = False

    def __init__(self, responses):
        self.responses = responses

    def get(self, url):
        return Reponse(*self.responses[url.rsplit("/", 1)[-1]])


def test_client_rend_none_sur_erreur_http():
    client = KenerClient("https://status.test", session=Session({"pages": (500, {})}))
    assert asyncio.run(client.get("pages")) is None


def test_client_lit_un_json_local_mocke():
    client = KenerClient("https://status.test", session=Session({"pages": (200, {"pages": []})}))
    assert asyncio.run(client.get("pages")) == {"pages": []}
