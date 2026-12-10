"""Lecture unique de la configuration.

config.json (hors git) prime ; à défaut, config.example.json sert de modèle.
Les identifiants Discord sont rendus en int par `cfg_id`.
"""
import json
import os

_RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# DH_CONFIG force un fichier précis (les tests prennent config.example.json, jamais la vraie config).
_CHEMINS = ([os.path.join(_RACINE, os.environ["DH_CONFIG"])] if os.environ.get("DH_CONFIG") else
            [os.path.join(_RACINE, "config.json"), os.path.join(_RACINE, "config.example.json")])

_config = None


def charger() -> dict:
    global _config
    if _config is None:
        for chemin in _CHEMINS:
            if os.path.exists(chemin):
                with open(chemin, encoding="utf-8") as f:
                    _config = json.load(f)
                break
        else:
            _config = {}
    return _config


def cfg(chemin: str, defaut=None):
    """cfg("ACCUEIL.SALON_ID", 0) : lit une clé imbriquée, ou rend le défaut."""
    valeur = charger()
    for morceau in chemin.split("."):
        if not isinstance(valeur, dict) or morceau not in valeur:
            return defaut
        valeur = valeur[morceau]
    return valeur


def cfg_id(chemin: str, defaut: int = 0) -> int:
    """Identifiant Discord (salon, rôle) : toujours un int, 0 si absent ou invalide."""
    try:
        return int(cfg(chemin, defaut) or 0)
    except (TypeError, ValueError):
        return 0
