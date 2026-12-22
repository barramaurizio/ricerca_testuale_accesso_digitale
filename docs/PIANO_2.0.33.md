# Piano RTAD 2.0.33

Pubblicata il 20/12/2026. GitHub `v2.0.33` / `app-v2.0.33`, commit `8591630`, DataStore #14027 via #14028 accettato. Sulla 2.0.32, pubblicata il 19/12/2026: GitHub `v2.0.32` / `app-v2.0.32`, commit `bb2e983`, DataStore #14000 via #14001 accettato. Piano `docs/PIANO_2.0.32.md`. Non hotfixare la 2.0.32.

Una cosa, Standalone e Add-on. La stessa frase a voce e a schermo. Invio e un clic stanno nella stessa frase. Il numero è `2.0.33`.

## Il nome di una sola emoji

Se il commento di un post è una sola emoji, come 🫂 o 🎯, il nome del file è quell'emoji. Prima un testo di un carattere restava il nome dell'indirizzo, e a schermo e a voce: «La pagina non consegna il testo del post. Il nome resta quello dell'indirizzo.» Vale per Salva immagine e per il video. Un nome di sito o un invito ad accedere non diventa il nome.

I due post di prova:
- `https://x.com/ilbianconerocom/status/2134381744115872037`, commento 🫂
- `https://x.com/juventusfc/status/2134423545513951557`, commento 🎯

## Registratore audio

In Strumenti, Invio sulla voce Registratore audio, o un clic, apre la finestra. Da dove: Microfono, oppure Ciò che senti, come la dettatura. Ciò che senti usa il Missaggio stereo degli altoparlanti, non le cuffie. Il microfono, gli altoparlanti o le cuffie si scelgono nell'elenco Dispositivo.

Formato: MP3 è già scelto. Freccia su e freccia giù scelgono anche M4A, WAV, FLAC, OGG, Opus o WMA. Per un formato diverso da WAV serve ffmpeg. Se ffmpeg manca, il file resta in WAV. Il convertitore di RTAD resta quello di dopo.

Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. In registrazione il pulsante Pausa è già pronto, in cima. Spazio, oppure Invio su Pausa, o un clic, mette in pausa. Un Tab porta a Ferma. In pausa il pulsante è Riprendi: Spazio, Invio, o un clic, riparte. In pausa, Da dove e Dispositivo restano disponibili. Freccia su e freccia giù, oppure un clic, cambiano il microfono, Ciò che senti, o il dispositivo. Riprendi continua la stessa registrazione da lì. Mentre registri, senza pausa, Da dove e Dispositivo restano fermi. Pausa non apre il salvataggio. Invio su Ferma, un doppio clic, o un clic, ferma del tutto e apre la finestra per salvare. La lettera S, o un clic sullo Stato, dice il tempo. Alt+P legge lo Stato. Due volte di seguito lo copia. In questa finestra Alt+P non è Pausa. Mentre registri, le altre finestre di RTAD restano utilizzabili. Dopo il salvataggio il registratore resta aperto e i pulsanti restano. Il riproduttore può restare aperto. Se la finestra è ridotta a icona, Alt+Tab, oppure Invio sull'icona Registratore audio, o un clic, la riporta. Invio su Registra, o un clic, inizia un'altra registrazione.

Invio sul pulsante Metti segnalibro, o un clic, salva il punto. Pausa e Ferma non lo creano. Dopo il salvataggio i segnalibri restano nel riproduttore.

Alt+X, oppure Invio su Salva, o un clic, scrive il file. A schermo, subito: «Audio salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se quel nome c'è già, la finestra propone nome (1). Il nome resta entro 255 caratteri. La cartella è l'ultima usata dal registratore. Al salvataggio il livello sale verso -1 dB, dal microfono e da Ciò che senti, senza arrivare al taglio. Poi chiede se ascoltare subito. Invio su Ascolta subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude la domanda. Esc resta sul registratore. Il file resta salvato e in elenco: il tasto applicazioni o il tasto destro, il trascinamento e Control+Alt+V hanno le voci di un audio.

La dettatura resta quella che scrive il testo. Nella Standalone installata, in Esplora file, sul vuoto o su una cartella: Registra con RTAD. Invia a ha Registratore RTAD. Portable e Add-on: niente menu di Esplora file automatico.

L'operatore resta monitorato e non è questa versione. Si riprende solo se la scritta letta è il controllo premuto, un nome solo simile non si preme, e se la finestra non cambia ci si ferma.

## Dopo, in quest'ordine

La 2.0.33 è il nome di una sola emoji e il registratore audio. Il resto viene dopo, una versione alla volta.

1. Registrazioni audio programmate, `2.0.34`. Ora di inizio e durata, in ore, minuti e secondi. Da dove, formato e cartella, come il registratore. All'ora detta parte, alla fine ferma e salva. Nella stessa versione il salvataggio lungo ha più tempo dei 10 minuti di adesso. Piano `docs/PIANO_2.0.34.md`.
2. Registratore video, `2.0.35`. La fotocamera della 2.0.11 resta quella che dice l'inquadratura. Il registratore salva il video e lo apre nel riproduttore. Registrare lo schermo sta con la condivisione, non qui. Poi, appena possibile, audio e video insieme.
3. Condivisione della finestra, quando c'è il portatile. Codice, riga visibile, Esc ferma. La voce arriva sul PC di chi assiste. Sull'altro PC resta spenta, con la casella «Voce anche qui».
4. Assistenza: premere i pulsanti di quella finestra RTAD, inviare un file, autorizzazioni dell'account concesse da chi è lì.
5. Un tasto passa da un PC all'altro. Un altro inverte i ruoli. Poi, se serve, mouse e tastiera su tutto Windows, solo finché la sessione resta aperta.

La condivisione aspetta il portatile. Il registratore si prova su questo PC.
