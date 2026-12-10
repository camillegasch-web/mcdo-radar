#!/usr/bin/env python3
"""Radar Présidentielle 2027 : collecte quotidienne d'actualités publiques (Google Actualités + RSS).

Principes :
- seuls les titres, liens, sources et dates publiés par les flux sont conservés ;
- le classement par rubrique et le comptage des personnalités reposent sur les titres ;
- traitement identique pour toutes les personnalités suivies (ordre alphabétique,
  mêmes requêtes, même règle de comptage) ;
- le « baromètre médiatique » compte des titres d'articles, ce n'est pas un sondage.
"""
import concurrent.futures as cf
import datetime as dt
import email.utils
import html
import json
import re
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "presidentielles" / "data"
NOW = dt.datetime.now(dt.timezone.utc)
MAX_DAYS = 240
MAX_ITEMS = 4000

# Liste indicative de personnalités citées dans la course à l'Élysée.
# Elle ne préjuge pas d'une candidature : la liste officielle est publiée par le
# Conseil constitutionnel. « bord » = identifiant de famille politique, identique à
# docs/presidentielles/data/guide.js. « aliases » = formes reconnues dans les titres.
PEOPLE = [
    {"id": "arthaud", "name": "Nathalie Arthaud", "family": "Lutte ouvrière", "bord": "revolutionnaire", "aliases": ["nathalie arthaud", "arthaud"]},
    {"id": "kazib", "name": "Anasse Kazib", "family": "Révolution permanente", "bord": "revolutionnaire", "aliases": ["anasse kazib", "kazib"]},
    {"id": "melenchon", "name": "Jean-Luc Mélenchon", "family": "La France insoumise", "bord": "gauche-radicale", "aliases": ["jean-luc melenchon", "melenchon"]},
    {"id": "roussel", "name": "Fabien Roussel", "family": "Parti communiste", "bord": "communiste", "aliases": ["fabien roussel"]},
    {"id": "tondelier", "name": "Marine Tondelier", "family": "Les Écologistes", "bord": "ecologistes", "aliases": ["marine tondelier", "tondelier"]},
    {"id": "glucksmann", "name": "Raphaël Glucksmann", "family": "Place publique / PS", "bord": "sociale-democratie", "aliases": ["raphael glucksmann", "glucksmann"]},
    {"id": "hollande", "name": "François Hollande", "family": "Parti socialiste", "bord": "sociale-democratie", "aliases": ["francois hollande", "hollande"]},
    {"id": "attal", "name": "Gabriel Attal", "family": "Renaissance", "bord": "centre", "aliases": ["gabriel attal", "attal"]},
    {"id": "philippe", "name": "Édouard Philippe", "family": "Horizons", "bord": "centre", "aliases": ["edouard philippe"]},
    {"id": "retailleau", "name": "Bruno Retailleau", "family": "Les Républicains", "bord": "droite", "aliases": ["bruno retailleau", "retailleau"]},
    {"id": "lisnard", "name": "David Lisnard", "family": "Nouvelle Énergie", "bord": "droite", "aliases": ["david lisnard", "lisnard"]},
    {"id": "villepin", "name": "Dominique de Villepin", "family": "Divers", "bord": "divers", "aliases": ["dominique de villepin", "villepin"]},
    {"id": "le-pen", "name": "Marine Le Pen", "family": "Rassemblement national", "bord": "extreme-droite", "aliases": ["marine le pen"]},
    {"id": "bardella", "name": "Jordan Bardella", "family": "Rassemblement national", "bord": "extreme-droite", "aliases": ["jordan bardella", "bardella"]},
    {"id": "zemmour", "name": "Éric Zemmour", "family": "Reconquête", "bord": "extreme-droite", "aliases": ["eric zemmour", "zemmour"]},
    {"id": "dupont-aignan", "name": "Nicolas Dupont-Aignan", "family": "Debout la France", "bord": "souverainistes", "aliases": ["dupont-aignan", "dupont aignan"]},
    {"id": "philippot", "name": "Florian Philippot", "family": "Les Patriotes", "bord": "souverainistes", "aliases": ["florian philippot", "philippot"]},
    {"id": "asselineau", "name": "François Asselineau", "family": "UPR", "bord": "souverainistes", "aliases": ["francois asselineau", "asselineau"]},
]
PEOPLE_BY_ID = {p["id"]: p for p in PEOPLE}

