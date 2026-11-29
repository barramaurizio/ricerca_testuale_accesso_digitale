# Piano RTAD 2.0.13

**Pubblicata** il 29/11/2026. GitHub `v2.0.13` / `app-v2.0.13`, commit `ad23149`. Il numero DataStore si aggiunge quando lo store l'accetta. Vale per Standalone e Add-on. Non si tocca la `2.0.12` pubblicata il 28/11/2026 (GitHub `v2.0.12` / `app-v2.0.12`, commit `0f55495`, DataStore #13344 via #13345 accettato).

Quattro cose, nella stessa versione. A voce e a schermo, la stessa frase. Il tasto e il gesto del mouse che fa la stessa cosa stanno nella stessa frase.

## 1. Leggere la ricevuta con un byte vuoto tra le lettere

Il 28/11/2026 `C:\Users\barra\Downloads\invoice.pdf` è una ricevuta Amazon di una pagina, prodotta da iText. Il testo c'è. Il lettore di RTAD restituisce zero righe. Descrivi immagine legge solo il marchio, 452 per 271 punti, e non l'ordine.

Le lettere nello stream sono separate da un byte vuoto. `_pdf_bytes_look_like_content`, in `Standalone/app_gui.py`, vede troppi byte vuoti e scambia lo stream per un'immagine, prima di guardare `BT` e `Tj`. Lo stream ha 60 `Tj` e il font `/F1` con ToUnicode. Chiamato `_pdf_text_from_content_stream` su quello stream, le parole e il numero d'ordine escono già. L'apostrofo di «d'acquisto» e alcune andate a capo restano da controllare, dopo che le righe entrano.

La prova è questa ricevuta, e la ricevuta del portatile Acer nello stesso formato: data ordine, contratto e articolo si leggono nel lettore. Stessa frase a voce e a schermo. Standalone e Add-on.

## 2. Più lavori insieme, senza che il programma smetta di rispondere

Maurizio usa RTAD così spesso: la musica resta accesa, e intanto apre un altro PDF o un'altra finestra. Il 28/11/2026, con Scrivi nel PDF aperta e la ricevuta da leggere, NVDA ha detto che non è disponibile.

La Standalone è una sola dalla 1.7.4 (`RTAD_INSTANCE_MUTEX_NAME` in `Standalone/app_gui.py`). La seconda apertura non crea un'altra finestra: consegna il file a quella già aperta. Scrivi nel PDF è modale (`ShowModal`). Finché quella finestra è aperta, il resto non prende il file.

Domani il programma continua a rispondere. La musica non si ferma. Una seconda finestra può restare aperta: il lettore, Scrivi nel PDF, un altro documento. NVDA non dice che non è disponibile. Standalone e Add-on.

Non c'è un numero massimo di finestre. Restano aperte insieme anche Taglia e unisci, Converti, le immagini e PDF e testo. Il download, una volta premuto Avvia, va avanti da solo: musica e lettore restano. Una sola analisi o un solo download alla volta: la seconda aspetta la frase «Analisi già in corso». Una domanda breve (Sì, No, Sfoglia, Crea) ferma le altre finestre solo finché si risponde. La fotocamera resta da sola, finché la si chiude. Il programma è uno solo, dalla 1.7.4: un secondo avvio consegna il file a quello già aperto.

## 3. Il modulo con i riquadri a destra, e la riga che esce dalla pagina

Il 28/11/2026 Maurizio ha compilato `new new ASSISTENZA-RESO.pdf` con Scrivi nel PDF. Senza questa finestra non avrebbe potuto compilarlo. Le prove hanno mostrato tre buchi.

Il modulo ha le voci a sinistra e un riquadro vuoto a destra. I riquadri sono campi del PDF, e restano vuoti: RTAD scrive sulla riga della voce, dove sta il cursore. Il dato copre la voce, oppure finisce sulla voce sotto se si preme Invio, perché tra una voce e l'altra non c'è spazio per una riga nuova.

«Data e numero ordine» e «Possibilmente allegare copia» distano pochi punti. In modifica diventano una riga sola. La data, scritta in fondo, esce dal bordo e l'ultima cifra non si vede. Lo Stato non lo dice.

«Aggiuntive» è lunga quanto la pagina. La frase del guasto, sulla stessa riga, perde l'ultima parola. Sotto quella voce c'è un vuoto vero, e lì una riga nuova resta da sola. Una riga di separazione fra le altre voci si attacca alla voce sotto.

Domani, se a destra della voce c'è il riquadro vuoto, il dato va in quel riquadro. Due scritte distanti pochi punti restano due righe. Se la riga esce dalla pagina, lo Stato lo dice, a voce e a schermo, e dice che cosa non si vede. La casella del consenso resta spenta: la frase scritta è il consenso. Standalone e Add-on.

## 4. La casella accanto alla frase

Accendere la casella vera di un modulo. Su `new new ASSISTENZA-RESO.pdf` è un pulsante, spento `/Off`, acceso `/Yes`, largo 9 punti. Sta a metà pagina, accanto alla riga dei 30 euro, non accanto a «Ho preso visione e acconsento». Per questo foglio la frase scritta resta il consenso, e la casella resta spenta. Sugli altri moduli, quando la casella sta accanto alla frase, si accende e lo Stato lo dice, a voce e a schermo. È in questa versione, non un numero a sé.

## Dopo, non in questa versione

Dettatura vocale. Operatore integrato. Confronto del parlato. Confronto del testo di un'immagine. Poi scrivere e modificare un testo qui, come in Blocco note. RTAD predefinito per i PDF, e un abbonamento, restano più avanti, se Maurizio vorrà.
