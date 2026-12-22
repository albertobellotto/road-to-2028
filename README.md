# Road to 2028

Sito statico di [roadto2028.it](https://roadto2028.it): la corsa alla Casa Bianca 2028 settimana per settimana.
Progetto sperimentale di Alberto Bellotto.

## Come funziona

Il sito è fatto di pagine statiche generate da `tools/build.py` a partire dai dati in `data/`.

- `data/index.json` – elenco delle edizioni pubblicate.
- `data/editions/AAAA-MM-GG.json` – un file per edizione (versione pubblica).
  Il campo `sintesi` (500-600 battute, spazi inclusi) è il testo che appare in home sotto il titolo dell'ultima edizione.
- `data/polls.json` – archivio dei sondaggi con le cifre.
- `tools/make_public.py` – trasforma l'edizione privata del briefing nella versione pubblica
  (toglie fonti senza link pubblico, spunti editoriali, elenco newsletter, id interni).
- `tools/build.py` – genera home, `edizioni/`, `candidati/`, `termometro/`, `sondaggi/`, `viaggi/`, `temi/`,
  `cerca/`, `og/` (immagini per le anteprime social), `404.html`, `sitemap.xml`, `robots.txt`, `feed.xml`.
  Queste cartelle vengono rigenerate a ogni esecuzione: **non modificarle a mano**.
- `assets/site.css` e `assets/site.js` – stile e interattività (grafici, mappa, filtri, ricerca).
- `assets/fonts/` – Libre Franklin e Source Serif 4 (licenza OFL) serviti dal sito stesso: nessuna richiesta a Google Fonts.
- `tools/fonts/` – Libre Franklin (licenza OFL) per disegnare le immagini di anteprima (serve Pillow).

Dopo ogni modifica ai dati: `python3 tools/build.py`.

## Flusso settimanale

1. Domenica sera il briefing viene inviato per email; la nuova edizione e le pagine rigenerate vanno sul ramo `bozza-AAAA-MM-GG`.
2. Se Alberto risponde alla mail con `PUBBLICA`, quel ramo viene unito in `main`.
3. GitHub Pages pubblica `main` su roadto2028.it.

Niente va su `main` senza approvazione.