# Partis cités dans un titre -> famille politique (en plus des personnalités).
PARTY_BORDS = {
    "revolutionnaire": r"lutte ouvriere|\bnpa\b|revolution permanente",
    "gauche-radicale": r"\blfi\b|insoumis|france insoumise",
    "communiste": r"\bpcf\b|communiste",
    "ecologistes": r"\becologistes\b|\beelv\b",
    "sociale-democratie": r"\bps\b|socialiste|place publique",
    "centre": r"\brenaissance\b|\bhorizons\b|\bmodem\b|macroniste|bloc central",
    "droite": r"\blr\b|les republicains|nouvelle energie",
    "extreme-droite": r"\brn\b|rassemblement national|reconquete",
    "souverainistes": r"debout la france|les patriotes|\bupr\b|frexit",
}


def find_bords(title, people):
    t = normal(title)
    bords = [PEOPLE_BY_ID[p]["bord"] for p in people if p in PEOPLE_BY_ID]
    bords += [b for b, rx in PARTY_BORDS.items() if re.search(rx, t)]
    return [b for b in dict.fromkeys(bords) if b != "divers"]


SECTIONS = [
    "Candidatures", "Sondages", "Programmes", "Partis & alliances",
    "Règles & calendrier", "Fact-checking", "Analyses & débats",
]

BASE_QUERIES = {
    "Candidatures": [
        "présidentielle 2027 candidature", "présidentielle 2027 candidat déclaré",
        "présidentielle 2027 investiture", "présidentielle 2027 primaire",
        "présidentielle 2027 parrainages",
    ],
    "Sondages": [
        "sondage présidentielle 2027", "intentions de vote présidentielle 2027",
        "sondage Ifop présidentielle", "sondage Elabe présidentielle",
        "sondage Ipsos présidentielle", "sondage Odoxa OR OpinionWay OR Harris présidentielle",
    ],
    "Programmes": [
        "présidentielle 2027 programme", "présidentielle 2027 propositions",
        "présidentielle 2027 retraites", "présidentielle 2027 pouvoir d'achat",
        "présidentielle 2027 immigration", "présidentielle 2027 écologie climat",
        "présidentielle 2027 sécurité", "présidentielle 2027 dette impôts",
    ],
    "Partis & alliances": [
        "présidentielle 2027 union de la gauche", "présidentielle 2027 droite Les Républicains",
        "présidentielle 2027 Rassemblement national", "présidentielle 2027 bloc central",
        "présidentielle 2027 alliance accord",
    ],
    "Règles & calendrier": [
        "Conseil constitutionnel présidentielle 2027", "Arcom temps de parole présidentielle",
        "CNCCFP comptes de campagne présidentielle", "présidentielle 2027 calendrier date premier tour",
        "inscription listes électorales 2027",
    ],
    "Fact-checking": [
        "présidentielle 2027 fact-checking", "présidentielle 2027 désinformation",
        "présidentielle 2027 vrai ou faux", "présidentielle ingérence étrangère deepfake",
    ],
    "Analyses & débats": [
        "présidentielle 2027 analyse", "présidentielle 2027 débat",
        "présidentielle 2027 décryptage", "présidentielle 2027 entretien",
    ],
}

# Médias consultés par recherche ciblée (site:) dans Google Actualités.
MEDIA = [
    ("Le Monde", "lemonde.fr"), ("Le Figaro", "lefigaro.fr"), ("Libération", "liberation.fr"),
    ("franceinfo", "francetvinfo.fr"), ("Public Sénat", "publicsenat.fr"), ("LCP", "lcp.fr"),
    ("Les Echos", "lesechos.fr"), ("L'Opinion", "lopinion.fr"), ("Ouest-France", "ouest-france.fr"),
    ("La Croix", "la-croix.com"), ("Mediapart", "mediapart.fr"), ("Le Parisien", "leparisien.fr"),
    ("BFMTV", "bfmtv.com"), ("20 Minutes", "20minutes.fr"), ("L'Express", "lexpress.fr"),
    ("Le Point", "lepoint.fr"), ("L'Humanité", "humanite.fr"), ("Marianne", "marianne.net"),
    ("Le JDD", "lejdd.fr"), ("RFI", "rfi.fr"), ("France 24", "france24.com"),
    ("Contexte", "contexte.com"), ("The Conversation", "theconversation.com"),
]
FACTCHECK_MEDIA = [
    ("AFP Factuel", "factuel.afp.com"), ("Les Surligneurs", "lessurligneurs.eu"),
    ("Libération CheckNews", "liberation.fr/checknews"), ("Le Monde Les Décodeurs", "lemonde.fr/les-decodeurs"),
]
DIRECT_FEEDS = [
    ("Le Monde", "https://www.lemonde.fr/politique/rss_full.xml"),
    ("franceinfo", "https://www.francetvinfo.fr/politique.rss"),
    ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_politique.xml"),
    ("Public Sénat", "https://www.publicsenat.fr/rss.xml"),
]


