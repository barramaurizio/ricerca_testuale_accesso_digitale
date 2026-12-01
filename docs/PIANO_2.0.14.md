# Piano RTAD 2.0.14

**Pubblicata** il 30/11/2026. GitHub `v2.0.14` / `app-v2.0.14`, commit `c83f8d4`, DataStore #13393 via #13394 accettato. Vale per Standalone e Add-on. Non si tocca la `2.0.13` pubblicata il 29/11/2026 (GitHub `v2.0.13` / `app-v2.0.13`, commit `ad23149`, DataStore #13381 via #13382 accettato).

## 1. La S dice il punto in cui sei — già risolto

Nel riproduttore la lettera S, fuori dai campi di testo, oppure un clic sull'etichetta Stato, dice il punto in cui sei adesso. Non il segnalibro, non un punto tenuto in memoria.

Mentre il file suona, è l'orario vero. Dopo una freccia, o un salto a un segnalibro, è il punto nuovo. Quando l'audio arriva in fondo da solo, a schermo e a voce: «Fermo. La riproduzione è finita. Sei a …, su ….» I due tempi sono la durata del file. La S lo ridice. Pausa e Ferma, in quel momento, non creano un segnalibro sul punto di prima. Pausa mentre il file suona ancora crea il segnalibro, come prima.

Il 29/11/2026 Maurizio l'ha provata: con la S sente sempre dove è, anche a file finito, e i segnalibri in pausa nascono lo stesso. Va bene. Codice in `Standalone/rtad_player.py` e nel gemello `addon/globalPlugins/ricerca_testuale/lib/rtad_player.py`.

L'attesa di alcuni secondi prima che il brano parta resta com'è. Lo Stato dice «Preparazione ascolto…»: ffmpeg prepara il wav dell'audio, e solo dopo si sente il file. Non si interviene.

## 2. La ricerca elenca ogni punto, in PDF e in EPUB

Come già fa un documento di Word: ogni paragrafo che contiene le parole è una riga dell'elenco. Un testo fa lo stesso, una riga per volta.

In un PDF, ogni riga estratta che contiene le parole è un risultato. In elenco, a schermo e a voce: «Testo PDF, riga N». In un EPUB, ogni paragrafo: «Testo EPUB, paragrafo N». L'estratto è quel punto, con la riga o il paragrafo accanto. Invio o un doppio clic apre il file nel lettore, come prima. Un clic solo seleziona la riga.

Nel lettore, Ctrl+F, F3 e il pulsante Cerca nel testo restano: scorrono il testo già aperto, un punto alla volta.

I tetti di lettura restano. Un PDF oltre i primi 40 MB, oltre 120 stream di contenuto, o una scansione, può ancora non avere quelle parole nel testo. Un EPUB oltre 80 capitoli o 8000 paragrafi si ferma lì. Il 30/11/2026 il manuale Acer (`User Manual_Acer_1.0_A_A.pdf`, circa 17 MB) con la parola Windows resta dentro il tetto.

Codice in `Standalone/app_gui.py` e nel gemello `addon/globalPlugins/ricerca_testuale/__init__.py`.

La prova sull’Add-on non è «ricarica gli Add-on». Quel comando rilegge la copia già installata. Il pacchetto si prepara con `python make_addon.py` e Maurizio lo installa, poi riavvia NVDA. Il 30/11/2026, prima delle guide, il pacchetto di prova teneva ancora il numero `2.0.13`: era per la prova in locale e non si carica su GitHub al posto di quello dello store. La prova è andata: nell’EPUB neutrino 16 e buchi neri 5, nel PDF della CIE carta 31, nel manuale Acer Windows 51. Il pacchetto della release è `2.0.14`. Alla pubblicazione si reinstalla quello della release.

## 3. Dopo, una versione ciascuna

Non in questa versione.

- `2.0.15`: confronto del testo di un'immagine, e la lista del font di un PDF letta una volta sola. Piano `docs/PIANO_2.0.15.md`.
- `2.0.16`: confronto del parlato.
- `2.0.17`: dettatura vocale.
- `2.0.18`: operatore integrato. Prima serve il primo passo, detto da Maurizio.

Poi, non iniziata: scrivere e modificare un testo qui, come in Blocco note. RTAD predefinito per i PDF, e un abbonamento, restano più avanti, se Maurizio vorrà. La riga sulla figura di un EPUB è nella `2.0.9`.
