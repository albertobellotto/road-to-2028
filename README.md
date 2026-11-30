# Road to 2028

Sito statico di [roadto2028.it](https://roadto2028.it): la corsa alla Casa Bianca 2028 settimana per settimana.
Progetto sperimentale di Alberto Bellotto.

## Come funziona

- `index.html` – il sito (una sola pagina, legge i dati da `data/`).
- `data/index.json` – elenco delle edizioni pubblicate.
- `data/editions/AAAA-MM-GG.json` – un file per edizione (versione pubblica).
- `data/polls.json` – archivio dei sondaggi con le cifre.
- `tools/make_public.py` – trasforma l'edizione privata del briefing nella versione pubblica
  (toglie fonti senza link pubblico, spunti editoriali, elenco newsletter, id interni).

## Flusso settimanale

1. Domenica sera il briefing viene inviato per email e la nuova edizione va sul ramo `bozza`.
2. Se Alberto risponde alla mail con `PUBBLICA`, il ramo `bozza` viene unito in `main`.
3. GitHub Pages pubblica `main` su roadto2028.it.

Niente va su `main` senza approvazione.