def normal(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "").casefold())
                   if not unicodedata.combining(c)).replace("’", "'")


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", s or ""))).strip()


def parse_date(s):
    try:
        v = email.utils.parsedate_to_datetime(s)
        return (v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc).isoformat()
    except Exception:
        try:
            return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(dt.timezone.utc).isoformat()
        except Exception:
            return None


def get(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; RadarPresidentielle/1.0; public RSS watch)",
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
    })
    with urllib.request.urlopen(req, timeout=16) as res:
        return res.read(2_000_000)


def google_news(query):
    p = urllib.parse.urlencode({"q": query + " when:30d", "hl": "fr", "gl": "FR", "ceid": "FR:fr"})
    return get("https://news.google.com/rss/search?" + p)


ATOM = "{http://www.w3.org/2005/Atom}"


def parse_rss(raw, hint, query, source_name=None, direct=False):
    root = ET.fromstring(raw)
    nodes = root.findall("./channel/item") or root.findall(f".//{ATOM}entry")
    out = []
    for node in nodes[:40]:
        title = clean(node.findtext("title") or node.findtext(f"{ATOM}title"))
        link = (node.findtext("link") or "").strip()
        if not link:
            x = node.find(f"{ATOM}link")
            link = (x.get("href") or "").strip() if x is not None else ""
        if not title or not link.startswith(("http://", "https://")):
            continue
        date_text = node.findtext("pubDate") or node.findtext(f"{ATOM}published") or node.findtext(f"{ATOM}updated") or ""
        date = parse_date(date_text)
        if not date:
            continue  # ne jamais inventer une date de publication
        src = node.find("source")
        source = source_name if direct else (clean(src.text) if src is not None and src.text else source_name)
        source = source or urllib.parse.urlparse(link).netloc.replace("www.", "")
        # Google Actualités suffixe le titre par « - Média » : on le retire.
        if not direct and source and title.endswith(" - " + source):
            title = title[: -len(" - " + source)].strip()
        out.append({"title": title, "url": re.sub(r"[?&]oc=5$", "", link), "source": source,
                    "date": date, "hint": hint, "query": query,
                    "channel": "RSS direct" if direct else "Google Actualités"})
    return out


# --- Classement (titres uniquement) -------------------------------------------------
ELECTION = r"presidentiel|2027|elysee|course a l.elysee|candidat|candidature|premier tour|second tour|parrainage|primaire|scrutin"
RULES = {
    "Sondages": r"sondage|intentions? de vote|\bifop\b|\belabe\b|\bipsos\b|\bodoxa\b|opinionway|harris interactive|toluna|\bcsa\b|\bbva\b|verian|barometre|cote de popularite|popularite",
    "Candidatures": r"candidat|candidature|se declare|se lance|se presente|investi|investiture|primaire|parrainage|ticket|renonce|se retire|retrait de (sa|la) candidature|entre en campagne|annonce sa|ambition presidentielle|ecurie|meeting|lancement de campagne",
    "Programmes": r"programme|proposition|propose|mesure|projet|promet|retraite|pouvoir d.achat|immigration|impot|fiscal|dette|deficit|economi|ecologi|climat|securite|sante|education|ecole|logement|nucleaire|europe|agricult|smic|salaire|chomage|defense|institution|referendum|proportionnelle",
    "Partis & alliances": r"alliance|union|accord|rassemblement|\bparti\b|\blr\b|\brn\b|\bps\b|\blfi\b|insoumis|renaissance|horizons|ecologiste|\bnfp\b|nouveau front populaire|gauche|droite|centre|socle commun|bloc central|majorite|coalition|reconquete|modem|communiste|congres",
    "Règles & calendrier": r"conseil constitutionnel|cnccfp|arcom|temps de parole|comptes? de campagne|calendrier|date du (premier|second|1er|2e) tour|parrainages|financement|loi electorale|procuration|listes electorales|inscription|decret|convocation des electeurs|depenses de campagne|plafond",
    "Fact-checking": r"fact.?check|verif|intox|\bfaux\b|fausse|trompeu|decodeurs|checknews|factuel|desinformation|deepfake|ingerence|manipulation|rumeur|infox|vrai ou faux|surligneurs",
    "Analyses & débats": r"analyse|tribune|debat|entretien|interview|editorial|decryptage|chronique|enquete|portrait|pourquoi|comment |ce que|strategie|bilan|tendance",
}
FACT_SOURCES = r"afp factuel|factuel|surligneurs|checknews|decodeurs"
NOISE = r"etats-unis|american|trump|biden|kamala|harris pour|presidentielle (americaine|bresilienne|portugaise|polonaise|roumaine|colombienne|chilienne|ivoirienne|camerounaise|gabonaise|beninoise|tunisienne|algerienne)|horoscope|loto|football|ligue 1|tennis|rugby|en 2027 le club"


