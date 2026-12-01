# Piano RTAD 2.0.15

**Pubblicata** il 01/12/2026. GitHub `v2.0.15` / `app-v2.0.15`, commit `5f24168`. Vale per Standalone e Add-on. Non si tocca la `2.0.14` pubblicata il 30/11/2026 (GitHub `v2.0.14` / `app-v2.0.14`, commit `c83f8d4`, DataStore #13393 via #13394 accettato). Il numero DataStore si aggiunge quando l'issue è chiusa.

Due cose, nella stessa versione. Si provano separate.

## 1. La lista del font si legge una volta sola

Un PDF può tenere le lettere in una lista: il codice 1 è la I, il 2 è la n, il 3 è la v, fino a Invoice. Firefox la legge. Prima la seconda passata scambiava i segni della lista per un intervallo e scriveva `opqrstu`. Dal 01/12/2026 la lista si legge una volta sola.

La ricevuta Yoast del 30/11/2026, `C:\Users\barra\Downloads\invoice-Y20262425510.pdf`, dice Invoice, Yoast, Maurizio Barra, Amerigo Vespucci 75, Torino, e €101.46. Il testo estratto il 30/11/2026 sera lo conferma. `opqrstu` non c'è più.

La stessa lista, in un altro PDF, si legge senza un intervento nuovo. Una scansione senza testo resta una scansione: lì serve l'OCR, non questa correzione. Le lingue e i segni che la lista indica, euro compreso, escono con la lista giusta. Non si aggiunge una tabella per lingua.

Codice in `Standalone/app_gui.py`, nella lettura della mappa ToUnicode, e nel gemello `addon/globalPlugins/ricerca_testuale/__init__.py`.

## 2. Confronto del testo di un'immagine

In Confronta file, già dalla 1.8.9, un'immagine si legge con l'OCR già scelto. Invio sul pulsante Confronta, o un clic, mostra e dice solo le parti diverse. Se non ci sono lettere: «Nessun testo letto.» Un audio o un video non si trascrivono qui. Si prova per conto suo, sulle immagini. Codice in `Standalone/rtad_compare.py`, gemello nell'Add-on.
