# Roadmap RTAD — dopo la 1.5.0

Autore progetto: Maurizio Barra (Accesso Digitale)  
Stato: piano di lavoro (niente date di calendario: solo ordine e criteri)

---

## Versionamento (accordo)

| Tipo | Esempio | Quando |
|------|---------|--------|
| **Patch / minore** | `1.5.1`, `1.5.2`, … | Fix, lucidature, una feature snella, allineamento Standalone ↔ Add-on |
| **Minor “corposa”** | `1.6.0` | Più arricchimenti insieme, o un modulo nuovo che cambia in modo sensibile l’uso |
| **Major** | `2.0.0` | Si apre con la finestra «Taglia e unisci» per audio e video. Poi le immagini, poi PDF e testo. |

**Come alla 1.4.x → 1.5.0:** si resta su `1.5.x` finché gli arricchimenti sono utili ma non “salto di prodotto”. Il numero `1.6` segnala un pacchetto sostanzioso (come i feed nella 1.5).

Regola Zero invariata: **Standalone → Add-on → compile → due tag** (`vX.Y.Z` add-on, `app-vX.Y.Z` standalone) → store se serve.

---

## Cosa NON entrare nel nucleo (per ora)

- Whisper / trascrizione ML su audio-video in massa  
- OCR pesante bundlato nell’Add-on NVDA (Tesseract/EasyOCR shippato nel pacchetto)  
- Scansione “tutto il PC” con motori lenti (OCR/vision) senza opt-in  
- Ricerca semantica oggetti/scene nel default (lupo, spiaggia, …) — pista Standalone opt-in o gemello “media”

Queste idee restano valide come **pista separata**, non come default RTAD.

---

## Piano per fasi (testabili una alla volta)

### Fase A — `1.5.1` (cronologia) — FATTA ✅

### Fase B — `1.5.2` (lettore email sicuro + date) — FATTA ✅

### Fase C — `1.5.3` (PDF migliorato) — FATTA ✅

PDF testo (FlateDecode + ToUnicode/CID), Copia Testo / Copia Immagine / Salva Immagine, data documento, avvisi accessibili.

### Fase D — `1.5.4` (profili di ricerca) — FATTA ✅

Obiettivo: salvare e richiamare in un colpo le impostazioni di ricerca usate spesso.

**Cosa salva un profilo**

1. Nome leggibile (es. «Documenti Desktop», «Feed TB», «PDF fatture»).  
2. Percorso (cartella, unità, URL feed, o «tutto il PC» se era impostato così).  
3. Tipo di file (combo: tutti / immagini / media / documenti / estensione personalizzata).  
4. Estensione personalizzata (se attiva).  
5. Opzione feed grezzi (checkbox occorrenze grezze).  
6. Testo di ricerca: **opzionale** (chiedere in salvataggio se includerlo).  
7. Avvio automatico: se c’è testo salvato, opzione «all’apertura del profilo avvia subito la ricerca».

**UX (Standalone = Add-on)**

- Menu **Profili**: Salva attuale, Carica / elenco rapido, Gestisci (elimina / rinomina).  
- Scorciatoia: **Ctrl+Shift+P** = salva profilo attuale; elenco anche da menu.  
- Stesso stile accessibile di Segnalibri/Cronologia (dialoghi semplici, `ui.message` / sintesi differita nell’Add-on).  
- Max ~20 profili; persistenza in `settings.json`.

*Criterio “fatto”:* creo «Documenti Desktop», chiudo e riapro, carico il profilo → percorso + filtro ripristinati; se avevo salvato anche il testo e l’auto-avvio, la ricerca parte.

### Fase E — `1.5.5` (stabilità ricerca / anti-freeze + date) — FATTA ✅

1. Limite lettura contenuti per file enormi; indicizzazione visibile.  
2. Sintesi avanzamento alleggerita; Alt+S / clipboard più sicuri.  
3. Coda sintesi Standalone (niente Speak concorrenti).  
4. Tetto inflate PDF + timeout soft per file + skip ZipFile su `.doc` OLE — senza ridurre le ricerche normali.  
5. Estrazione PDF lineare (niente regex/GIL su brochure tipo `La_Torino_del_Gusto.pdf`).  
6. **Data (gg/mm/aaaa) su tutti i risultati** (txt, Word, media, immagini, nome file…), come già per email e PDF.  
7. Add-on: **feedparser vendored** (RSS in NVDA senza pip).  
8. Add-on: **`.eml`/MBOX allineati allo Standalone** (un hit per messaggio → stessa conta risultati).

### Fase F — `1.5.6` (completezza posta / caselle grandi + allegati ricette) — FATTA

1. Caselle Thunderbird/MBOX **senza tetto di dimensione** (streaming messaggio per messaggio).  
2. Fix critico: un tetto ~2 GB saltava in silenzio INBOX/Tutti i messaggi Gmail.  
3. Messaggi singoli con PDF grandi **non più saltati**; tetto singolo messaggio rimosso.  
4. Allegati PDF (anche octet-stream / `%PDF`); filtro `.pdf` include anche caselle/.eml.  
5. **Apri / Salva allegato PDF** estratto (non l’intera INBOX); meno rumore (WinSxS, Cursor, log RTAD).

### Fase F2 — `1.5.7` (voce Standalone + Mute gemello Add-on) — FATTA

1. Velocità (e tono) SAPI5; menu + scorciatoie; persistenza.  
2. Standalone: SAPI regolabile (OneCore via token); opzione NVDA.  
3. Add-on gemello: Mute F7 + menu Voce (velocità/voce = NVDA, niente SAPI parallela).

### Fase G — anteprima + avvisi a fine ricerca (`1.5.x` successiva)

### Fase H — OCR testo in immagini / PDF scansione (`1.5.8`) — FATTA / PUBBLICATA

### Fase H2 — EasyOCR + polish OCR (nella `1.5.8`) — FATTA

### Fase H3 — Guida pratica + EPUB (`1.5.9`, pubblicata)

1. **Guida pratica** (menu Aiuto): linguaggio semplice; sezione «Novità recenti» aggiornata a ogni release.  
2. Ricerca **EPUB** (`.epub`) gemello SA/Add-on; risultati `[EPUB]`.  
3. ZIP opt-in → dopo OCR cloud `1.6.0`.

**Regola versione:** ultima pubblicata = `1.8.3` (23/10/2026). **Non hotfixare 1.8.3.** In corso, non pubblicata: `1.8.4` (`docs/PIANO_1.8.4.md`).

### Fase J — `1.6.0` (OCR cloud + correzioni) — PUBBLICATA

**Scelta motore cloud: Google Cloud Vision** (non Azure come primo passo).

Motivi (RTAD cerca anche grafiche/poster/meme, non solo documenti):
- Vision è in media più forte su testo stilizzato, font decorativi, lettere a texture/strisce.
- API REST semplice + chiave personale dell’utente (stesso modello per Standalone e Add-on).
- Azure Document Intelligence resta candidato *secondario* se un giorno servono fatture/moduli UE con residenza dati EU.

Contenuto previsto `1.6.0`:
1. Motore «Google Vision» nel menu Motore OCR (opt-in, chiave utente).
2. Gemello Standalone + Add-on (`rtad_ocr.py`).
3. Correzione lista risultati che restava su «Ricerca in corso…» a fine ricerca con 0 hit.
4. ZIP opt-in: subito dopo, non nello stesso pacchetto se rischia di allungare troppo.

**Candidati vision semantica (dopo):** caption/tag sul risultato; ricerca scene solo se feedback la chiedono.

---

## Decisioni UX (settembre–ottobre 2026)