def find_people(title):
    t = normal(title)
    found = []
    for p in PEOPLE:
        if any(re.search(r"(?<![a-z])" + re.escape(normal(a)) + r"(?![a-z])", t) for a in p["aliases"]):
            found.append(p["id"])
    # « Le Pen » seul : uniquement si aucun autre Le Pen n'est nommé.
    if "le-pen" not in found and re.search(r"(?<![a-z])le pen(?![a-z])", t) and "marion" not in t and "jean-marie" not in t:
        found.append("le-pen")
    return found


def classify(a):
    t = normal(a["title"])
    src = normal(a.get("source"))
    if re.search(NOISE, t):
        return None
    people = find_people(a["title"])
    election = bool(re.search(ELECTION, t))
    # Pertinence : l'élection doit être citée, ou une personnalité suivie dans un
    # contexte explicitement politique/électoral provenant d'une requête dédiée.
    if not election and not (people and a.get("hint") in ("Personnalités",) and re.search(r"campagne|sondage|programme|candidat|presiden|elect|vote|meeting", t)):
        return None
    sections = [name for name, rx in RULES.items() if re.search(rx, t)]
    if re.search(FACT_SOURCES, src) and "Fact-checking" not in sections:
        sections.append("Fact-checking")
    hint = a.get("hint")
    if hint in SECTIONS and hint not in sections and hint in ("Sondages", "Fact-checking", "Règles & calendrier"):
        # Les requêtes très ciblées peuvent conserver leur rubrique d'origine
        # seulement si le titre reste dans le champ électoral.
        if election:
            sections.append(hint)
    if not sections:
        sections = ["Analyses & débats"] if election else []
    if not sections:
        return None
    a["sections"] = list(dict.fromkeys(sections))
    a["section"] = hint if hint in a["sections"] else a["sections"][0]
    a["people"] = people
    a["bords"] = find_bords(a["title"], people)
    return a


def score(a):
    days = max(0.0, (NOW - dt.datetime.fromisoformat(a["date"])).total_seconds() / 86400)
    s = 20
    s += 18 if "Candidatures" in a["sections"] else 0
    s += 14 if "Sondages" in a["sections"] else 0
    s += 14 if "Règles & calendrier" in a["sections"] else 0
    s += 12 if "Programmes" in a["sections"] else 0
    s += 12 if "Fact-checking" in a["sections"] else 0
    s += 6 if a.get("people") else 0
    s += 6 if re.search(r"presidentiel|2027", normal(a["title"])) else 0
    s += 16 if days <= 2 else 10 if days <= 7 else 4 if days <= 21 else 0
    return min(100, s)


def dedupe_key(a):
    base = re.sub(r"[^a-z0-9]+", "", normal(a["title"]))
    return base if len(base) >= 24 else re.sub(r"/$", "", a["url"].split("?")[0]).lower()


# --- Podcasts & vidéos ------------------------------------------------------------------
# Podcasts : recherchés dans le répertoire public Apple Podcasts, puis lecture du flux RSS.
PODCASTS = [
    ("Le Temps du débat", "Le Temps du débat"),
    ("L'Heure du Monde", "L'Heure du Monde"),
    ("Les Informés", "Les informés de franceinfo"),
    ("L'invité de 8h20", "L'invité de 8h20 le grand entretien"),
    ("Code source", "Code source Le Parisien"),
    ("Actus du jour", "HugoDécrypte Actus du jour"),
    ("Le débat de midi", "Le débat de midi France Inter"),
    ("La Story", "La Story Les Echos"),
]
# Vidéos : chaînes YouTube (identifiant résolu depuis la page publique de la chaîne).
YOUTUBE = [
    ("LCP", "@LCP"), ("Public Sénat", "@publicsenat"), ("franceinfo", "@franceinfo"),
    ("HugoDécrypte", "@HugoDecrypte"), ("Le Monde", "@lemondefr"), ("France 24", "@FRANCE24"),
    ("ARTE", "@arte"), ("Le Figaro", "@LeFigaro"), ("BFMTV", "@BFMTV"), ("CNEWS", "@CNEWS"),
    ("Mediapart", "@Mediapart"), ("Brut", "@brut"),
]
MEDIA_DAYS = 45
MEDIA_RELEVANT = r"presidentiel|2027|elysee|candidat|campagne|programme|debat|sondage|meeting|election|vote|scrutin|primaire"


