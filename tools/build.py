#!/usr/bin/env python3
"""Genera le pagine statiche di roadto2028.it a partire da data/.

Uso: python3 tools/build.py
Legge data/index.json, data/editions/*.json, data/polls.json e scrive:
  index.html (home), 404.html, sitemap.xml, robots.txt,
  edizioni/, candidati/, termometro/, sondaggi/, viaggi/, temi/, cerca/, og/ (immagini per le anteprime).
Le cartelle generate vengono svuotate e riscritte a ogni esecuzione: non modificarle a mano.
Lo stile sta in assets/site.css, l'interattività (grafici, mappa, filtri, ricerca) in assets/site.js.
Solo libreria standard di Python; Pillow serve per le immagini di anteprima (se manca, si usa logo.png)."""
import json, os, re, shutil, hashlib
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://roadto2028.it"
NAME = "Road to 2028"
TAGLINE = "La corsa alla Casa Bianca 2028 settimana per settimana"
AUTHOR = "Alberto Bellotto"
GEN_DIRS = ["edizioni", "candidati", "termometro", "sondaggi", "viaggi", "temi", "cerca", "og"]
CF = """<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "d3a96add5a404d73a1a4ebce8bbb9c68"}'></script><!-- End Cloudflare Web Analytics -->"""
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
ARR = {"up": "▲", "down": "▼", "eq": "="}
ARR_LABEL = {"up": "sale", "down": "scende", "eq": "stabile"}
PARTY = {"D": "Democratici", "R": "Repubblicani"}
RACES = {"D": "Primarie democratiche", "R": "Primarie repubblicane", "approval": "Approvazione di Trump", "h2h": "Sfide dirette"}
TEMI = {"regole": ("Regole e calendario", "Regole e calendario delle primarie 2028: DNC e RNC, Stati che votano per primi, dibattiti, delegati."),
        "soldi": ("Soldi", "I soldi della corsa al 2028: finanziatori, megadonatori, super PAC, raccolte fondi e depositi FEC."),
        "sondaggi": ("Sondaggi", "Che cosa dicono i sondaggi sul 2028, settimana per settimana: primarie, approvazione di Trump, sfide dirette.")}
US = [["AK","Alaska",0,0],["ME","Maine",11,0],["VT","Vermont",10,1],["NH","New Hampshire",11,1],["WA","Washington",1,2],["ID","Idaho",2,2],["MT","Montana",3,2],["ND","North Dakota",4,2],["MN","Minnesota",5,2],["IL","Illinois",6,2],["WI","Wisconsin",7,2],["MI","Michigan",8,2],["NY","New York",9,2],["RI","Rhode Island",10,2],["MA","Massachusetts",11,2],["OR","Oregon",1,3],["NV","Nevada",2,3],["WY","Wyoming",3,3],["SD","South Dakota",4,3],["IA","Iowa",5,3],["IN","Indiana",6,3],["OH","Ohio",7,3],["PA","Pennsylvania",8,3],["NJ","New Jersey",9,3],["CT","Connecticut",10,3],["CA","California",1,4],["UT","Utah",2,4],["CO","Colorado",3,4],["NE","Nebraska",4,4],["MO","Missouri",5,4],["KY","Kentucky",6,4],["WV","West Virginia",7,4],["VA","Virginia",8,4],["MD","Maryland",9,4],["DE","Delaware",10,4],["AZ","Arizona",2,5],["NM","New Mexico",3,5],["KS","Kansas",4,5],["AR","Arkansas",5,5],["TN","Tennessee",6,5],["NC","North Carolina",7,5],["SC","South Carolina",8,5],["DC","Washington DC",9,5],["OK","Oklahoma",4,6],["LA","Louisiana",5,6],["MS","Mississippi",6,6],["AL","Alabama",7,6],["GA","Georgia",8,6],["HI","Hawaii",0,7],["TX","Texas",4,7],["FL","Florida",9,7]]
STN = {s[0]: s[1] for s in US}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# ---------------------------------------------------------------- dati
def load():
    ix = json.load(open(os.path.join(ROOT, "data", "index.json")))
    eds = []
    for d in ix.get("editions", []):
        if not DATE_RE.match(str(d)):
            continue
        p = os.path.join(ROOT, "data", "editions", d + ".json")
        if os.path.exists(p):
            e = json.load(open(p))
            if DATE_RE.match(str(e.get("date", ""))):
                eds.append(e)
    eds.sort(key=lambda e: e["date"], reverse=True)
    pp = os.path.join(ROOT, "data", "polls.json")
    polls = json.load(open(pp)) if os.path.exists(pp) else []
    return eds, polls

def esc(s):
    return escape("" if s is None else str(s), quote=True)

def fdate(d, year=True):
    p = str(d or "").split("-")
    if len(p) != 3:
        return esc(d)
    try:
        s = "%d %s" % (int(p[2]), MESI[int(p[1]) - 1])
    except (ValueError, IndexError):
        return esc(d)
    return s + (" " + p[0] if year else "")

def trunc(s, n=158):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= n:
        return s
    cut = s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:.–- ")
    return cut + "…"

def fit(prefix, parts, n=158, sep="; ", end="."):
    """Aggiunge pezzi interi finché la descrizione sta in n caratteri: niente frasi tagliate a metà."""
    out = prefix
    for i, x in enumerate(parts):
        cand = out + (sep if i else "") + x
        if len(cand + end) > n:
            break
        out = cand
    return out.rstrip(".") + end

def ok_url(u):
    return isinstance(u, str) and u.startswith("https://")