- **Niente** secondo/terzo pulsante Cronologia in interfaccia.  
- **Pin / Windows+N:** gestiti da Windows.  
- **Notifiche fine ricerca:** in `1.6.2` (con svuota cache OCR + Vision fasce basse).  
- **Log lunghi:** ultime 30–40 righe bastano.  
- **Voce:** Standalone = SAPI regolabile (OneCore via token); Add-on = Mute + NVDA per rate/voice.  
- **PDF 1.5.3:** rilasciato.  
- **Profili** = `1.5.4`; **posta completa + allegati ricette** = `1.5.6`; **voce** = `1.5.7`; **OCR locale** = `1.5.8`; **guida pratica + EPUB** = `1.5.9`.
- **OCR cloud Google Vision** = `1.6.0` (gemello SA/Add-on, chiave utente).  
- **ZIP opt-in:** in `1.6.1` (con arrivi ultimo minuto).  
- **1.6.2:** notifiche fine ricerca + svuota cache OCR + Vision fasce basse/margini — **pubblicata**.  
- **1.6.3:** Nucleo immagini (descrizione/etichette) + ricerca contenuto visivo (A) + scheda tecnica (B); sottomenù Explorer Standalone; Gemini immersivo + grounding OCR/data; finestra descrizione indipendente — **pubblicata** (GitHub + DataStore, issue #11999 → #12001).  
- **1.6.4:** Descrivi web/URL/Appunti/cattura; NVDA+Shift+G; alt-text; PDF describe; elenco `[ELENCO]`; fix Explorer in background — **pubblicata** (06/10/2026; DataStore #12027 → #12028).  
- **1.6.5:** polish icone/grafici web (3BMeteo/wx) + sottomenù Explorer PDF/documenti — **pubblicata** (07/10/2026; DataStore #12044 → #12045).  
- **1.6.6:** dialogo unico + batch + PDF ToUnicode per font + Gemini API — **pubblicata** (08/10/2026; DataStore #12055 → #12056).
- **Oggetti nelle foto:** avviato in 1.6.3; blocco immagini chiuso con 1.6.6.
- **Chat Cursor:** nuova chat dedicata per ogni versione; chat **separata** per canale YouTube Accesso Digitale (stesso workspace OK).  
- **Canale YouTube Accesso Digitale:** ripresa futura (banner, tag, contenuti tech originali); non mescolare con i cicli release RTAD.  
- **Descrizione audio/video:** **1.6.7 pubblicata** (media gemello; Whisper di massa resta fuori dal nucleo).  
- **1.6.8:** documenti strutturati + UX salvataggi — **pubblicata**.  
- **1.6.9:** PDF TOC/link + app predefinita + titoli report + guida Acrobat/NVDA — **pubblicata** (12/10/2026; DataStore #12149 → #12150).  
- **1.7.0:** lettore documento + spazi PDF + toast — **pubblicata** (13/10/2026; DataStore #12178 → #12179).  
- **1.7.1:** PDF-scansione (stem/stampa/UX + date scheda + focus lettore) — **pubblicata**.
- **1.7.2:** batch cartella media + B0 cache + glossario — **pubblicata**.  
- **1.7.3:** sidecar stem + Excel `.xlsx` + «Trascrivi e cerca» — **pubblicata**.  
- **1.7.4:** updater Setup↔Portable + guida HTML + shell «Apri» smart — **pubblicata** (17/10/2026; DataStore #12249 → #12250).  
- **1.7.5:** OCR orizzontale + Trova copie + Incolla Appunti (+ drag SA) — **pubblicata**.  
- **1.7.6:** drop + updater `updates\` + CD/DVD + wrap + marker — **pubblicata** (19/10/2026; DataStore #12312 → #12313).  
- **1.7.7:** OCR tabelle riga-per-riga (cache v20 + Vision) + Add-on OCR — **pubblicata** (20/10; DataStore #12333 → #12334).  
- **`1.8.0` e `1.8.1` pubblicate** il 21/10/2026. **`1.8.2` pubblicata** il 22/10/2026 (`docs/PIANO_1.8.2.md`, DataStore accettato). **`1.8.3` pubblicata** il 23/10/2026 (`docs/PIANO_1.8.3.md`, DataStore accettato). **`1.8.4` pubblicata** il 24/10/2026. **`1.8.5` pubblicata** il 25/10/2026 (`docs/PIANO_1.8.5.md`, DataStore #12491 accettato). **`1.8.6` pubblicata** il 26/10/2026 (`docs/PIANO_1.8.6.md`, DataStore #12533 via #12534 accettato).

---

## Ordine di lavoro

1. ~~1.5.0 / 1.5.1 / 1.5.2 / 1.5.3~~ fatte.  
2. ~~1.5.4 profili~~ fatta.  
3. ~~**1.5.5 stabilità / anti-freeze + date su tutti i risultati**~~ fatta.  
4. ~~**1.5.6 completezza posta**~~ fatta (caselle grandi + allegati PDF + Apri/Salva PDF).  
5. ~~**1.5.7 voce Standalone + Mute gemello Add-on**~~ fatta.  
6. ~~**1.5.8 OCR locale**~~ **pubblicata**.  
7. ~~**1.5.9** guida pratica + EPUB~~ **pubblicata**.  
8. ~~**1.6.0** Google Cloud Vision + fix lista~~ **pubblicata** (`v1.6.0` / `app-v1.6.0`; DataStore OK).
9. ~~**1.6.1** arrivi ultimo minuto + ZIP opt-in + fix lista mid-search + reset voce SAPI~~ **pubblicata**.
10. ~~**1.6.2** notifica fine ricerca + svuota cache OCR + Vision fasce basse/margini~~ **pubblicata**.
11. ~~**1.6.3** immagini: descrizione + ricerca visiva + scheda tecnica (+ sottomenù Explorer SA)~~ **pubblicata** (`v1.6.3` / `app-v1.6.3`; DataStore OK).
12. ~~**1.6.4** web/URL/appunti/cattura + Shift+G + alt-text + PDF + elenco~~ **pubblicata** (`v1.6.4` / `app-v1.6.4`; DataStore OK).  
13. ~~**1.6.5** polish grafici web + sottomenù PDF/documenti~~ **pubblicata**.  
14. ~~**1.6.6** dialogo unico + batch + PDF ToUnicode + Gemini API~~ **pubblicata**.  
15. ~~**1.6.7** descrizione audio/video (MVP media gemello)~~ **pubblicata**.  
16. ~~**1.6.8** documenti strutturati + UX salvataggi~~ **pubblicata**.  
17. ~~**1.6.9** PDF TOC/link + app predefinita + titoli report~~ **pubblicata**.  
18. ~~**1.7.0** lettore + spazi PDF + toast~~ **pubblicata**.  
19. ~~**1.7.1** — PDF-scansione stem/stampa/UX + date scheda + focus~~ **pubblicata**.  
20. ~~**1.7.2** — batch media + B0 + glossario~~ **pubblicata**.  
21. ~~**1.7.3:** sidecar stem + orfani Solo AV + Excel `.xlsx` + «Trascrivi e cerca»~~ **pubblicata**.  
22. ~~**1.7.4:** updater Setup/Portable + guida HTML + shell Apri + Sfoglia + istanza unica~~ **pubblicata**.  
23. ~~**1.7.5:** OCR orizzontale + Trova copie + Incolla/drag~~ — **pubblicata**.  
24. ~~**1.7.6:** drop + updater `updates\` + CD/DVD + wrap + marker~~ — **pubblicata**.  
25. ~~**1.7.7:** OCR tabelle + Add-on OCR~~ — **pubblicata**.  
26. ~~**`1.8.0`:** chat Gemini sul file~~ — **pubblicata** (21/10; DataStore #12370 → #12371).  
27. ~~**`1.8.1`:** Gemini a schermo + «Chiedi a Gemini» in Esplora file~~ — **pubblicata** (21/10).  
28. ~~**`1.8.2`:** dopo un HTTP 503 provare il modello Gemini successivo; frase a schermo senza «credito finito»; tasti Alt+L / Alt+H / Alt+B.~~ **pubblicata** il 22/10/2026. Piano: `docs/PIANO_1.8.2.md`.  
29. ~~**`1.8.3`:** conversazione Gemini anche senza un file (Alt+Q); allegati in chat (Alt+A); HTTP 402 in italiano.~~ **pubblicata** il 23/10/2026. Piano: `docs/PIANO_1.8.3.md`.  
30. ~~**`1.8.4`:** chiedere a Gemini da un `.rtad.txt` già salvato.~~ **pubblicata** il 24/10/2026. Piano: `docs/PIANO_1.8.4.md`.  
31. ~~**`1.8.5`:** Traduci il testo già aperto (Alt+U).~~ **pubblicata** il 25/10/2026. Piano: `docs/PIANO_1.8.5.md`. DataStore #12491 accettato.  
32. ~~**`1.8.6`:** Whisper sul proprio PC, opt-in.~~ **pubblicata** il 26/10/2026. Piano: `docs/PIANO_1.8.6.md`. DataStore #12533 via #12534 accettato.  
33. ~~**`1.8.7`:** punti di lettura, cifre nei PDF, lettere EPUB, Apri con apre solo questo programma.~~ **pubblicata** il 27/10/2026. Piano: `docs/PIANO_1.8.7.md`. GitHub `v1.8.7` / `app-v1.8.7`, commit `868c9b2`. DataStore #12546 via #12547 accettato.  
34. ~~**`1.8.8`:** scheda video, glossario nel lettore, pagine HTML, indirizzo Internet in elenco.~~ **pubblicata** il 28/10/2026. Piano: `docs/PIANO_1.8.8.md`. GitHub `v1.8.8` / `app-v1.8.8`, commit `93faddb`. DataStore #12565 via #12566 accettato. Commit `ee28948`: finestra di benvenuto e guida HTML. Gli exe Standalone sulla release sono stati sostituiti. Il pacchetto Add-on dello store resta quello accettato.  
35. ~~**`1.8.9`:** PDF DocuSign firmati e confronto tra più file.~~ **pubblicata** il 29/10/2026. Piano: `docs/PIANO_1.8.9.md`. GitHub `v1.8.9` / `app-v1.8.9`, commit `bdc84ff`. DataStore #12598 via #12599 accettato.  
36. ~~**`1.9.0`:** Gemini su ogni risultato, elenco fino a 200, incolla di un messaggio.~~ **pubblicata** il 30/10/2026. Piano: `docs/PIANO_1.9.0.md`. GitHub `v1.9.0` / `app-v1.9.0`, commit `8365774`. DataStore #12641 via #12642 accettato.  
37. **`1.9.1` scritta, non pubblicata da sola:** Leggi documento su una pagina HTML apre il lettore dentro RTAD. Entra nella build 1.9.2. Piano: `docs/PIANO_1.9.1.md`.
38. ~~**`1.9.2`:** un capitolo EPUB nello stesso lettore. I link interni restano nel libro. Un link http esce nel browser di Windows.~~ **pubblicata** l’1/11/2026. Piano: `docs/PIANO_1.9.2.md`. GitHub `v1.9.2` / `app-v1.9.2`, commit `d381367`. DataStore #12681 via #12682 accettato.
39. ~~**`1.9.3`:** la stessa finestra per il corpo HTML di un’e-mail, l’articolo di un feed e una fonte della chat. Se l’immagine viene da Internet, l’indirizzo diretto sta in scheda e in descrizione, e si può salvare il file. L’audio o il video già scaricato per l’analisi si può salvare. Ogni pagina passa da yt-dlp, anche `.m3u8` e `.mpd`.~~ **pubblicata** il 2/11/2026. Piano: `docs/PIANO_1.9.3.md`. GitHub `v1.9.3` / `app-v1.9.3`, commit `08832c4`. DataStore #12733 via #12734 accettato.
40. ~~**`1.9.4`:** in Word, il link interno salta al titolo. In ODT arrivano titoli e link. Salva immagine, audio o video propone il nome della pagina il più lungo che Windows accetta; se lo cambi, anche solo qualche carattere, Salva testo propone lo stesso nome. Le due guide del programma, HTML del menu e pratica, su GitHub Pages.~~ **pubblicata** il 3/11/2026. Piano: `docs/PIANO_1.9.4.md`. GitHub `v1.9.4` / `app-v1.9.4`, commit `6bd5814`. DataStore #12743 accettato.
41. ~~**`1.9.5`:** VIDEO_TS, avviso su un DVD commerciale incontrato con la ricerca. Niente copia del film. La conversazione di Gemini usa il nome del file già salvato. Salva Immagine sull’elenco ricorda l’ultima cartella. Nella Standalone, Salva video o Salva immagine a volte non legge subito il nome: Tab e poi Shift+Tab, la voce si riattiva. La frase è nelle guide. Menu Aiuto: «Apri le guide», stesso indirizzo delle guide sul web. Non è una voce dello store NVDA.~~ **pubblicata** il 4/11/2026. Piano: `docs/PIANO_1.9.5.md`. GitHub `v1.9.5` / `app-v1.9.5`, commit `6c4e9c6`. DataStore #12756 via #12757 accettato.
42. ~~**`1.9.6`:** OneCore, la voce di Windows nella Standalone, oltre alle voci già registrate come SAPI. Menu Voce, «Scegli voce». E «Solo la voce di questo programma». L’Add-on resta sulla voce di NVDA.~~ **pubblicata** il 5/11/2026. GitHub `v1.9.6` / `app-v1.9.6`. Piano: `docs/PIANO_1.9.6.md`.
43. ~~**`1.9.7`:** descrizione del video. Il riassunto breve è già scelto. Freccia giù, o un clic, passa alla dettagliata: in cima il riassunto, sotto il racconto scena per scena, una sola richiesta a Gemini. I timestamp del racconto sono spenti e si accendono se si vuole. Se accesi, avanzano con le scene, sullo stesso orologio del video. Solo ciò che si vede o si sente. Su RaiPlay video e audio si uniscono.~~ **pubblicata** il 6/11/2026. GitHub `v1.9.7` / `app-v1.9.7`, commit `163464f`. Piano: `docs/PIANO_1.9.7.md`. Non si rifà.
44. ~~**`1.9.8`:** login del browser, con il consenso di chi usa RTAD. I cookie restano sul suo PC. Su Windows la casella legge i cookie di Firefox, anche con la finestra aperta. La chiave di Edge, Chrome, Brave, Opera e Vivaldi spesso non si decifra, anche a programma chiuso. Un flusso con protezione DRM resta non scaricabile. RaiPlay Sound: una pagina audio, come il GR1, porta al file e lo mette in elenco; il file resta nel formato consegnato da Rai, anche se il nome finisce in `.mp4` e dentro c’è solo l’audio. A schermo e a voce si dice che è l’audio. Standalone e Add-on.~~ **pubblicata** il 7/11/2026. GitHub `v1.9.8` / `app-v1.9.8`, commit `771db55`. DataStore #12813 via #12814 accettato. Piano: `docs/PIANO_1.9.8.md`. Non si rifà.
45. ~~**`1.9.9`:** nella Standalone, Salva e Sfoglia sono finestre di RTAD, con l’elenco Unità, i 4 secondi su Solo Audio e Video, lo stato, il ritorno con Alt+Tab, l’apertura nel programma, Apri cartella e Ordinamento. Nell’Add-on, Salva e Sfoglia restano le finestre di Windows. Ci sono i 4 secondi su Solo Audio e Video, e se la finestra di ricerca resta ferma il focus torna su un campo.~~ **pubblicata** il 9/11/2026. GitHub `v1.9.9` / `app-v1.9.9`, commit `ed01ac2`. DataStore #12858 via #12859 accettato. Piano: `docs/PIANO_1.9.9.md`. Non si rifà.
46. ~~**`1.9.10`:** Ctrl+E scrive insieme testo, pagina web e tabella, nella cartella da cui sono stati presi i file. La ricerca successiva non rilegge quei file di risultati. Nell’Add-on, se la ricerca è ridotta a icona, Alt+Tab la riapre sul campo. `lastTestedNVDAVersion` = `2026.3.1`.~~ **pubblicata** il 9/11/2026. GitHub `v1.9.10` / `app-v1.9.10`, commit `2f1d38c`. DataStore #12896 via #12898 accettato. Piano: `docs/PIANO_1.9.10.md`. Non si rifà.
47. ~~**`2.0.0`:** Taglia e unisci audio e video, Taglia e unisci immagini, Converti audio e video. Aggiungi cartella. Il file di partenza resta com'è. Standalone e Add-on, a schermo e a voce.~~ **pubblicata** l’11/11/2026. GitHub `v2.0.0` / `app-v2.0.0`, commit `b70e333`. DataStore #12942 via #12943 accettato. Piano: `docs/PIANO_2.0.md`. Non si rifà.
48. ~~**`2.0.1`:** Giro di un’immagine, un quarto a destra, un quarto a sinistra o mezzo giro. L’anteprima è più alta: il file scritto resta a misura intera. In Esplora file, «Cerca con Accesso Digitale», sulla Standalone installata: su un’immagine «Taglia e unisci»; su un audio o un video «Taglia e unisci» e «Converti». La finestra si apre con quel file già in elenco. L’Add-on non aggiunge voci in Esplora file. Nella cronologia di Gemini, Rinomina: il contenuto resta com’è.~~ **pubblicata** il 12/11/2026. GitHub `v2.0.1` / `app-v2.0.1`. Commit `c430151`. DataStore #12978 via #12979 accettato. Piano: `docs/PIANO_2.0.1.md`. Non si rifà.
49. ~~**`2.0.2`:** Salva immagine: se la pagina consegna il testo del post, un pezzo breve di quel testo è il nome del file. Se non lo consegna, il nome resta quello di oggi. Il testo disegnato dentro la foto resta fuori. Con Ctrl+Alt+V, o Descrivi da URL, indirizzo del post oppure della foto. Cartella comune `%AppData%\Roaming\RTAD`: chat di Gemini, punti di lettura e profili di ricerca. Portable, Installer e Add-on. Se la stessa conversazione è stata cambiata in tutte e due, a schermo e a voce si dice che non è stata sovrascritta e restano tutte e due.~~ **pubblicata** il 13/11/2026. GitHub `v2.0.2` / `app-v2.0.2`. Commit `384771d`. DataStore #13000 via #13001 accettato. Piano: `docs/PIANO_2.0.2.md`. Non si rifà.
50. ~~**`2.0.3`:** Con Ctrl+Alt+V, o Descrivi da URL, post con più immagini (su X fino a quattro): elenco con casella, scarico e descrizione una dopo l’altra, ogni report in una finestra a parte. Nome dal testo del post con 1, 2, 3 o 4. Il navigatore dell’Add-on resta per la figura sotto il focus.~~ **pubblicata** il 14/11/2026. GitHub `v2.0.3` / `app-v2.0.3`. Commit `20d8838`. DataStore #13027 via #13028 accettato. Piano: `docs/PIANO_2.0.3.md`. Non si rifà.
51. ~~**`2.0.4`:** Nome dal testo del post fino a ~240 (allineato ai video). Dopo Salva video o Salva audio, Taglia e unisci (e Converti) usano il file già salvato (cartella e titolo), non il `rtad_media_*` in `%TEMP%`; taglio `titolo-taglio`; se resta in Temp, Stato e Fatti dicono il percorso intero. Unione: `nome1-unione-nome2` (da tre in su, i primi due e `e-N`). Installer: `.lnk` in `shell:sendto`.~~ **pubblicata** il 15/11/2026. GitHub `v2.0.4` / `app-v2.0.4`, commit `5a4ba86`. Piano: `docs/PIANO_2.0.4.md`. Non si rifà.
52. ~~**`2.0.5`:** tutte le immagini di una pagina qualsiasi (filtro + caselle), non solo i post. Stesso schema: elenco, caselle vere, Scarica e descrivi / Solo la prima, report uno per foto. Standalone e Add-on.~~ **pubblicata** il 16/11/2026. GitHub `v2.0.5` / `app-v2.0.5`, commit `3e83931`, DataStore #13068 via #13069 accettato. Piano: `docs/PIANO_2.0.5.md`. Non si rifà.
53. ~~**`2.0.6`:** post/pagina con immagine **e** video → entrambi i flussi (Ctrl+Alt+V / Descrivi da URL); più **Audio sul video** (sostituzione audio, anche su video muto); Spazio ascolta/ferma in Taglia e unisci.~~ **pubblicata** il 17/11/2026. GitHub `v2.0.6` / `app-v2.0.6`. Commit `6bd826e`. DataStore #13083 via #13084 accettato. Piano: `docs/PIANO_2.0.6.md`. Non si rifà.
54. ~~**`2.0.7`:** Audio sul video — mix/sovrapposizione con volumi 0–200; caselle di durata indipendenti e ore/min/s; ascolto con pausa e orario, frecce avanti/indietro e volume, memoria per file.~~ **pubblicata** il 18/11/2026. GitHub `v2.0.7` / `app-v2.0.7`, commit `ddd1e43`. Piano: `docs/PIANO_2.0.7.md`. Non si rifà.
55. ~~**`2.0.8`:** lettore audio/video in RTAD (Standalone e Add-on): Pausa/Riprendi/Ferma, frecce, volume 0–200, segnalibri di posizione, Apri con / Invia a / Cerca con Accesso Digitale, Imposta riproduttore predefinito in Windows.~~ **pubblicata** il 20/11/2026. GitHub `v2.0.8` / `app-v2.0.8`, commit `c8512b5`. Piano: `docs/PIANO_2.0.8.md`. Non si rifà.
56. ~~**`2.0.9`:** queste immagini in un solo PDF, una per pagina; figura e formula nel capitolo EPUB. Il report della figura prende il nome dell’immagine nel libro e sta accanto al libro.~~ **pubblicata** il 22/11/2026. GitHub `v2.0.9` / `app-v2.0.9`, commit `7a8ef52`, DataStore #13179 via #13180 accettato. Piano: `docs/PIANO_2.0.9.md`. Non si rifà.
57. ~~**`2.0.10`:** PDF e testo: pagine da-a, più PDF nell’ordine, selezione salvata dal lettore.~~ **pubblicata** il 24/11/2026. GitHub `v2.0.10` / `app-v2.0.10`, commit `046f0cd`. Il numero DataStore si aggiunge quando lo store l’accetta. Piano: `docs/PIANO_2.0.10.md`. Non si rifà.
58. ~~**`2.0.11`:** inquadratura con fotocamera e videocamera. A voce e a schermo: persona, documento o oggetto tenuto in mano, se è al centro o tagliato, se la distanza è giusta, se il fuoco è a posto, se la luce del luogo basta, e i suggerimenti per arrivare a uno scatto o a un video ben inquadrato.~~ **pubblicata** il 26/11/2026. GitHub `v2.0.11` / `app-v2.0.11`, commit `7b9f3e1`. DataStore #13290 via #13291 accettato. Piano: `docs/PIANO_2.0.11.md`. Non si rifà.
59. ~~**`2.0.12`:** due cose. Finestra «Scrivi nel PDF», a voce e a schermo: la pagina in sola lettura, e la riga in modifica. Pagina su e Pagina giù cambiano pagina. La pagina in modifica è tutta la pagina: Invio va a capo, anche tra una riga e l'altra. I dettagli si leggono con S o Alt+P. La pagina si aggiorna subito. Il file si scrive con Riscrivi. Pagina, riga, punto sulla pagina, e il carattere del cursore. Si riscrive la riga, si aggiunge una scritta, un collegamento dove sta il cursore, Alt+J scrive Nota e, premuto di nuovo senza spostarsi, Fine nota in fondo alla riga; se la frase continua, la seconda pressione è sull'ultimo carattere, anche più sotto, Alt+Maiusc+M è la nota tua, evidenzia, sottolinea e barra dall'inizio scelto fino al carattere di arrivo, il nome e cognome dove sta il cursore. Se non c’è spazio per una riga a sé, il testo sta all’inizio della riga dopo. Un punto nell’elenco Posto, per esempio in basso a sinistra, mette la firma lì, e, nella Standalone, un’immagine della firma in basso a destra. Sull'Add-on l'immagine non entra: manca Pillow. Il nome scritto entra lo stesso. La firma elettronica p7m resta di Aruba Sign. Il file di partenza resta com’è: nome-scritto. E, sui post di X, l’elenco con le caselle mostra tutte le foto che la pagina consegna, fino a 40, come per gli altri siti. Dalla 2.0.3 il post si fermava a quattro. Il 26/11/2026 un post ne ha 6 e la pagina ha già i sei indirizzi: RTAD, ferma a quattro, ne ha date le prime quattro. Piano: `docs/PIANO_2.0.12.md`.~~ **pubblicata** il 28/11/2026. GitHub `v2.0.12` / `app-v2.0.12`, commit `0f55495`. DataStore #13344 via #13345 accettato. Non si rifà.
60. ~~**`2.0.13`:** quattro cose. I PDF con un byte vuoto tra le lettere si leggono. La ricevuta Amazon del 28/11/2026 (`invoice.pdf`, iText) ha il testo, e il lettore dà zero righe: in `_pdf_bytes_look_like_content` i byte vuoti la fanno scambiare per un'immagine. Saltato quel controllo, le parole e il numero d'ordine escono già. Descrivi immagine legge solo il marchio, 452 per 271. La ricevuta del portatile Acer è lo stesso formato. E più lavori insieme: musica, un altro PDF, una seconda finestra. La Standalone è una sola dalla 1.7.4; la seconda apertura consegna il file a quella già aperta. Con Scrivi nel PDF aperta, la finestra è modale e NVDA dice che non è disponibile. Il programma continua a rispondere. E il modulo con i riquadri a destra, provato il 28/11/2026 su `new new ASSISTENZA-RESO.pdf`: il dato va nel riquadro, due scritte distanti pochi punti restano due righe, e se la riga esce dalla pagina lo Stato lo dice.  La casella vera, quando sta accanto alla frase, si accende con Spazio; se il quadrato sta accanto a un'altra riga, resta spenta. ~~ **pubblicata** il 29/11/2026. GitHub `v2.0.13` / `app-v2.0.13`, commit `ad23149`. DataStore #13381 via #13382 accettato. Piano: `docs/PIANO_2.0.13.md`. Non si rifà.
61. ~~**Casella:** accendere la casella vera di un modulo, quando sta accanto alla frase. Su `new new ASSISTENZA-RESO.pdf` la casella resta spenta, accanto ai 30 euro.~~ È nella `2.0.13`, pubblicata il 29/11/2026. Non è un numero a sé.
62. ~~**`2.0.14`:** la S dice il punto in cui sei, anche a file finito. A schermo e a voce: «Fermo. La riproduzione è finita. Sei a …, su ….» Pausa mentre suona crea il segnalibro. La ricerca elenca ogni punto in un PDF e in un EPUB, come già fa in un documento: «Testo PDF, riga N» e «Testo EPUB, paragrafo N». Standalone e Add-on.~~ **pubblicata** il 30/11/2026. GitHub `v2.0.14` / `app-v2.0.14`, commit `c83f8d4`, DataStore #13393 via #13394 accettato. Piano: `docs/PIANO_2.0.14.md`. Non si rifà. La riga sulla figura di un EPUB è nella `2.0.9`.
63. ~~**`2.0.15`:** la lista del font di un PDF si legge una volta sola. La ricevuta Yoast del 30/11/2026 (`invoice-Y20262425510.pdf`) dice Invoice, Yoast, Torino e €101.46. Prima il testo salvato iniziava con `opqrstu`. Nel confronto, già dalla 1.8.9, un'immagine si legge con l'OCR già scelto. Invio sul pulsante Confronta, o un clic, mostra solo le parti diverse. Una pagina che è solo una scansione resta una scansione. Standalone e Add-on.~~ **pubblicata** il 01/12/2026. GitHub `v2.0.15` / `app-v2.0.15`, commit `5f24168`, DataStore #13418 via #13417 accettato. Piano: `docs/PIANO_2.0.15.md`. Non si rifà.
64. ~~**`2.0.16`:** nel riproduttore la scheda dice titolo, autore, album, anno e genere, se il file li ha. La lettera B, oppure un clic sulla riga, la dice. Se il file ha dei capitoli, mentre suona si dice il capitolo in cui sei. Sulla scelta delle immagini, la casella Deseleziona tutto le spegne tutte. Standalone e Add-on.~~ **pubblicata** il 02/12/2026. GitHub `v2.0.16` / `app-v2.0.16`, commit `dadab5b`, DataStore #13456 via #13457 accettato. Piano: `docs/PIANO_2.0.16.md`. Non si rifà.
65. ~~**`2.0.17`:** riconoscimento del brano. In un'unione fatta qui, mentre suona, la scheda dice il brano in cui sei. Se titolo e autore non ci sono, AcoustID li cerca dal suono, anche in un file lungo messo insieme. Se il titolo è già nel file, la scheda inizia con «Titolo:». Standalone e Add-on.~~ **pubblicata** il 03/12/2026. GitHub `v2.0.17` / `app-v2.0.17`, commit `9a93d47`, DataStore #13468 via #13469 accettato. Piano: `docs/PIANO_2.0.17.md`. Non si rifà.
66. ~~**`2.0.18`:** confronto del parlato. In più, l'audio o il video scaricati restano finché il resoconto è aperto: Sfoglia, il trascinamento, «Apri con» di un altro file, o una ricerca nuova, non li cancellano. Salva audio e Salva Video li trovano. Quando il resoconto si chiude, se il file non è più in elenco, il temporaneo si toglie. Un documento o un'immagine già sul PC non rientrano: aprirne un altro non li toglie. L'aggiornamento della Standalone può durare quanto serve: prima il download aveva due minuti e, se la Portable da circa 276 MB non arrivava in tempo, si sentiva «Errore download.» e il file a metà veniva tolto. Nella cronologia di Gemini, dopo il nome nuovo, se la conversazione riguarda un'immagine ancora sul PC, una finestra chiede se il file resta com'è o prende il nome della conversazione. Il contenuto della conversazione resta. La stessa finestra si apre anche quando la stessa immagine riprende una conversazione che ha già un nome suo. Salva del confronto propone Confronto-nome1-e-nome2; da tre file in su, e-N. Standalone e Add-on.~~ **pubblicata** il 04/12/2026. GitHub `v2.0.18` / `app-v2.0.18`, commit `092102b`, DataStore #13505 via #13506 accettato. Piano: `docs/PIANO_2.0.18.md`. Non si rifà.
67. ~~**`2.0.19`:** dettatura vocale. Microfono, oppure Ciò che senti dal Missaggio stereo, senza fermare il video. Precisione Grande, pausa, Ferma con la domanda, nome prima della data. Standalone e Add-on. Pubblicata il 05/12/2026, GitHub `v2.0.19` / `app-v2.0.19`, commit `1e5f8fe`, DataStore #13532 via #13533 accettato. Piano: `docs/PIANO_2.0.19.md`.~~
68. ~~**`2.0.20`:** la dettatura resta aperta e la finestra principale si usa mentre il testo finisce di scriversi. Trova precedente, oltre a Trova ancora: Alt+Maiusc+Y, Alt+Y resta Trova ancora. Ciò che senti resta il Missaggio stereo degli altoparlanti: NVDA, se è impostato sulle cuffie, non entra nel testo. Nell'Add-on il microfono si apre senza gli effetti di Windows: la voce di NVDA non prende il posto del parlato. Salva video, Salva audio, Salva immagine e la dettatura ricordano cartelle distinte. Standalone e Add-on.~~ **pubblicata** il 06/12/2026. GitHub `v2.0.20` / `app-v2.0.20`, commit `3582d83`, DataStore #13545 via #13546 accettato. Piano: `docs/PIANO_2.0.20.md`. Non si rifà.
69. ~~**`2.0.21`:** elenco Figure del PDF nel lettore; Tutto sull'immagine con Salva immagine e nomi accanto al PDF; annuncio salvataggio dopo 400 ms in Standalone; focus sull'elenco figure al ritorno; Maiusc+Tab in Salva; Strumenti Imposta RTAD predefinito per i PDF con Installer; Figura di questa pagina invariata; copertina a tavolozza nell'elenco; i segni sotto i 48 pixel restano fuori. Standalone e Add-on.~~ **pubblicata** il 07/12/2026. GitHub `v2.0.21` / `app-v2.0.21`, commit `d0b905a`, DataStore #13575 via #13576 accettato. Piano: `docs/PIANO_2.0.21.md`. Non si rifà.
70. ~~**`2.0.22`:** editor di testi semplici, come il Blocco note, per .txt e per log, csv, md, ini, cmd, bat, ps1, json, xml, py. Il .html resta il lettore di pagina. Cartella ricordata, nome entro 255 caratteri, codifiche UTF-8, UTF-8 con BOM, ANSI e UTF-16, Copia, Incolla, Cerca, Trova successivo e precedente, Stampa, Esegui senza lanciare il file all'apertura, punti di lettura anche prima di salvare. RTAD tra le app per i .txt e per i documenti Word e RTF, in sola lettura, col Setup. Sempre lo sceglie Maurizio. Portable e Add-on non registrano. Corsi con Firefox aperto, una lezione alla volta, e dettatura con tratti non scritti e audio tenuto fino al salvataggio. Standalone e Add-on.~~ **pubblicata** il 08/12/2026. GitHub `v2.0.22` / `app-v2.0.22`, commit `7b22475`. L'aggiornamento è `c538da6`, DataStore #13615 via #13616 accettato. Piano: `docs/PIANO_2.0.22.md`. Non si rifà.
71. ~~**`2.0.23`:** Ctrl+T apre un editor vuoto, dalla finestra principale, da un editor già aperto e dal lettore del documento. Quello in cui stai resta com'è. Alt+T resta Tutto il PC. Ctrl+T non è Alt+T. Esc chiude solo la finestra che ha il focus. Un doppio clic su un .rtad.txt, o su un .chat.txt, apre il resoconto, con la trascrizione: il file sul disco resta com'è. Nel resoconto, Modifica testo apre quel file nell'editor. Se chiudi il programma e un editor ha il testo cambiato, chiede se salvare. Salva e chiudi apre nome e cartella, anche se il file c'è già. Standalone e Add-on.~~ **pubblicata** il 09/12/2026. GitHub `v2.0.23` / `app-v2.0.23`, commit `2362ed6`. Piano: `docs/PIANO_2.0.23.md`. Non si rifà.
72. ~~**`2.0.24`, pubblicata il 10/12/2026:** modificare Word, RTF e simili come i file di testo. Al salvataggio i paragrafi si riscrivono, senza stili, link e allineamento. L'operatore integrato viene dopo. Al ritorno sulla chat, il cursore torna nel campo «La tua domanda», nel punto in cui stavi scrivendo. Il lettore e la dettatura restano come sono. Nel lettore, Alt+Y Stampa il PDF manda alla stampante tutto il file, con il giro che il PDF ha già. Alt+J Stampa una scelta stampa pagine o sezioni. Stampa immagine resta la figura. Nel riproduttore, un file di sole parole non viene cercato come brano a ogni pausa: se il servizio non lo conosce, si dice una volta, e S dice solo il punto. Alt+P in questa finestra è Pausa, non lo Stato. GitHub `v2.0.24` / `app-v2.0.24`, commit `a5846e7`. DataStore #13686 via #13687 accettato. Piano: `docs/PIANO_2.0.24.md`.~~
73. ~~**`2.0.25`, pubblicata il 11/12/2026:** la cartella proposta, aprendo un testo o un Word, RTF, DOC, ODT, è quella del file. Sfoglia ne propone un'altra. L'ultima cartella ricordata resta per un file nuovo e per Salva con nome senza un file sotto. Salvare sul posto non la sostituisce; salvare in un'altra cartella sì. Immagini, audio, video e dettatura tengono le loro. In chat, Invio su un .eml, o un clic, lo allega: Gemini riceve il testo del messaggio, non il MIME. Nel nome dell'editor si può scrivere qualsiasi estensione, anche .html: si salva il testo. Il .html aperto dall'elenco resta il lettore di pagina. I resoconti .rtad.txt e .chat.txt restano nel lettore. Esegui resta su .cmd, .bat, .ps1 e .py. Standalone e Add-on. GitHub `v2.0.25` / `app-v2.0.25`, commit `4d07bc1`. DataStore #13704 via #13705 accettato. Piano: `docs/PIANO_2.0.25.md`.~~
74. ~~**`2.0.26`, pubblicata il 12/12/2026:** Invio su una voce, o un clic, apre la finestra e la porta in primo piano una volta. Il focus va sul primo controllo, e solo se non c'è già una domanda. Vale per l'editor, le immagini, i file, l'audio e il video, e per le altre finestre di lavoro. Il ritorno sulla chat resta com'è. Lo scarico e la stampa, che si aggiornano da soli, non si alzano. Se a scarico finito un'altra finestra trattiene il resoconto, si sente «Il resoconto è dietro. Alt+Tab, o un clic sulla barra che lampeggia, lo porta davanti.» La stessa frase resta scritta nel resoconto. Nel resoconto di audio, video e immagini, Invio sul pulsante Modifica testo, o un clic, apre quel testo nell'editor. Qui non si scrive. Invio sul pulsante Glossario, o un clic, apre Glossario trascrizioni, lo stesso di Strumenti. Una correzione nel glossario vale per le prossime trascrizioni. Una nota solo in questo testo resta nel file, quando salvi nell'editor. Questo resoconto resta com'è finché non lo riapri. I due pulsanti non hanno una lettera Alt. Nel lettore del file .rtad.txt questi pulsanti c'erano già dalla 2.0.23. Nel riproduttore, la lettera B, o un clic sulla scheda, dice il nome del file, sempre. Se nel file ci sono titolo e autore, li dice anche. Non dice «Cerco il brano.» da sola. Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt. La lettera S, o un clic sullo stato, dice il punto in cui sei e il nome del file. Nel riproduttore, Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Pausa e Ferma non lo creano da soli. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. I segnalibri restano se chiudi e esci. Dopo Ferma, Invio su Riprendi, o un clic, riparte da quel punto. Il pulsante non ha una lettera Alt. La frase sul trascina non è una versione e non entra. L'operatore integrato viene dopo e non entra. Il lettore di pagina degli HTML e il tetto dei 2 MB sono la 2.0.27. Standalone e Add-on. GitHub `v2.0.26` / `app-v2.0.26`, commit `9026cb1`. DataStore #13740 via #13741 accettato. Piano: `docs/PIANO_2.0.26.md`.~~
75. ~~**`2.0.27`, pubblicata il 13/12/2026:** il lettore di pagina degli HTML. Il testo dice i titoli, il grassetto e gli elenchi, a schermo e a voce. Un titolo è «Titolo 1.» con il suo livello. Un grassetto è «grassetto:» e le parole. Un elenco è «Elenco.» e «Voce.», un elenco numerato è «Elenco numerato.» e 1., 2., 3. Vale per una pagina Internet, un file .html, un capitolo EPUB, il corpo HTML di un messaggio e un articolo di un feed. Invio sul file .html non apre l'editor. Il tetto è 8 MB. Sopra, si sente «La pagina supera 8 MB. Aprila nel browser di Windows.» Le parti che il sito disegna solo dopo restano in quel browser. Stanno insieme perché sono lo stesso lettore. Standalone e Add-on. GitHub `v2.0.27` / `app-v2.0.27`, commit `64602eb`. DataStore #13770 via #13773 accettato. Piano: `docs/PIANO_2.0.27.md`.~~
76. ~~**`2.0.28`, pubblicata il 14/12/2026:** con più finestre dello stesso tipo, per esempio più editor, più lettori di pagina o più riproduttori, Ctrl+Tab passa alla successiva. Ctrl+Maiusc+Tab torna alla precedente. Vale solo mentre sei già in RTAD. A schermo, nel titolo della finestra, e a voce, si legge il nome e quante sono, per esempio «Editor di testo — nome — 2 di 3.». Se ce n'è una sola, si sente «C'è solo questa finestra.» Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. Alt+Tab resta quello di Windows. Dalla finestra principale, da un editor e dal lettore del documento, Ctrl+T resta l'editor vuoto. Dalla finestra in cui stai, dove se ne possono aprire più di una, Ctrl+T ne apre un'altra vuota. In Confronta file, Alt+C chiude e Alt+O confronta. Nella scelta dei file, Alt+C cambia cartella. Ctrl+Tab non è Ctrl+T e non è Alt+Tab. Standalone e Add-on. GitHub `v2.0.28` / `app-v2.0.28`, commit `3066aac`. Piano: `docs/PIANO_2.0.28.md`.~~
77. ~~**`2.0.29`, pubblicata il 16/12/2026:** nel lettore di pagina, per un file .html sul disco, Invio sul pulsante Modifica il testo com'è, o un clic, apre quel file nell'editor, con i tag. Il lettore resta aperto e non scrive il file. Ctrl+S nell'editor lo salva. Una pagina Internet, un EPUB, un messaggio o un feed non hanno questo pulsante: i loro link si aprono già nel lettore, e non sono un file tuo da riscrivere. Il pulsante non ha una lettera Alt. L'operatore non entra: resta monitorato. Si riprende solo se la scritta letta è il controllo premuto, un nome solo simile non si preme, e se la finestra non cambia ci si ferma. Standalone e Add-on. GitHub `v2.0.29` / `app-v2.0.29`, commit `66c8958`. DataStore #13890 via #13891 accettato. Piano: `docs/PIANO_2.0.29.md`.~~
78. ~~**`2.0.30`, pubblicata il 17/12/2026:** nel lettore PDF, se il file ha una pagina sola, il campo Pagina mostra già 1. A schermo e a voce: «Questo PDF ha una pagina sola. Invio sul pulsante Figura di questa pagina, o un clic, apre il disegno. Il numero è già 1.» Se si scrive un altro numero, si sente che quella pagina non è nel file. Con più pagine si scrive il numero, oppure si sceglie una sezione che indica la pagina, come dalla 2.0.10. Se il sommario indica una pagina di un volume e questo file ne ha una sola, si apre la 1. L'elenco Figure del PDF resta quello della 2.0.21. L'operatore non entra: resta monitorato. Si riprende solo se la scritta letta è il controllo premuto, un nome solo simile non si preme, e se la finestra non cambia ci si ferma. Standalone e Add-on. GitHub `v2.0.30` / `app-v2.0.30`, commit `5002749`, DataStore #13938 via #13939 accettato. Piano: `docs/PIANO_2.0.30.md`.~~
79. ~~**`2.0.31`, pubblicata il 18/12/2026:** se la pagina di un post consegna un testo corto, come «#RomaJuve 🔜», il nome del file è quel testo. Un nome di sito o un invito ad accedere non diventa il nome. Nell'editor, la prima volta che riapri un testo già salvato e, con Ctrl+Fine, sei già in fondo, Invio va a capo. Nel lettore PDF, se la pagina non ha un testo suo, Invio sul pulsante Leggi le parole, o un clic, mette nel lettore le parole del disegno. Se accanto al file c'è già nome-pagina-N.rtad.txt, si usano quelle. In Scrivi nel PDF, la casella a metà pagina accanto ai 30 euro si accende con Spazio sulla riga, o un clic: la 2.0.13 la lasciava spenta. Se la pagina è una tabella, Invio sul pulsante Leggi le righe, o un clic, legge le righe: la prima è l'intestazione. Nel lettore, Invio su Salva testo, o un clic, scrive «Testo salvato in …» a schermo subito, con tutto il percorso, e la voce parte dopo quattro decimi di secondo. Se il nome c'è già, la finestra propone nome (1).rtad.txt. I due pulsanti non hanno una lettera Alt. L'elenco Figure del PDF resta quello della 2.0.21. L'operatore non entra: resta monitorato. Si riprende solo se la scritta letta è il controllo premuto, un nome solo simile non si preme, e se la finestra non cambia ci si ferma. Standalone e Add-on. GitHub `v2.0.31` / `app-v2.0.31`, commit `c2ea11a`, DataStore #13983 via #13984 accettato. Piano: `docs/PIANO_2.0.31.md`.~~
80. ~~**`2.0.32`, pubblicata il 19/12/2026:** le foto di un post di X tornano, con il nome del commento. Un post con solo il video consegna anche la copertina, e l'indirizzo resta in elenco per il video. Se il post non ha una foto sua, si prende l'immagine del collegamento. Se il nome del file c'è già, la finestra propone nome (1). L'operatore non entra: resta monitorato. Si riprende solo se la scritta letta è il controllo premuto, un nome solo simile non si preme, e se la finestra non cambia ci si ferma. Standalone e Add-on. GitHub `v2.0.32` / `app-v2.0.32`, commit `bb2e983`, DataStore #14000 via #14001 accettato. Piano: `docs/PIANO_2.0.32.md`.~~
81. ~~**`2.0.33`, pubblicata il 20/12/2026:** se il commento di un post è una sola emoji, come 🫂 o 🎯, il nome del file è quell'emoji. In Strumenti c'è il Registratore audio: microfono o Ciò che senti, pausa, riprendi, ferma, e il file si salva in MP3 o in un altro formato, poi chiede se ascoltare subito. In pausa si può cambiare Da dove e Dispositivo. L'operatore resta monitorato e non è una versione. Si riprende solo se la scritta letta è il controllo premuto, un nome solo simile non si preme, e se la finestra non cambia ci si ferma. GitHub `v2.0.33` / `app-v2.0.33`, commit `8591630`, DataStore #14027 via #14028 accettato. Piano: `docs/PIANO_2.0.33.md`.~~
82. ~~**`2.0.34`, pubblicata il 22/12/2026:** nel registratore audio si può programmare una registrazione: data, ora di inizio e ora di fine. All'ora detta parte, alla fine salva, e il file si chiama Prima Programmazione, Seconda Programmazione, e così via. Le programmazioni in attesa restano se chiudi RTAD o riavvii Windows. Ogni giorno, dopo il salvataggio, la stessa programmazione torna per il giorno dopo. Il salvataggio lungo ha più tempo.~~ **pubblicata** il 22/12/2026. GitHub `v2.0.34` / `app-v2.0.34`, commit `69eb47e`, DataStore #14118 via #14119 accettato. Piano: `docs/PIANO_2.0.34.md`.
83. ~~**`2.0.35`, pubblicata il 23/12/2026:** Registratore video: fotocamera o schermo, con l'audio insieme. RTAD legge fotocamera, schermo e scheda video del PC. Nel registratore la guida inquadratura si accende e si spegne. La fotocamera della 2.0.11 resta quella che dice l'inquadratura. Il registratore audio resta. Si può modificare una programmazione: il pulsante diventa Aggiorna programmazione. Se chiudi solo il registratore e lasci l'attesa, circa 30 secondi prima dell'ora si riapre da solo.~~ **pubblicata** il 23/12/2026. GitHub `v2.0.35` / `app-v2.0.35`, commit `5e8a2a7`, DataStore #14153 via #14154 accettato. Piano: `docs/PIANO_2.0.35.md`.
84. ~~**`2.0.36`, pubblicata il 24/12/2026:** Un solo RTAD tra i programmi predefiniti di Windows. Nell'Installer il Registratore video sta dove c'è già quello audio. All'apertura, se l'altro RTAD era già aperto, l'annuncio dice che le programmazioni le segue quello. Nelle guide: se YouTube dice Download non riuscito, si accende il login del browser; con due scarichi insieme, Alt+Tab o un clic riporta ciascuna finestra.~~ **pubblicata** il 24/12/2026. GitHub `v2.0.36` / `app-v2.0.36`, commit `da688cb`, DataStore #14177 via #14178 accettato. Piano: `docs/PIANO_2.0.36.md`.
85. ~~**`2.0.37`, pubblicata il 24/12/2026:** Dopo un riavvio, o se la schermata di accesso è ancora davanti, il registratore audio e il registratore video aspettano il PIN. Prima si entra in Windows, poi il registratore si apre come oggi. Nell'editor, dopo Esc e Salva e chiudi, a schermo e a voce: «Testo salvato in …», con tutto il percorso.~~ **pubblicata** il 24/12/2026. GitHub `v2.0.37` / `app-v2.0.37`, commit `920d36c`, DataStore #14187 via #14188 accettato. Piano: `docs/PIANO_2.0.37.md`.
86. ~~**`2.0.38`, pubblicata il 25/12/2026:** Nella Standalone installata, su un `.bat`, `.cmd`, `.ps1` o `.py`, Apri con RTAD apre l'editor. Poi Esegui dopo la conferma. Il doppio clic resta l'esecuzione.~~ **pubblicata** il 25/12/2026. GitHub `v2.0.38` / `app-v2.0.38`, commit `0660813`. Piano: `docs/PIANO_2.0.38.md`.
87. **`2.0.39`:** non iniziata. Controllo remoto, se nel frattempo non arriva altro.




### Fase K — `1.6.4` (immagini: completezza) — PUBBLICATA

1. ~~Descrivi da web / URL / Appunti / cattura~~ (+ Shift+G, CLI).  
2. ~~Alt-text breve + descrizione lunga~~.  
3. Dialogo unico «Tutto sull’immagine» → **rimandato a 1.6.6**.  
4. ~~Descrivi da PDF~~.  
5. Batch cartella → **rimandato a 1.6.6**.  
6. ~~Elenco per tipo `[ELENCO]`~~.

### Fase L — `1.6.5` (polish web + PDF Explorer) — PUBBLICATA

1. ~~Fix 3BMeteo / icone web (SVG/WebP, LogNull, fallback cattura)~~.
2. ~~Sottomenù Explorer PDF/documenti (Apri/Leggi/Copia/Descrivi)~~ — SA `setup.iss`.

### Fase M — `1.6.6` (chiusura immagini + PDF testo + Gemini) — PUBBLICATA

1. ~~Dialogo unico «Tutto sull’immagine»~~.
2. ~~Batch cartella~~ (`.rtad.txt` + Explorer «Analizza immagini…»).
3. ~~**PDF testo multi-font / ToUnicode per font**~~.
4. ~~**Gemini API**~~: tolto `generationConfig.temperature`.
5. ~~GitHub `v1.6.6` + `app-v1.6.6` + DataStore #12055 → #12056~~.

### Fase N — `1.6.7` (audio/video MVP) — PUBBLICATA

1. ~~Modulo gemello `rtad_media.py`~~ + hub URL/yt-dlp + File API (~2 GB / ~3 h).  
2. ~~Scheda tecnica~~ (ffprobe, Short, Titolo/ID/URL sorgente).  
3. ~~«Tutto sull’audio/video»~~ + ripresa trascrizione + avanzamento + Salva testo.  
4. ~~GitHub + DataStore~~ (#12099 → #12100).

### Fase O — `1.6.8` (documenti strutturati + UX salvataggi) — PUBBLICATA

Dettaglio: **`docs/PIANO_1.6.8.md`** + **`docs/NOTE_RILASCIO_1.6.8.txt`**.

1. ~~**Formattazione documenti**~~ DOCX/EPUB strutturati; PDF testo piano + messaggio onesto (TOC PDF → 1.6.9).  
2. ~~**UX feedback**~~ report media (cartella/nome) + auto-salvataggio risultati + Sfoglia file/cartella.  
3. ~~Guida + novità IT/EN + gemelli + `rtad_docstruct.py`~~.  

### Fase P — `1.6.9` (PDF TOC + polish media) — PUBBLICATA ✅

Dettaglio: **`docs/PIANO_1.6.9.md`** + **`docs/NOTE_RILASCIO_1.6.9.txt`**.  
GitHub `v1.6.9` / `app-v1.6.9`; DataStore #12149 → #12150 (accepted).

1. ~~**PDF TOC/link**~~ + Invio con app predefinita (salto Acrobat/Sumatra).  
2. ~~**Titoli lunghi**~~ stem `.rtad.txt` ~220.  
3. ~~**Guida**~~ parole nei video via `.rtad.txt` + escamotage Acrobat/NVDA.  
4. ~~Marcatori `[Hn]` / titoli senza spazi in estratto~~.  
5. Batch media / B0 → **1.7.1+** (rimandati; 1.7.0 = lettore + spazi + toast).

### Fase Q — `1.7.0` (nuovo pacchetto post-documenti) — PUBBLICATA

Dettaglio: **`docs/PIANO_1.7.0.md`**, note **`docs/NOTE_RILASCIO_1.7.0.txt`**.

1. ~~**P0** toast + spazi PDF~~  
2. ~~**P3 MVP** lettore documento (cerca / titoli / esterno)~~  
3. **Poi 1.7.1+:** batch media + B0; focus freccia; (opz.) ri-salto Acrobat.

---

## Idee in lista d’attesa

- ~~Descrivi grafica web / URL / appunti / Shift+G / alt-text / PDF / elenco~~ → `1.6.4`  
- ~~Polish web meteo + sottomenù PDF/documenti (Apri/Leggi/Copia)~~ → `1.6.5`  
- ~~Dialogo unico / batch / PDF ToUnicode / Gemini temperature~~ → `1.6.6` pubblicata  
- ~~Descrizione audio/video MVP~~ → `1.6.7` pubblicata  
- ~~Lettore documenti strutturato + UX salvataggi~~ → **`1.6.8`**  
- ~~TOC/link PDF + titoli report + guida `.rtad.txt`~~ → **`1.6.9`** pubblicata  
- ~~Lettore documenti interno MVP + toast + spazi PDF~~ → **`1.7.0`** pubblicata  
- ~~PDF-scansione: copia/salva testo da «Descrivi immagine da PDF»~~ → **`1.7.1`**  
- ~~Focus freccia lettore~~ → **`1.7.1`**  
- Batch media / B0 → **`1.7.2`** (`PIANO_1.7.2.md`)  
- Glossario post-trascrizione (nomi propri) → **`1.7.2` P2**  
- ~~«Trascrivi e cerca»~~ → **1.7.3**  
- Incolla Appunti / drag&drop → **1.7.5** (`PIANO_1.7.5.md`)  
- Whisper locale opt-in; OneCore native → dopo 1.7.7  
- **Chat Gemini sul file** (domande, cronologia, salva/stampa, web) → **`1.8.0`** (`docs/PIANO_1.8.0.md`)  
- Canale YouTube Accesso Digitale (banner, SEO, contenuti) — chat dedicata  
- Feedback esterni → aggiornano priorità qui  

---

## Igiene chat Cursor (accordo 05/10/2026)

- Una **nuova chat per ogni versione** (es. 1.6.5), stesso progetto RTAD.  
- **YouTube / brand Accesso Digitale:** chat separata; workspace RTAD va bene se i file (logo, ecc.) restano qui.  
- Richieste urgenti dal feedback store possono anticipare un pezzo della roadmap.  
- **Versione già pubblicata:** non hotfix; fix nella successiva.

---

*Documento di piano: si aggiorna quando una fase è chiusa o cambia priorità.*