def media_item(entry, kind, show):
    t = normal(entry["title"])
    people = find_people(entry["title"])
    if re.search(NOISE, t) or not (re.search(MEDIA_RELEVANT, t) or people):
        return None
    if not (re.search(r"presidentiel|2027|elysee|candidat|campagne|primaire", t) or people):
        return None  # « débat » ou « vote » seuls sont trop vagues
    try:
        if (NOW - dt.datetime.fromisoformat(entry["date"])).days > MEDIA_DAYS:
            return None
    except ValueError:
        return None
    return {"title": entry["title"], "url": entry["url"], "date": entry["date"], "type": kind,
            "show": show, "people": people, "bords": find_bords(entry["title"], people)}


def podcast_work(item):
    label, term = item
    try:
        q = urllib.parse.urlencode({"term": term, "entity": "podcast", "media": "podcast", "country": "fr", "limit": "10"})
        found = json.loads(get("https://itunes.apple.com/search?" + q)).get("results", [])
        want = normal(label)
        best = next((r for r in found if normal(r.get("collectionName", "")).startswith(want)), None)
        if not best or not best.get("feedUrl"):
            return label, [], None, "Émission non trouvée dans le répertoire public"
        entries = parse_rss(get(best["feedUrl"]), "Podcast", label, source_name=label, direct=True)
        items = [m for e in entries if (m := media_item(e, "podcast", label))]
        return label, items, best.get("collectionViewUrl"), None
    except Exception as e:
        return label, [], None, str(e)[:160]


def youtube_work(item):
    label, handle = item
    try:
        page = get("https://www.youtube.com/" + handle).decode("utf-8", "ignore")
        m = re.search(r'"(?:channelId|externalId)":"(UC[\w-]{22})"', page) or re.search(r"channel/(UC[\w-]{22})", page)
        if not m:
            return label, [], None, "Identifiant de chaîne introuvable"
        raw = get("https://www.youtube.com/feeds/videos.xml?channel_id=" + m.group(1))
        entries = parse_rss(raw, "Vidéo", label, source_name=label, direct=True)
        items = [x for e in entries if (x := media_item(e, "video", label))]
        return label, items, "https://www.youtube.com/" + handle, None
    except Exception as e:
        return label, [], None, str(e)[:160]


def collect_media(old_items):
    merged = {i["url"]: i for i in old_items
              if (NOW - dt.datetime.fromisoformat(i["date"])).days <= MEDIA_DAYS}
    shows, errors = [], []
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(podcast_work, PODCASTS)) + list(pool.map(youtube_work, YOUTUBE))
    for label, items, link, err in results:
        if err:
            errors.append({"source": label, "error": err})
        shows.append({"name": label, "url": link, "ok": err is None})
        for i in items:
            merged.setdefault(i["url"], i)
    items = sorted(merged.values(), key=lambda x: x["date"], reverse=True)[:600]
    return {"updated_at": NOW.isoformat(), "items": items, "shows": shows, "errors": errors,
            "method": "Derniers épisodes et vidéos dont le titre concerne la présidentielle ou cite une personnalité suivie."}


# --- Collecte ------------------------------------------------------------------------
def jobs():
    out = []
    for section, queries in BASE_QUERIES.items():
        out += [(section, q, None, None) for q in queries]
    for p in PEOPLE:
        out.append(("Personnalités", f'"{p["name"]}" présidentielle', None, None))
    for name, domain in MEDIA:
        out.append(("Analyses & débats", f"site:{domain} présidentielle 2027", name, None))
    for name, domain in FACTCHECK_MEDIA:
        out.append(("Fact-checking", f"site:{domain} présidentielle OR candidat OR 2027", name, None))
    out += [("Analyses & débats", f"Flux {name}", name, url) for name, url in DIRECT_FEEDS]
    return out


