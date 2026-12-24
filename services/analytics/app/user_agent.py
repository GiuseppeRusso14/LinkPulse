"""Riconoscimento di dispositivo e browser dall'header User-Agent.

Bastano poche regole per le categorie mostrate nella dashboard. L'ordine conta:
quasi tutti i browser dichiarano anche "Chrome" o "Safari" per compatibilità.
"""

import re

OTHER = "Altro"

DEVICES = [
    # Programmi automatici, comprese le anteprime dei link nelle app di messaggistica.
    ("Bot", r"bot\b|crawler|spider|preview|facebookexternalhit|whatsapp|curl|wget|python"),
    ("Tablet", r"ipad|tablet|android(?!.*mobile)"),
    ("Smartphone", r"iphone|ipod|mobile"),
    ("Computer", r"windows|macintosh|linux|cros"),
]

BROWSERS = [
    ("Edge", r"edg(e|a|ios)?/"),
    ("Opera", r"opr/|opera"),
    ("Samsung Internet", r"samsungbrowser/"),
    ("Firefox", r"firefox/|fxios/"),
    ("Chrome", r"chrome/|crios/"),
    ("Safari", r"safari/"),
]


def _first_match(rules, text):
    return next((name for name, pattern in rules if re.search(pattern, text, re.I)), OTHER)


def parse(user_agent):
    """Restituisce la coppia (dispositivo, browser)."""
    device = _first_match(DEVICES, user_agent)
    browser = OTHER if device == "Bot" else _first_match(BROWSERS, user_agent)
    return device, browser
