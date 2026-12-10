#!/usr/bin/env python3
"""Tests hors-ligne du classement Radar Présidentielle 2027 (aucun accès réseau)."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import update_presidentielles as up  # noqa: E402

D = up.NOW.isoformat()


def art(title, hint="Analyses & débats", source="Le Monde"):
    return {"title": title, "url": "https://ex.fr/" + str(abs(hash(title))), "source": source,
            "date": D, "hint": hint, "query": "q", "channel": "Google Actualités"}


def sections(title, **kw):
    a = up.classify(art(title, **kw))
    return None if a is None else a["sections"]


fails = []


def check(cond, label):
    if not cond:
        fails.append(label)


check("Sondages" in sections("Présidentielle 2027 : nouveau sondage Ifop sur les intentions de vote"), "sondage")
check("Candidatures" in sections("Présidentielle 2027 : Éric Zemmour se déclare candidat"), "candidature")
check("Règles & calendrier" in sections("Présidentielle : le Conseil constitutionnel rappelle les règles des parrainages"), "règles")
check("Fact-checking" in sections("Vrai ou faux : ce chiffre cité par un candidat à la présidentielle", hint="Fact-checking", source="AFP Factuel"), "factcheck")
check(sections("Présidentielle 2027 : le programme de Fabien Roussel sur les retraites") == ["Programmes"], "programme sans faux positif retraite")
check(sections("Ligue 1 : le PSG s'impose face à Lyon") is None, "hors sujet")
check(sections("Présidentielle américaine : Trump en campagne") is None, "présidentielle étrangère")
check(up.find_people("Bardella et Retailleau s'affrontent") == ["bardella", "retailleau"], "personnes")
check(up.find_people("Jean-Marie Le Pen, une histoire") == [], "homonyme Le Pen")
check(up.find_people("Marine Le Pen en meeting") == ["le-pen"], "Marine Le Pen")
check(up.find_people("Marion Maréchal et Marine Le Pen") == ["le-pen", "marechal"], "Le Pen + Maréchal")

old = (up.NOW - dt.timedelta(days=3)).isoformat()
a1 = art("Présidentielle 2027 : Jordan Bardella en meeting à Lille")
a2 = dict(a1, url="https://autre.fr/x", channel="RSS direct", source="franceinfo", date=old)
arts, new = up.build([a1, a2])
check(len(arts) == 1 and arts[0]["source"] == "franceinfo", "dédoublonnage")
m = {p["id"]: p for p in up.mentions(arts)}
check(m["bardella"]["d7"] == 1 and sum(m["bardella"]["daily30"]) == 1, "baromètre")

raw = b"""<rss><channel><item><title>Pr\xc3\xa9sidentielle 2027 : sondage Elabe - Les Echos</title>
<link>https://news.google.com/rss/articles/abc?oc=5</link><pubDate>Tue, 08 Dec 2026 07:00:00 GMT</pubDate>
<source url="https://www.lesechos.fr">Les Echos</source></item>
<item><title>Sans date</title><link>https://x.fr/a</link></item></channel></rss>"""
items = up.parse_rss(raw, "Sondages", "q")
check(len(items) == 1 and items[0]["title"] == "Présidentielle 2027 : sondage Elabe" and items[0]["source"] == "Les Echos", "parse_rss")

if fails:
    print("ÉCHECS :", fails)
    sys.exit(1)
print("OK : règles de classement Présidentielle 2027 vérifiées")