def work(job):
    hint, q, source, url = job
    try:
        raw = get(url) if url else google_news(q)
        return job, parse_rss(raw, hint, q, source_name=source, direct=bool(url)), None
    except Exception as e:  # une source en panne ne bloque pas la collecte
        return job, [], str(e)[:160]


def age_days(a):
    return max(0, (NOW - dt.datetime.fromisoformat(a["date"])).days)


def mentions(articles):
    out = []
    for p in PEOPLE:
        mine = [a for a in articles if p["id"] in a.get("people", [])]
        d7 = [a for a in mine if age_days(a) < 7]
        d30 = [a for a in mine if age_days(a) < 30]
        daily = [0] * 30
        for a in d30:
            daily[29 - age_days(a)] += 1
        out.append({"id": p["id"], "name": p["name"], "family": p["family"], "bord": p["bord"],
                    "d7": len(d7), "d30": len(d30), "daily30": daily,
                    "latest": [{"title": a["title"], "url": a["url"], "source": a["source"], "date": a["date"]} for a in mine[:3]]})
    return out


def write(name, var, payload):
    (OUT / f"{name}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / f"{name}.js").write_text(f"window.{var} = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")


def build(raw_articles, previous_keys=frozenset(), stats=None):
    cutoff = NOW - dt.timedelta(days=MAX_DAYS)
    merged = {}
    for a in raw_articles:
        when = dt.datetime.fromisoformat(a["date"])
        if not (cutoff <= when <= NOW + dt.timedelta(hours=6)):
            continue
        a = classify(dict(a))
        if a is None:
            continue
        k = dedupe_key(a)
        cur = merged.get(k)
        if cur is None:
            merged[k] = a
            continue
        cur["sections"] = list(dict.fromkeys(cur["sections"] + a["sections"]))
        cur["people"] = list(dict.fromkeys(cur["people"] + a["people"]))
        cur["bords"] = list(dict.fromkeys(cur.get("bords", []) + a.get("bords", [])))
        if a.get("channel") == "RSS direct" and cur.get("channel") != "RSS direct":
            cur.update(url=a["url"], source=a["source"], channel=a["channel"])
    articles = sorted(merged.values(), key=lambda x: x["date"], reverse=True)[:MAX_ITEMS]
    for a in articles:
        a["score"] = score(a)
    new_count = sum(dedupe_key(a) not in previous_keys for a in articles)
    return articles, new_count


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        old = json.loads((OUT / "news.json").read_text(encoding="utf-8")).get("articles", [])
    except Exception:
        old = []
    previous = {dedupe_key(a) for a in old}
    full = jobs()
    collected, errors, ok = list(old), [], 0
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for job, found, err in pool.map(work, full):
            if err:
                errors.append({"source": job[2] or job[1], "error": err})
                continue
            ok += 1
            collected += found
    if ok == 0:
        raise RuntimeError("Aucun flux disponible ; historique conservé. " + str(errors[:3]))
    # Les nouveaux articles passent après l'historique : on garde la 1re version vue.
    articles, new_count = build(collected, previous)
    info = {
        "updated_at": NOW.isoformat(), "sources_ok": ok, "sources_total": len(full),
        "new_count": new_count, "source_errors": errors[:20],
        "source_count": len({a["source"] for a in articles}),
        "sections": SECTIONS,
        "people": [{k: p[k] for k in ("id", "name", "family", "bord")} for p in PEOPLE],
        "method": "Classement automatique sur le titre, la source et la date ; aucune lecture du texte intégral.",
        "articles": articles,
    }
    write("news", "PRESI_DATA", info)
    write("mentions", "PRESI_MENTIONS", {
        "updated_at": NOW.isoformat(),
        "method": "Nombre de titres d'articles collectés citant la personnalité. Mesure d'exposition dans les titres collectés, pas une intention de vote.",
        "people": mentions(articles),
    })
    try:
        old_media = json.loads((OUT / "media.json").read_text(encoding="utf-8")).get("items", [])
    except Exception:
        old_media = []
    media = collect_media(old_media)
    write("media", "PRESI_MEDIA", media)
    print(f"PODCASTS & VIDÉOS : {len(media['items'])} éléments ; {len(media['errors'])} sources en erreur")
    print(f"COLLECTE : {ok}/{len(full)} flux ; {new_count} nouveaux ; {len(articles)} articles ; {info['source_count']} médias")
    if errors:
        print(f"ATTENTION : {len(errors)} sources indisponibles :", errors[:3])


if __name__ == "__main__":
    main()
