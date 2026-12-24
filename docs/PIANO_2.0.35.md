# Piano RTAD 2.0.35

Pubblicata il 23/12/2026. GitHub `v2.0.35` / `app-v2.0.35`, commit `5e8a2a7`, DataStore #14153 via #14154 accettato. Sulla 2.0.34, pubblicata il 22/12/2026: GitHub `v2.0.34` / `app-v2.0.34`, commit `69eb47e`, DataStore #14118 via #14119 accettato. Piano `docs/PIANO_2.0.34.md`. Non hotfixare la 2.0.34.

Una cosa, Standalone e Add-on. La stessa frase a voce e a schermo. Invio e un clic stanno nella stessa frase. Il numero è `2.0.35`.

## Registratore video

Il registratore audio della 2.0.33 e della 2.0.34 resta. La fotocamera della 2.0.11 resta quella che dice l'inquadratura. Nel Registratore video la stessa guida si accende e si spegne. Com'è ora dice l'inquadratura, a schermo e a voce. La voce non entra nel file. Alt+K resta la cattura di un'immagine dello schermo. La condivisione della finestra resta dopo, quando c'è il portatile.

In Strumenti c'è il Registratore video. Video e audio partono insieme.

- Video da: Fotocamera, oppure Schermo.
- Fotocamera: l'elenco delle webcam. RTAD prende la misura più alta che la fotocamera consegna, con i fotogrammi di quella misura.
- Schermo: Tutto lo schermo, alla misura nativa, con i fotogrammi dello schermo, fino a 60. Se lo schermo va più veloce, 60. Se ci sono più schermi, anche Schermo 1, Schermo 2, e così via. Il puntatore del mouse entra nel video.
- RTAD legge la fotocamera, lo schermo e la scheda video del PC dove è installato. Se c'è una scheda NVIDIA, Intel o AMD che ffmpeg sa usare, la usa. Altrimenti il processore.
- Guida inquadratura: casella, Spazio o un clic. Com'è ora: Invio o un clic. A schermo e a voce. La voce non entra nel file. In questa finestra Alt+O registra. Com'è ora non ha una lettera Alt. Nella Fotocamera Alt+O resta Com'è ora. Con Video da Schermo la guida dice che l'inquadratura è per la fotocamera.
- Da dove: Microfono, oppure Ciò che senti, stereo, come il registratore audio.
- Formato: MP4 è già scelto. Anche MKV. Serve ffmpeg.
- Qualità: H.264, misura nativa, audio AAC stereo a 48 kHz. Al salvataggio il livello dell'audio sale verso -1 dB.
- Pausa, riprendi, ferma, segnalibri, ultima cartella, nome entro 255 caratteri, nome (1) se c'è già.
- Dopo il salvataggio chiede se riprodurre subito.
- Registrazione programmata, come il registratore audio: data, ora di inizio e ora di fine. All'ora detta parte, alla fine salva. Prima Programmazione, Seconda Programmazione, e così via.
- In attesa, Alt+O registra lo stesso. Se all'ora detta c'è già una registrazione, la programmata non parte.
- Spazio o Invio sul pulsante Modifica programmazione, o un clic, porta nei campi quella scelta nell'elenco. Invio sulla riga, o un doppio clic, fa la stessa cosa. Il fuoco va su Data, giorno. Il pulsante è Aggiorna programmazione. Invio, o un clic, la riscrive al suo posto. Poi il pulsante torna Programma.
- Se chiudi solo il registratore e lasci l'attesa, circa 30 secondi prima dell'ora il registratore si riapre da solo. All'ora detta parte. Se parte in ritardo, registra per tutta la durata da adesso.
- Se la Standalone e l'Add-on sono aperti insieme, le programmazioni le segue uno solo. L'altro non apre un secondo registratore e non scrive lo stesso file.

Nel registratore audio valgono le stesse cose dell'attesa: Modifica programmazione, Aggiorna programmazione, e la riapertura circa 30 secondi prima.

L'operatore resta monitorato e non è una versione.

## Dopo

1. Unione dei due registratori, se Maurizio vorrà.
2. Condivisione della finestra, quando c'è il portatile.
