# Piano RTAD 2.0.31

Pubblicata il 18/12/2026. GitHub `v2.0.31` / `app-v2.0.31`. Il commit corto entra prima del push. Sulla 2.0.30, pubblicata il 17/12/2026: GitHub `v2.0.30` / `app-v2.0.30`, commit `5002749`, DataStore #13938 via #13939 accettato. Piano `docs/PIANO_2.0.30.md`.

Cinque cose, Standalone e Add-on. La stessa frase a voce e a schermo. Invio e un clic stanno nella stessa frase. Il numero è `2.0.31`.

Oltre alle tre sotto, il nome del file è il testo corto del post, come «#RomaJuve 🔜», e nell'editor il primo Invio in fondo a un testo riaperto va a capo. Un nome di sito o un invito ad accedere non diventa il nome. Nel lettore, Invio su Salva testo, o un clic, scrive a schermo subito «Testo salvato in …», con tutto il percorso. La voce parte dopo quattro decimi di secondo, nella Standalone e nell'Add-on. Se il nome c'è già, la finestra propone nome (1).rtad.txt.

## 1. Le parole del disegno entrano nel lettore

Nel lettore PDF, se la pagina non ha un testo suo, a schermo e a voce: «Questa pagina non ha un testo suo. Invio sul pulsante Leggi le parole, o un clic, mette nel lettore le parole del disegno.»

Le parole stanno nel riquadro del testo. Cerca nel testo le trova. Copia testo le copia. Il punto di lettura ci si può posare. Il PDF sul disco resta com'è. Salva testo è quello già nel lettore.

Se accanto al PDF c'è già il file salvato dalla figura, si usano quelle parole, senza rileggere il disegno. Il nome è quello di `page_figure_stem` in `Standalone/rtad_docstruct.py`: `nome-pagina-N.rtad.txt`, per esempio `16122026_001-pagina-1.rtad.txt`. A schermo e a voce, prima di metterle nel lettore: «Le parole di questa pagina sono già salvate accanto al file. Invio sul pulsante Leggi le parole, o un clic, le mette nel lettore.»

Se la pagina ha già un testo suo, Invio sul pulsante, o un clic, non lo sostituisce. A schermo e a voce: «Questa pagina ha già un testo suo.»

La pagina è quella del campo Pagina. Su un file di una pagina sola il campo mostra già 1, dalla 2.0.30. Con più pagine si scrive il numero, oppure si sceglie una sezione che indica la pagina, come dalla 2.0.10.

L'elenco Figure del PDF resta quello della 2.0.21. Un fax in bianco e nero può dire «Nessuna figura in questo PDF.» Le parole di quella pagina arrivano da questo pulsante.

Il pulsante sta nel lettore, sulla riga di Figura di questa pagina. Non ha una lettera Alt. Nel lettore sono già prese F (Figura di questa pagina), Y (Stampa il PDF), J (Stampa una scelta), O (Sommario), K (Link), T (Testo), L (Apri link), R (Cerca), C (Copia), S (Salva), D (Salva la selezione), U (Traduci), G (Gemini), E (Apri file esterno). Sulla finestra principale non si riusano con Alt da solo: P, S, T, K, N, I, L, H, B, Q, A, F, G, C, R, V, M. Alt+F resta Figura di questa pagina.

La lettura del disegno è quella già usata per la figura della pagina: Windows OCR. Nell'Add-on non entra EasyOCR.

Codice: `DocumentStructureFrame` in `Standalone/app_gui.py` e il gemello in `addon/globalPlugins/ricerca_testuale/__init__.py`. Il nome del file accanto al PDF sta in `rtad_docstruct.py`, gemello nell'Add-on.

Prova: `D:\ScanSnap Home\16122026_001.pdf`, una pagina, fax. L'elenco può dire «Nessuna figura». Le parole entrano nel lettore, e la ricerca le trova. Se il file `16122026_001-pagina-1.rtad.txt` è già accanto al PDF, si usa quello. Su un PDF che ha già il testo, si sente che la pagina ha già un testo suo.

## 2. La casella accanto ai 30 euro

In Scrivi nel PDF, dalla 2.0.13, Spazio sulla riga della frase accende la casella vera, se il quadrato sta accanto a quella frase. Un clic sulla casella fa la stessa cosa. Lo Stato dice «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».» Poi: «Scritto in nome, nella stessa cartella. Il file di partenza resta com'è.» Il filtro è `_phrase_beside` in `Standalone/rtad_pdfedit.py`: il nome del campo deve stare nella riga, o la riga nel nome. Il gemello è `addon/globalPlugins/ricerca_testuale/lib/rtad_pdfedit.py`.

Su `new new ASSISTENZA-RESO.pdf` la casella è un pulsante, spento `/Off`, acceso `/Yes`, largo 9 punti. Sta a metà pagina, accanto alla riga dei 30 euro, non accanto a «Ho preso visione e acconsento». Per questo la 2.0.13 la lascia spenta. La frase del consenso resta il consenso scritto.