def fonti(lst):
    lst = [f for f in (lst or []) if isinstance(f, dict)]
    if not lst:
        return ""
    out = []
    for f in lst:
        if ok_url(f.get("url")):
            out.append('<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(f["url"]), esc(f.get("label") or f["url"])))
        elif f.get("label"):
            out.append(esc(f["label"]))
    return '<div class="fonti"><span class="lab">Fonti:</span> ' + " · ".join(out) + "</div>" if out else ""

def ed_url(d):
    return "/edizioni/%s/" % d

def cand_url(slug):
    return "/candidati/%s/" % slug

# ---------------------------------------------------------------- indici
def build_index(eds, polls):
    C = {}
    def add(slug, name, party, date=None):
        if not slug or not SLUG_RE.match(slug):
            return None
        c = C.setdefault(slug, {"slug": slug, "name": name or slug, "party": party, "dates": set(), "trends": {}, "entries": [], "trips": []})
        if name and not c.get("_named"):
            c["name"], c["_named"] = name, True
        if party in ("D", "R"):
            c["party"] = party
        if date:
            c["dates"].add(date)
        return c
    for e in sorted(eds, key=lambda e: e["date"]):
        for x in e.get("candidati") or []:
            names = x.get("names") or []
            for i, s in enumerate(x.get("slugs") or []):
                c = add(s, names[i] if i < len(names) else x.get("title"), x.get("party"), e["date"])
                if c:
                    c["entries"].append((e["date"], x))
        for p in ("D", "R"):
            for t in (e.get("termometro") or {}).get(p) or []:
                c = add(t.get("slug"), t.get("name"), p)
                if c:
                    c["trends"][e["date"]] = t
                    c["name"] = t.get("name") or c["name"]
    for v in all_trips(eds):
        c = add(v.get("slug"), v.get("name"), v.get("party"))
        if c:
            c["trips"].append(v)
    for c in C.values():
        c["polls"] = sorted([p for p in polls if any(r.get("slug") == c["slug"] for r in p.get("results") or [])
                             or any(pr.get(k, {}).get("slug") == c["slug"] for pr in p.get("pairs") or [] for k in ("a", "b"))],
                            key=lambda p: str(p.get("fieldEnd")), reverse=True)
        c["last_trend"] = c["trends"][max(c["trends"])] if c["trends"] else None
        c["weight"] = len(c["dates"]) + len(c["trends"])
    return {k: v for k, v in C.items() if v["party"] in ("D", "R")}

def all_trips(eds):
    seen, out = set(), []
    for e in sorted(eds, key=lambda e: e["date"], reverse=True):
        for v in e.get("viaggi") or []:
            k = "|".join(str(v.get(x, "")) for x in ("slug", "dateStart", "luogo", "usState", "paese"))
            if k in seen:
                continue
            seen.add(k)
            out.append(dict(v, ed=e["date"]))
    return sorted(out, key=lambda v: str(v.get("dateStart") or ""), reverse=True)

# ---------------------------------------------------------------- blocchi HTML
def cname(C, slug, name, party=None, cls=""):
    """Nome di un candidato con link alla scheda, se esiste."""
    dot = '<span class="party %s"></span>' % esc(party) if party in ("D", "R") else ""
    if slug in C:
        return '<a href="%s"%s>%s%s</a>' % (cand_url(slug), ' class="%s"' % cls if cls else "", dot, esc(name))
    return dot + esc(name)

def board(C, e):
    t = e.get("termometro") or {}
    def col(p):
        rows = "".join('<div class="row"><div class="arr %s" aria-label="%s">%s</div><div>%s<p>%s</p></div></div>' % (
            esc(r.get("trend")), ARR_LABEL.get(r.get("trend"), ""), ARR.get(r.get("trend"), "="), cname(C, r.get("slug"), r.get("name")), esc(r.get("note")))
            for r in t.get(p) or [])
        return '<div class="col %s"><h3>%s</h3>%s</div>' % (p, PARTY[p], rows or '<p class="note">Nessuna valutazione.</p>')
    return '<div class="board">%s%s</div><p class="note">Valutazione editoriale sulla base delle notizie della settimana.</p>' % (col("D"), col("R"))

def items_html(sec, date=None, sect_id=None):
    its = (sec or {}).get("items") or []
    if not its:
        return '<p class="meta">Nessuna novità rilevante questa settimana.</p>'
    out = []
    for i in its:
        tag = ' <a class="tag" href="%s%s">%s</a>' % (ed_url(date), "#" + sect_id if sect_id else "", fdate(date)) if date else ""
        body = ('<p><span class="lab">Cosa è successo:</span> %s</p>' % esc(i.get("cosa"))) if i.get("cosa") else '<p>%s</p>' % esc(i.get("text"))
        if i.get("perche"):
            body += '<p><span class="lab">Perché conta:</span> %s</p>' % esc(i["perche"])
        out.append('<div class="entry"><h3>%s%s</h3>%s%s</div>' % (esc(i.get("title")), tag, body, fonti(i.get("fonti"))))
    return "".join(out) + fonti((sec or {}).get("fonti"))

def cand_entry(C, x, date=None):
    slugs, names = x.get("slugs") or [], x.get("names") or []
    title = esc(x.get("title"))
    if len(slugs) == 1 and slugs[0] in C:
        title = '<a href="%s" style="color:inherit">%s</a>' % (cand_url(slugs[0]), title)
    tag = ' <a class="tag" href="%s">%s</a>' % (ed_url(date), fdate(date)) if date else ""
    h = '<div class="entry"><h3><span class="party %s"></span>%s%s</h3>' % (esc(x.get("party")), title, tag)
    if len(slugs) > 1:
        links = [cname(C, s, names[i] if i < len(names) else s) for i, s in enumerate(slugs)]
        h += '<p class="meta">Schede: %s</p>' % " · ".join(links)
    if x.get("cosa"):
        h += '<p><span class="lab">Cosa ha fatto:</span> %s</p>' % esc(x["cosa"])
    if x.get("perche"):
        h += '<p><span class="lab">Perché conta:</span> %s</p>' % esc(x["perche"])
    return h + fonti(x.get("fonti")) + "</div>"

def tdate(v):
    if v.get("dateLabel"):
        return esc(v["dateLabel"])
    s = fdate(v.get("dateStart"), False)
    if v.get("dateEnd") and v["dateEnd"] != v.get("dateStart"):
        s += "–" + fdate(v["dateEnd"], False)
    return s

def tplace(v):
    s = esc(v.get("luogo") or "")
    if v.get("usState"):
        s += (", " if s else "") + esc(STN.get(v["usState"], v["usState"]))
    elif v.get("paese") and v["paese"] != "Stati Uniti":
        s += (", " if s else "") + esc(v["paese"])
    return s

def trip_rows(C, lst, show_cand=True, data_attrs=False):
    if not lst:
        return '<p class="meta">Nessun viaggio registrato.</p>'
    rows = []
    for v in lst:
        da = ' data-party="%s" data-slug="%s" data-st="%s" data-ann="%s" data-abroad="%s"' % (
            esc(v.get("party")), esc(v.get("slug")), esc(v.get("usState") or ""), "1" if v.get("stato") == "annunciato" else "",
            "1" if (v.get("paese") and v["paese"] != "Stati Uniti") else "") if data_attrs else ""
        rows.append("<tr%s><td class=\"when\">%s%s</td>%s<td>%s</td><td><span class=\"pill\">%s</span></td><td>%s%s</td></tr>" % (
            da, tdate(v), ' <span class="pill ann">annunciato</span>' if v.get("stato") == "annunciato" else "",
            "<td>%s</td>" % cname(C, v.get("slug"), v.get("name"), v.get("party")) if show_cand else "",
            tplace(v), esc(v.get("tipo") or ""), esc(v.get("nota") or ""), fonti(v.get("fonti"))))
    return ('<div class="scroll"><table><thead><tr><th>Date</th>%s<th>Dove</th><th>Tipo</th><th>Note e fonti</th></tr></thead><tbody>%s</tbody></table></div>'
            % ("<th>Candidato</th>" if show_cand else "", "".join(rows)))

def pdate(p):
    if p.get("dateApprox"):
        return esc(p.get("dateLabel") or fdate(p.get("fieldEnd")))
    a, b = str(p.get("fieldStart") or ""), str(p.get("fieldEnd") or "")
    if not a or a == b:
        return fdate(b)
    if a[:7] == b[:7]:
        return "%d-%s" % (int(a[8:]), fdate(b))
    return fdate(a, a[:4] != b[:4]) + " – " + fdate(b)

def color_map(polls, race):
    """Colori stabili: prima i nomi dell'ultimo sondaggio nazionale (in ordine di %), poi gli altri per frequenza."""
    cnt = {}
    for p in polls:
        if p.get("race") == race:
            for x in p.get("results") or []:
                cnt[x["slug"]] = cnt.get(x["slug"], 0) + 1
    lp = latest_poll(polls, race) or latest_poll(polls, race, False)
    order = [x["slug"] for x in sorted_results(lp)] if lp else []
    order += sorted([s for s in cnt if s not in order], key=lambda s: (-cnt[s], s))
    return {s: ("var(--s%d)" % (i + 1) if i < 6 else "var(--mute)") for i, s in enumerate(order)}

def sorted_results(p):
    return sorted(p.get("results") or [], key=lambda x: -(x.get("pct") or 0))

def poll_card(C, polls, p, show_race=True):
    if p.get("race") == "h2h":
        body = "".join('<p><strong>%s %s%%</strong> – %s %s%% <span class="meta">(scarto %+d)</span></p>' % (
            cname(C, pr["a"].get("slug"), pr["a"].get("name")), esc(pr["a"].get("pct")), cname(C, pr["b"].get("slug"), pr["b"].get("name")),
            esc(pr["b"].get("pct")), (pr["a"].get("pct") or 0) - (pr["b"].get("pct") or 0)) for pr in p.get("pairs") or [])
    else:
        cm = color_map(polls, p.get("race"))
        mx = max([60] + [x.get("pct") or 0 for x in p.get("results") or []])
        body = '<div class="bars viz">' + "".join('<div class="bar"><span>%s</span><span class="t"><b style="width:%.1f%%;background:%s"></b></span><span class="v">%s%%</span></div>' % (
            cname(C, x.get("slug"), x.get("name")), 100 * (x.get("pct") or 0) / mx, cm.get(x.get("slug"), "var(--ink)"), esc(x.get("pct"))) for x in sorted_results(p)) + "</div>"
    info = " · ".join(esc(x) for x in [p.get("universe"), p.get("sample") and "campione " + str(p["sample"]), p.get("moe") and "margine " + str(p["moe"])] if x)
    return '<div class="pcard" id="p-%s"><h3>%s<span class="meta">%s%s · %s</span></h3><p class="meta">%s</p>%s%s%s</div>' % (
        esc(p.get("id")), esc(p.get("pollster")), (RACES.get(p.get("race"), "") + " · ") if show_race else "", esc(p.get("scope")), pdate(p),
        info, body, '<p class="meta">%s</p>' % esc(p["note"]) if p.get("note") else "", fonti(p.get("fonti")))

def latest_poll(polls, race, national=True):
    lst = [p for p in polls if p.get("race") == race and (not national or p.get("scope") == "Nazionale")]
    lst.sort(key=lambda p: str(p.get("fieldEnd")), reverse=True)
    return lst[0] if lst else None

def tiles(counts, cls_for=None, clickable=False, small=False):
    out = []
    for c, n, x, y in US:
        k = counts.get(c, 0)
        cls = cls_for(c) if cls_for else ""
        title = "%s: %d %s" % (n, k, "viaggio" if k == 1 else "viaggi")
        if clickable:
            out.append('<button class="tile%s" style="grid-column:%d;grid-row:%d" data-st="%s" title="%s" aria-label="%s"%s>%s</button>' % (
                " on" if k else "", x + 1, y + 1, c, esc(title), esc(title), "" if k else " disabled", c + ("<small>%d</small>" % k if k else "")))
        else:
            out.append('<span class="tile %s" style="grid-column:%d;grid-row:%d" title="%s">%s</span>' % (cls, x + 1, y + 1, esc(n if not cls else n), c))
    return '<div class="tiles%s"%s>%s</div>' % (" sm" if small else "", ' role="group" aria-label="Mappa degli Stati visitati"' if clickable else ' aria-hidden="true"', "".join(out))

# ---------------------------------------------------------------- pagina
def is_sp(e):
    """Edizione speciale: fuori dal ciclo settimanale (niente termometro proprio)."""
    return bool(e and e.get("speciale"))

class Site:
    def __init__(self, eds, polls):
        self.eds, self.polls = eds, polls
        self.latest = eds[0] if eds else None
        self.latest_week = next((e for e in eds if not is_sp(e)), None)  # ultima edizione settimanale
        self.C = build_index(eds, polls)
        self.pages = []  # (path, lastmod)
        self.ver = ""
        self.og_ok = False

    def nav(self, key):
        items = [("ultima", ed_url(self.latest["date"]) if self.latest else "/edizioni/", "Ultima edizione"), ("candidati", "/candidati/", "Candidati"),
                 ("termometro", "/termometro/", "Termometro"), ("sondaggi", "/sondaggi/", "Sondaggi"), ("viaggi", "/viaggi/", "Viaggi"), ("temi", "/temi/", "Temi")]
        link = lambda k, u, l: '<a href="%s"%s>%s</a>' % (u, ' aria-current="page"' if k == key else "", l)
        # "Ultima edizione" ha una sottovoce che porta all'archivio (si apre al passaggio del mouse o con la freccia)
        first = ('<div class="hassub">%s<button type="button" class="subt" aria-expanded="false" aria-controls="sub-ed" aria-label="Apri il sottomenu delle edizioni"></button>'
                 '<div class="sub" id="sub-ed">%s</div></div>' % (link(*items[0]), link("edizioni", "/edizioni/", "Tutte le edizioni")))
        return first + "".join(link(*i) for i in items[1:])

    def write(self, path, title, desc, body, key="", og=None, jsonld=None, head_extra="", og_type="website", index=True, lastmod=None, full_title=False):
        url = SITE + path
        og = og or "/og/default.png"
        if not self.og_ok:
            og = "/logo.png"
        ld = "".join('<script type="application/ld+json">%s</script>' % json.dumps(j, ensure_ascii=False).replace("</", "<\\/") for j in (jsonld or []))
        t = title if full_title else "%s · %s" % (title, NAME)
        doc = f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(t)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
{'<meta name="robots" content="max-image-preview:large">' if index else '<meta name="robots" content="noindex,follow">'}
<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="it_IT">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{SITE}{og}">
{'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">' if og.startswith('/og/') else ''}
<meta name="twitter:card" content="{'summary_large_image' if og.startswith('/og/') else 'summary'}">
<link rel="icon" href="/logo.png">
<link rel="apple-touch-icon" href="/logo.png">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
<link rel="preload" href="/assets/fonts/libre-franklin-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/source-serif-4-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={self.ver}">
<script>document.documentElement.classList.add('js')</script>
{head_extra}{ld}
</head>
<body>
<a class="skip" href="#main">Vai al contenuto</a>
<header class="site"><div class="top">
  <a class="brand" href="/"><img src="/logo.png" alt="" width="96" height="96"><span class="bt">Road to<br><strong>2028</strong></span></a>
  <nav class="main" aria-label="Sezioni">{self.nav(key)}</nav>
  <form class="q" action="/cerca/" method="get" role="search"><input name="q" type="search" placeholder="Cerca nome, tema, testata…" aria-label="Cerca"></form>
</div></header>
<main id="main" class="band"><div class="wrap">
{body}
</div></main>
<script src="/assets/site.js?v={self.ver}" defer></script>
{CF}
</body>
</html>
"""
        doc = re.sub(r"\n{2,}", "\n", doc)
        out = os.path.join(ROOT, path.strip("/"), "index.html") if path != "/404.html" else os.path.join(ROOT, "404.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(doc)
        if index and path != "/404.html":
            self.pages.append((path, lastmod or (self.latest["date"] if self.latest else None)))

    # ------------------------------------------------ JSON-LD comuni
    def publisher(self):
        return {"@type": "Organization", "name": NAME, "url": SITE + "/", "logo": {"@type": "ImageObject", "url": SITE + "/logo.png", "width": 288, "height": 288}}

    def crumbs(self, *pairs):
        return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate((("Road to 2028", "/"),) + pairs)]}

    def crumb_html(self, *pairs):
        return '<p class="crumb"><a href="/">Home</a> › ' + " › ".join('<a href="%s">%s</a>' % (u, esc(n)) for n, u in pairs) + "</p>"

    # ------------------------------------------------ edizione
    def edition(self, e, prev_e, next_e):
        C, d = self.C, e["date"]
        byP = lambda p: "".join(cand_entry(C, x) for x in e.get("candidati") or [] if x.get("party") == p) or '<p class="meta">Nessuna novità rilevante questa settimana.</p>'
        punti = "".join('<li id="punto-%d">%s%s%s</li>' % (i + 1, "<strong>%s.</strong> " % esc(p["title"].rstrip(".")) if p.get("title") else "", esc(p.get("text")), fonti(p.get("fonti")))
                        for i, p in enumerate(e.get("punti") or []))
        trips = sorted(e.get("viaggi") or [], key=lambda v: str(v.get("dateStart") or ""))
        sec = []
        for k, l in (("regole", "Regole e calendario"), ("soldi", "Soldi"), ("sondaggi", "Sondaggi")):
            ps = sorted([p for p in self.polls if p.get("addedIn") == d], key=lambda p: str(p.get("fieldEnd")), reverse=True) if k == "sondaggi" else []
            extra = ('<p class="meta">Sondaggi con cifre registrati questa settimana · <a href="/sondaggi/">grafici e storico</a></p>' + "".join(poll_card(C, self.polls, p) for p in ps)) if ps else ""
            sec.append('<section class="s" id="%s"><h2>%s</h2>%s<div class="prose">%s</div><p class="note"><a href="/temi/%s/">Tutte le voci su: %s</a></p></section>' % (k, l, extra, items_html(e.get(k)), k, l.lower()))
        prossima = "".join('<tr><td class="when">%s</td><td>%s%s</td></tr>' % (esc(p.get("when")), esc(p.get("text")), fonti(p.get("fonti"))) for p in e.get("prossima") or [])
        pager = '<nav class="pager" aria-label="Altre edizioni"><span>%s</span><span>%s</span></nav>' % (
            '<a href="%s">← %s</a>' % (ed_url(prev_e["date"]), ("Speciale del " if is_sp(prev_e) else "Edizione del ") + fdate(prev_e["date"])) if prev_e else "",
            '<a href="%s">%s →</a>' % (ed_url(next_e["date"]), ("Speciale del " if is_sp(next_e) else "Edizione del ") + fdate(next_e["date"])) if next_e else '<a href="/edizioni/">Tutte le edizioni →</a>')
        sp = is_sp(e)
        if sp:
            # edizione speciale: niente termometro, sezioni vuote omesse
            sec = [x for k, x in zip(("regole", "soldi", "sondaggi"), sec) if (e.get(k) or {}).get("items") or (k == "sondaggi" and any(p.get("addedIn") == d for p in self.polls))]
            head = '<article><p class="meta"><span class="pill">Edizione speciale</span> · <time datetime="%s">%s</time>%s</p><h1>%s</h1>' % (
                d, fdate(d), (" · " + esc(e.get("period"))) if e.get("period") else "", esc(e.get("headline")))
            intro = ('<p class="prose" style="font-size:19px">%s</p>' % esc(e.get("intro"))) if e.get("intro") else ""
            parts = [(p, l, c) for p, l, c in (("D", "Democratici", "d"), ("R", "Repubblicani", "r")) if any(x.get("party") == p for x in e.get("candidati") or [])]
            cols = "".join('<div id="%s"><h3 style="color:var(--%s)">%s</h3><div class="prose">%s</div></div>' % (l.lower(), c, l, byP(p)) for p, l, c in parts)
            cand = ('<section class="s" id="candidati"><h2>I candidati</h2>%s</section>' % (('<div class="grid2">%s</div>' % cols) if len(parts) > 1 else cols)) if parts else ""
            body = (self.crumb_html(("Edizioni", "/edizioni/"), (fdate(d), ed_url(d)))
                    + head + intro
                    + '<section class="s" id="punti" style="border-top:0"><h2>I punti chiave</h2><ol class="pts prose">%s</ol></section>' % punti
                    + cand
                    + (('<section class="s" id="viaggi"><h2>Viaggi e tappe</h2>%s<p class="note"><a href="/viaggi/">Mappa e storico dei viaggi</a></p></section>' % trip_rows(C, trips)) if trips else "")
                    + "".join(sec)
                    + (('<section class="s" id="prossima"><h2>Da seguire</h2><table class="prose"><tbody>%s</tbody></table></section>' % prossima) if prossima else "")
                    + '<p class="note">Edizione speciale, fuori dal ciclo settimanale: il termometro resta quello dell’ultima edizione settimanale (<a href="/termometro/">vedi</a>).</p></article>'
                    + pager)
        else:
            body = (self.crumb_html(("Edizioni", "/edizioni/"), (fdate(d), ed_url(d)))
                + '<article><p class="meta">Edizione del <time datetime="%s">%s</time> · %s</p><h1>%s</h1>' % (d, fdate(d), esc(e.get("period")), esc(e.get("headline")))
                + '<section class="s" id="punti" style="border-top:0"><h2>La settimana in cinque punti</h2><ol class="pts prose">%s</ol></section>' % punti
                + '<section class="s" id="termometro"><h2>Chi sale, chi scende</h2>%s<p class="note"><a href="/termometro/">Il termometro nel tempo</a></p></section>' % board(C, e)
                + '<section class="s" id="candidati"><div class="grid2"><div id="democratici"><h2 style="color:var(--d)">Democratici</h2><div class="prose">%s</div></div><div id="repubblicani"><h2 style="color:var(--r)">Repubblicani</h2><div class="prose">%s</div></div></div></section>' % (byP("D"), byP("R"))
                + '<section class="s" id="viaggi"><h2>Viaggi e tappe della settimana</h2>%s<p class="note"><a href="/viaggi/">Mappa e storico dei viaggi</a></p></section>' % trip_rows(C, trips)
                + "".join(sec)
                + '<section class="s" id="prossima"><h2>Prossima settimana</h2><table class="prose"><tbody>%s</tbody></table></section></article>' % prossima
                + pager)
        titles = [p.get("title", "").rstrip(".") for p in e.get("punti") or [] if p.get("title")]
        kind = "edizione speciale del" if sp else "edizione del"
        desc = fit("Road to 2028, %s %s%s: " % (kind, fdate(d), "" if sp and not e.get("period") else " (%s)" % e.get("period", "")), titles[1:] if titles and titles[0] == e.get("headline") else titles)
        og = self.og_image("ed-" + d, e.get("headline", ""), ("Edizione speciale · " if sp else "Edizione del ") + fdate(d))
        ld = [{"@context": "https://schema.org", "@type": "NewsArticle", "headline": trunc(e.get("headline"), 110), "description": desc,
               "datePublished": d + "T20:00:00+01:00", "dateModified": d + "T20:00:00+01:00", "inLanguage": "it-IT",
               "mainEntityOfPage": {"@type": "WebPage", "@id": SITE + ed_url(d)}, "url": SITE + ed_url(d),
               "image": [SITE + (og or "/logo.png")], "author": {"@type": "Person", "name": AUTHOR}, "publisher": self.publisher(),
               "articleSection": "Elezioni USA 2028", "isAccessibleForFree": True,
               "about": [{"@type": "Person", "name": c["name"], "url": SITE + cand_url(s)} for s, c in self.C.items() if d in c["dates"]][:20]},
              self.crumbs(("Edizioni", "/edizioni/"), (fdate(d), ed_url(d)))]
        self.write(ed_url(d), "%s – %s %s" % (e.get("headline"), kind, fdate(d)), desc, body, "ultima" if e is self.latest else "", og=og, jsonld=ld, og_type="article", lastmod=d,
                   head_extra='<meta property="article:published_time" content="%sT20:00:00+01:00"><meta property="article:author" content="%s">' % (d, AUTHOR))

    def archive(self):
        SP_TAG = '<span class="pill" style="background:var(--r);color:#fff;font-weight:700;margin-right:8px;vertical-align:2px">Edizione speciale</span>'
        rows = "".join('<tr><td class="when"><a href="%s">%s</a></td><td>%s<a href="%s" style="color:var(--ink);text-decoration:none"><strong>%s</strong></a><br><span class="meta">%s</span></td><td class="meta">%s</td></tr>' % (
            ed_url(e["date"]), fdate(e["date"]), SP_TAG if is_sp(e) else "", ed_url(e["date"]), esc(e.get("headline")),
            esc(" · ".join(p.get("title", "").rstrip(".") for p in (e.get("punti") or [])[1:] if p.get("title"))), "Edizione speciale" if is_sp(e) else esc(e.get("period"))) for e in self.eds)
        body = (self.crumb_html(("Edizioni", "/edizioni/")) + '<h1>Tutte le edizioni</h1><p class="meta">Il briefing settimanale sulla corsa alla Casa Bianca 2028, dalla più recente.</p>'
                + '<div class="scroll"><table><thead><tr><th>Data</th><th>Fatto principale e altri punti</th><th>Periodo</th></tr></thead><tbody>%s</tbody></table></div>' % rows)
        self.write("/edizioni/", "Archivio delle edizioni", "Tutte le edizioni di Road to 2028, il briefing settimanale sulla corsa alla Casa Bianca 2028: candidati, regole, soldi, sondaggi e viaggi.",
                   body, "", jsonld=[self.crumbs(("Edizioni", "/edizioni/"))])

    # ------------------------------------------------ candidati
    def cand_sorted(self, party):
        return sorted([c for c in self.C.values() if c["party"] == party], key=lambda c: (-c["weight"], c["name"]))

    def candidates(self):
        def grp(p):
            out = []
            for c in self.cand_sorted(p):
                t = c["last_trend"]
                n = len(c["dates"])
                sub = "%d %s" % (n, "settimana citato" if n == 1 else "settimane citato") if n else ("nel termometro" if c["trends"] else "nei viaggi")
                out.append('<a class="card" href="%s"><b><span class="party %s"></span>%s%s</b><small>%s</small></a>' % (
                    cand_url(c["slug"]), p, esc(c["name"]), ' <span class="%s" aria-label="%s">%s</span>' % (t["trend"], ARR_LABEL.get(t["trend"], ""), ARR.get(t["trend"], "")) if t else "", sub))
            return "".join(out)
        body = (self.crumb_html(("Candidati", "/candidati/")) + '<h1>Candidati</h1><p class="meta">Tutti i nomi citati nelle edizioni, ordinati per presenza nel briefing. La freccia è l’ultima valutazione del termometro.</p>'
                + '<h2 style="color:var(--d);margin-top:24px">Democratici</h2><div class="cards">%s</div><h2 style="color:var(--r);margin-top:28px">Repubblicani</h2><div class="cards">%s</div>' % (grp("D"), grp("R")))
        self.write("/candidati/", "Candidati 2028: democratici e repubblicani", "Chi si muove verso le primarie 2028: le schede dei possibili candidati democratici e repubblicani, con termometro, sondaggi, viaggi e cronologia.",
                   body, "candidati", og=self.og_image("candidati", "Candidati 2028", "Democratici e repubblicani"), jsonld=[self.crumbs(("Candidati", "/candidati/"))])
        for c in self.C.values():
            self.candidate(c)

    def candidate(self, c):
        C, s = self.C, c["slug"]
        ds = sorted(c["trends"])
        strip = ('<div class="scroll"><table style="width:auto"><thead><tr>%s</tr></thead><tbody><tr>%s</tr><tr>%s</tr></tbody></table></div>' % (
            "".join('<th><a href="%s#termometro">%s</a></th>' % (ed_url(d), fdate(d)) for d in ds),
            "".join('<td class="c %s" aria-label="%s">%s</td>' % (esc(c["trends"][d].get("trend")), ARR_LABEL.get(c["trends"][d].get("trend"), ""), ARR.get(c["trends"][d].get("trend"), "=")) for d in ds),
            "".join('<td class="meta" style="min-width:14em">%s</td>' % esc(c["trends"][d].get("note")) for d in ds))) if ds else '<p class="meta">Mai nel termometro finora.</p>'
        ptab = ""
        if c["polls"]:
            rows = []
            for p in c["polls"]:
                r = next((x for x in p.get("results") or [] if x.get("slug") == s), None)
                if r:
                    val = "%s%%" % esc(r.get("pct"))
                else:
                    pr = next(pr for pr in p.get("pairs") or [] if s in (pr["a"].get("slug"), pr["b"].get("slug")))
                    me, ot = (pr["a"], pr["b"]) if pr["a"].get("slug") == s else (pr["b"], pr["a"])
                    val = "%s%% contro %s %s%%" % (esc(me.get("pct")), esc(ot.get("name")), esc(ot.get("pct")))
                rows.append('<tr><td class="when"><a href="/sondaggi/#p-%s">%s</a></td><td>%s</td><td>%s</td><td>%s</td><td class="n"><strong>%s</strong></td></tr>' % (
                    esc(p.get("id")), pdate(p), esc(p.get("pollster")), esc(p.get("scope")), RACES.get(p.get("race"), ""), val))
            ptab = '<section class="s" id="sondaggi"><h2>Nei sondaggi</h2><div class="scroll"><table><thead><tr><th>Date</th><th>Istituto</th><th>Ambito</th><th>Corsa</th><th style="text-align:right">Risultato</th></tr></thead><tbody>%s</tbody></table></div></section>' % "".join(rows)
        vtab = '<section class="s" id="viaggi"><h2>Viaggi</h2>%s<p class="note"><a href="/viaggi/?c=%s">Sulla mappa dei viaggi</a></p></section>' % (trip_rows(C, c["trips"], False), s) if c["trips"] else ""
        ents = "".join(cand_entry(C, x, d) for d, x in sorted(c["entries"], key=lambda t: t[0], reverse=True))
        pl = "democratica" if c["party"] == "D" else "repubblicana"
        lt = c["last_trend"]
        status = ('<p class="prose" style="font-size:19px"><span class="%s" style="font-weight:800">%s %s</span> nell’ultimo termometro: %s</p>' % (
            esc(lt.get("trend")), ARR.get(lt.get("trend"), ""), ARR_LABEL.get(lt.get("trend"), ""), esc(lt.get("note")))) if lt else ""
        last = max(list(c["dates"]) + list(c["trends"]) or [None]) if (c["dates"] or c["trends"]) else None
        upd = (' · aggiornato il <time datetime="%s">%s</time>' % (last, fdate(last))) if last else ""
        body = (self.crumb_html(("Candidati", "/candidati/"), (c["name"], cand_url(s)))
                + '<h1><span class="party %s"></span>%s</h1><p class="meta">%s · corsa alla nomination %s 2028%s</p>%s' % (c["party"], esc(c["name"]), PARTY[c["party"]], pl, upd, status)
                + '<section class="s" id="termometro"><h2>Termometro nel tempo</h2>%s</section>' % strip + ptab + vtab
                + '<section class="s" id="cronologia"><h2>Cronologia</h2><div class="prose">%s</div></section>' % (ents or '<p class="meta">Nessuna scheda dedicata finora: compare nel termometro, nei sondaggi o nei viaggi.</p>'))
        base = "%s e la corsa alla nomination %s 2028: termometro, sondaggi, viaggi e cronologia settimana per settimana." % (c["name"], pl)
        note = lt.get("note", "").strip().rstrip(".") if lt else ""
        opts = ([base + " Ultimo termometro: %s." % note, "%s verso il 2028. %s. Termometro, sondaggi, viaggi e cronologia." % (c["name"], note),
                 "%s verso il 2028. %s." % (c["name"], note)] if note else []) + [base]
        desc = next((o for o in opts if len(o) <= 158), trunc(base))
        ld = [{"@context": "https://schema.org", "@type": "ProfilePage", "name": c["name"], "url": SITE + cand_url(s), "inLanguage": "it-IT",
               **({"dateModified": last + "T20:00:00+01:00"} if last else {}),
               "mainEntity": {"@type": "Person", "name": c["name"], "affiliation": {"@type": "Organization", "name": "Partito democratico" if c["party"] == "D" else "Partito repubblicano"}}},
              self.crumbs(("Candidati", "/candidati/"), (c["name"], cand_url(s)))]
        self.write(cand_url(s), "%s verso il 2028" % c["name"], desc, body, "candidati", og=self.og_image("c-" + s, c["name"], "Verso il 2028 · " + PARTY[c["party"]], c["party"]),
                   jsonld=ld, og_type="profile", lastmod=last)

    # ------------------------------------------------ termometro
    def termometro(self):
        C = self.C
        ds = sorted(e["date"] for e in self.eds if not is_sp(e))[-16:]
        def rows(p):
            return "".join('<tr><th scope="row" style="white-space:normal;font-size:15px;color:var(--ink)">%s</th>%s</tr>' % (
                cname(C, c["slug"], c["name"], p), "".join('<td class="c %s" title="%s">%s</td>' % (esc(c["trends"][d].get("trend")), esc(c["trends"][d].get("note")), ARR.get(c["trends"][d].get("trend"))) if d in c["trends"] else '<td class="c eq">·</td>' for d in ds))
                for c in sorted([c for c in C.values() if c["party"] == p and c["trends"]], key=lambda c: c["name"]))
        latest = ('<section class="s" style="border-top:0"><h2>Questa settimana</h2><p class="meta">Edizione del %s · <a href="%s#termometro">leggi l’edizione</a></p>%s</section>' % (
            fdate(self.latest_week["date"]), ed_url(self.latest_week["date"]), board(C, self.latest_week))) if self.latest_week else ""
        hist = ('<section class="s"><h2>Settimana per settimana</h2><p class="meta">Chi sale e chi scende nelle ultime %d edizioni. Passa sopra una freccia per la motivazione, o apri la scheda del candidato.</p><div class="scroll"><table><thead><tr><th>Nome</th>%s</tr></thead><tbody>%s%s</tbody></table></div></section>' % (
            len(ds), "".join('<th><a href="%s#termometro">%s</a></th>' % (ed_url(d), fdate(d)) for d in ds), rows("D"), rows("R")))
        body = self.crumb_html(("Termometro", "/termometro/")) + "<h1>Termometro: chi sale e chi scende</h1>" + latest + hist
        self.write("/termometro/", "Termometro 2028: chi sale e chi scende", "Il termometro settimanale della corsa al 2028: quali candidati democratici e repubblicani salgono o scendono, con la motivazione, settimana per settimana.",
                   body, "termometro", og=self.og_image("termometro", "Chi sale, chi scende", "Il termometro della corsa al 2028"), jsonld=[self.crumbs(("Termometro", "/termometro/"))])

    # ------------------------------------------------ sondaggi
    def sondaggi(self):
        C, P = self.C, self.polls
        tabs = '<div class="tabs" role="group" aria-label="Corsa">' + "".join('<button type="button" data-race="%s" aria-pressed="%s">%s</button>' % (k, "true" if k == "D" else "false", l) for k, l in RACES.items()) + "</div>"
        secs = []
        for race, label in RACES.items():
            lst = sorted([p for p in P if p.get("race") == race], key=lambda p: str(p.get("fieldEnd")), reverse=True)
            h = '<section class="race s" id="corsa-%s" data-race="%s" style="border-top:0"><h2>%s</h2>' % (race, race, label)
            if not lst:
                secs.append(h + '<p class="empty">Nessun sondaggio salvato per questa corsa.</p></section>')
                continue
            if race != "h2h":
                nat = [p for p in lst if p.get("scope") == "Nazionale"]
                latest = nat[0] if nat else lst[0]
                kp = "".join('<div class="kpi"><b>%s%%</b><small>%s</small></div>' % (esc(x.get("pct")), esc(x.get("name"))) for x in sorted_results(latest)[:3])
                h += '<p class="meta">Ultimo nazionale: %s, %s</p><div class="kpis">%s</div>' % (esc(latest.get("pollster")), pdate(latest), kp)
                if len(nat) > 1:
                    h += ('<h3 style="margin-top:20px">Andamento nei sondaggi nazionali</h3><div class="legend viz" data-legend="%s"></div><div class="fig viz" data-chart="%s" role="img" aria-label="Andamento nei sondaggi nazionali, %s"><svg></svg><div class="tip"></div></div>'
                          '<p class="note">Ogni punto è un sondaggio; la linea collega i sondaggi in ordine di data (con più sondaggi nello stesso giorno passa per la media, segnata con ≈). Istituti e domande diversi: confrontare con cautela. Dati completi nella tabella sotto.</p>' % (race, race, label))
                rows = "".join('<tr><td class="when"><a href="#p-%s">%s</a></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                    esc(p.get("id")), pdate(p), esc(p.get("pollster")), esc(p.get("scope")), esc(p.get("sample")),
                    " · ".join("%s %s%%" % (esc(str(x.get("name", "")).split(" ")[-1]), esc(x.get("pct"))) for x in sorted_results(p)[:3])) for p in lst)
                h += '<h3 style="margin-top:24px">Tutti i sondaggi</h3><div class="scroll"><table><thead><tr><th>Date</th><th>Istituto</th><th>Ambito</th><th>Campione</th><th>Primi tre</th></tr></thead><tbody>%s</tbody></table></div>' % rows
            h += '<h3 style="margin-top:24px">Schede</h3>' + "".join(poll_card(C, P, p, False) for p in lst) + "</section>"
            secs.append(h)
        data = json.dumps([{k: p.get(k) for k in ("id", "race", "scope", "pollster", "fieldEnd", "dateApprox", "dateLabel", "results")} for p in P], ensure_ascii=False).replace("</", "<\\/")
        body = (self.crumb_html(("Sondaggi", "/sondaggi/")) + '<h1>Sondaggi sul 2028</h1><p class="meta">Le cifre dei sondaggi sulle primarie 2028, l’approvazione di Trump e le sfide dirette, raccolte settimana per settimana. Commento nelle <a href="/temi/sondaggi/">voci di tema</a>.</p>'
                + tabs + "".join(secs) + '<script type="application/json" id="polls-data">%s</script>' % data)
        self.write("/sondaggi/", "Sondaggi 2028: primarie, Trump, sfide dirette", "Tutti i sondaggi sulla corsa al 2028 con le cifre: primarie democratiche e repubblicane, approvazione di Trump, sfide dirette. Grafici e schede per istituto.",
                   body, "sondaggi", og=self.og_image("sondaggi", "Sondaggi 2028", "Primarie, approvazione di Trump, sfide dirette"), jsonld=[self.crumbs(("Sondaggi", "/sondaggi/"))])

    # ------------------------------------------------ viaggi
    def viaggi(self):
        C = self.C
        allt = all_trips(self.eds)
        if not allt:
            body = '<h1>Viaggi dei candidati</h1><p class="empty">Nessun viaggio registrato ancora.</p>'
        else:
            done = [v for v in allt if v.get("stato") != "annunciato"]
            cnt = {}
            for v in done:
                if v.get("usState"):
                    cnt[v["usState"]] = cnt.get(v["usState"], 0) + 1
            states = {v["usState"] for v in done if v.get("usState")}
            abroad = [v for v in done if v.get("paese") and v["paese"] != "Stati Uniti"]
            byc = {}
            for v in done:
                byc[v.get("name")] = byc.get(v.get("name"), 0) + 1
            top = max(byc.items(), key=lambda t: t[1]) if byc else None
            cands = sorted({v["slug"]: v for v in allt if v.get("slug")}.values(), key=lambda v: v.get("name", ""))
            ctrl = ('<div class="tabs" id="vctrl">' + "".join('<button type="button" data-vp="%s" aria-pressed="%s">%s</button>' % (k, "true" if not k else "false", l) for k, l in (("", "Tutti"), ("D", "Democratici"), ("R", "Repubblicani")))
                    + '<select class="f" id="vcand" aria-label="Candidato"><option value="">Tutti i candidati</option>%s</select></div>' % "".join(
                        '<option value="%s" data-party="%s">%s</option>' % (esc(v["slug"]), esc(v.get("party")), esc(v.get("name"))) for v in cands))
            kpis = ('<div class="kpis small" id="vkpi"><div class="kpi"><b data-k="n">%d</b><small>viaggi registrati</small></div><div class="kpi"><b data-k="s">%d</b><small>Stati visitati</small></div><div class="kpi"><b data-k="a">%d</b><small>tappe all’estero</small></div>%s</div>' % (
                len(done), len(states), len(abroad), '<div class="kpi"><b data-k="t">%s</b><small data-k="tl">il più in movimento (%d)</small></div>' % (esc(str(top[0]).split(" ")[-1]), top[1]) if top else ""))
            body = (self.crumb_html(("Viaggi", "/viaggi/")) + '<h1>Viaggi dei candidati</h1><p class="meta">Dove vanno i possibili candidati: Stati chiave, raccolte fondi, comizi per altri, missioni all’estero. Clicca uno Stato per filtrare.</p>'
                    + ctrl + kpis + tiles(cnt, clickable=True) + '<p class="note" id="vnote">Intensità del colore = numero di viaggi nello Stato (esclusi quelli solo annunciati).</p>'
                    + '<h2 style="margin-top:24px">Elenco</h2><div id="vlist">%s</div>' % trip_rows(C, allt, True, True))
        self.write("/viaggi/", "Viaggi dei candidati 2028: mappa e storico", "Dove vanno i possibili candidati al 2028: viaggi negli Stati che votano per primi, raccolte fondi, comizi e missioni all’estero, con mappa e storico.",
                   body, "viaggi", og=self.og_image("viaggi", "Viaggi dei candidati", "Mappa e storico delle tappe verso il 2028"), jsonld=[self.crumbs(("Viaggi", "/viaggi/"))])

    # ------------------------------------------------ temi
    def temi(self):
        hub = []
        for k, (label, desc) in TEMI.items():
            ents = [(e["date"], e.get(k)) for e in self.eds if ((e.get(k) or {}).get("items"))]
            body_items = "".join(items_html(sec, d, k) for d, sec in ents) or '<p class="meta">Niente in archivio.</p>'
            tabs = '<nav class="tabs" aria-label="Temi">' + "".join('<a href="/temi/%s/"%s>%s</a>' % (kk, ' aria-current="page"' if kk == k else "", ll) for kk, (ll, _) in TEMI.items()) + "</nav>"
            extra = '<p class="meta">Per le cifre e i grafici vai alla pagina <a href="/sondaggi/">Sondaggi</a>.</p>' if k == "sondaggi" else ""
            body = self.crumb_html(("Temi", "/temi/"), (label, "/temi/%s/" % k)) + "<h1>%s</h1><p class=\"meta\">%s</p>%s%s<div class=\"prose\">%s</div>" % (label, esc(desc), tabs, extra, body_items)
            self.write("/temi/%s/" % k, "%s · Temi 2028" % label, desc, body, "temi", og=self.og_image("t-" + k, label, "Temi della corsa al 2028"),
                       jsonld=[self.crumbs(("Temi", "/temi/"), (label, "/temi/%s/" % k))], lastmod=ents[0][0] if ents else None)
            first = ents[0] if ents else None
            last_titles = "".join('<li><a href="%s#%s">%s</a></li>' % (ed_url(first[0]), k, esc(i.get("title"))) for i in (first[1].get("items") or [])[:4]) if first else ""
            hub.append('<div class="pbox"><h2 style="font-size:22px"><a href="/temi/%s/" style="color:var(--ink)">%s</a></h2><p class="meta">%s</p>%s<p><a class="more" href="/temi/%s/">Tutte le voci →</a></p></div>' % (
                k, label, esc(desc), ('<p class="meta" style="margin-bottom:0">Ultima edizione (%s):</p><ul class="prose" style="font-size:16px;padding-left:20px">%s</ul>' % (fdate(first[0]), last_titles)) if first else "", k))
        body = self.crumb_html(("Temi", "/temi/")) + '<h1>Temi</h1><p class="meta">Le voci del briefing raccolte per argomento, dalla più recente.</p><div class="pband">%s</div>' % "".join(hub)
        self.write("/temi/", "Temi della corsa al 2028: regole, soldi, sondaggi", "Regole e calendario delle primarie, soldi e finanziatori, sondaggi: le voci del briefing Road to 2028 raccolte per tema.",
                   body, "temi", jsonld=[self.crumbs(("Temi", "/temi/"))])

    # ------------------------------------------------ ricerca e 404
    def cerca(self):
        body = '<h1 id="qtitle">Cerca</h1><p class="meta" id="qmeta">Scrivi almeno due lettere nel campo di ricerca.</p><div class="prose" id="qres"></div>'
        self.write("/cerca/", "Cerca", "Cerca nelle edizioni di Road to 2028.", body, "", index=False)
        body404 = '<h1>Pagina non trovata</h1><p class="prose">L’indirizzo non esiste o è cambiato. Prova dalla <a href="/">home</a>, dall’<a href="/edizioni/">archivio delle edizioni</a> o dai <a href="/candidati/">candidati</a>.</p>'
        self.write("/404.html", "Pagina non trovata", "Pagina non trovata.", body404, "", index=False)

    # ------------------------------------------------ home
    def home(self):
        C, e = self.C, self.latest
        redirect = ("<script>(function(){var h=location.hash.slice(1);if(!h)return;var m={ultima:'%s',candidati:'/candidati/',termometro:'/termometro/',sondaggi:'/sondaggi/',viaggi:'/viaggi/',temi:'/temi/',archivio:'/edizioni/'},u=m[h];"
                    "if(!u&&/^c-[a-z0-9-]+$/.test(h))u='/candidati/'+h.slice(2)+'/';if(!u&&/^e-\\d{4}-\\d{2}-\\d{2}$/.test(h))u='/edizioni/'+h.slice(2)+'/';if(u)location.replace(u)})()</script>"
                    % (ed_url(e["date"]) if e else "/edizioni/"))
        ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "alternateName": "roadto2028.it", "url": SITE + "/", "inLanguage": "it-IT", "description": TAGLINE + ".",
               "publisher": self.publisher(), "potentialAction": {"@type": "SearchAction", "target": SITE + "/cerca/?q={search_term_string}", "query-input": "required name=search_term_string"}},
              dict(self.publisher(), **{"@context": "https://schema.org", "founder": {"@type": "Person", "name": AUTHOR}})]
        desc = "La corsa alla Casa Bianca 2028 settimana per settimana: candidati democratici e repubblicani, termometro, sondaggi, viaggi, regole e soldi."
        if not e:
            self.write("/", "%s – %s" % (NAME, TAGLINE), desc, '<p class="empty">Nessuna edizione pubblicata ancora.</p>', "", head_extra=redirect, jsonld=ld, full_title=True)
            return
        d = e["date"]
        heads = "".join('<li><a href="%s#punto-%d"><span>%s</span></a></li>' % (ed_url(d), i + 1, esc((p.get("title") or trunc(p.get("text"), 80)).rstrip(".")))
                        for i, p in enumerate(e.get("punti") or []))
        sp, w = is_sp(e), (self.latest_week or e)
        hero_l = ('<div><p class="kick">%s · %s</p><h1><a href="%s">%s</a></h1><p class="meta">%s</p>%s<ol class="heads">%s</ol><a class="more" href="%s">Leggi l’edizione completa →</a> &nbsp;·&nbsp; <a class="more" href="/edizioni/">Archivio</a></div>'
                  % ("Edizione speciale" if sp else "Ultima edizione", fdate(d), ed_url(d), esc(e.get("headline")),
                     ('Fuori dal ciclo settimanale · <a href="%s">ultima edizione settimanale (%s)</a>' % (ed_url(w["date"]), fdate(w["date"]))) if sp and w is not e else "Settimana " + esc(e.get("period")),
                     '<p class="sintesi">%s</p>' % esc(e["sintesi"]) if e.get("sintesi") else "", heads, ed_url(d)))
        t = w.get("termometro") or {}
        def mcol(p):
            return '<div class="%s"><h3>%s</h3><ul>%s</ul></div>' % (p, PARTY[p], "".join('<li><a href="%s"><b class="%s" aria-label="%s">%s</b>%s</a></li>' % (
                cand_url(r["slug"]) if r.get("slug") in C else "/termometro/", esc(r.get("trend")), ARR_LABEL.get(r.get("trend"), ""), ARR.get(r.get("trend"), "="), esc(r.get("name"))) for r in t.get(p) or []))
        hero_r = '<aside class="mini" aria-labelledby="h-term"><div class="mh"><h2 id="h-term">Termometro</h2><a class="more" href="/termometro/">Motivazioni →</a></div><div class="cols">%s%s</div></aside>' % (mcol("D"), mcol("R"))
        # sondaggi
        boxes = []
        for race in ("D", "R"):
            p = latest_poll(self.polls, race) or latest_poll(self.polls, race, False)
            if p:
                nums = "".join('<span><b>%s%%</b><small>%s</small></span>' % (esc(x.get("pct")), esc(x.get("name"))) for x in sorted_results(p)[:3])
                boxes.append('<a class="pbox" href="/sondaggi/#corsa-%s"><h3 style="color:var(--%s)">%s</h3><p class="meta">%s · %s · %s</p><div class="nums">%s</div></a>' % (
                    race, race.lower(), RACES[race], esc(p.get("pollster")), esc(p.get("scope")), pdate(p), nums))
        p = latest_poll(self.polls, "approval")
        if p:
            nums = "".join('<span><b%s>%s%%</b><small>%s</small></span>' % (' style="color:var(--down)"' if x.get("slug") == "disapprova" else "", esc(x.get("pct")), esc(x.get("name"))) for x in sorted(p.get("results") or [], key=lambda x: x.get("slug") != "approva")[:2])
            boxes.append('<a class="pbox" href="/sondaggi/#corsa-approval"><h3>%s</h3><p class="meta">%s · %s</p><div class="nums">%s</div></a>' % (RACES["approval"], esc(p.get("pollster")), pdate(p), nums))
        polls_band = ('<section class="s"><div class="secthead"><h2>Gli ultimi numeri</h2><a class="more" href="/sondaggi/">Grafici e storico dei sondaggi →</a></div><div class="pband">%s</div></section>' % "".join(boxes)) if boxes else ""
        # mini-mappa viaggi della settimana
        trips = sorted((e.get("viaggi") or (w.get("viaggi") if sp else None) or []), key=lambda v: str(v.get("dateStart") or ""))
        st_party, st_ann = {}, {}
        for v in trips:
            if v.get("usState"):
                if v.get("stato") == "annunciato":
                    st_ann.setdefault(v["usState"], set()).add(v.get("party"))
                else:
                    st_party.setdefault(v["usState"], set()).add(v.get("party"))
        def tcls(c):
            if c in st_party:
                s = st_party[c]
                return "DR" if len(s) > 1 else next(iter(s))
            return "ann" if c in st_ann else ""
        abroad = sorted({v.get("paese") for v in trips if v.get("paese") and v["paese"] != "Stati Uniti"})
        tl = "".join('<li><span class="when">%s</span><span>%s · %s%s</span></li>' % (tdate(v), cname(C, v.get("slug"), v.get("name"), v.get("party")), tplace(v), ' <span class="pill ann">annunciato</span>' if v.get("stato") == "annunciato" else "") for v in trips)
        viaggi_box = ('<div><div class="secthead"><h2>Viaggi della settimana</h2><a class="more" href="/viaggi/">Mappa completa →</a></div>%s%s<p class="note">Blu: democratici · rosso: repubblicani · tratteggio: viaggio annunciato.</p><ul class="tlist">%s</ul></div>' % (
            tiles({}, tcls, small=True), ('<div class="abroad"><span class="meta">All’estero:</span> ' + "".join('<span class="pill">%s</span>' % esc(a) for a in abroad) + "</div>") if abroad else "", tl)) if trips else '<div><h2>Viaggi della settimana</h2><p class="meta">Nessun viaggio registrato questa settimana. <a href="/viaggi/">Lo storico</a></p></div>'
        ag_e = e if (e.get("prossima") or not sp) else w
        agenda = "".join('<li><span class="when">%s</span><span>%s</span></li>' % (esc(p.get("when")), esc(p.get("text"))) for p in ag_e.get("prossima") or [])
        agenda_box = '<div><div class="secthead"><h2>Prossimi appuntamenti</h2><a class="more" href="%s#prossima">Con le fonti →</a></div><ul class="agenda">%s</ul></div>' % (ed_url(ag_e["date"]), agenda or '<li class="meta">Nessun appuntamento segnalato.</li>')
        # griglia candidati
        def cgrid(p):
            return "".join('<a href="%s"><span class="party %s"></span>%s%s</a>' % (cand_url(c["slug"]), p, esc(c["name"]),
                           '<b class="%s" aria-label="%s">%s</b>' % (c["last_trend"]["trend"], ARR_LABEL.get(c["last_trend"]["trend"], ""), ARR.get(c["last_trend"]["trend"], "")) if c["last_trend"] else "")
                           for c in self.cand_sorted(p))
        cand_band = ('<section class="s"><div class="secthead"><h2>Candidati</h2><a class="more" href="/candidati/">Tutte le schede →</a></div><h3 style="color:var(--d)">Democratici</h3><div class="ccards">%s</div><h3 style="color:var(--r);margin-top:18px">Repubblicani</h3><div class="ccards">%s</div></section>'
                     % (cgrid("D"), cgrid("R")))
        body = ('<div class="hero">%s%s</div>' % (hero_l, hero_r) + polls_band + '<section class="s"><div class="split">%s%s</div></section>' % (viaggi_box, agenda_box) + cand_band)
        self.write("/", "%s – %s" % (NAME, TAGLINE), desc, body, "", og="/og/default.png", head_extra=redirect, jsonld=ld, full_title=True)

    # ------------------------------------------------ immagini OG
    def og_image(self, name, title, kicker, party=None):
        if not self.og_ok:
            return None
        from PIL import Image, ImageDraw, ImageFont
        fdir = os.path.join(ROOT, "tools", "fonts")
        F = lambda w, s: ImageFont.truetype(os.path.join(fdir, "libre-franklin-latin-%d-normal.woff" % w), s)
        W, H = 1200, 630
        ink, blue, red = (21, 23, 26), (29, 79, 160), (192, 41, 43)
        im = Image.new("RGB", (W, H), (255, 255, 255))
        dr = ImageDraw.Draw(im)
        logo = Image.open(os.path.join(ROOT, "logo.png")).convert("RGBA").resize((132, 132), Image.LANCZOS)
        im.paste(logo, (64, 56), logo)
        dr.text((222, 66), "Road to", font=F(600, 40), fill=ink)
        dr.text((220, 104), "2028", font=F(800, 68), fill=blue)
        dr.text((W - 64, 92), "roadto2028.it", font=F(600, 28), fill=(93, 99, 107), anchor="ra")
        dr.rectangle((64, 222, W - 64, 228), fill=ink)
        y = 262
        dr.text((64, y), kicker.upper(), font=F(800, 26), fill=blue if party != "R" else red)
        y += 52
        size = 76
        while size > 40:
            f = F(800, size)
            words, lines, cur = str(title).split(), [], ""
            for w_ in words:
                t = (cur + " " + w_).strip()
                if dr.textlength(t, font=f) <= W - 128:
                    cur = t
                else:
                    lines.append(cur)
                    cur = w_
            lines.append(cur)
            if len(lines) <= 3 and len(lines) * size * 1.12 <= H - y - 60:
                break
            size -= 4
        for ln in lines[:3]:
            dr.text((64, y), ln, font=f, fill=ink)
            y += int(size * 1.12)
        dr.rectangle((0, H - 22, W // 2, H), fill=blue)
        dr.rectangle((W // 2, H - 22, W, H), fill=red)
        out = os.path.join(ROOT, "og", name + ".png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.convert("P", palette=Image.ADAPTIVE, colors=64).save(out, optimize=True)
        return "/og/%s.png" % name

    # ------------------------------------------------ sitemap, robots, feed
    def finish(self):
        urls = "".join("<url><loc>%s%s</loc>%s</url>\n" % (SITE, p, "<lastmod>%s</lastmod>" % lm if lm else "") for p, lm in sorted(set(self.pages)))
        open(os.path.join(ROOT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % urls)
        open(os.path.join(ROOT, "robots.txt"), "w").write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE)
        items = "".join("<item><title>%s</title><link>%s%s</link><guid>%s%s</guid><pubDate>%s</pubDate><description>%s</description></item>\n" % (
            esc(("Edizione speciale: " if is_sp(e) else "") + str(e.get("headline"))), SITE, ed_url(e["date"]), SITE, ed_url(e["date"]), rfc822(e["date"]),
            esc("; ".join(p.get("title", "").rstrip(".") for p in e.get("punti") or [] if p.get("title")))) for e in self.eds[:20])
        open(os.path.join(ROOT, "feed.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>%s</title><link>%s/</link><description>%s</description><language>it</language>\n%s</channel></rss>\n' % (NAME, SITE, TAGLINE, items))

def rfc822(d):
    import datetime
    dt = datetime.date.fromisoformat(d)
    return dt.strftime("%a, %d %b %Y") + " 20:00:00 +0100"

def main():
    eds, polls = load()
    s = Site(eds, polls)
    try:
        import PIL  # noqa: F401
        s.og_ok = os.path.exists(os.path.join(ROOT, "tools", "fonts", "libre-franklin-latin-800-normal.woff"))
    except ImportError:
        print("attenzione: Pillow non disponibile, anteprime social con logo.png")
    h = hashlib.sha1()
    for f in ("assets/site.css", "assets/site.js"):
        h.update(open(os.path.join(ROOT, f), "rb").read())
    s.ver = h.hexdigest()[:8]
    for d in GEN_DIRS:
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
    if s.og_ok:
        s.og_image("default", TAGLINE, "Il briefing settimanale")
    s.home()
    for i, e in enumerate(eds):
        s.edition(e, eds[i + 1] if i + 1 < len(eds) else None, eds[i - 1] if i > 0 else None)
    s.archive()
    s.candidates()
    s.termometro()
    s.sondaggi()
    s.viaggi()
    s.temi()
    s.cerca()
    s.finish()
    print("ok: %d edizioni, %d candidati, %d pagine in sitemap" % (len(eds), len(s.C), len(s.pages)))

if __name__ == "__main__":
    main()
