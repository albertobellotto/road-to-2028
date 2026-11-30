#!/usr/bin/env python3
"""Trasforma un'edizione privata (JSON del briefing) nella versione pubblica del sito.
Uso: python3 tools/make_public.py edizione-privata.json   -> scrive data/editions/<data>.json e aggiorna data/index.json
Toglie: fonti senza link pubblico, spunti editoriali, elenco newsletter, id del Doc su Drive, flag di prova."""
import json, sys, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def clean_fonti(lst):
    return [{"label": f.get("label", ""), "url": f["url"]} for f in (lst or []) if isinstance(f, dict) and str(f.get("url", "")).startswith("https://")]
def walk(o):
    if isinstance(o, dict):
        return {k: (clean_fonti(v) if k == "fonti" else walk(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(x) for x in o]
    return o
src = json.load(open(sys.argv[1]))
pub = walk({k: v for k, v in src.items() if k not in ("spunti", "sourcesUsed", "driveDocId", "test")})
date = pub["date"]
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)
json.dump(pub, open(os.path.join(ROOT, "data", "editions", date + ".json"), "w"), ensure_ascii=False, indent=1)
ix_path = os.path.join(ROOT, "data", "index.json")
ix = json.load(open(ix_path)) if os.path.exists(ix_path) else {"editions": []}
ix["editions"] = sorted(set(ix["editions"]) | {date}, reverse=True)
json.dump(ix, open(ix_path, "w"), ensure_ascii=False, indent=1)
print("ok", date, len(ix["editions"]), "edizioni")