In questa versione la casella compare sulla riga dov'è il quadrato, la riga dei 30 euro, anche se il nome del campo non è quella frase. La distanza è quella già usata in `_checks_beside`: il centro del quadrato rispetto alla riga più vicina, entro il massimo tra l'altezza del quadrato, la misura della riga e 12 punti, per 1,1. Spazio su quella riga, nella pagina in sola lettura e in quella in modifica, la accende o la spegne e non scrive uno spazio. Un clic sulla casella fa la stessa cosa. A schermo e a voce la frase è la stessa della 2.0.13, con le parole di quella riga: «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».»

Una casella che la 2.0.13 accende già, perché sta accanto alla sua frase, resta così. Un quadrato lontano da ogni riga non compare e resta spento. Alt+E, Riscrivi, non accende le caselle da solo. Il file di partenza resta com'è.

Prova: lo stesso `new new ASSISTENZA-RESO.pdf` del 28/11/2026. La casella accanto ai 30 euro si accende e si spegne, e il file nuovo la tiene. Una casella già accesa dalla 2.0.13, su un altro modulo, si accende ancora.

## 3. Una pagina che è una tabella

Nel lettore PDF, Invio sul pulsante Leggi le righe, o un clic. Se le parole della pagina stanno in colonne, a schermo e a voce: «Questa pagina è una tabella. Invio sul pulsante Leggi le righe, o un clic, legge le righe.»

La prima riga è l'intestazione. Poi ogni riga con le sue colonne. Nel riquadro del testo, una riga del file per ogni riga della tabella, le colonne separate da « | ». La stessa frase a voce. Cerca nel testo trova una cella. Salva testo scrive quelle righe. Il PDF sul disco resta com'è.

Se la pagina ha già le parole con una posizione, si usano quelle posizioni. Se non ha un testo suo, si usano le parole del punto 1, con le loro posizioni: il file già salvato accanto al PDF, oppure la lettura del disegno. L'ordine di lettura è quello della 1.7.7, `rebuild_ocr_reading_order` in `Standalone/rtad_ocr.py`: prima la riga (Y), poi la colonna (X). Windows OCR, da solo, legge spesso una colonna per volta. Il gemello è nell'Add-on.

Se le parole non stanno in colonne, Invio sul pulsante, o un clic, non sostituisce il testo. A schermo e a voce: «Questa pagina non è una tabella.»

Il pulsante sta nel lettore, accanto a Leggi le parole. Non ha una lettera Alt. Le lettere già prese sono quelle del punto 1.

Prova: la ricevuta Amazon `C:\Users\barra\Downloads\invoice.pdf` e la ricevuta Yoast `invoice-Y20262425510.pdf`, già lette nella 2.0.13 e nella 2.0.15. L'intestazione si sente una volta, poi le righe. Una pagina di solo testo, senza colonne, dice che non è una tabella.

## Non entra

- L'operatore. Resta nel codice, fuori da questa versione. Si riprende solo se succedono insieme tre cose: la scritta letta è il controllo premuto, un nome solo simile non si preme, e se la finestra non cambia ci si ferma.
- Contare il fax tra le figure dell'elenco. Resta fuori, come dalla 2.0.21.
- EasyOCR nell'Add-on.
- Spostare un tasto già pubblicato. Alt+F resta Figura di questa pagina.
- Riscrivere il PDF quando le parole entrano nel lettore. Il file di partenza resta com'è.
- Un abbonamento.

## Prompt per la chat nuova

RTAD. Ultima pubblicata 2.0.31 il 18/12/2026: GitHub v2.0.31 / app-v2.0.31. Il commit corto entra prima del push. Sulla 2.0.30: GitHub v2.0.30 / app-v2.0.30, commit 5002749, DataStore #13938 via #13939 accettato. Non hotfixarla. Prossima 2.0.32, non è iniziata. Il piano è docs/PIANO_2.0.31.md. Cinque cose, Standalone e Add-on. 1. Il nome del file è il testo corto del post, come «#RomaJuve 🔜». Un nome di sito o un invito ad accedere non diventa il nome. 2. Nell'editor, il primo Invio in fondo a un testo riaperto va a capo. 3. Nel lettore PDF, se la pagina non ha un testo suo, Invio su Leggi le parole, o un clic, mette nel lettore le parole del disegno. Se accanto al file c'è già nome-pagina-N.rtad.txt, si usano quelle. Il pulsante non ha una lettera Alt. L'elenco Figure del PDF resta quello della 2.0.21. 4. In Scrivi nel PDF, la casella a metà pagina accanto ai 30 euro si accende con Spazio sulla riga, o un clic. La 2.0.13 la lasciava spenta. 5. Se la pagina è una tabella, Invio su Leggi le righe, o un clic, legge le righe: la prima è l'intestazione. Il pulsante non ha una lettera Alt. L'operatore resta monitorato e non è una versione.
