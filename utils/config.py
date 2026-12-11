"""Lecture unique de la configuration.

config.json (hors git) prime ; à défaut, config.example.json sert de modèle.
Les réglages modifiés depuis le panel (table server_settings) passent par-dessus, sans redémarrage :
`appliquer_surcharges` les pose, `cfg` les lit.
Les identifiants Discord sont rendus en int par `cfg_id`.
"""
import copy
import json
import os

_RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# DH_CONFIG force un fichier précis (les tests prennent config.example.json, jamais la vraie config).
_CHEMINS = ([os.path.join(_RACINE, os.environ["DH_CONFIG"])] if os.environ.get("DH_CONFIG") else
            [os.path.join(_RACINE, "config.json"), os.path.join(_RACINE, "config.example.json")])

_fichier = None
_config = None
_surcharges: dict = {}


def _lire_fichier() -> dict:
    global _fichier
    if _fichier is None:
        for chemin in _CHEMINS:
            if os.path.exists(chemin):
                with open(chemin, encoding="utf-8") as f:
                    _fichier = json.load(f)
                break
        else:
            _fichier = {}
    return _fichier


def charger() -> dict:
    """Configuration en vigueur : le fichier, puis les surcharges du panel."""
    global _config
    if _config is None:
        _config = copy.deepcopy(_lire_fichier())
        for chemin, valeur in _surcharges.items():
            noeud = _config
            *parents, feuille = chemin.split(".")
            for morceau in parents:
                if not isinstance(noeud.get(morceau), dict):
                    noeud[morceau] = {}
                noeud = noeud[morceau]
            noeud[feuille] = copy.deepcopy(valeur)
    return _config


def appliquer_surcharges(surcharges: dict) -> None:
    """Remplace toutes les surcharges ({"ACCUEIL.SALON_ID": 123, ...}) ; effet immédiat pour les cogs."""
    global _config, _surcharges
    _surcharges = dict(surcharges)
    _config = None


def valeur_fichier(chemin: str, defaut=None):
    """Valeur du fichier seul, sans les surcharges (pour « Réinitialiser »)."""
    valeur = _lire_fichier()
    for morceau in chemin.split("."):
        if not isinstance(valeur, dict) or morceau not in valeur:
            return defaut
        valeur = valeur[morceau]
    return copy.deepcopy(valeur)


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


def module_actif(section: str) -> bool:
    """Un module coupé depuis le panel (SECTION.ACTIF = false) ne fait plus rien."""
    return cfg(f"{section}.ACTIF", True) is not False
