# Piano RTAD 2.0.21

Pubblicata il 07/12/2026. GitHub `v2.0.21` / `app-v2.0.21`. Vale per Standalone e Add-on. Non si tocca la `2.0.20` pubblicata il 06/12/2026 (GitHub `v2.0.20` / `app-v2.0.20`, commit `3582d83`, DataStore #13545 via #13546 accettato). Il commit corto e il numero DataStore della 2.0.21, quando esistono.

Nel lettore PDF, sotto Figura di questa pagina, l'elenco **Figure del PDF** elenca le figure incastonate nel file, nell'ordine delle pagine. Dopo l'inventario, a schermo e a voce: per esempio «Figure: 98». Invio o doppio clic sulla riga apre **Tutto sull'immagine**. Un clic solo seleziona. **Salva immagine** è il primo pulsante utile dopo il report quando si arriva dall'elenco; **Salva testo** propone lo stesso nome con `.rtad.txt`. I file stanno accanto al PDF, con nome `PDF-pagina-N-figura-M`. La riga **Esito salvataggio** e la frase detta coincidono; nella Standalone l'annuncio parte dopo **400 ms** (`_say_keep`), nell'Add-on subito. **Alt+Tab** dal lettore torna sull'elenco figure, sul campo Pagina o su **Figura di questa pagina**, non sul riquadro del testo principale.

**Figura di questa pagina** resta com'era dalla 2.0.10: render della pagina intera, OCR nel riquadro, **Salva testo** prima di **Salva immagine** in quella finestra. Le immagini con profilo ICC e la copertina a tavolozza entrano nell'inventario (manuale Acer: 98 figure invece di 89). I segni più piccoli di 48 pixel restano fuori.

Nella finestra **Salva** della Standalone (lavoro entrato dalla 2.0.20): l'etichetta **Tipo di file** nasce prima della casella; **Maiusc+Tab** dal tipo di file torna sul nome.

**Strumenti → Imposta RTAD predefinito per i PDF…** apre le app predefinite di Windows. Con l'**Installer** (registro in `setup.iss`, `RTAD.Pdf`) RTAD compare tra le app PDF; **Sempre** lo scegli tu. **Portable** e **Add-on** aprono solo le impostazioni e non registrano associazioni.

Prova Standalone del 06/12/2026 su manuale Acer: Salva immagine/testo, focus, finestra principale utilizzabile con il lettore aperto. La copertina a tavolozza, pagina 1, entra dopo: sul manuale Acer l'elenco arriva a 98. **Add-on:** da riprovare con pacchetto `ricerca_testuale_accesso_digitale-2.0.21.nvda-addon` fresco.

Poi, **non iniziata:** `2.0.22` — operatore integrato e scrivere o modificare un testo qui, come in Blocco note.