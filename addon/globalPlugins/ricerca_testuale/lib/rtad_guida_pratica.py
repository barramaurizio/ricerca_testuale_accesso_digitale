# -*- coding: utf-8 -*-
"""Guida pratica RTAD — linguaggio semplice, gemello Standalone / Add-on.

Manutenzione (ogni rilascio):
  1) Aggiorna la sezione «Novità recenti (in parole semplici)» qui sotto.
  2) Lascia intatta la guida tecnica (F1 / README HTML / note di rilascio).
  3) Sincronizza questo file in Standalone/ e in addon/.../lib/.

La documentazione tecnica resta per chi vuole approfondire.
"""

GUIDE_TITLE = "Guida pratica — avvicinarsi al programma"

GUIDE_TEXT = """\
Benvenuto in Ricerca Testuale Accesso Digitale
================================================

Questa è una guida semplice. Ti spiega cosa fa il programma e come usarlo
senza termini difficili. Se poi vuoi i dettagli tecnici e l’elenco completo
dei comandi, restano disponibili la Guida ai Comandi (F1) e le altre voci
del menu Aiuto.

Il progetto esiste in due forme che lavorano allo stesso modo:
• Applicazione Standalone: un programma Windows a sé (file .exe).
• Add-on per NVDA: la stessa ricerca, dentro lo screen reader NVDA.

Le funzioni principali sono le stesse. Cambiano solo qualche scorciatoia
e il modo in cui si apre la finestra.

Dalla versione 2.0.8 la Standalone, Portable e Installer, è costruita con Python 3.13. Su Windows 7 non parte: manca il punto di ingresso PssQuerySnapshot in KERNEL32, e la finestra dice che python313.dll non si carica. Non è una funzione rotta. Chi resta su Windows 7 tiene la Portable 2.0.7. Dalla 2.0.8 in poi serve Windows 8.1 o successivo.



Riconoscere un brano — passi e domande
---------------------------------------
La scheda dice il nome del file, sempre. Se nel file ci sono titolo e autore, li dice anche. Non dice «Cerco il brano.» da sola. Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt.

1. Apri l'audio o il video nel riproduttore. La lettera B, fuori dai campi di testo, oppure un clic sulla riga della scheda, la dice. La lettera S, oppure un clic sullo stato, dice il punto in cui sei e il nome del file. Se nel file ci sono titolo e autore, li dice anche. La B due volte, o un secondo clic sulla scheda, copia la scheda. La S due volte, o un secondo clic sullo stato, copia lo Stato.
2. Se la scheda inizia con «Titolo:» o con «Adesso:», quelle parole sono già nel file, o nel pezzo dell'unione. Poi dice il nome del file.
3. Se titolo e autore non ci sono, la lettera B, o un clic sulla scheda, dice: «Questo file non ha titolo né autore. Nome del file: ….». Vale per un parlato e per un brano, anche rap o canto a cappella.
4. Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt. Se il servizio lo conosce, la scheda dice «Il servizio dice», poi titolo e autore, e il nome del file. Se non lo conosce: «Questo brano non è nel servizio», e il nome del file. Senza chiave, o senza fpcalc, lo dice e non parte.

Domande
• Se la scheda inizia con «Titolo:», il servizio ha riconosciuto il brano? No. Il titolo è già scritto nel file. Il servizio non parte. Succede con un disco, con un MP3 che ha i tag, e con un video scaricato quando il titolo del video è stato scritto nel file. La parola «Autore» dentro il titolo, per esempio in un nome di YouTube, non è la riga «Autore:».
• Se non dice «Questo brano non è nel servizio», allora l'ha riconosciuto? No. Quella frase esce solo quando il servizio è stato chiamato e il brano non c'è nel catalogo. Se c'è già un titolo, il servizio non è chiamato, e quella frase non c'è.
• La scheda cerca il brano da sola? No. Non dice «Cerco il brano.» all'apertura. Invio sul pulsante Riconosci il brano, o un clic, prova solo quando lo chiedi. Di solito resta spento.
• «Nel file non è scritto un titolo né un autore» vuol dire che il brano non ha un nome? No. Vuol dire che dentro il file quei tag non ci sono. Il nome del file si dice dopo.
• Il nome del file si dice sempre? Sì. La lettera B, o un clic sulla scheda, lo dice. La lettera S, o un clic sullo stato, lo dice insieme al punto in cui sei. Se nel file ci sono titolo e autore, li dice anche. Non dipende dal resoconto salvato.
• Il genere folk o country? Il genere della scheda è la parola scritta nel file. Se nel file c'è «Sconosciuto», la scheda dice Sconosciuto. Il servizio non classifica il genere.
• Il servizio può dire un autore diverso dal nome del file? Sì. Riconosce l'incisione che sta suonando, se quella registrazione è nel catalogo. Il nome del file è quello che ha scritto chi ha salvato il file.
• Un brano di nicchia, un live, un inedito? Se nessuno ha inviato quella incisione, la scheda dice «Questo brano non è nel servizio», e poi il nome del file. Un brano conosciuto c'è se quella incisione è stata inviata e la durata è vicina. Una classifica, da sola, non mette il brano nel catalogo.
• Un file lungo, messo insieme fuori da qui? Si ascolta il tratto in cui sei, non tutto il file come un brano solo. Se non ci sono pause, il tratto non si divide, e spesso il servizio non lo conosce. Per sentire «Adesso» su ogni pezzo, si riunisce in Taglia e unisci, dagli originali. Gli originali restano com'erano. Il file unito prima di questa versione ha una scheda sola, finché non lo riunisci qui.
• Senza la chiave, o senza fpcalc? Resta la scheda del file. Se non ha titolo né autore: «Questo file non ha titolo né autore. Nome del file: ….».
• Dal 1° gennaio 2027 la chiave dell'utente è obbligatoria. Il servizio gratuito è per un uso non commerciale. RTAD è libero.

Novità recenti (in parole semplici) — versione 2.0.38
-----------------------------------------------------
• Nella Standalone installata, in Esplora file, su un file .bat, .cmd, .ps1 o .py, tasto destro o tasto Applicazioni: Apri con RTAD. Invio sulla voce, o un clic, apre il file nell'editor. Si legge e si può modificare. Il doppio clic su un .bat o un .cmd resta l'esecuzione. Nell'editor, Invio su Esegui, o un clic, lo lancia dopo la conferma. Annulla non lo esegue. L'Installer non mette RTAD in Apri con per i .bat e i .cmd, così il doppio clic continua a partire. Con Ctrl+Alt+V, trascinando il file sulla finestra, o con Sfoglia, il file va in elenco: Invio sul file lo apre nell'editor e non lo lancia. Poi Esegui, dopo la conferma. Portable e Add-on non hanno il menu di Esplora file: da lì si apre da Sfoglia, da Ctrl+Alt+V, o dall'elenco, poi Esegui. Un file .exe non si apre nell'editor. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.37: Dopo un riavvio di Windows, o se la schermata di accesso è ancora davanti, il registratore audio e il registratore video aspettano il PIN. Prima si inserisce il PIN, con la tastiera. Chi vede: il PIN si può inserire anche con il mouse, sulla schermata di Windows. Poi, se ci sono programmazioni in attesa, il registratore si apre come oggi. Se l'ora arriva mentre il PC è bloccato, il registratore aspetta lo sblocco. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.37: Nell'editor, se il testo è cambiato e premi Esc, Invio su Salva e chiudi, o un clic, scrive il file. A schermo, subito: «Testo salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se l'editor si chiude, la stessa frase resta sulla finestra principale. Vale anche per Ctrl+S e per Invio su Salva, o un clic. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.36: Dopo l'installazione del Setup, in Windows, tra i programmi predefiniti, compare un solo RTAD: Ricerca Testuale Accesso Digitale. Prima c'erano quattro voci: RTAD Riproduttore, RTAD PDF, RTAD Testo e RTAD Documenti. Il solo RTAD tiene audio, video, PDF, testi, documenti Word, RTF, ODT e .xlsx, e anche EPUB, pagine HTML e immagini. Ogni tipo continua ad aprirsi come oggi: un audio o un video nel riproduttore, un PDF o un documento nel lettore, un testo semplice nell'editor, un'immagine in Tutto sull'immagine. Apri con e la finestra «Come vuoi aprire questo file?» mostrano Ricerca Testuale Accesso Digitale: puoi scegliere Sempre o Solo una volta. Da Strumenti, Imposta riproduttore predefinito in Windows, oppure Imposta RTAD predefinito per i PDF, oppure Imposta RTAD predefinito per i testi e i documenti: Invio sulla voce, o un clic, apre le impostazioni di Windows sulle app predefinite. Portable e Add-on non registrano le associazioni di Windows.
• Resta dalla 2.0.36: Nella Standalone installata, il Registratore video sta negli stessi posti dove c'è già quello audio. Invia a ha Registratore video RTAD: Invio sulla voce, o un clic, apre il Registratore video. In Esplora file, sul vuoto del desktop o di una cartella, e sul tasto destro di una cartella: Registra video con RTAD. Invio sulla voce, o un clic, apre il Registratore video. Il registratore audio resta: Invia a Registratore RTAD, e Registra con RTAD. Il disco non ha queste voci. Portable e Add-on: niente menu di Esplora file automatico.
• Resta dalla 2.0.36: All'apertura, se ci sono programmazioni in attesa e l'altro RTAD era già aperto, a schermo e a voce: «All'apertura, le programmazioni le segue l'altro RTAD, che era già aperto.» Se all'ora detta questo RTAD non le segue perché l'altro le ha già prese, resta la stessa frase. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.36: Se lo scarico di un video da YouTube, o da un altro sito, dice «Download non riuscito», Spazio sulla casella «Usa il login del browser», o un clic, la accende, poi si riprova. All'avvio, Invio o un clic su «Autorizza». Succede più spesso su YouTube, meno sugli altri siti. I cookie restano sul tuo PC. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.36: Se mentre scarichi un video scarichi anche un'immagine, o fai due lavori insieme, e una delle due finestre sembra non disponibile, Alt+Tab passa da una all'altra e ciascuna torna fruibile. Chi vede: un clic su ciascuna delle due finestre, o sulla sua icona nella barra di Windows. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.35: In Strumenti, Invio sulla voce Registratore video, o un clic, apre la finestra. Il registratore audio resta. La fotocamera della 2.0.11 resta quella che dice l'inquadratura. Nel Registratore video, Spazio sulla casella Guida inquadratura, o un clic, la accende o la spegne. Invio sul pulsante Com'è ora, o un clic, dice l'inquadratura. A schermo e a voce. La voce non entra nel file. In questa finestra Alt+O registra. Com'è ora non ha una lettera Alt. Nella Fotocamera Alt+O resta Com'è ora. Con Video da Schermo la guida dice che l'inquadratura è per la fotocamera. Video da: Fotocamera, oppure Schermo. Fotocamera: l'elenco delle webcam. RTAD prende la misura più alta che quella fotocamera consegna, con i fotogrammi di quella misura. Schermo: Tutto lo schermo, alla misura nativa, con i fotogrammi dello schermo, fino a 60. Se lo schermo va più veloce, 60. Se ci sono più schermi, l'elenco ha anche Schermo 1, Schermo 2, e così via. Il puntatore del mouse entra nel video. RTAD legge la fotocamera, lo schermo e la scheda video di questo PC. Se c'è una scheda NVIDIA, Intel o AMD che ffmpeg sa usare, la usa. Altrimenti il processore. Alt+K resta la cattura di un'immagine dello schermo. Da dove: Microfono, oppure Ciò che senti, stereo, come il registratore audio. Il microfono, gli altoparlanti o le cuffie si scelgono nell'elenco Dispositivo. Formato: MP4 è già scelto. Freccia su e freccia giù scelgono anche MKV. Serve ffmpeg. Il video è H.264, qualità alta. L'audio è AAC stereo a 48 kHz. Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. Video e audio partono insieme. In registrazione il pulsante Pausa è già pronto, in cima. Spazio, Alt+U, oppure Invio su Pausa, o un clic, mette in pausa. Un Tab porta a Ferma. In pausa il pulsante è Riprendi: Spazio, Alt+D, Invio, o un clic, riparte. In pausa, Video da, Fotocamera o Schermo, Da dove e Dispositivo restano disponibili. Mentre registri, senza pausa, restano fermi. Pausa non apre il salvataggio. Invio su Ferma, un doppio clic, Alt+E, o un clic, ferma del tutto e apre la finestra per salvare. Si apre la finestra Salva di RTAD. Il fuoco è già su Nome file, e il nome proposto è selezionato. Si scrive il nome. Tab e Maiusc+Tab passano da un campo all'altro. Invio sul pulsante Salva, o un clic, scrive il file. Esc, oppure Invio sul pulsante Annulla, o un clic, lascia la registrazione da salvare. Alt+Tab non serve. Chi vede: un clic su Nome file, si scrive il nome, un clic su Salva. La lettera S, o un clic sullo Stato, dice il tempo. Alt+P legge lo Stato. Due volte di seguito lo copia. Invio sul pulsante Metti segnalibro, o un clic, salva il punto. Pausa e Ferma non lo creano. Dopo il salvataggio i segnalibri restano nel riproduttore. Alt+X, oppure Invio su Salva, o un clic, scrive il file. A schermo, subito: «Video salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se quel nome c'è già, la finestra propone nome (1). Il nome resta entro 255 caratteri. La cartella è l'ultima usata dal registratore video. Al salvataggio il livello dell'audio sale verso -1 dB, senza arrivare al taglio. Poi chiede se riprodurre subito. Invio su Riproduci subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude la domanda. Esc resta sul registratore. Registrazione programmata: data, ora di inizio e ora di fine, come il registratore audio. In attesa, Alt+O, oppure Invio sul pulsante Registra, o un clic, registra lo stesso. Se all'ora detta c'è già una registrazione, o una registrazione ferma e non ancora salvata, la programmata non parte. A schermo e a voce: «C'è già una registrazione. La registrazione programmata non parte.» All'ora detta parte da sola. All'ora di fine ferma e salva. Le registrazioni programmate si chiamano Prima Programmazione, Seconda Programmazione, e così via. Le programmazioni in attesa restano se chiudi RTAD o riavvii Windows. Spazio o Invio sul pulsante Modifica programmazione, o un clic, porta nei campi quella scelta nell'elenco. Invio sulla riga dell'elenco, o un doppio clic, fa la stessa cosa. Il fuoco va su Data, giorno. Cambi ciò che serve. Poi Invio sul pulsante Aggiorna programmazione, o un clic, la riscrive al suo posto. Se chiudi solo il registratore e lasci l'attesa, circa 30 secondi prima dell'ora il registratore si riapre da solo. Se la Standalone e l'Add-on sono aperti insieme, le programmazioni le segue uno solo. Se restano in attesa programmazioni sia del registratore audio sia del registratore video, alla riapertura si aprono tutte e due le finestre. Ciascuna parte alla sua ora. Non c'è un timer che ferma una registrazione a mano. L'audio temporaneo può andare oltre le 6 ore. Il video temporaneo non ha quel tetto. Il tetto vero è lo spazio sul disco. Mentre aspetta e mentre registra, lo schermo resta acceso. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.35: Nel registratore audio, in attesa di una programmazione, Alt+O, oppure Invio sul pulsante Registra, o un clic, registra lo stesso. Se all'ora detta c'è già una registrazione, o una registrazione ferma e non ancora salvata, la programmata non parte. A schermo e a voce: «C'è già una registrazione. La registrazione programmata non parte.» Spazio o Invio sul pulsante Modifica programmazione, o un clic, porta nei campi quella scelta nell'elenco. Invio sulla riga dell'elenco, o un doppio clic, fa la stessa cosa. Il fuoco va su Data, giorno. Cambi ciò che serve. Poi Invio sul pulsante Aggiorna programmazione, o un clic, la riscrive al suo posto. Se chiudi solo il registratore e lasci l'attesa, circa 30 secondi prima dell'ora il registratore si riapre da solo. Se la Standalone e l'Add-on sono aperti insieme, le programmazioni le segue uno solo. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.34: Nel registratore audio, Registrazione programmata: data, ora di inizio e ora di fine, in ore, minuti e secondi. La durata la calcola RTAD. Spazio sulla casella Ogni giorno, o un clic, la accende o la spegne. Invio sul pulsante Programma, o un clic, la mette in elenco e in attesa. Si possono mettere più programmazioni. L'elenco le mostra. Il riepilogo dice ciò che è già avvenuto, quella in corso e ciò che è ancora in attesa. Se c'è già qualcosa in elenco, dopo dice solo: Per aggiungerne un'altra. Completa data, ora di inizio e ora di fine. In attesa, lo Stato dice quanto manca alla prossima, e si aggiorna da solo. Alt+P, oppure la lettera S, oppure un clic sullo Stato, lo dice a voce. All'ora detta parte da sola. All'ora di fine ferma e salva, senza la finestra Salva. A schermo e a voce: «Audio salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Le registrazioni programmate si chiamano Prima Programmazione, Seconda Programmazione, e così via, nell'ordine in cui si salvano. Poi la data e l'ora. Il conto riparte ogni giorno. Il Nome del file vale per la registrazione a mano. Poi chiede se ascoltare subito. La domanda dice il nome e il percorso di quel file. Invio su Ascolta subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude questa domanda. Esc chiude questa domanda. Il file resta salvato. Se finisce un'altra registrazione, si apre un'altra domanda, con il nome e il percorso di quel file. La domanda di prima resta aperta. Le programmazioni in attesa restano anche se chiudi RTAD o riavvii Windows. Alla riapertura RTAD le riprende. La Standalone deve essere aperta all'ora detta. Nell'Add-on NVDA deve essere aperto. Se Ogni giorno è acceso, dopo il salvataggio la stessa programmazione torna per il giorno dopo. Se chiudi solo il registratore, Invio su Lascia in attesa e chiudi, o un clic, lascia l'attesa. Il salvataggio lungo ha il tempo che serve, più dei 10 minuti di prima. Il file temporaneo può andare oltre le 6 ore. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.33: Se il commento di un post è una sola emoji, come 🫂 o 🎯, il nome del file è quell'emoji. Prima un testo di un carattere restava il nome dell'indirizzo, e a schermo e a voce: «La pagina non consegna il testo del post. Il nome resta quello dell'indirizzo.» Vale per Salva immagine e per il video. I due post di prova sono https://x.com/ilbianconerocom/status/2134381744115872037 (commento 🫂) e https://x.com/juventusfc/status/2134423545513951557 (commento 🎯). Un nome di sito o un invito ad accedere non diventa il nome. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.33: In Strumenti, Invio sulla voce Registratore audio, o un clic, apre la finestra. Da dove: Microfono, oppure Ciò che senti, come la dettatura. Ciò che senti usa il Missaggio stereo degli altoparlanti, non le cuffie. Il microfono, gli altoparlanti o le cuffie si scelgono nell'elenco Dispositivo. Formato: MP3 è già scelto. Freccia su e freccia giù scelgono anche M4A, WAV, FLAC, OGG, Opus o WMA. Per un formato diverso da WAV serve ffmpeg. Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. In registrazione il pulsante Pausa è già pronto, in cima. Spazio, oppure Invio su Pausa, o un clic, mette in pausa. Un Tab porta a Ferma. In pausa il pulsante è Riprendi: Spazio, Invio, o un clic, riparte. In pausa, Da dove e Dispositivo restano disponibili. Freccia su e freccia giù, oppure un clic, cambiano il microfono, Ciò che senti, o il dispositivo. Riprendi continua la stessa registrazione da lì. Mentre registri, senza pausa, Da dove e Dispositivo restano fermi. Pausa non apre il salvataggio. Invio su Ferma, un doppio clic, o un clic, ferma del tutto e apre la finestra per salvare. Mentre registri, le altre finestre di RTAD restano utilizzabili. Dopo il salvataggio il registratore resta aperto e i pulsanti restano. Il riproduttore può restare aperto. Se la finestra è ridotta a icona, Alt+Tab, oppure Invio sull'icona Registratore audio, o un clic, la riporta. Invio su Registra, o un clic, inizia un'altra registrazione. La lettera S, o un clic sullo Stato, dice il tempo. Invio sul pulsante Metti segnalibro, o un clic, salva il punto. Pausa e Ferma non lo creano. Alt+X, oppure Invio su Salva, o un clic, scrive il file. A schermo, subito: «Audio salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se quel nome c'è già, la finestra propone nome (1). Il nome resta entro 255 caratteri. La cartella è l'ultima usata dal registratore. Al salvataggio il livello sale verso -1 dB, dal microfono e da Ciò che senti, senza arrivare al taglio. Poi chiede se ascoltare subito. Invio su Ascolta subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude la domanda. Esc resta sul registratore. Il file resta salvato e in elenco. La dettatura resta quella che scrive il testo. Nella Standalone installata, in Esplora file, sul vuoto o su una cartella: Registra con RTAD. Invia a ha Registratore RTAD. Dalla 2.0.36, negli stessi posti, c'è anche il Registratore video: Invia a Registratore video RTAD, e Registra video con RTAD. Portable e Add-on: niente menu di Esplora file automatico. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.32: Dalla notte tra il 18 e il 19 dicembre 2026 la pagina normale di un post di X non consegna più la foto. Con Ctrl+Alt+V, o Descrivi da URL, si incolla l'indirizzo del post. RTAD chiede la pagina come l'anteprima di un link. Le foto tornano, fino a 40, con le caselle, come dalla 2.0.3. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate. Il nome del file è il commento del post, anche se è corto, come dalla 2.0.31. Un post con solo il video consegna anche la copertina, l'immagine che si vede accanto al video. A schermo e a voce: «Il post ha un video e un'immagine. L'indirizzo resta in elenco, come per un video: dopo lo scarico il menu del tasto applicazioni o del tasto destro ha tutte le voci, compreso Audio/video e Tutto sull'audio/video. Ora la descrizione dell'immagine.» Se il post non ha una foto sua né la copertina del video, e la pagina consegna l'immagine del collegamento, si prende quella. Se la pagina non consegna ancora la foto, a schermo e a voce: «La pagina non consegna un'immagine.» L'indirizzo resta in elenco. Il nome del video è il commento intero. Vale per la Standalone e per l'Add-on.
• Salva immagine, Salva video, Salva audio e gli altri scarichi: se quel nome c'è già nella cartella, la finestra propone nome (1), poi (2). Vale anche quando un'immagine o un video nuovo torna con lo stesso nome. Invio sul pulsante Salva immagine, Salva video o Salva audio, o un clic, salva con il nome proposto. Si può ancora scrivere il nome di prima e sostituirlo. Se il nome ha già (1), il successivo è (2). Il testo resta accanto al file appena salvato. Nella finestra: «Se quel nome c'è già, la finestra propone nome (1). Si può ancora scrivere il nome di prima e sostituirlo.» Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.31: Se la pagina di un post consegna un testo corto, come «#RomaJuve 🔜», il nome del file è quel testo. Prima un testo più corto di 12 caratteri restava il nome dell'indirizzo. Un nome di sito o un invito ad accedere non diventa il nome. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.31: Nell'editor, la prima volta che riapri un testo già salvato e, con Ctrl+Fine, sei già in fondo, Invio va a capo. Prima il primo Invio restava fermo e il secondo andava a capo. In mezzo al testo Invio va a capo, come già fa. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.31: Nel lettore PDF, se la pagina non ha un testo suo, a schermo e a voce: «Questa pagina non ha un testo suo. Invio sul pulsante Leggi le parole, o un clic, mette nel lettore le parole del disegno.» Le parole stanno nel riquadro: Cerca nel testo le trova, Copia testo le copia, il punto di lettura ci si può posare. Se accanto al PDF c'è già nome-pagina-N.rtad.txt, si usano quelle parole, senza rileggere il disegno. Se la pagina ha già un testo suo, si sente «Questa pagina ha già un testo suo.» Il pulsante non ha una lettera Alt. L'elenco Figure del PDF resta quello della 2.0.21. Il PDF sul disco resta com'è. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.31: In Scrivi nel PDF, la casella compare sulla riga dov'è il quadrato. Sul reso del 28/11, la casella a metà pagina accanto ai 30 euro, Spazio sulla riga la accende o la spegne, e un clic sulla casella fa la stessa cosa. A schermo e a voce: «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».» Nella 2.0.13 restava spenta, perché il nome del campo non è quella riga. Una casella già accesa dalla 2.0.13, accanto alla sua frase, resta così. Un quadrato lontano da ogni riga non compare. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.31: Nel lettore PDF, se la pagina è una tabella, a schermo e a voce: «Questa pagina è una tabella. Invio sul pulsante Leggi le righe, o un clic, legge le righe.» La prima riga è l'intestazione, poi ogni riga con le colonne separate da « | ». Cerca nel testo trova una cella. Salva testo scrive quelle righe. Se le parole non stanno in colonne, si sente «Questa pagina non è una tabella.» Il pulsante non ha una lettera Alt e sta accanto a Leggi le parole. Il PDF sul disco resta com'è. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.31: Nel lettore PDF, Invio sul pulsante Salva testo, o un clic, scrive il testo del riquadro. A schermo, subito: «Testo salvato in …», con tutto il percorso. La voce parte dopo quattro decimi di secondo, nella Standalone e nell'Add-on, così il nome del pulsante non la copre. Se quel nome c'è già, la finestra propone nome (1).rtad.txt. Si può ancora scrivere il nome di prima e sostituirlo. Vale anche per le parole messe nel lettore da Leggi le parole e da Leggi le righe. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.30: Nel lettore PDF, se il file ha una pagina sola, il campo Pagina mostra già 1. A schermo e a voce: «Questo PDF ha una pagina sola. Invio sul pulsante Figura di questa pagina, o un clic, apre il disegno. Il numero è già 1.» Se si scrive un altro numero, si sente che quella pagina non è nel file. Con più pagine si scrive il numero, oppure si sceglie una sezione che indica la pagina, come dalla 2.0.10. Se il sommario indica una pagina di un volume e questo file ne ha una sola, si apre la 1. L'elenco Figure del PDF resta quello della 2.0.21. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.29: Nel lettore di pagina, se il file è un .html o uno .htm sul disco, Invio sul pulsante Modifica il testo com'è, o un clic, apre quel file nell'editor, con i tag. Il lettore resta aperto e non scrive il file. Nell'editor, Invio su Salva, o un clic, oppure Ctrl+S, scrive il file. Poi, nel lettore, Invio su Ricarica, o un clic, mostra il testo nuovo. Il pulsante non ha una lettera Alt. Una pagina Internet, un capitolo EPUB, il corpo di un messaggio e un articolo di un feed non hanno questo pulsante: i loro link si aprono già nel lettore, con Invio o con un doppio clic. Un link che è un altro .html sul disco, una volta aperto, ha il pulsante. Invio sul file .html nell'elenco, o un doppio clic, resta il lettore di pagina. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.28: Con più finestre dello stesso tipo, per esempio più editor, più lettori di pagina o più riproduttori, Ctrl+Tab passa alla successiva. Ctrl+Maiusc+Tab torna alla precedente. Vale solo mentre sei già in RTAD. A schermo, nel titolo della finestra, e a voce, si legge il nome e quante sono, per esempio «Editor di testo — nome — 2 di 3.». Se ce n'è una sola, si sente «C'è solo questa finestra.» Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. Alt+Tab resta quello di Windows. Dalla finestra principale, da un editor e dal lettore del documento, Ctrl+T resta l'editor vuoto. Ctrl+Tab non è Ctrl+T e non è Alt+Tab. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.28: Dalla finestra in cui stai, Ctrl+T apre un'altra finestra vuota dello stesso tipo. Invio sulla stessa voce in Strumenti, o un clic, fa la stessa cosa. Vale per il riproduttore, Taglia e unisci audio/video, Taglia e unisci immagini, Converti audio e video, PDF e testo, Scrivi nel PDF e Confronta file. Quella in cui stai resta com'è. Nel riproduttore, quello che suonava va in pausa. In Converti, Alt+T resta Converti tutti. In Taglia e unisci audio/video, Alt+T resta Tieni. In Taglia e unisci immagini, Alt+T resta Tieni questo taglio. In PDF e testo, Alt+T resta Tieni queste pagine. Ctrl+T non è Alt+T. Nella dettatura, Ctrl+T dice «La dettatura è già aperta.» La fotocamera resta da sola, finché la si chiude. Tutto sull'audio/video e Tutto sull'immagine si avviano una alla volta: finché scegli, le altre finestre aspettano; dopo Avvia la principale torna libera, e una seconda analisi dice «Analisi già in corso. Attendi il risultato, poi potrai avviarne un'altra.» Alt+T, sulla finestra principale, resta Tutto il PC. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.28: In Confronta file, Alt+C chiude. Alt+C, oppure Invio sul pulsante Chiudi, o un clic, chiude. Anche Esc chiude. Alt+O, oppure Invio sul pulsante Confronta, o un clic, confronta. Nella scelta dei file, Alt+C cambia cartella: lì non chiude. Alt+C non è Alt+O. Alt+A aggiunge e Alt+L toglie, come prima. Copia non ha una lettera: Invio sul pulsante, o un clic. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.27: Nel lettore di pagina, il testo dice i titoli, il grassetto e gli elenchi, a schermo e a voce. Un titolo è «Titolo 1.» con il suo livello, poi le parole. Un grassetto è «grassetto:» e le parole. Un elenco è «Elenco.» e ogni riga «Voce.». Un elenco numerato è «Elenco numerato.» e le righe 1., 2., 3. Vale per una pagina Internet, un file .html sul disco, un capitolo EPUB, il corpo HTML di un messaggio e un articolo di un feed. Invio sul file .html, o un clic, non apre l'editor. Il tetto della pagina è 8 MB. Sopra, si sente «La pagina supera 8 MB. Aprila nel browser di Windows.» Le parti che il sito disegna solo dopo restano in quel browser. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.26: Invio su una voce, o un clic, apre la finestra e la porta in primo piano una volta. Il focus va sul primo controllo, e solo se non c'è già una domanda. Vale per l'editor, le immagini, i file, l'audio e il video, e per le altre finestre di lavoro. Il ritorno sulla chat resta com'è. Lo scarico e la stampa, che si aggiornano da soli, non si alzano. Se a scarico finito un'altra finestra trattiene il resoconto, si sente «Il resoconto è dietro. Alt+Tab, o un clic sulla barra che lampeggia, lo porta davanti.» La stessa frase resta scritta nel resoconto. Vale per la Standalone e per l'Add-on. Se mentre scarichi un video scarichi anche un'immagine, o fai due lavori insieme, e una delle due finestre sembra non disponibile, Alt+Tab passa da una all'altra e ciascuna torna fruibile. Chi vede: un clic su ciascuna delle due finestre, o sulla sua icona nella barra di Windows.
• Resta dalla 2.0.26: Nel resoconto di audio, video e immagini, Invio sul pulsante Modifica testo, o un clic, apre quel testo nell'editor. Qui non si scrive. Invio sul pulsante Glossario, o un clic, apre Glossario trascrizioni, lo stesso di Strumenti. Una correzione nel glossario vale per le prossime trascrizioni. Una nota solo in questo testo resta nel file, quando salvi nell'editor. Questo resoconto resta com'è finché non lo riapri. I due pulsanti non hanno una lettera Alt. Nel lettore del file .rtad.txt questi pulsanti c'erano già dalla 2.0.23. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.26: Nel riproduttore, la lettera B, o un clic sulla scheda, dice il nome del file, sempre. Se nel file ci sono titolo e autore, li dice anche. Non dice «Cerco il brano.» da sola. Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt. La lettera S, o un clic sullo stato, dice il punto in cui sei e il nome del file. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.26: Nel riproduttore, Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Pausa e Ferma non lo creano da soli. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. I segnalibri restano se chiudi e esci. Dopo Ferma, Invio su Riprendi, o un clic, riparte da quel punto. Il pulsante non ha una lettera Alt. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.25: Aprendo un file che c'è già, testo o Word, RTF, DOC, ODT, la cartella proposta è quella del file. Invio su Sfoglia, o un clic, ne propone un'altra. L'ultima cartella ricordata resta il punto di partenza per un file nuovo e per Salva con nome senza un file sotto. Salvare sul posto non la sostituisce. Salvare in un'altra cartella sì. Immagini, audio, video e dettatura tengono le loro cartelle. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.25: In chat, Invio su un file .eml, o un clic, lo allega. Gemini riceve il testo del messaggio, intestazioni e corpo, come nel lettore. Non il MIME grezzo. Se non c'è testo, si dice «non c'è testo da leggere.» Non entrano le caselle Thunderbird senza estensione, i file .mbox interi e i .msg di Outlook. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.25: Tutti i file, nel nome. Nell'elenco Estensione, la voce Tutti i file si sceglie con le frecce, o con un clic. Salvando, il nome può finire con l'estensione scritta, anche .html o .htm. Si salva il testo, con i tag. Il .html e lo .htm aperti dall'elenco restano il lettore di pagina: Invio sul file non apre l'editor. I resoconti .rtad.txt e .chat.txt restano nel lettore. Esegui resta solo su .cmd, .bat, .ps1 e .py. L'elenco delle estensioni non guadagna una voce HTML. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.24: Modifica Word, RTF, DOC e ODT nell'editor, come i file di testo. Invio sul file, o un doppio clic con RTAD predefinito, li apre qui. Nel menu del risultato, Invio sulla voce Apri e modifica testo, o un clic, fa la stessa cosa. La cartella è in vista e ricorda l'ultima usata. Invio su Sfoglia, o un clic, ne sceglie un'altra. Il nome resta entro 255 caratteri: se è più lungo, lo Stato dice «Il nome resta entro 255 caratteri.» Invio su Salva, o un clic, oppure Ctrl+S, scrive in quella cartella. Se il file c'è già, si può salvare lì. Invio su Salva con nome, o un clic, cambia nome e cartella e scrive una copia. La codifica non si sceglie. Il file di partenza resta com'è finché non salvi su quel percorso. Un vecchio .doc si salva come .docx accanto; il .doc resta com'è. Se chiudi il programma e un testo è cambiato, anche uno solo, la domanda chiede: Salva e chiudi, Non salvare, oppure Annulla. Se sono più di uno, li elenca tutti, poi si chiede uno per uno. Invio sul pulsante, o un clic. Stili, link, allineamento e giustificazione non sono il Word completo: al salvataggio i paragrafi si riscrivono. L'operatore integrato viene dopo. La voce Apri in sola lettura con l'app predefinita resta a parte: Invio, o un clic, apre una copia e non scrive qui. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.24: Al ritorno sulla chat, dopo Alt+Tab o dopo l'icona, il cursore torna nel campo «La tua domanda», nel punto in cui stavi scrivendo. Le lettere si scrivono subito. Il lettore e la dettatura restano come sono. Se tornando sulla chat NVDA dice riquadro, o le lettere non si scrivono, Tab e poi Maiusc+Tab, oppure prima Maiusc+Tab e poi Tab, rimettono il cursore nel campo della domanda. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.24: Nel lettore PDF, Invio sul pulsante Stampa il PDF, o un clic, oppure Alt+Y, stampa tutto il file, com'è l'originale, con il giro che il PDF ha già. Non si sceglie una pagina. Anche dal menu del risultato, su un PDF, Invio sulla voce Stampa il PDF, o un clic, stampa tutto il file. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è Stampa il PDF. Invio sulla voce, o un clic, stampa tutto il file. Portable e Add-on: niente menu di Esplora file. Il menu dentro RTAD, sull'elenco, resta. Invio sul pulsante Stampa una scelta, o un clic, oppure Alt+J, apre la finestra: si scelgono pagine, sezioni o capitoli, ciò che il file ha davvero. Invio sul pulsante Stampa questa scelta, o un clic, stampa solo quella scelta, dal file originale. Se si chiede qualcosa che non c'è, a voce e a schermo si dice che cosa c'è e che cosa non c'è. Stampa immagine resta la figura, dalla 2.0.10. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.24: Nel riproduttore, un file di sole parole, lungo e senza titolo né autore nel file, non viene cercato come brano a ogni pausa. La lettera S, oppure un clic sullo Stato, dice il punto in cui sei e il nome del file. Alt+P, o Invio sul pulsante Pausa, o un clic, mette in pausa o riprende: in questa finestra non è lo Stato della finestra principale. In pausa il pulsante diventa Riprendi. La lettera B, o un clic sulla scheda, dice il nome del file e non cerca il brano. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.23: Ctrl+T apre un editor vuoto, dalla finestra principale, da un editor già aperto e dal lettore del documento. Quello in cui stai resta com'è. Il nuovo dice «Nuovo testo, senza nome.» Invio sulla voce Editor di testo in Strumenti, o un clic, fa la stessa cosa. Alt+T resta Tutto il PC. Ctrl+T non è Alt+T. Esc chiude solo la finestra che ha il focus: se il testo non è cambiato, il file resta com'è; se è cambiato, resta la domanda Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. L'applicazione resta aperta. Vale per la Standalone e per l'Add-on.
• Un doppio clic su un file .rtad.txt, o su un file .chat.txt, apre il resoconto, con la trascrizione. A schermo e a voce: «Apro il resoconto, con la trascrizione. Il file sul disco resta com'è.» Il file sul disco resta intero. Vale per la Standalone e per l'Add-on.
• Nel resoconto, Invio sul pulsante Modifica testo, o un clic, apre quel testo nell'editor. Qui non si scrive. Invio su Salva, o un clic, scrive il file. Se annulli, il file resta com'è. Il resoconto che stai leggendo resta com'è finché non lo riapri. Invio sul pulsante Glossario, o un clic, apre Glossario trascrizioni, lo stesso di Strumenti. I due pulsanti non hanno una lettera Alt. Se chiudi il programma e un editor ha il testo cambiato, la domanda è la stessa di Esc: Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. Il nome del file è nella domanda. Salva e chiudi apre nome e cartella, anche se il file c'è già. Il nome si può lasciare o cambiare. Invio su Sfoglia, o un clic, cambia la cartella. Poi Invio, oppure Invio su Salva, o un clic, scrive il file. Annulla resta nel programma. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.22: In Strumenti, Invio sulla voce Editor di testo, o un clic, apre l'editor, come il Blocco note. La finestra principale resta utilizzabile. Puoi tenere aperti due testi. Scrivi nel riquadro. Invio va a capo. Ctrl+Z annulla l'ultima scrittura nel riquadro. La cartella ricorda l'ultima usata. Invio su Sfoglia, o un clic, ne sceglie un'altra. Il nome del file resta entro 255 caratteri: se è più lungo, lo Stato dice «Il nome resta entro 255 caratteri.» Invio su Salva, o un clic, oppure Ctrl+S, scrive in quella cartella, con la codifica e l'estensione scelte. Codifica: UTF-8, UTF-8 con BOM, ANSI (Windows), UTF-16. Se ANSI non tiene un carattere, lo Stato lo dice e il file si salva in UTF-8. Estensione: testo, log, csv, md, ini, cmd, bat, ps1, json, xml, py. Il .html resta il lettore di pagina. I resoconti .rtad.txt e .chat.txt restano nel lettore. Invio sul file, in elenco, lo apre qui e non lo lancia. Invio su Esegui, o un clic, lancia un comando .cmd, .bat, .ps1, oppure uno script .py. Prima chiede. Il pulsante già pronto è Annulla. Tab su Esegui, poi Invio, oppure un clic, lo lancia. Resta aperta la finestra, così leggi l'esito. Invio su Salva con nome, o un clic, porta sul nome: si può cambiare, poi Salva. Il file di prima resta com'è. I punti di lettura sono quelli del lettore, nella cartella comune. Si possono segnare anche prima di salvare: Ctrl+B, oppure Invio su Segna punto di lettura, o un clic. Si scrivono sul file con Salva. Alla riapertura riprendi dall'ultimo. Ctrl+Maiusc+B torna all'ultimo. Nell'elenco, frecce e Invio, oppure un doppio clic, vanno a quel punto. Un clic solo seleziona. Se il nome del file cambia in Windows, i punti restano sul nome di prima. Salva con nome li porta sul nome nuovo. Invio su Copia testo, o un clic, copia il testo. Se c'è una selezione, copia quella. Invio su Incolla, o un clic, incolla gli appunti. Invio su Cerca, o un clic, oppure Ctrl+F, cerca nel testo. F3, oppure Invio su Trova successivo, o un clic, trova la parola dopo. Maiusc+F3, oppure Invio su Trova precedente, o un clic, trova la parola prima. Invio su Stampa, o un clic, oppure Ctrl+P, manda il testo alla stampante predefinita. Puoi scegliere «Microsoft Print to PDF» se serve un PDF. Ctrl+P sulla finestra principale resta la stampa dei risultati. Alt+P legge lo Stato. Due volte di seguito lo copia. Un clic sull'etichetta Stato fa la stessa cosa. Chiudi, se il testo è cambiato, chiede: Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. In Strumenti, Imposta RTAD predefinito per i testi e i documenti… apre le app predefinite di Windows: con il Setup installato RTAD compare per i .txt e per i documenti Word e RTF. Il .txt si modifica qui. Word, RTF e simili si aprono in sola lettura: Invio sul pulsante Apri in sola lettura, o un clic, apre una copia con l'app predefinita. Il file di partenza resta com'è. Sempre lo scegli tu. Portable e Add-on aprono le impostazioni e non registrano. Modificarli come Word viene dopo. Vale per la Standalone e per l'Add-on.
• Un corso si scarica con Firefox aperto, dalla lezione che stai guardando. Ctrl+Alt+V, oppure incolla, oppure trascina l'indirizzo: «L'indirizzo è in elenco» e lo scarico non parte. Invio sulla voce Audio/video da questo URL, o un clic, apre Tutto sull'audio/video. Lo scarico parte con Invio su Avvia analisi, o un clic. Se il corso ha più lezioni: «Il corso ha più lezioni. In Firefox apri la lezione da scaricare, poi Avvia di nuovo.» Se Firefox non consegna il video: «Il corso non ha consegnato il video. In Firefox la pagina del corso deve essere aperta, poi Autorizza di nuovo.» Chrome, Edge, Brave, Opera e Vivaldi non usano questo metodo. «Contenuto protetto (DRM). Resta non scaricabile.» Annulla resta sulla finestra anche mentre Gemini sale. Nella dettatura, dopo Alt+Tab il focus torna sul controllo dov'eri. Con Pause e punteggiatura, una pausa chiude la frase e una pausa lunga va a capo. Se un tratto non è stato letto, lo Stato lo dice: «Un tratto non è stato letto.» Alt+P lo ridice. A testo finito: «Il testo è arrivato in fondo. L'audio resta finché non salvi.» Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.21: Nel lettore PDF, sotto il pulsante Figura di questa pagina, l'elenco Figure del PDF elenca le figure disegnate nel file, nell'ordine delle pagine. Dopo qualche secondo senti quante ce ne sono, per esempio Figure: 98. Invio o doppio clic sulla riga apre Tutto sull'immagine. Un clic solo seleziona. Salva immagine è il primo pulsante dopo il report, quando arrivi dall'elenco: Invio, con Salva immagine attivo, e un clic salvano la copia accanto al PDF, con nome PDF-pagina-N-figura-M. Salva testo propone lo stesso nome con .rtad.txt. La riga Esito salvataggio e la voce, nella Standalone dopo quattro decimi di secondo, dicono «salvato in» con tutto il percorso. Nell'Add-on la frase è detta subito. Alt+Tab dal lettore torna sull'elenco figure, sul campo Pagina o su Figura di questa pagina, non sul riquadro del testo. Figura di questa pagina resta com'era dalla 2.0.10: pagina intera, Salva testo e Salva immagine accanto al PDF, con Salva testo prima di Salva immagine in quella finestra. Anche la copertina a tavolozza entra nell'elenco, in grigio o a colori. I segni più piccoli di 48 pixel restano fuori: per quelli, e per la pagina intera, resta Figura di questa pagina. Nella finestra Salva della Standalone, l'etichetta Tipo di file sta prima della casella, e Maiusc+Tab dal tipo di file torna sul nome del file. In Strumenti, Imposta RTAD predefinito per i PDF… apre le app predefinite di Windows: con il Setup installato RTAD compare tra le app PDF; Sempre lo scegli tu. Portable e Add-on aprono le impostazioni e non registrano il programma. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.20: In Strumenti, Invio sulla voce Dettatura vocale, o un clic, apre la finestra e la lascia aperta, come il riproduttore e i documenti. La finestra principale resta utilizzabile: mentre il testo finisce di scriversi puoi cercare, leggere e scaricare. Invio sulla voce un'altra volta, o un clic, riporta sulla dettatura già aperta. Ctrl+F porta al campo Cerca nel testo. Invio, o Alt+Y, oppure Invio sul pulsante Trova ancora, o un clic, trova la parola dopo. Alt+Maiusc+Y, oppure Invio sul pulsante Trova precedente, o un clic, trova la parola prima. Alt+Y resta Trova ancora. Alt+Maiusc+Y non è Alt+Y. Ciò che senti prende il Missaggio stereo degli altoparlanti, non le cuffie. La lezione resta sugli altoparlanti. In NVDA imposti l'uscita audio sulle cuffie: i comandi li senti tu, e non entrano nel testo. Non c'è un secondo mixer. Dopo Ferma la registrazione è già chiusa: anche con NVDA sugli altoparlanti, quello che dici da lì in poi non entra. I minuti di attesa sono solo la scrittura del testo, e con la finestra libera li usi per il resto. Salva video ricorda la cartella dei video. Salva audio ricorda la cartella degli audio. Salva immagine ricorda la cartella delle immagini. La dettatura ricorda la sua, e non cambia le altre. Un documento già sul PC propone la cartella del file. Un allegato PDF ricorda la sua. Una conversazione ricorda la sua. Nell'Add-on il microfono si apre senza gli effetti di Windows: la voce di NVDA non prende il posto del parlato. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.19: In Strumenti, Invio sulla voce Dettatura vocale, o un clic, apre la finestra. Nell'elenco Da dove: Microfono, oppure Ciò che senti. Ciò che senti usa il Missaggio stereo: registra ciò che sta suonando, senza prendere gli altoparlanti, così il video può continuare e la lezione si può scrivere mentre la si ascolta. Il microfono si sceglie nell'elenco Dispositivo. Con Ciò che senti quell'elenco non si usa. Ascolta, con Invio o un clic, parte subito. La prima volta Windows chiede il microfono: nell'Add-on compare NVDA, nella Standalone installata il programma. Python lo chiede solo a chi avvia dal sorgente. Dopo Consenti si è già in ascolto. Durante l'ascolto Precisione è spenta e torna dopo Ferma. Whisper non è dentro l'Add-on: sta sul PC, insieme alla Standalone. Se c'è già, non chiede. Se manca, chiede prima di scaricarlo. Nell'elenco Lingua: Italiano, English, oppure Rileva da solo. Parole della lezione, separate da virgole: il modello le tiene presenti. Per esempio irisina, ippocampo, ufficio. Al primo ascolto il campo può restare vuoto: il modello indovina da solo e non lo riempie. Serve quando si riascolta, o quando i termini si sanno già. La casella Pause e punteggiatura, con Spazio o un clic, accende o spegne: una pausa nel parlato chiude la frase, una pausa lunga va a capo. Per correggere una parola: parmigiano = Parmisano. Si cambia solo quella coppia, anche nel testo già scritto: sessuale da sola non diventa testuale. Le coppie stanno nello stesso campo, separate da virgola, punto e virgola o a capo. Il campo è una riga sola. Restano su questo PC per le dettature successive, nella Standalone e nell'Add-on, e non dentro il file salvato. Il tempo dell'avanzamento parte da Ascolta, non è il punto del video. Salva si può premere anche mentre scrive: il file tiene il testo di quel momento, e si salva di nuovo al 100 per cento. La casella Segna l'ora, con Spazio o un clic, mette l'orario all'inizio di un tratto. L'orario parte da quando inizi ad ascoltare e non conta la pausa. Nome del file: il titolo va prima della data, giorno, mese, anno e ora, per esempio Lezione spalla-05-12-2026-1156. Il titolo arriva a 234 caratteri. Data e .txt restano, e il nome intero resta entro i 255 di Windows. Se il campo resta vuoto, il file si chiama Dettatura. Alt+O, oppure Invio sul pulsante Ascolta, o un clic, inizia. Alt+U mette in pausa. Alt+D riprende. Alt+E ferma e chiede: Salva e azzera, oppure Tieni il testo. Invio sul pulsante, o un clic. Salva e azzera lo archivia e il prossimo ascolto parte vuoto. Tieni il testo lo conserva anche se chiudi: alla riapertura resta qui. Esc, oppure Annulla, continua. Nel testo si scrive e si corregge. Ctrl+F porta al campo Cerca nel testo: Invio, o Alt+Y, trova la parola dopo. Alt+X salva il testo. Alt+J copia tutto il testo. Alt+W cancella il testo, dopo la domanda. Avanzamento: la frase e la barra dicono la percentuale. 100 per cento vuol dire che il testo è arrivato dove è arrivato l'audio. Alt+P legge lo Stato e l'avanzamento. Due volte di seguito lo copia e lo rilegge. Un clic sullo Stato, o sull'avanzamento, fa la stessa cosa. Con Ciò che senti, per quel momento la cattura si ferma, così quella voce non entra nel testo. Invio sul pulsante Chiudi, o un clic, chiude. Esc fa lo stesso. Se il testo non è salvato, lo chiede. Nell'elenco Precisione: Veloce, oppure Grande. Veloce pesa circa 487 MB. Grande pesa circa 3 GB e si scarica solo se si dice sì. Se il modello scelto è già sul PC, si usa quello e non si scarica di nuovo. Se manca, si chiede prima. La voce di questo programma, e quella di NVDA, se escono dagli altoparlanti, possono finire nel testo, anche dal microfono. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.18: In Confronta file, un audio o un video si trascrive e poi si confrontano le frasi, come già per i testi dalla 1.8.9. Invio sul pulsante Confronta, o un clic, mostra e dice solo le parti diverse, con il nome del file davanti. Se accanto al file c'è già la trascrizione, si usa quella. Se Whisper è già sul PC, si usa quello. Se c'è la chiave Gemini, a schermo e a voce: «Trascrizione con Gemini di nome. Attendere.» Se non c'è né Whisper né la chiave: «Per confrontare il parlato serve Whisper sul PC, oppure la chiave Gemini, da Strumenti.» e su quel file «Nessun parlato letto.» Un'immagine resta con l'OCR già scelto. Se non ci sono lettere: «Nessun testo letto.» Vale per la Standalone e per l'Add-on.
• L'audio o il video scaricati restano finché il resoconto è aperto. Sfoglia, il trascinamento, «Apri con» di un altro file, o una ricerca nuova, non li cancellano. Invio sul pulsante Salva audio, o un clic, e Invio sul pulsante Salva Video, o un clic, li trovano. Quando il resoconto si chiude, se il file non è più in elenco, il temporaneo si toglie. Un documento o un'immagine già sul PC non rientrano: aprirne un altro non li toglie. Vale per la Standalone e per l'Add-on.
• Nella Standalone, l'aggiornamento può durare quanto serve. Invio su Sì nella domanda, o un clic, scarica la Portable o il Setup anche se il file è grosso: non si ferma più a due minuti. Se la rete si interrompe, a schermo e a voce: «Errore download.» e il file a metà viene tolto. L'Add-on apre la pagina di download, come prima.
• Nella cronologia di Gemini, dopo che la conversazione ha il nome nuovo, se riguarda un'immagine ancora sul PC, una finestra chiede il nome del file. La stessa frase è a schermo e a voce. Invio sul pulsante Il file resta com'è, o un clic, lascia il nome dell'immagine. Invio sul pulsante Il file prende il nome della conversazione, o un clic, rinomina anche il file, nella stessa cartella. Se quel nome c'è già, si aggiunge (1). Esc lascia il nome dell'immagine. Il contenuto della conversazione resta com'è. La stessa finestra si apre anche quando la stessa immagine riprende una conversazione che ha già un nome suo, diverso da quello del file. Invio sul pulsante Salva, o un clic, propone quel nome per il testo della chat. Se il testo della chat ha già quel nome, si aggiunge (1). Vale per la Standalone e per l'Add-on.
• In Confronta file, Invio sul pulsante Salva testo, o un clic, propone un nome con i file confrontati, nella cartella del primo file. Con due file: Confronto-nome1-e-nome2. Da tre file in su restano i primi due nomi e si aggiunge e-N: N è quanti file sono. Se i nomi sono lunghi, resta il principio di entrambi. Se quel nome c'è già, si aggiunge (1). Vale per audio, video, immagini e testi, nella Standalone e nell'Add-on.
• Resta dalla 2.0.17: Se nel file non ci sono titolo né autore, il servizio può darti titolo e autore, quando quel brano è nel suo catalogo. In Strumenti, Invio sulla voce Chiave AcoustID…, o un clic, apre la finestra dove si incolla la chiave. Anche il pulsante Chiave AcoustID…: Invio, o un clic. Nel riproduttore, un'unione fatta in Taglia e unisci tiene il titolo e l'autore di ogni pezzo. Mentre quel pezzo suona, la scheda dice «Adesso: …. Autore: ….». La lettera B, fuori dai campi di testo, oppure un clic su quella riga, dice la scheda. La lettera S dice il punto in cui sei e, se ci sono, titolo e autore. La lettera B due volte, o un secondo clic sulla scheda, copia il brano. La lettera S due volte, o un secondo clic sullo stato, copia lo Stato. Se nel file c'è già un titolo, la scheda inizia con «Titolo:»: quelle parole sono scritte nel file, e il servizio non è chiamato. Se titolo e autore non ci sono, la scheda dice «Questo file non ha titolo né autore. Nome del file: ….». Non dice «Cerco il brano.». Non dipende dal resoconto salvato. Un file unito prima di questa versione ha una scheda sola, finché non lo riunisci qui: gli originali restano com'erano. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.17: La chiave da incollare è una sola, la chiave dell'utente. La chiave dell'applicazione è già nel programma. In Strumenti, Invio sulla voce Chiave AcoustID…, o un clic, apre la finestra. Anche il pulsante Chiave AcoustID…: Invio, o un clic. Si incolla la chiave. Invio su Salva, o un clic, la tiene. Esc annulla. Se il campo è vuoto, Invio su Salva, o un clic, la toglie. La chiave sta sul PC, in %AppData%\\Roaming\\RTAD, la stessa per la Standalone e per l'Add-on. Su https://acoustid.org/login si scrive il proprio indirizzo e-mail. Il sito manda un link e un codice: si apre il link, oppure si incolla il codice. Poi, nella pagina della chiave API, si copia la prima, la chiave dell'utente. Non si crea un'applicazione. fpcalc non è dentro il programma: si scarica https://github.com/acoustid/chromaprint/releases/download/v1.6.2/chromaprint-fpcalc-1.6.2-windows-x86_64.zip , si apre lo zip e si copia fpcalc.exe nella stessa cartella di ffmpeg.exe. Se ffmpeg sta in C:\\ffmpeg\\bin, fpcalc.exe sta lì. Il servizio gratuito è per un uso non commerciale. Dal 1° gennaio 2027 la chiave dell'utente è obbligatoria. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.17: Conversazioni Gemini resta aperta, come il lettore del documento, Scrivi nel PDF, il riproduttore, Taglia e unisci, Converti, le immagini e PDF e testo. Si possono tenere insieme: la finestra principale resta utilizzabile. Esc, oppure Invio sul pulsante Annulla o un clic, chiude solo Conversazioni. Una domanda breve resta davanti finché si risponde; poi le altre finestre tornano utilizzabili. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.16: Nel riproduttore, sotto il nome del file, la scheda dice titolo, autore, album, anno e genere, se il file li ha. La lettera B, fuori dai campi di testo, oppure un clic su quella riga, la dice. La lettera S dice il punto in cui sei e, se ci sono, titolo e autore. Se il file ha dei capitoli, mentre suona la scheda diventa il capitolo in cui sei, a schermo e a voce. Se titolo e autore non ci sono: «Questo file non ha titolo né autore. Nome del file: ….» La lettera S due volte, o un secondo clic sullo stato, copia lo Stato. La lettera B due volte, o un secondo clic sulla scheda, copia il brano. Un secondo riproduttore si apre accanto: quello che suonava va in pausa, e lo dice. Per passare all'altro, Ctrl+Tab passa al successivo. Ctrl+Maiusc+Tab torna al precedente. Vale solo mentre sei già in RTAD. Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. Alt+Tab resta quello di Windows. La domanda Riprendere la riproduzione resta aperta: le altre finestre si usano. Vale per la Standalone e per l'Add-on.
• Sulla scelta delle immagini di una pagina o di un post, la casella Deseleziona tutto. Spazio, o un clic, le spegne tutte. Spazio di nuovo, o un clic, le riaccende. Il resto resta: tutte accese all'apertura, Solo la prima, Scarica e descrivi. Invio sul pulsante Annulla, o un clic, chiude e l'indirizzo resta in elenco. Esc fa lo stesso. Da quell'indirizzo, nel menu del tasto destro o del tasto applicazioni: Audio/video da questo URL. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.15: Una ricevuta PDF con le lettere in una lista, come quella di Yoast del 30/11/2026, si legge: Invoice, Yoast, Torino e €101.46. Invio sul pulsante Leggi documento, o un clic, apre il lettore, e Salva testo scrive quelle parole. Prima il testo salvato iniziava con opqrstu. La stessa lista, in un altro PDF scritto allo stesso modo, si legge senza un intervento nuovo. L'euro e le lettere accentate escono da quella lista. Una pagina che è solo una scansione resta una scansione: lì serve l'OCR. Vale per la Standalone e per l'Add-on.
• In Confronta file, già dalla 1.8.9, un'immagine si legge con l'OCR già scelto. Invio sul pulsante Confronta, o un clic, mostra e dice solo le parti diverse, con il nome del file davanti. Se sull'immagine non ci sono lettere, a schermo e a voce: «Nessun testo letto.» Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.14: Nella ricerca, un PDF e un EPUB elencano ogni punto in cui stanno le parole, come già fa un documento. In un PDF la riga dell'elenco dice «Testo PDF, riga N». In un EPUB dice «Testo EPUB, paragrafo N». Invio o un doppio clic apre il file nel lettore. Un clic solo seleziona la riga. Nel lettore, Ctrl+F, oppure Invio sul pulsante Cerca nel testo, o un clic, scorre il testo già aperto, un punto alla volta. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.14: Nel riproduttore, la lettera S, fuori dai campi di testo, oppure un clic sull'etichetta Stato, dice il punto in cui sei adesso. Mentre il file suona, è l'orario vero. Quando l'audio arriva in fondo da solo, a schermo e a voce: «Fermo. La riproduzione è finita. Sei a …, su ….» I due tempi sono la durata del file. La S lo ridice. Pausa e Ferma non creano il segnalibro. Dalla 2.0.26, Invio sul pulsante Metti segnalibro, o un clic, lo salva. A file finito, il punto è la durata. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.13: Un PDF con un byte vuoto tra le lettere, come una ricevuta, ha le righe nel lettore. Invio sul pulsante Leggi documento, o un clic, lo apre. Prima le righe erano zero. A schermo e a voce ci sono le parole, la data e il numero. Descrivi immagine resta sul marchio. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.13: Il riproduttore, Scrivi nel PDF, Taglia e unisci, Converti, le immagini e PDF e testo restano finestre a sé. La musica continua. Alt+Tab torna alla finestra principale, oppure un clic su di essa. NVDA non dice che non è disponibile. Non c'è un numero massimo di finestre. Il programma è uno solo, dalla 1.7.4: un secondo avvio consegna il file a quello già aperto. Una sola analisi alla volta: «Analisi già in corso. Attendi il risultato, poi potrai avviarne un'altra.» Una domanda breve ferma le altre finestre solo finché si risponde. La fotocamera resta da sola, finché la si chiude. Nel riproduttore, la lettera S, fuori dai campi di testo, oppure un clic sull'etichetta Stato, dice a che punto sei, sulla durata: «In riproduzione. Sei a …, su ….» Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.13: In Scrivi nel PDF, se a destra della voce c'è un riquadro vuoto, la prima lettera lo dice subito, a voce e a schermo: «Il dato è nel riquadro a destra della voce.» Il dato va in quel riquadro. Due scritte distanti pochi punti restano due righe. Se la riga esce dalla pagina, due bip e lo Stato dice: «La riga esce dalla pagina. Non si vede: «…».» Alt+P lo ridice, due volte di seguito lo copia. Un clic sull'etichetta Stato fa la stessa cosa. Se accorci finché entra: «Ora la riga entra nella pagina.» oppure «Ora il dato entra nel riquadro a destra della voce.» Il conto dei caratteri arriva dopo Firma o Riscrivi, non mentre si scrive. La misura è quella scelta nell'elenco Misura. Alt+E, oppure Invio sul pulsante Riscrivi, o un clic, salva la pagina e non accende le caselle. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.13: Se la casella di un modulo sta accanto alla sua frase, compare come casella. Tab dalla pagina in sola lettura ci arriva. Maiusc+Tab dalla pagina in modifica ci arriva, poi alla pagina in sola lettura. Spazio sulla riga della frase, nella pagina in sola lettura e in quella in modifica, la accende o la spegne e non scrive uno spazio. Un clic sulla casella fa la stessa cosa. Lo Stato dice «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».» Se il quadrato non sta accanto alla frase, non compare e resta spento. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.12: In Strumenti, Invio sulla voce Scrivi nel PDF, o un clic, apre la finestra. Anche dal menu del risultato, su un PDF: Scrivi nel PDF. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è Scrivi nel PDF. Invia a ha Scrivi nel PDF RTAD. Portable e Add-on: niente menu di Esplora file automatico. Pagina 1 è la prima del file. La pagina, in sola lettura, mostra il testo di questa pagina. Le frecce e un clic scelgono la riga. Pagina su e Pagina giù cambiano pagina. Invio sul pulsante Pagina precedente o Pagina successiva, o un clic, fa la stessa cosa. Invio o doppio clic sulla pagina porta sulla pagina in modifica. Tab fa la stessa cosa. La pagina in modifica è la stessa pagina, tutta. Invio va a capo: si può scrivere tra una riga e l'altra. Backspace cancella il carattere prima del cursore, Canc quello dopo. Le frecce e un clic si muovono nel testo. Pagina, riga e carattere non si dicono da soli. La lettera S, fuori dalla pagina in modifica, oppure Alt+P, li legge. Un clic sull'etichetta Stato fa la stessa cosa di Alt+P. Nella pagina in modifica la lettera S scrive la esse. La pagina in sola lettura si aggiorna subito, a schermo. Maiusc+Tab torna sulla pagina. Se la pagina è modificata e non ancora scritta, lo Stato lo dice. Nell'elenco Posto, freccia su e giù scelgono dove scrivere: sotto la riga, in alto a sinistra, in alto al centro, a metà pagina a sinistra, in basso a sinistra, in basso a destra, oppure su una pagina bianca nuova. Nell'elenco Carattere: Helvetica normale o grassetto, Times normale o grassetto, Courier a spaziatura fissa. Nell'elenco Misura: piccolo 10, normale 12, grande 16, titolo 22. Alt+E, oppure Invio sul pulsante Riscrivi, o un clic, salva sempre questa pagina. Lo Stato dice Salvato, e il nome del file. C'è tutto quello che è in questa pagina. Dopo una nota, un segno o la firma, il cursore resta dove hai finito. Lo Stato dice prima quello che hai appena fatto, poi la pagina e la riga. Chiudi non scrive: se c'è qualcosa da scrivere, la prima volta lo dice. Se il carattere del PDF lo permette, la riga di prima viene sostituita. Altrimenti un rettangolo bianco la copre e sopra resta la scritta nuova: lo Stato lo dice, perché un lettore potrebbe ancora leggere la riga di prima sotto il bianco. Invio sul pulsante Scritta nuova, o un clic, oppure Alt+U, aggiunge la riga del cursore nel posto scelto nell'elenco Posto. Il posto di partenza è sotto la riga selezionata. Invio sul pulsante Collegamento web, o un clic, oppure Alt+W, mette il nome del sito dove sta il cursore, nella pagina in modifica. Se quel nome è già sulla riga, resta lì e diventa il collegamento. Nel campo Nome del sito si scrive il nome, per esempio Juventus. Nel campo Indirizzo si scrive l'http. Sono il collegamento, non la firma. Nel PDF salvato quelle parole sono cliccabili. Invio sul pulsante Apri collegamento, o un clic, apre l'indirizzo nel browser e questa finestra resta aperta. Alt+J, oppure Invio sul pulsante Annotazione, o un clic, scrive Nota dove sta il cursore, davanti al testo già scritto. Se il cursore è su una riga vuota, Nota sta prima di quel testo, e non spezza una parola. Alt+J un'altra volta, senza spostarsi, oppure Invio sul pulsante Annotazione, o un clic, scrive Fine nota in fondo a questa riga. Se la frase continua, si va sull'ultimo carattere da includere, anche più sotto, anche sul punto, e Alt+J, oppure Invio sul pulsante Annotazione, o un clic, scrive Fine nota dopo quel carattere. Il cursore resta dopo Fine nota. Alt+Maiusc+M, oppure Invio sul pulsante Nota mia, o un clic, apre una finestra. Invio va a capo, così la nota sta su più righe e con le frecce si scorre. L'ultima riga è Fine nota. Invio sul pulsante Inserisci, o un clic, la mette dove sta il cursore. È una nota tua, senza segnare il testo che segue. Nella pagina in modifica si può cambiare, poi Alt+E la riscrive. Alt+M resta Strumenti, nella finestra principale. Questa combinazione vale solo in questa finestra. Il collegamento, la nota, la firma, evidenzia, sottolinea e barra usano il punto dove hai lasciato il cursore nella pagina in modifica, anche dopo Tab o un clic su un pulsante. Se tra due righe non c'è spazio per una riga a sé, il testo sta all'inizio della riga dopo, prima di ciò che c'era, e lo Stato lo dice. Alt+X, oppure Invio sul pulsante Evidenzia, o un clic, segna l'inizio dove sta il cursore. Alt+X un'altra volta, sul carattere dove vuoi arrivare, anche più sotto, colora di giallo da quella parola fino a quel carattere, incluso. Se non ti sposti, il giallo arriva in fondo a questa riga. Il carattere dopo resta fuori. Per escludere il punto, fermati sulla lettera prima del punto. Alt+Y Sottolinea e Alt+Maiusc+Z Barra fanno lo stesso. Alt+Z la prende NVIDIA, la sovrapposizione. Lo Stato dice la prima parola e l'ultimo carattere. La lettera S, o Alt+P, lo ridice. Nella pagina in sola lettura la stessa parola sta in fondo alla riga, così si legge anche scorrendo. Nel campo Nome e cognome si scrive la firma, per esempio Maurizio Barra. Non è il collegamento. Invio sul pulsante Firma, o un clic, oppure Alt+D, la scrive dove sta il cursore, in corsivo. Nell'elenco Posto, se si sceglie un punto, per esempio in basso a sinistra, la firma va lì. Se una firma c'è già, lo Stato la dice. Nella Standalone, Tab sul pulsante Scegli immagine, poi Invio, o un clic, sceglie un'immagine della firma e la mette in basso a destra. Sull'Add-on l'immagine non entra: manca Pillow. Il nome scritto entra lo stesso. La firma elettronica p7m resta di Aruba Sign. Se il PDF di partenza ha una firma elettronica, il file nuovo non la porta. Il file si chiama nome-scritto. Se c'è già, si aggiorna quello: non ne nasce un altro. Esc non scrive. Il file di partenza resta com'è. Lo Stato, la barra di stato e la frase detta sono la stessa. Alt+P legge lo Stato: premuto due volte di seguito lo copia. Nella finestra, Alt e la lettera del pulsante fa la stessa cosa: O Apri documento, E Riscrivi, U Scritta nuova, W Collegamento web, J Annotazione, X Evidenzia, Y Sottolinea, D Firma. Alt+Maiusc+Z è Barra. Alt+Z la prende NVIDIA. In Esplora, Control+C sul PDF, poi qui Control+Alt+V. Trascinare il PDF sulla finestra fa la stessa cosa. Esc chiude. Una scansione senza testo non ha righe: si scrive lo stesso, nel posto scelto o su una pagina bianca. Se un carattere non entra nel font scelto, lo Stato dice quale e non lo scrive. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.12: Con Ctrl+Alt+V, o Descrivi da URL, se il post ha più immagini, l'elenco con le caselle mostra tutte le foto che la pagina consegna. Dalla 2.0.3 il post si fermava a quattro: il 26/11/2026 un post ne aveva 6 e ne entravano 4. Dalla 2.0.12 entrano tutte, nello stesso elenco delle pagine web, fino a 40. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra. Invio su Solo la prima, o un clic, prende solo la prima. Il nome resta il testo del post, con 1, 2, 3… Il navigatore dell'Add-on resta per la figura sotto il focus. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.11: In Strumenti, Invio sulla voce Fotocamera, o un clic, apre la fotocamera. La mano dice luce, contrasto, colore, nitidezza, volto, distanza e stabilità, e parla solo quando qualcosa cambia. Spazio sulla lista Misure, o Invio sul pulsante Com'è ora, o un clic, ripete tutto. Quando è pronto dice: «Pronto. Luce giusta, nitido, volto al centro. Puoi scattare o registrare.» Se non c'è un volto: «Pronto. Luce giusta, nitido. Nessun volto. Puoi scattare o registrare.» Se l'immagine è pronta e la ripresa no: «Pronto. Luce giusta, nitido, volto al centro. Puoi scattare. Per registrare, fermo.» Se l'audio non va: «Puoi scattare. Per registrare, non sento l'audio.» La casella Suono quando è pronto è spuntata: un breve suono quando diventa pronto. Alt+S, oppure Invio sul pulsante Scatta, o un clic, salva nome-scatto. Alt+V, oppure Invio sul pulsante Registra video, o un clic, registra. Alt+V di nuovo, oppure Invio sul pulsante Ferma video, o un clic, chiude e dice com'è la ripresa. Durante la ripresa la mano non parla da sola: Alt+O dice dov'è il volto. Con la finestra davanti, il centro stretto dice «Il volto è proprio al centro.» Un piccolo spostamento dice «un filo». Il file si chiama nome-ripresa. Il giudizio sta accanto, stesso nome, testo. Se il nome c'è già, arriva il -2. L'originale resta. Senza fotocamera: «Nessuna fotocamera. Collega la webcam e riapri.» Se è occupata: «La fotocamera è già in uso.» Se si stacca: «La fotocamera si è staccata.» Senza FFmpeg: «Per la fotocamera serve ffmpeg.» Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su una foto c'è Com'è questa foto; su un video, Com'è questo video. Sul vuoto del desktop o di una cartella: Fotocamera (Accesso Digitale). Invia a ha Mano sulla foto o video RTAD e Fotocamera RTAD. Portable e Add-on: niente menu di Esplora file automatico. Vale per la Standalone e per l'Add-on.
• Nella lista Parametri, su e giù scelgono. Freccia a destra alza, freccia a sinistra abbassa, e la mano dice il valore nuovo. Home rimette automatico, se la fotocamera lo consegna. Agli estremi: «Sei al massimo.» «Sei al minimo.» Se il valore è fisso: «Questo valore è fisso.» Se un parametro non arriva: «Questa fotocamera non consegna il fuoco.» Stessa frase per gli altri, con l'articolo. Vale per la Standalone e per l'Add-on.
• Nel menu del risultato, Invio sulla voce Com'è questa foto, o un clic, giudica la foto già salvata. Com'è questo video fa lo stesso sul video: campiona i fotogrammi e l'audio, e dice se è fermo, se si muove o se traballa, se la luce cala o sfarfalla, se l'audio è silenzio, basso, giusto, troppo alto o saturo. Se il video è muto, la riga lo dice. Gli stessi pulsanti stanno in Tutto sull'immagine e in Tutto sull'audio/video. Non spende la chiave. Tutto sull'immagine resta il racconto di che cosa c'è. Vale per la Standalone e per l'Add-on.
• Resta dalla 2.0.10: In PDF e testo, Invio sul pulsante Scrivi il PDF, o un clic, scrive le pagine da-a del PDF selezionato. Pagina 1 è la prima del file. Se scrivi solo A, parte dalla prima. Se scrivi solo Da, arriva fino all'ultima. Il file si chiama nome-pagine-3-8. Con almeno due PDF, Invio sul pulsante Unisci i PDF, o un clic, li mette nell'ordine dell'elenco: il file si chiama nome1-pagine-1-13-unione-nome2-pagine-1-8-9-20. Da tre file in su: i primi due, con le loro pagine, e e-N. Se su una riga tieni più intervalli, restano tutti: Invio sul pulsante Tieni queste pagine, o un clic, aggiunge il blocco e non cancella i precedenti. Unisci i PDF e Unisci i testi usano tutti gli intervalli della riga, nell'ordine in cui li hai tenuti. Nell'elenco PDF, nell'ordine, il nome resta quello del file caricato, intero. Dopo Scrivi o Unisci, le pagine tenute si staccano da quella riga. Il nome nuovo sta solo in Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco, se vuoi unire quel file nuovo. Invio sul pulsante Metti da parte, o un clic, toglie la riga dall'elenco di lavoro e la lascia in Da parte. Il file sul disco resta. Invio o doppio clic su una riga di Da parte la rimette nell'elenco. Un clic solo seleziona la riga. Invio sul pulsante Unisci i testi, o un clic, scrive un testo: ogni file è un titolo, sotto ci sono le pagine tenute, per esempio pagine 9-20 di 115. Lo Stato dice le stesse pagine. Vale anche con un solo PDF. Se la pagina non c'è: «La pagina 40 non c'è: questo file ne ha 12.» Un PDF di sole scansioni resta un PDF di quelle pagine. Il testo si crea lo stesso, e dentro c'è solo: «Nessun testo in queste pagine.» Se il PDF di partenza ha una firma, lo Stato dice che il file nuovo non la porta. Il file di partenza resta com'è. Se il nome c'è già, si aggiunge -2. Lo Stato, la barra di stato e Fatti dicono la stessa frase. Nella finestra, Control+Alt+V, oppure Invio sul pulsante Incolla, o un clic, mette il file o la cartella copiati. Le cartelle dentro non si aprono. Sul risultato PDF, nel menu: PDF e testo…. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è PDF e testo. Invia a ha PDF e testo RTAD. Portable e Add-on: niente Invia a automatico. Nella Standalone installata, in Apri con, c’è Ricerca Testuale Accesso Digitale: Sempre lo rende il lettore predefinito dei PDF. Lo scegli tu, nelle app predefinite di Windows. Portable e Add-on non possono.
• Resta dalla 2.0.10: Nel lettore, Invio sul pulsante Salva la selezione, o un clic, scrive solo il testo selezionato: nome-selezione. Nel riquadro, Shift e le frecce, oppure NVDA+F9 e poi NVDA+F10 una volta sola. Se non c'è una selezione: «Nessun testo selezionato. Nel riquadro, Shift e le frecce, oppure NVDA+F9 e poi NVDA+F10 una volta sola. Poi Invio sul pulsante Salva la selezione, o un clic.» Salva testo resta tutto il documento. Vale per ogni documento aperto con Leggi documento, nella Standalone e nell'Add-on.
• Resta dalla 2.0.10: Nel lettore, Invio o doppio clic su una sezione del sommario resta qui: va al testo di quella sezione. Non apre l'app predefinita. A schermo e a voce dice la sezione e, se c'è, la pagina di questo file. La figura della pagina si apre qui: con più pagine, scrivi il numero, oppure seleziona una sezione che indica la pagina, poi Invio sul pulsante Figura di questa pagina, o un clic. Se il PDF ha una pagina sola, dalla 2.0.30, il campo Pagina mostra già 1. La pagina si vede nella finestra e il testo disegnato è nel riquadro sotto. Invio sul pulsante Tutto sull'immagine, o un clic, la descrive. Salva testo e Salva immagine scrivono accanto a questo PDF, con il nome del PDF e il numero di pagina: Invio sul pulsante, o un clic. Stampa testo e Stampa immagine mandano alla stampante: Invio sul pulsante, o un clic. Vale per ogni PDF aperto con Leggi documento, nella Standalone e nell'Add-on.
• Resta dalla 2.0.9: In Taglia e unisci immagini, Invio sul pulsante In un PDF, o un clic, scrive le immagini dell'elenco in un solo PDF, una per pagina, nell'ordine. Se sulla riga c'è un taglio o un giro, nel PDF entra quello. Con una immagine il file si chiama nome-pdf. Con più immagini si chiama Unito-pdf. Se il nome c'è già, si aggiunge -2. Il file di partenza resta com'è. Lo Stato, la barra di stato e Fatti dicono la stessa frase, con il nome e quante pagine. Nella finestra, Control+Alt+V, oppure Invio sul pulsante Incolla, o un clic, mette il file o la cartella copiati. Le cartelle dentro non si aprono. Sul risultato immagine, nel menu: In un PDF…. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su un'immagine c'è In un PDF; su una cartella, In un PDF (Accesso Digitale). Invia a ha In un PDF RTAD. Portable e Add-on: niente Invia a automatico.
• Nel capitolo EPUB, l'elenco Figure sta sotto i link. Invio o doppio clic sulla riga apre Tutto sull'immagine. Un clic solo seleziona. Una figura a sé dice Figura, oppure Figura senza didascalia. Una formula dentro la frase dice formula; in elenco, Formula oppure Formula senza didascalia. Un segno ripetuto dice simbolo e non entra in elenco. Senza figure: Nessuna figura in questo capitolo. Lo stato del capitolo dice anche quante figure. Il report salvato prende il nome dell'immagine nel libro e sta accanto al libro. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.8: Strumenti, Riproduttore audio/video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Riproduci con RTAD. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.8: Nel riproduttore: mentre suona, freccia destra e sinistra avanti e indietro di 5 secondi; freccia su e giù regolano il volume fino a 200 percento. Invio sul pulsante Pausa, o un clic, oppure Spazio fuori dall'elenco segnalibri, mette in pausa: il pulsante diventa Riprendi. Invio su Riprendi, o un clic, oppure Spazio, riparte da lì. Invio sul pulsante Ferma, o un clic, ferma. Se è già fermo: a schermo e a voce «Già fermo».
• Resta dalla 2.0.8: Segnalibri di posizione del file: dalla 2.0.26, Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Il nome è l'orario. Pausa e Ferma non lo creano. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. I segnalibri restano se chiudi e esci. Il pulsante non ha una lettera Alt. Non se ne creano andando a un segnalibro già presente, né con Tab o Alt+V sul pulsante Vai al segnalibro. Sull'elenco, freccia su e giù scelgono. Alt+V, oppure Tab sul pulsante Vai al segnalibro e poi Invio o un clic, oppure Spazio o Invio sull'elenco, riparte da quel punto. Invio sul pulsante Rinomina, o un clic, cambia il nome: in elenco restano orario e nome. I segnalibri stanno in %AppData%\\Roaming\\RTAD\\media_marks.json. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.8: Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un audio o un video: in cima c'è Riproduci con RTAD; restano Apri/analizza, Tutto sull'audio/video, Riassunto, Scheda, Taglia e unisci, Converti. Invio sulla voce Riproduci con RTAD, o un clic, apre il riproduttore su quel file. L'Add-on non aggiunge voci in Esplora file.
• Resta dalla 2.0.8: Nella Standalone installata, Invia a ha anche Riproduttore RTAD: sul file audio o video apre il riproduttore. Resta il collegamento Ricerca Testuale Accesso Digitale per analizzare. Portable e Add-on: niente Invia a automatico.
• Resta dalla 2.0.8: Nella Standalone installata, Apri con e la finestra «Come vuoi aprire questo file?» mostrano Ricerca Testuale Accesso Digitale, un solo RTAD: puoi scegliere Sempre o Solo una volta. Da Strumenti, Imposta riproduttore predefinito in Windows: Invio sulla voce, o un clic, apre le impostazioni di Windows sulle app predefinite. L'Add-on non registra associazioni di Windows.
• Resta dalla 2.0.7: In Taglia e unisci audio/video, con un video e un audio in elenco, Invio sul pulsante Audio sul video, o un clic, apre le scelte: Sostituisci (come nella 2.0.6) oppure Mix con volumi da 0 a 200 percento, in modo pulito. Due caselle indipendenti, Tutto il video e Tutto l'audio: Spazio sulla casella, o un clic, le accende o le spegne. Se una casella è spenta, subito sotto ci sono ore, minuti e secondi di quel pezzo, regolabili con le frecce su e giù. A fine lavoro, a schermo e a voce, dice le durate del video e dell'audio scelti e del risultato. Il file si chiama nomevideo-con-audio-nomeaudio. Il file di partenza resta com'è. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.7: In Taglia e unisci audio/video, Spazio sull'elenco di lavoro o sui Fatti ascolta il pezzo; Spazio di nuovo mette in pausa e dice l'orario a schermo e a voce; Spazio ancora riparte da lì. Mentre suona o in pausa, freccia destra e sinistra avanti e indietro di 5 secondi; mentre suona, freccia su e giù regolano il volume fino a 200 percento, senza strappi. Ogni file ricorda punto e volume finché la finestra resta aperta. Spazio sulla casella Ascolto solo i primi 20 secondi, o un clic, oppure Alt+S, accende o spegne l'anteprima corta; disattivata, si ascolta tutto il pezzo. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.6: Con Ctrl+Alt+V, o Descrivi da URL, se il post o la pagina ha un video e anche immagini, RTAD riconosce entrambi. Si apre la descrizione dell'immagine come prima. L'indirizzo resta in elenco con lo scarico, come per YouTube: dopo, il menu del tasto applicazioni o del tasto destro ha tutte le voci, compreso Audio/video e Tutto sull'audio/video. Non si apre da solo l'hub. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.6: In Taglia e unisci audio/video, con un video e un audio in elenco, Invio sul pulsante Audio sul video, o un clic, scrive un video nuovo con quell'audio al posto di quello del video (sostituzione). Utile anche se il video è muto. Una copertina dentro un mp3 non conta come video. Il file di partenza resta com'è. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.6: In Taglia e unisci audio/video, Spazio sull'elenco di lavoro o sui Fatti ascolta il pezzo; se sta già suonando, Spazio di nuovo ferma. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro, come prima. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.5: Con Ctrl+Alt+V, o Descrivi da URL, su una pagina qualsiasi con più immagini appare l'elenco con una casella accanto a ciascuna. Spazio sulla casella Nascondi icone piccole, o un clic, la spegne e mostra anche le icone; se è accesa, le lascia fuori. Spazio sulla casella di ciascuna immagine, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra: ogni foto ha il suo report in una finestra a parte. Alt+Tab passa da una all'altra. Invio sul pulsante Solo la prima, o un clic, prende solo la prima. Se la pagina consegna titolo o commento, il nome del file usa quel testo; con più foto si aggiunge 1, 2, 3… I post con più immagini restano come nella 2.0.3. Vale nella Standalone e nell'Add-on. Il navigatore dell'Add-on resta per la figura sotto il focus.
• Resta dalla 2.0.4: Salva immagine e le descrizioni da post: se la pagina consegna il testo del post, il nome del file usa quel testo il più lungo possibile, fino a circa 240 caratteri, come già per i video. Prima era un pezzo breve a 80. Se nel testo c'è un URL insieme alle parole, può restare. Un testo che è solo un indirizzo non diventa il nome. Con più foto dello stesso post restano 1, 2, 3 o 4. Vale nella Standalone e nell'Add-on.
• Dopo Salva video o Salva audio, Taglia e unisci, o Converti, dal risultato usano il file già salvato: stessa cartella e stesso titolo, non il file temporaneo in Temp. Sul report, Invio sul pulsante Taglia e unisci, o un clic, oppure Invio sul pulsante Converti, o un clic, apre quella finestra sul file salvato. Il file tagliato si chiama titolo-taglio. Se il risultato resta in Temp, Stato e Fatti dicono il percorso intero.
• Unione audio o video: con due file, Invio sul pulsante Unisci, o un clic, scrive nome1-unione-nome2. Se i titoli sono lunghi, resta il principio di entrambi. Da tre file in su: i primi due nomi e e-N. Se il nome c'è già, si aggiunge -2. Il file di partenza resta com'è.
• Nella Standalone installata, l'Installer mette il collegamento in Invia a (shell:sendto). Punta all'exe installato e segue gli aggiornamenti. Non è la copia dell'exe intero. Portable e Add-on: niente Invia a automatico.
• Resta dalla 2.0.3: Con Ctrl+Alt+V, o Descrivi da URL, se il post ha più immagini (su X fino a quattro), appare l'elenco con una casella accanto a ciascuna, tutte accese. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra: ogni foto ha il suo report in una finestra a parte. Alt+Tab passa da una all'altra; sul titolo si sente «Descrizione immagine (2 di 4)». Invio sul pulsante Solo la prima, o un clic, prende solo la prima. Il nome del file resta il testo del post; con più foto si aggiunge 1, 2, 3 o 4. Vale nella Standalone e nell'Add-on. Il navigatore dell'Add-on resta per la figura sotto il focus.
• Resta dalla 2.0.2: Salva immagine, se la pagina consegna il testo del post, propone il testo del post come nome del file. Invio sul pulsante Salva immagine, o un clic, salva con quel nome. Se la pagina non consegna il testo, il nome resta quello di oggi. Il testo disegnato dentro la foto resta fuori. Con Ctrl+Alt+V, o Descrivi da URL, puoi incollare l'indirizzo del post oppure l'indirizzo della foto: con il post, il nome è il commento; con solo la foto, se l'hai già descritta con la pagina, il nome resta quello del post. Vale per X e per le altre pagine che consegnano il commento, nella Standalone e nell'Add-on.
• Resta dalla 2.0.2: Le chat di Gemini, i punti di lettura e i profili di ricerca della Standalone e dell'Add-on stanno nella cartella comune %AppData%\\Roaming\\RTAD. Portable, Installer e Add-on leggono la stessa cartella. Se la stessa conversazione è stata cambiata in tutte e due, a schermo e a voce: «Questa conversazione è stata cambiata anche nell'altra copia. Non l'ho sovrascritta. Restano tutte e due.» Se all'avvio le due copie erano diverse, a schermo e a voce: «Due copie di una conversazione sono diverse. Le tengo tutte e due. Non ne ho sovrascritta una.»
• Resta dalla 2.0.1: Taglia e unisci immagini: l'anteprima è più alta, così la foto si vede meglio mentre si lavora. Il file scritto resta a misura intera: una foto 900 per 900 resta 900 per 900. Invio sul pulsante Un quarto a destra, o un clic, gira l'immagine di un quarto verso destra. Invio sul pulsante Un quarto a sinistra, o un clic, la gira dall'altra parte. Invio sul pulsante Mezzo giro, o un clic, la capovolge. Il file di partenza resta com'è. Invio sul pulsante Esegui, o un clic, scrive il file nuovo: si chiama nome-giro-un-quarto-a-destra, nome-giro-un-quarto-a-sinistra o nome-giro-mezzo-giro. Il file unito si chiama Unito-uno-sotto-l-altro oppure Unito-uno-accanto-all-altro. Se il nome c'è già, si aggiunge -2. Dall'elenco, Alt e la lettera: B un quarto a destra, J un quarto a sinistra, N mezzo giro. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su un'immagine c'è Taglia e unisci; su un audio o un video ci sono Taglia e unisci e Converti. Invio sulla voce, o un clic, apre la finestra con quel file già in elenco. L'Add-on non aggiunge voci in Esplora file. Nella cronologia di Gemini, Invio sul pulsante Rinomina, o un clic, dà un nome nuovo alla conversazione. Il contenuto resta com'è. Vale nella Standalone e nell'Add-on.
• Resta dalla 2.0.0: Strumenti, Taglia e unisci audio/video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Taglia e unisci. Invio sul pulsante Aggiungi, o un clic, mette i file in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. L'ordine dell'elenco è l'ordine del risultato. Invio sul pulsante Sposta su o Sposta giù, o un clic, cambia l'ordine. Invio o doppio clic su una riga ascolta quel pezzo. Un clic solo seleziona la riga. Due numeri, 1:20, sono un minuto e 20 secondi. Tre numeri, 01:20:50, sono un'ora, 20 minuti e 50 secondi. Se scrivi solo la Fine, il tratto parte dall'inizio. Se scrivi solo l'Inizio, il tratto arriva fino alla fine del file. Il file unito si chiama nome1-unione-nome2. Da tre file in su: i primi due e e-N. Se il nome c'è già, si aggiunge -2. Lo Stato, la barra di stato e Fatti dicono la stessa frase, con il nome di ogni file. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi, K Aggiungi cartella, S Sposta su, G Sposta giù, M Rimuovi, C Ascolta, F Ferma, T Tieni, O Togli, L Altro tratto, E Esegui, U Unisci. Invio sul pulsante Tieni da qui a qui, o un clic, tiene quel tratto. Invio sul pulsante Togli questo tratto, o un clic, toglie quel tratto e tiene il prima e il dopo. Invio sul pulsante Ferma, o un clic, ferma l'ascolto o il lavoro. Invio sul pulsante Altro tratto, o un clic, aggiunge quel tratto senza cambiare la riga. Con un file solo, Invio sul pulsante Esegui, o un clic, taglia la riga selezionata e scrive un file nuovo. Con almeno due file, Invio sul pulsante Unisci, o un clic, unisce l'elenco: il file intero, oppure il tratto già scelto. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Un clic solo seleziona la riga. Il file di partenza resta com'è. Se i file non sono uguali, a schermo e a voce: «I file non sono uguali: li converto, ci vuole più tempo.» Se manca ffmpeg: «Per questo formato serve ffmpeg». A schermo e a voce: «Creato nome, durata, nella stessa cartella.»
• Resta dalla 2.0.0: Strumenti, Taglia e unisci immagini. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un'immagine: Taglia e unisci. Invio sul pulsante Aggiungi file, o un clic, mette le immagini in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette le immagini di quella cartella. Le cartelle dentro non si aprono. L'ordine dell'elenco è l'ordine del risultato. Invio sul pulsante Sposta su o Sposta giù, o un clic, cambia l'ordine. Invio o doppio clic su una riga dice quel taglio. Un clic solo seleziona la riga. I quattro numeri sono sinistra, alto, larghezza e altezza. Invio sul pulsante Metà sinistra, Metà destra, Metà sopra, Metà sotto o Centro, o un clic, scrive quei numeri e li tiene sulla riga. Col mouse, trascina un rettangolo sull'immagine: al rilascio i quattro numeri si riempiono e il taglio è sulla riga. Invio sul pulsante Tieni questo taglio, o un clic, tiene i quattro numeri sulla riga selezionata. Invio sul pulsante Esegui, o un clic, scrive il taglio di quella riga. Il file si chiama nome-taglio, poi nome-taglio-2. Con almeno due immagini, Invio sul pulsante Uno sotto l'altro, o un clic, le mette una sotto l'altra. Invio sul pulsante Uno accanto all'altro, o un clic, le mette una accanto all'altra. Si unisce l'immagine intera, oppure il taglio già scelto. Il file unito si chiama nome1-unione-nome2. Da tre file in su: i primi due e e-N. Se il nome c'è già, si aggiunge -2. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi file, K Aggiungi cartella, S Sposta su, G Sposta giù, M Rimuovi, I metà sinistra, D metà destra, P metà sopra, O metà sotto, C centro, T tieni questo taglio, E esegui, V uno sotto l'altro, Q uno accanto all'altro. Il file di partenza resta com'è. A schermo e a voce: «Creato nome, nella stessa cartella.»
• Resta dalla 2.0.0: Strumenti, Converti audio e video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Converti. Invio sul pulsante Aggiungi file, o un clic, mette i file in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. In lettura entrano anche M4B, AIFF, MKA, FLV, MTS e M2TS. Invio o doppio clic su una riga dice quel file. Un clic solo seleziona la riga. Nell'elenco Formato, freccia su e freccia giù scelgono: MP3, M4A, WAV, FLAC, OGG, Opus, WMA, MP4 e MKV. Vale per Converti la riga e per Converti tutti. Invio sul pulsante Converti la riga, o un clic, scrive il file selezionato. Invio sul pulsante Converti tutti, o un clic, scrive ogni riga. Da un video a un formato audio si tiene solo l'audio. Un audio non diventa un video. Il file di partenza resta com'è. Il file nuovo sta nella stessa cartella, con la nuova estensione. Se il nome c'è già, si chiama nome-2. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Un clic solo seleziona la riga. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi file, K Aggiungi cartella, M Rimuovi, C Converti la riga, T Converti tutti, F Ferma. Invio sul pulsante Ferma, o un clic, ferma il lavoro. A schermo e a voce: «Creato nome, durata, nella stessa cartella.» Se manca ffmpeg: «Per questo formato serve ffmpeg».
• Resta dalla 1.9.10: Ctrl+E, oppure Invio sul pulsante Esporta Risultati, o un clic, apre la finestra. Spazio sulla casella, o un clic, sceglie il formato: testo, pagina web, tabella. Puoi accenderne più di una. Invio sul pulsante Esporta, o un clic, scrive tutti i file scelti, con lo stesso nome, nella cartella. Invio sul pulsante Sfoglia cartella, o un clic, cambia la cartella. Nella Standalone, con la voce di RTAD accesa, Salva e Sfoglia sono finestre di RTAD. Con la voce di RTAD spenta, sono le finestre di Windows, come nell'Add-on: le legge NVDA. La cartella proposta è quella da cui hai preso i file. La ricerca successiva non rilegge quei file di risultati: in elenco restano i documenti. Se quei file ci sono già, una domanda ha tre pulsanti. Invio sul pulsante Sì a tutti, o un clic, li sostituisce. Invio sul pulsante No a tutti, o un clic, torna alla finestra. A schermo e a voce: «Niente è stato scritto. I file già presenti restano.» Invio sul pulsante Scegli uno per uno, o un clic, chiede per ogni file: Invio sul pulsante Sì, o un clic, lo sostituisce; Invio sul pulsante No, o un clic, lo lascia. Esc annulla. Con la voce di RTAD, sull'elenco si sente il posto, per esempio «1 di 65». Su un pulsante si sente la parola Pulsante. Con la voce di RTAD, Ctrl+E dice «Esporta risultati, finestra di dialogo». La tabella si apre in Excel con lettere e simboli al loro posto. Esc annulla. A schermo e a voce: «Esportati 3 file: testo, pagina web e tabella. Cartella: nome.»
• Nell'Add-on, se la finestra di ricerca è ridotta a icona, Alt+Tab la riapre e il focus torna sul campo.
• Resta dalla 1.9.9, con la voce di RTAD accesa: Nella Standalone, Salva e Sfoglia sono finestre di RTAD, al posto di quelle di Windows. L'elenco Unità scorre solo i dischi, con freccia su e freccia giù oppure con la lettera iniziale. Invio o un doppio clic apre il disco e il focus resta su quell'elenco. Tab mostra solo le cartelle di quel disco: la lettera iniziale porta alla cartella, Invio o un doppio clic la apre. Shift+Tab torna all'elenco delle unità. I file della cartella aperta sono i più recenti in cima: Home va al primo, la lettera iniziale porta al file, Invio o un doppio clic lo sceglie. Il tipo di file si sente col nome prima: Immagini casella combinata. Freccia giù cambia. Alt+freccia giù apre l'elenco e le frecce restano sui tipi. Su Solo Audio e Video, il campo in cui incollare l'URL si apre dopo 4 secondi: se prima scegli un altro tipo, non si apre. Invio sul filtro già su Audio e Video lo apre subito. Invio sul pulsante Indietro, o un clic, oppure Alt+freccia sinistra, torna al percorso precedente. Invio sul pulsante Apri, Salva o Seleziona, o un clic, conferma. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Con la voce di RTAD le dice RTAD. Con NVDA acceso e la voce di RTAD spenta, le dice NVDA. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows. I 4 secondi su Solo Audio e Video ci sono anche lì: Freccia su o freccia giù, prima, sceglie un altro tipo e il campo non si apre. Invio sul filtro già su Audio e Video lo apre subito.
• Nella Standalone, Alt+P e la lettera S dicono lo stato per intero, anche con «Pronuncia i tasti di spostamento» acceso: il nome del tasto non copre la frase. Dopo una copia, la frase resta circa 2 secondi, a schermo e a voce, poi la barra torna alla riga della ricerca. S, F8 e Alt+P rileggono quella riga. Nell'Add-on la lettera S e Alt+P restano come nella 1.9.8.
• Nella Standalone, se esci con Alt+Tab, la voce dice «Non sei nel programma?». Quando torni e rilasci Alt, già sulla finestra di ricerca, dice il controllo, per esempio Elenco. Se ti fermi sul lettore, quello resta davanti. La casella Stato riprende la riga di prima: il download, la ricerca o l'ultimo esito. Se Alt+Tab si ferma sull'Add-on aperto accanto, dice «Add-on di NVDA, versione» e il numero di quella finestra. Nell'Add-on, se la finestra di ricerca resta aperta e ferma per alcuni minuti, al ritorno con Alt+Tab il focus torna su un campo.
• Nella Standalone, Invio su un risultato, o un doppio clic, resta nel programma quando RTAD può aprirlo. Un documento: «Apro «nome» nel lettore di Ricerca Testuale. La voce resta qui.» Se c'è un numero di riga, il cursore va lì. Un'immagine: «Apro «nome» in Tutto sull'immagine. La voce di RTAD resta in questa finestra.» Se accanto al testo c'è un video, la domanda dice Apri testo, che resta nel lettore, oppure Apri nel lettore di Windows, che fa partire il video: da lì segue NVDA. Esc chiude la domanda. Nell'Add-on, Invio apre il file come prima: l'editor, Word, il lettore di Windows, e NVDA segue quella finestra. Se accanto al testo c'è un video, la domanda dice Apri testo, che apre il testo come prima, oppure Apri nel lettore di Windows, che fa partire il video: da lì segue NVDA. Esc chiude la domanda.
• Nella Standalone, Apri cartella apre i file in RTAD: «Cartella di «nome». I file sono nell'elenco Elementi, i più recenti in cima. Freccia su e freccia giù scorrono. Invio o un doppio clic apre il file. Esc o Annulla torna ai risultati. La voce resta qui.» Nell'Add-on, Apri Cartella Contenitore apre Esplora file, come prima.
• Nella Standalone, Ordinamento è una voce del menu. Invio sulla voce, o un clic, apre l'elenco: Dal più recente, Dal meno recente, Alfabeticamente (A-Z). «Ordinamento dei risultati. Freccia su e freccia giù scelgono. Invio o un doppio clic applica. Esc chiude.» Nell'Add-on, Ordinamento Risultati resta il sottomenù di prima: lo legge NVDA.
• Resta dalla 1.9.8: In «Tutto sull'audio/video», Spazio sulla casella «Usa il login del browser», o un clic, la accende. All'avvio, Invio o un clic su «Autorizza» legge i cookie, solo per questo download. I cookie restano sul tuo PC. Su Windows la chiave di Edge, Chrome, Brave, Opera e Vivaldi spesso non si decifra, anche a programma chiuso. Firefox, se è aperto e sei entrato nel sito, si legge con la finestra aperta. Se il sito consegna video e audio separati, ffmpeg li unisce. Un flusso con protezione DRM resta non scaricabile: Netflix, Sky, DAZN, Prime e gli altri con Widevine, PlayReady o FairPlay restano chiusi. Se lo scarico di un video da YouTube, o da un altro sito, dice «Download non riuscito», Spazio sulla casella «Usa il login del browser», o un clic, la accende, poi si riprova. All'avvio, Invio o un clic su «Autorizza». Succede più spesso su YouTube, meno sugli altri siti. I cookie restano sul tuo PC.
• Una pagina audio di RaiPlay Sound, come il GR1, porta al file e lo mette in elenco. Il file resta nel formato consegnato da Rai, anche se il nome finisce in .mp4 e dentro c'è solo l'audio. A schermo e a voce si dice che è l'audio.
• Resta dalla 1.9.7: In «Tutto sull'audio/video», il riassunto breve è già scelto.
  Freccia giù, o un clic, passa alla descrizione dettagliata:
  in cima resta il riassunto e sotto il racconto scena per scena,
  una sola richiesta a Gemini. I timestamp del racconto sono spenti.
  Spazio sulla casella, o un clic, li accende. Se accesi, avanzano
  con le scene, sullo stesso orologio del video.
  Solo ciò che si vede o si sente. A schermo e a voce.
  Su una pagina che tiene video e audio separati, per esempio RaiPlay,
  si scaricano entrambi e ffmpeg li unisce.
  Il file scaricato da un indirizzo resta in vista nell'elenco.
  Insert+Tab dice quella riga, senza «invisibile» e senza «fuori schermo».
• Resta dalla 1.9.6: Nella Standalone, menu Voce, «Solo la voce di questo programma»:
  Ctrl+Shift+S, oppure Invio sulla voce, o un clic, accende o spegne la modalità. Tab e Shift li dice la voce in uso.
  Dentro RTAD questa voce dice anche dove sei: la casella, il pulsante,
  la riga dell'elenco con le frecce, la casella combinata, la voce di menu, e il simbolo che scrivi. Con Alt e le frecce dice il menu: Menu File, Menu Segnalibri, Menu Cronologia, Menu Profili, Menu Voce, Menu Strumenti, Menu Aiuto. «Pronuncia i tasti di spostamento» è spento. Invio sulla voce, o un clic, lo accende: allora dice anche Tab, Shift Tab, Shift, Control, Control A, Alt, le frecce, Inizio, Fine, Pagina su, Pagina giù, Insert, Canc, Backspace, Esc, Invio, i tasti da F1 a F12, e il tastierino numerico. Blocca maiuscole e Num Lock dicono attivato o disattivato. Se esci con Alt+Tab, o con un clic fuori dalla finestra, oppure un comando apre un'altra finestra, la voce dice: Non sei nel programma? Tieni premuto Alt e premi Tab: lo ripete a ogni finestra. Quando Tab torna sul programma, dice dove eri. Lo ripete anche a ogni clic fuori, finché non torni. Stampa schermo, Blocco scorrimento e Pausa si dicono se arrivano al programma. Stampa schermo spesso resta a Windows. Con le frecce sul menu, insieme al nome dice la scorciatoia scritta accanto. Invio sulla voce, o un clic, esegue quel comando. F8, oppure menu Voce, Dove sei: Invio sulla voce, o un clic. Dice la finestra in primo piano e il controllo: pulsante, campo di testo, elenco. «Pronuncia le lettere mentre scrivi» è spento. Invio sulla voce, o un clic, lo accende. I simboli si dicono lo stesso: punto, virgola, punto interrogativo.
  Se NVDA è acceso, spegni il sintetizzatore con NVDA+S, altrimenti senti due voci. Se la spegni con Ctrl+Shift+S, oppure Invio sulla voce, o un clic, Spazio, F4 e gli esiti li dice NVDA. F7, oppure Invio sulla voce, o un clic, mette in pausa la voce di RTAD: quelle frasi le dice NVDA. F7 di nuovo, oppure Invio sulla voce, o un clic, la riaccende.
  Le domande del programma, come Sì e No e le copie sul PC, le dice questa voce: il testo, i pulsanti, e su quale sei. Se la finestra è già aperta, Ctrl+Shift+S accende la voce e legge la domanda. Invio sul pulsante, o un clic, risponde. Tab passa all'altro. Esc chiude e viene detto. Nel menu del tasto applicazioni, insieme al nome dice il posto, per esempio 1 di 15. Esc, uscendo da un menu, viene detto. Nella Standalone, Salva e Sfoglia sono finestre di RTAD, dall'elenco Unità. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows.
  L'Add-on resta sulla voce di NVDA.
• Nella Standalone, menu Voce, «Scegli voce»: Invio sulla voce, o un clic,
  oppure Ctrl+Shift+V, apre l'elenco. Ci sono le voci di Windows (OneCore)
  e quelle già registrate come SAPI. Invio sul pulsante OK, o un clic,
  imposta la voce. Doppio clic sulla riga fa la stessa cosa.
  Un clic solo seleziona la riga. Velocità e tono del menu valgono
  anche per le voci di Windows. L'Add-on resta sulla voce di NVDA.
• Resta dalla 1.9.5: La ricerca, se incontra un DVD video (VIDEO_TS), lo dice a schermo e a voce:
  «La ricerca ha incontrato un DVD video (VIDEO_TS).
  RTAD cerca i file dati sul disco (mp3, pdf, foto), non copia il film.»
  I file dati nelle altre cartelle restano.
• La conversazione di Gemini usa il nome del file già salvato.
  Salva conversazione propone quello stesso nome.
  Invio sul pulsante, e un clic.
• Salva Immagine sull'elenco ricorda l'ultima cartella,
  la stessa della finestra di analisi.
  Invio sul pulsante, e un clic.
• Nella Standalone, aprendo Salva video o Salva immagine, a volte il nome
  non viene letto subito. Tab e poi Shift+Tab lo legge sempre:
  la voce si riattiva. Salva testo di solito lo legge da solo.
  Nell'Add-on il nome si sente subito.
• Nel menu Aiuto, «Apri le guide»: Invio sulla voce, o un clic,
  apre le guide sul web, la pagina con i due link.
  L'indirizzo è
  https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/
• Resta dalla 1.9.4: In Word, Invio o doppio clic su un link interno va a quel titolo, qui.
  A schermo e a voce: «Titolo “nome”, qui nel testo.»
  Se il titolo non c'è: «Il titolo di destinazione non c'è.»
  Un clic solo seleziona la riga.
• In un file ODT, Leggi documento mostra i titoli e i link, come in Word.
  Invio o doppio clic su un titolo del sommario, o su un link interno,
  va a quel titolo, qui. Un clic solo seleziona la riga.
  Un sito web si apre fuori.
• Salva immagine, se la pagina consegna il testo del post, propone il testo del post il più lungo possibile, fino a circa 240 caratteri. Se non lo consegna, propone il nome della pagina, il più lungo che Windows accetta. Con Ctrl+Alt+V, o Descrivi da URL, l'indirizzo del post oppure l'indirizzo della foto: con il post, il nome è il commento; con solo la foto, se l'hai già descritta con la pagina, il nome resta quello del post. Salva audio o Salva video propone il nome della pagina, il più lungo che Windows accetta per un file.
  Se lo cambi, anche solo qualche carattere, Salva testo propone
  lo stesso nome, con .rtad.txt. Invio sul pulsante, e un clic.
• La guida del menu e la guida pratica sono anche sul web,
  lo stesso testo di chi ha il programma, aggiornate a ogni versione.
  L'indirizzo è
  https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/
• Resta dalla 1.9.3: Il corpo HTML di un'e-mail, l'articolo di un feed e una fonte
  della chat si aprono nel lettore di pagina.
  Invio o doppio clic su un'intestazione o su un link
  della stessa pagina va a quel punto, qui.
  Invio su Apri nel browser di Windows apre la pagina anche lì,
  e un clic sullo stesso pulsante.
  Word e PDF restano sul lettore di prima.
• Se l'immagine viene da Internet, la scheda tecnica
  e la descrizione avanzata dicono
  «Indirizzo immagine: https://….».
  Se la pagina è un altro indirizzo, anche «Pagina: https://….».
  Solo un'area dello schermo:
  «Immagine dallo schermo. Un indirizzo non c'è.»
  Invio su Salva immagine, e un clic, tengono la copia.
  A schermo e a voce il punto in cui il file è stato scritto.
• Salva video, o Salva audio se è arrivata solo la traccia,
  tiene il file già scaricato per l'analisi.
  Se video e audio sono due tracce, salva entrambi.
  Invio sul pulsante, e un clic.
  A schermo e a voce il punto in cui il file è stato scritto.
  Un link diretto scrive «Indirizzo file: https://….».
  Su YouTube, X e le altre pagine l'indirizzo temporaneo
  non si scrive. Ogni pagina passa da yt-dlp,
  anche una playlist .m3u8 o .mpd.
  Un contenuto protetto resta non scaricabile.
  Il login del browser, con il consenso, è in questa versione.
• Resta dalla 1.9.2: Leggi documento su un EPUB apre un capitolo nel lettore
  dentro RTAD. A schermo e a voce:
  «Capitolo: titolo. N intestazioni, M link. Passo 1 di 1.»
  Il sommario del libro è nella finestra:
  Invio apre quel capitolo, qui.
  Invio su un'intestazione va a quel punto, qui.
  Invio su un link interno resta nel libro.
  Indietro e Avanti tornano al capitolo di prima.
  Anche Alt+freccia sinistra e Alt+freccia destra.
  Un link http esce nel browser di Windows:
  «Apertura sito web esterno: titolo.»
  Senza intestazioni: «Nessuna intestazione in questa pagina.»
  Senza link: «Nessun link in questa pagina.»
  Senza sommario: «Nessuna voce di sommario.»
  Word e PDF restano sul lettore di prima.
• Leggi documento su una pagina HTML, o su un indirizzo
  Internet già scaricato come pagina, apre il lettore
  dentro RTAD. A schermo e a voce:
  «Pagina: titolo. N intestazioni, M link. Passo 1 di 1.»
  Invio su un'intestazione va a quel punto, qui.
  Invio su un link della stessa pagina va a quel punto.
  Invio su un link di un altro sito apre quella pagina, qui.
  Indietro e Avanti tornano al punto di prima:
  un'altra intestazione della stessa pagina, o un altro sito.
  Anche Alt+freccia sinistra e Alt+freccia destra.
  «Apri nel browser di Windows» apre il link selezionato.
  Per un'intestazione, prima Invio nel lettore, poi lo stesso pulsante:
  il browser si apre su quel punto. Invio resta nel lettore.
  Senza intestazioni: «Nessuna intestazione in questa pagina.»
  Senza link: «Nessun link in questa pagina.»
  Word e PDF restano sul lettore di prima.
• Nelle guide, il procedimento per FFmpeg (un file già
  sul computer), per yt-dlp (un indirizzo Internet)
  e per i crediti prepagati di Gemini.
• Resta dalla 1.9.0: Chiedi a Gemini… su ogni risultato che ha un file,
  un messaggio o un estratto: anche un messaggio dentro
  una casella Thunderbird, un .eml, un vecchio .doc,
  uno zip, un feed. In chat, a schermo e a voce:
  «Punto della ricerca: … Estratto: …».
  Gemini riceve lo stesso punto.
  Un messaggio della casella è una chat sua,
  non tutta la casella. Un allegato PDF già estratto
  apre la chat su quel PDF.
  Una riga che è solo un indirizzo dice, a schermo e a voce:
  «Questa riga è solo un indirizzo. Aprilo nel browser.»
  Senza la chiave resta:
  «Per conversare con Gemini serve la chiave personale, da Strumenti.»
• Ctrl+H e Ctrl+Shift+H ricordano fino a 200 testi
  e 200 percorsi. L'ultimo usato sta in cima.
  I venti già salvati restano: il ventunesimo si aggiunge
  quando cerchi o scegli un percorso nuovo.
• Ctrl+Alt+V, se negli Appunti non c'è un file,
  prende il testo di un messaggio, lo mette in elenco
  e lo apre nel lettore di pagina.
  A schermo e a voce:
  «Messaggio incollato. È in elenco: titolo.
  Si apre ora. Invio o doppio clic sulla riga lo riapre.»
  Da lì, Chiedi a Gemini.
  Un file .eml copiato o trascinato resta un file, come gli altri:
  «Il file è in elenco: nome. Da qui puoi fare altre operazioni.»
  Poi chiede: «Apri ora questo messaggio nel lettore di pagina?»
  Invio sul pulsante Sì, oppure un clic.
  Se il messaggio non ha un corpo HTML resta il lettore della posta.
  La stessa voce sta nel menu del tasto destro, o del tasto applicazioni:
  «Apri nel lettore di pagina». Invio sulla voce, oppure un clic.
• Resta dalla 1.8.9. Confronta file…: da due a dodici file, in Strumenti
  e nel menu del risultato. Confronta, senza chiave,
  mostra e dice solo le parti diverse, con il nome
  del file davanti. Le parti uguali non si rileggono.
• In cima a ogni file, solo se non coincidono in tutti:
  tipo, dimensione, ultima modifica e, per un audio
  o un video, la durata. Se sono uguali, quelle righe
  non si rileggono. Non si mescolano alle frasi del testo.
• Alt+A aggiunge, anche se sei sull'elenco.
  Alt+L toglie il file sotto il cursore, anche mentre
  ne aggiungi altri. Canc sull'elenco fa lo stesso.
  Sulla finestra principale Alt+L resta la chiave Google.
• Nella scelta i più recenti sono in cima. Ogni riga dice
  nome, data, tipo e dimensione. Il primo è già selezionato.
  Shift+freccia giù prende un gruppo di fila.
  Control+freccia salta, e quelli già presi restano.
  Poi di nuovo Shift+freccia giù: un altro gruppo,
  senza perdere i primi.
  Control+Spazio aggiunge o toglie un file solo.
  Il numero che senti è il totale. Invio conferma.
  Alt+C cambia cartella. La finestra di Windows resta.
• Sotto, i file già nel confronto: Alt+L ne toglie uno
  prima di Invio. Puoi anche confermare solo una rimozione.
  Senza file, la riga selezionata dice
  «Nessun file nel confronto.»
  Con meno di due: «Servono almeno due file.»
  Mentre lavora: «Confronto in corso. Attendere.»
• La stessa lista, con la scritta «Allegati», è nella
  scelta di Gemini. Alt+L toglie un allegato prima di Invio.
  Senza allegati: «Nessun allegato presente.»
  Sulla conversazione, Alt+L toglie ancora un allegato
  già messo, prima della domanda.
• Chiedi a Gemini spiega quelle differenze, non i file interi.
  Senza la chiave il confronto resta, a schermo e a voce:
  «Per conversare con Gemini serve la chiave personale, da Strumenti.»
  Se non hai ancora confrontato: «Prima fai Confronta.»
• Copia e Salva testo. Salva propone un nome con i file confrontati, nella cartella del primo file: Confronto-nome1-e-nome2. Da tre file in su restano i primi due nomi e si aggiunge e-N. Se i nomi sono lunghi, resta il principio di entrambi. Se quel nome c'è già, si aggiunge (1).
  Un nome che finisce con .chat.txt diventa
  nome (1).chat.txt, non nome.chat (1).txt.
  Lo stesso nome libero vale quando salvi una chat.
• Il confronto legge il testo dei documenti: PDF, Word,
  ODT, Excel, EPUB, HTML e file di testo.
  Un'immagine si legge con l'OCR già scelto.
  Invio sul pulsante Confronta, o un clic, confronta quel testo.
  Se non ci sono lettere, a schermo e a voce: «Nessun testo letto.»
  Un audio o un video si trascrive e poi si confrontano le frasi.
  Se accanto al file c'è già la trascrizione, si usa quella.
  Se Whisper è già sul PC, si usa quello.
  Se c'è la chiave Gemini, a schermo e a voce:
  «Trascrizione con Gemini di nome. Attendere.»
  Se non c'è né Whisper né la chiave:
  «Per confrontare il parlato serve Whisper sul PC, oppure la chiave Gemini, da Strumenti.»
  Su quel file: «Nessun parlato letto.»
  La durata compare solo se tra i file c'è un audio
  o un video, e solo se non è la stessa per tutti.
• Un PDF firmato con DocuSign si legge: ogni font trova
  la sua tabella anche se il collegamento sta in uno
  stream compresso. Il sommario dice «Spett.le» e «PREMESSO».
  Virgolette, «sub-licenze» e «proporVi» restano a posto.
  «trascriv iamo» resta con lo spazio: toglierlo
  incollerebbe parole vere in altri file.
• Resta dalla 1.8.8: la scheda di un video dice durata,
  larghezza e altezza, anche se l'indice sta in fondo.
  Il glossario, se è acceso, corregge un .rtad.txt
  prima di leggerlo. Una pagina HTML si sente come testo.
  Un indirizzo Internet nel percorso entra in elenco.
• Resta dalla 1.8.7: nel lettore, Control+B aggiunge un punto dove sei arrivato.
  Puoi segnarne quanti vuoi: il precedente resta.
  Chiudi e riapri: torni sull'ultimo, a schermo e a voce.
  Se è uno solo: «Segnalibro di lettura: ripreso da qui.»
  Se sono di più: «Segnalibro di lettura 2 di 3: ripreso da qui.»
  L'elenco «Punti di lettura» li mostra in ordine nel libro.
  Frecce e Invio scelgono quello che vuoi.
  Control+Shift+B torna all'ultimo.
  «Elimina punto di lettura» toglie quello selezionato nell'elenco.
  Non è il Segnalibro Ctrl+D, che salva un percorso di ricerca.
  Standalone e Add-on tengono ciascuno i propri punti.
  Vale per ogni documento aperto con «Leggi documento»:
  anche txt, md, html, csv, log, rtf, odt, Excel e un .rtad.txt.
  Un file aperto con Notepad o con il lettore PDF di Windows
  usa i segnalibri di quel programma.
• In un PDF, se l'ultima cifra di un anno è disegnata a parte,
  202 7 torna 2027. Lo stesso per un importo come 2,8.
• Nei libri EPUB, i codici strani come &#232; diventano lettere e segni.
  Li senti nel lettore e li trovi nel testo copiato.
• Sull'elenco, «Copia testo del documento» copia il libro intero:
  prima il sommario e i link, poi i capitoli.
  «Copia Testo pulito» e «Copia OCR completo» servono alle immagini,
  non al libro. «Leggi documento» su un EPUB apre un capitolo.
  Su Word e PDF resta il lettore di prima.
  È la stessa lettura che parte da Esplora file.
• Se apri un file o una cartella da Esplora file, anche a programma
  chiuso, restano in elenco. A schermo e a voce:
  «Il file è in elenco: nome. Da qui puoi fare altre operazioni.»
• Dopo l'installazione del programma Windows, Apri con può proporre
  Ricerca Testuale. Se lo scegli, si apre solo questo programma:
  il file va in elenco e un documento si apre nel lettore.
  Non si apre anche Notepad, Word o il lettore PDF.
  Il doppio clic resta al programma di sempre.
  In Apri con, «Solo una volta» vale per quel file.
  «Sempre» lo associa a quell'estensione, per esempio i txt o i PDF.
  Per tornare indietro: tasto destro sul file, Proprietà, Cambia,
  oppure Impostazioni di Windows, App, App predefinite.
  Dal lettore, «Apri file esterno» apre il programma di sempre,
  quando vuoi confrontare.
  Su un audio o un video analizza, non lo riproduce.
• Invia a, nella Standalone installata. L'Installer mette da solo il collegamento .lnk in Invia a (shell:sendto), la stessa cartella di AppData, Roaming, Microsoft, Windows, SendTo. Punta all'exe installato e segue gli aggiornamenti. Non è la copia dell'exe intero: quella è ferma a una versione e pesa quanto il programma. Se c'era l'exe intero, cancellalo e lascia il .lnk. Su un file, tasto destro o tasto Applicazioni, Invia a, Ricerca Testuale Accesso Digitale: il file si apre nel programma. Portable e Add-on: niente Invia a automatico. Se serve a mano: Tasto Windows e R, scrivi shell:sendto, Invio; dal Desktop, sul collegamento del programma, Ctrl+C; nella cartella Invia a, Ctrl+V. Nella Standalone installata, Invia a ha Registratore RTAD e Registratore video RTAD. In Esplora file, sul vuoto del desktop o di una cartella, e sul tasto destro di una cartella: Registra con RTAD, e Registra video con RTAD. Invio sulla voce, o un clic, apre quel registratore. Il disco non ha queste voci. Portable e Add-on: niente menu di Esplora file automatico.
• Resta dalla 1.8.6: puoi trascrivere un audio o un video sul tuo PC, anche senza
  chiave Gemini. Nell'analisi accendi «Trascrizione parlato» e poi
  «Sul mio PC (Whisper)». È spento finché non lo accendi.
• Al primo uso scarica il modello. Lo senti e lo leggi.
  Un file fino a 20 minuti. In una cartella, fino a 5 file.
  Se sono di più: «Whisper: 5 file su N. Non entrati: …».
• Il testo diventa nome.rtad.txt, se accanto non c'era già.
  Se c'era, resta com'era. Da lì valgono Chiedi a Gemini e Traduci.
• Un secondo avvio mentre lavora interrompe, a voce e a schermo:
  «Interruzione richiesta. Attendi la chiusura.»
• Se la prima riga inizia con «Per questo formato serve ffmpeg»,
  il file è già sul computer: paragrafo 12.
  Se inizia con «yt-dlp non trovato» o «serve yt-dlp nel PATH»,
  è un link Internet: paragrafo 13.
• Resta dalla 1.8.5: puoi tradurre il testo che hai già davanti: la trascrizione
  di un video, un resoconto .rtad.txt, il testo di un documento
  nel lettore. Pulsante «Traduci» (Alt+U).
• L'originale resta. La traduzione si aggiunge sotto.
  Nel video restano i timestamp, come [00:43].
• Scegli la lingua di arrivo. L'italiano è già selezionato.
  La lingua di partenza la riconosce Gemini. Si usa la chiave
  Gemini che hai già: non serve un secondo traduttore.
• Un testo lungo va a pezzi, fino alla fine. A schermo e a voce
  senti a che punto è. Alla fine: «Traduzione completa.»
  Un secondo clic su Traduci interrompe.
• Non parte da sola. Nell'analisi audio/video c'è la casella
  «Traduci la trascrizione», spenta. Si accende solo se
  chiedi anche la trascrizione.
• Se c'è già una traduzione, chiede: «C'è già una traduzione.
  Vuoi sostituirla?»
• Per un testo lungo usa Traduci, non la domanda in chat
  «traduci tutto»: quella si ferma al limite di una risposta.
• Salva testo, dopo la traduzione, propone un nome e tu puoi cambiarlo.
  Dal video propone lo stesso nome.rtad.txt. Se sovrascrivi,
  l'originale resta nel file e sotto c'è la traduzione.
  Dal resoconto già salvato propone nome.rtad.rtad.txt:
  il primo file resta com'era e accanto ne nasce un altro.
  Puoi anche aggiungere (1) al nome, se vuoi una copia in più.
• Resta dalla 1.8.4: da un resoconto già salvato (il file .rtad.txt) puoi chiedere
  a Gemini senza far rifare l'analisi. Sul risultato: tasto
  Applicazioni, poi Chiedi a Gemini. Nel programma Windows,
  in Esplora file, la stessa voce sul file .rtad.txt.
• Se accanto c'è ancora la foto, il video o il documento
  con lo stesso nome, quello resta il file di partenza.
  Gemini usa il testo già scritto.
• Se quel file non c'è più, la chat resta sul testo salvato
  e lo dice, a voce e a schermo:
  «Il file originale non è più accanto a questo resoconto.
  La conversazione resta sul testo salvato.»
• Un elenco ancora vuoto ha una frase vera, a schermo e in voce.
  Prima di cercare: «Nessuna ricerca avviata.»
  Se il filtro non trova nulla: «Nessun risultato con questo filtro.»
  Se non c'è ancora una fonte: «Ancora nessuna fonte.»
  Se il glossario non ha regole: «Nessuna correzione nel glossario.»
• Nell'Add-on NVDA dice anche quando il percorso è impostato,
  quando un testo è salvato e quando i risultati sono esportati.
• Poi valgono Alt+A, fino a 12 allegati, e Shift+Invio.
• Resta dalla 1.8.3: puoi aprire una conversazione anche senza un file.
  Sulla finestra principale: Alt+Q, oppure Strumenti →
  Nuova conversazione Gemini. Poi scrivi e premi Invio.
• Nella chat, Alt+A apre l'elenco della cartella, i più recenti
  in cima. Ogni riga dice nome, data, tipo e dimensione.
  Su un audio o un video, se ti fermi, senti anche la durata.
  Il primo è già selezionato. Shift+freccia giù prende un gruppo
  di fila. Control+freccia salta, e quelli già presi restano.
  Poi di nuovo Shift+freccia giù: un altro gruppo, senza perdere
  i primi. Control+Spazio aggiunge o toglie un file solo.
  Il numero è il totale, a voce e a schermo.
  Invio allega, fino a 12: immagini, documenti, audio, video e un file .eml.
  Invio sul file .eml, o un clic, lo allega.
  Gemini riceve il testo del messaggio, intestazioni e corpo, come nel lettore.
  Non il MIME grezzo. Se non c'è testo, si dice «non c'è testo da leggere.»
  Non entrano le caselle Thunderbird senza estensione, i file .mbox interi
  e i .msg di Outlook.
  Se qualcuno non entra, la frase dice quanti su quanti, e il motivo.
  Il file da cui nasce la conversazione sta in cima all’elenco
  Allegati: «nome, file di questa conversazione».
  Su un video quella riga dice anche che Gemini, in questa finestra,
  non riceve il video. Quelli aggiunti con Alt+A stanno sotto.
  Se non c’è né il file di partenza né un allegato aggiunto,
  l’elenco dice «Nessun allegato presente».
  Sotto, gli allegati già messi: Alt+L ne toglie uno prima di Invio.
  Sulla conversazione, Alt+L toglie un allegato già messo,
  prima della domanda. Sulla finestra principale Alt+L
  resta la chiave Google.
  Alt+C cambia cartella.
  «Finestra di Windows» resta per le cartelle piccole.
  Puoi aggiungerne altri più tardi. Vale anche se la chat era
  nata da un file: quello di partenza resta.
• Shift+Invio, mentre scrivi la domanda, va a capo e non invia.
  Invio da solo invia.
• Se i crediti prepagati della chiave sono finiti, la frase lo
  dice in italiano: si ricaricano in Google AI Studio.
  In quel caso non si prova un altro modello.
  Il procedimento è al paragrafo 14.
• Resta dalla 1.8.2: se Gemini è occupato su un modello, si prova
  quello dopo. Alt+L chiave Google, Alt+H chiave Gemini,
  Alt+B conversazioni. Alt+G sulla finestra principale apre
  i Segnalibri. «Chiedi a Gemini» sul resoconto resta Alt+G.
• Le conversazioni del programma Windows e quelle dell’Add-on
  restano due elenchi diversi.
• «Conversazioni Gemini» è accanto ad Avvia ricerca (Alt+B).
  Accanto c’è anche «Nuova conversazione» (Alt+Q).
  Sul resoconto o nel lettore: «Chiedi a Gemini» (Alt+G).
• La risposta può distinguere ciò che è nel materiale da un
  approfondimento sul web (la casella è accesa; puoi spegnerla).
• I link non si aprono con Invio sull’elenco. Per aprirne uno:
  Tab fino al pulsante Apri fonte, poi Invio. Alt+F fa lo stesso.
• Mentre scrivi la domanda il testo va a capo. Invio invia.
  Puoi copiare, salvare e stampare. La cronologia resta sul PC.


1. A cosa serve
---------------
Ti aiuta a trovare parole o frasi nei file del computer: documenti, PDF,
libri EPUB, email, feed di notizie, e anche (se lo attivi) il testo
scritto dentro le immagini.

Esempi tipici:
• cercare una fattura o una ricevuta;
• ritrovare un messaggio di posta;
• cercare una frase in un libro .epub;
• cercare una notizia nei feed;
• leggere il testo di una cartolina o di un’immagine (con OCR).


2. Prima ricerca in quattro passi
---------------------------------
1) Indica DOVE cercare: cartella, disco, oppure «tutto il PC».
2) Scrivi COSA cercare: la parola o la frase.
3) (Facoltativo) Scegli il tipo di file: tutti, documenti, immagini…
4) Premi Avvia ricerca (oppure Invio nel campo del testo).

Durante la ricerca puoi seguire lo stato di avanzamento.
Per interrompere senza chiudere il programma: Annulla (Alt+N).
Esc, di solito, interrompe la ricerca; non chiude il programma
(a meno che tu non abbia attivato l’opzione in Strumenti).


3. Dove cercare (il «percorso»)
-------------------------------
Il percorso è semplicemente il posto in cui guardare:
• una cartella (Documenti, Download…);
• un’intera unità (per esempio D:);
• più posti insieme, nel campo percorso: scrivi un percorso, poi il punto e virgola attaccato, poi l'altro percorso. Per esempio I:\\Juve;C:\\Documenti. Uno spazio prima o dopo il punto e virgola non dà fastidio: viene tolto.
• oppure tutto il PC (pulsante / comando dedicato).

Il programma ricorda l’ultimo percorso usato, così non devi
riscriverlo ogni volta.


4. Segnalibri, cronologia e profili
-----------------------------------
Tre strumenti utili, in parole povere:

• Segnalibri: posti che usi spesso, salvati con un nome/elenco rapido
  (come i preferiti del browser). Scorciatoia tipica: Ctrl+D.

• Cronologia: gli ultimi testi e gli ultimi percorsi che hai cercato,
  per ripeterli in fretta (Ctrl+H per i testi, Ctrl+Shift+H per i percorsi).

• Profili: uno «scenario completo» salvato (dove cercare, che tipi di file,
  opzioni, e se vuoi anche il testo). Li carichi quando ti servono
  (Ctrl+Shift+P per salvare, Ctrl+Shift+L per caricare).


5. Tipi di file, posta e libri
------------------------------
Puoi limitare la ricerca a:
• documenti (Word, Excel .xlsx, PDF, EPUB, testo…);
• immagini;
• audio/video: sul nome file subito; sulle parole dette nel video
  solo se hai già il file .rtad.txt accanto (la trascrizione).
  «Tutto il PC» le trova ovunque, purché quei .rtad.txt esistano.
  Senza trascrizione: «Tutto sull'audio/video», con «Sul mio PC
  (Whisper)» oppure con Gemini, oppure «Trascrivi e cerca»
  o analizza la cartella
  (non ascolta da solo tutti i video del disco a ogni ricerca).
  Nel riassunto, il breve è già scelto. Freccia giù, o un clic,
  passa alla descrizione dettagliata: in cima resta il riassunto
  e sotto il racconto scena per scena, una sola richiesta.
  I timestamp del racconto sono spenti. Spazio sulla casella, o un clic,
  li accende. Se accesi, avanzano con le scene, sullo stesso orologio del video.
  Solo ciò che si vede o si sente.
  Un file già sul disco, come un m4a, può chiedere FFmpeg:
  paragrafo 12. Un indirizzo Internet, come YouTube,
  chiede yt-dlp: paragrafo 13.
  I crediti della chiave Gemini: paragrafo 14.
  Nella Standalone, aprendo Salva video o Salva immagine, a volte
  il nome non viene letto subito. Tab e poi Shift+Tab lo legge sempre:
  la voce si riattiva. Il nome proposto è già quello.
  Salva testo, la descrizione, di solito lo legge da solo.
  Nell'Add-on il nome si sente subito.
• oppure un’estensione che scegli tu (es. solo .pdf o solo .epub).

Per la posta (Thunderbird e simili): il programma può cercare nei messaggi
e, nei PDF allegati, anche aprire o salvare l’allegato senza dover aprire
tutta la casella di posta.

Per i libri digitali (.epub): cerca nel testo dei capitoli, come in un
documento normale. Non serve scompattare il file a mano.


6. Feed e notizie
-----------------
Se segui siti o feed Thunderbird, puoi cercare nelle notizie.
Il pulsante «Feed Thunderbird» prova a trovare da solo le cartelle giuste.
Nei risultati, Invio o doppio clic su una notizia apre l'articolo
nel lettore di pagina. A schermo e a voce:
«Articolo nel lettore di pagina.»
Nel menu del tasto destro, o del tasto applicazioni, la voce è
«Apri nel lettore di pagina»: Invio sulla voce, oppure un clic.
Dentro, Invio su Apri nel browser di Windows apre la pagina anche lì,
e un clic sullo stesso pulsante.
Una riga grezza del file feed resta sull'editor, alla riga trovata.


7. Leggere il testo nelle immagini (OCR)
----------------------------------------
A volte il testo non è in un documento, ma «disegnato» in una foto
(cartolina, screenshot, manifesto).

• C’è una casella da attivare: «Includi testo in immagini e PDF scansionati».
• Di solito è spenta, perché questa lettura è più lenta.
• Motore predefinito: quello già presente in Windows (leggero).
• Motore facoltativo EasyOCR: spesso meglio sulle scritte stilizzate;
  più comodo nell’applicazione Standalone (installazione a parte).
  Nell’Add-on NVDA resta pratico soprattutto il motore Windows.
• Motore Google Cloud Vision: il più completo sulle grafiche difficili
  (font strani, lettere a strisce, poster). Serve Internet e la TUA
  chiave API: menu Strumenti → «Chiave API Google Vision», oppure il
  pulsante «Chiave Google». Ogni persona usa la propria chiave;
  non c’è una chiave condivisa nel programma.
• Su tabelle e elenchi a colonne, l’ordine di lettura è riga per riga
  (quando il motore indica dove sta ogni parola). Se invece metteva
  una lettera per riga, viene ricomposta in orizzontale.
• La ricerca è tollerante: anche se l’OCR legge male un titolo stilizzato
  (es. «SQUAD ST» al posto di «SQUADLIST»), spesso la trova lo stesso.
  In «Copia Testo pulito» può ripristinare la parola cercata; «Copia OCR
  completo» lascia il testo così come l’ha letto il motore.

Puoi anche attivare l’OCR, lasciare vuoto il testo da cercare e Avviare:
comparirà l’elenco delle immagini in cui è stato trovato del testo.

Sul risultato di un’immagine, col tasto Applicazioni:
• «Copia Testo pulito» — la parte essenziale (es. auguri + nome);
• «Copia OCR completo» — tutto ciò che è stato letto.


8. Voce e silenzio
------------------
• Nella Standalone, F7, oppure Invio sulla voce, o un clic: mette in pausa la voce di RTAD. Spazio, F4 e gli esiti li dice NVDA. F7 di nuovo, oppure Invio sulla voce, o un clic, riaccende la voce di RTAD. Se «Solo la voce di questo programma» è spento, quelle frasi le dice già NVDA.
• Nell'Add-on, F7 silenzia o riattiva gli annunci di RTAD. La voce resta quella di NVDA. Invio sulla voce del menu, o un clic, oppure il tasto F7.
• Nella Standalone, menu Voce, «Scegli voce»: Invio sulla voce, o un clic,
  oppure Ctrl+Shift+V, apre l'elenco. Ci sono le voci di Windows (OneCore)
  e quelle già registrate come SAPI. Invio sul pulsante OK, o un clic,
  imposta la voce. Doppio clic sulla riga fa la stessa cosa.
  Un clic solo seleziona la riga. Velocità e tono del menu valgono
  anche per le voci di Windows.
• Nella Standalone, menu Voce, «Solo la voce di questo programma»:
  Ctrl+Shift+S, oppure Invio sulla voce, o un clic, accende o spegne la modalità. Tab e Shift li dice la voce in uso.
  Dentro RTAD questa voce dice anche dove sei: la casella, il pulsante,
  la riga dell'elenco con le frecce, la casella combinata, la voce di menu, e il simbolo che scrivi. Con Alt e le frecce dice il menu: Menu File, Menu Segnalibri, Menu Cronologia, Menu Profili, Menu Voce, Menu Strumenti, Menu Aiuto. «Pronuncia i tasti di spostamento» è spento. Invio sulla voce, o un clic, lo accende: allora dice anche Tab, Shift Tab, Shift, Control, Control A, Alt, le frecce, Inizio, Fine, Pagina su, Pagina giù, Insert, Canc, Backspace, Esc, Invio, i tasti da F1 a F12, e il tastierino numerico. Blocca maiuscole e Num Lock dicono attivato o disattivato. Se esci con Alt+Tab, o con un clic fuori dalla finestra, oppure un comando apre un'altra finestra, la voce dice: Non sei nel programma? Tieni premuto Alt e premi Tab: lo ripete a ogni finestra. Quando Tab torna sul programma, dice dove eri. Lo ripete anche a ogni clic fuori, finché non torni. Stampa schermo, Blocco scorrimento e Pausa si dicono se arrivano al programma. Stampa schermo spesso resta a Windows. Con le frecce sul menu, insieme al nome dice la scorciatoia scritta accanto. Invio sulla voce, o un clic, esegue quel comando. F8, oppure menu Voce, Dove sei: Invio sulla voce, o un clic. Dice la finestra in primo piano e il controllo: pulsante, campo di testo, elenco. «Pronuncia le lettere mentre scrivi» è spento. Invio sulla voce, o un clic, lo accende. I simboli si dicono lo stesso: punto, virgola, punto interrogativo.
  Se NVDA è acceso, spegni il sintetizzatore con NVDA+S, altrimenti senti due voci. Se la spegni con Ctrl+Shift+S, oppure Invio sulla voce, o un clic, Spazio, F4 e gli esiti li dice NVDA. F7, oppure Invio sulla voce, o un clic, mette in pausa la voce di RTAD: quelle frasi le dice NVDA. F7 di nuovo, oppure Invio sulla voce, o un clic, la riaccende.
  Le domande del programma, come Sì e No e le copie sul PC, le dice questa voce: il testo, i pulsanti, e su quale sei. Se la finestra è già aperta, Ctrl+Shift+S accende la voce e legge la domanda. Invio sul pulsante, o un clic, risponde. Tab passa all'altro. Esc chiude e viene detto. Nel menu del tasto applicazioni, insieme al nome dice il posto, per esempio 1 di 15. Esc, uscendo da un menu, viene detto. Nella Standalone, Salva e Sfoglia sono finestre di RTAD, dall'elenco Unità. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows.
• Nell’Add-on, velocità e voce seguono le impostazioni di NVDA;
  il Mute riguarda gli annunci di questo strumento.


9. Cosa fare con i risultati
----------------------------
Nella lista risultati:
• Invio: apre il file (o la notizia) nel punto utile, quando possibile.
• Spazio o F4: ascolta un’anteprima del contesto.
• Tasto Applicazioni: menu con Copia, Salva, Apri cartella, ecc.

Puoi filtrare la lista (Ctrl+F), esportare o stampare i risultati
dal menu File.


10. Chiudere in sicurezza
-------------------------
• Alt+F4, Ctrl+Q oppure il pulsante Chiudi: escono dal programma
  (nell’Add-on chiudono la finestra di ricerca; NVDA resta aperto).
• Esc: di regola annulla la ricerca o chiude una finestra secondaria;
  non esce da solo, così si evitano chiusure accidentali.
• Se preferisci che Esc chiuda anche il programma, c’è l’opzione
  in Strumenti.


10b. Riproduttore audio/video
-----------------------------
• Menu Strumenti, Riproduttore audio/video: Invio sulla voce, o un clic,
  apre la finestra. Anche dal menu del risultato, su un audio o un video:
  Riproduci con RTAD. Invio sulla voce, o un clic.
• Formati: gli stessi audio e video già usati in Taglia e unisci e in
  Converti (mp3, m4a, wav, flac, ogg, opus, wma, mp4, mkv, webm, avi, mov
  e gli altri già in elenco). Non serve aggiungerne altri per questa versione.
• Controlli: freccia destra e sinistra avanti e indietro di 5 secondi;
  freccia su e giù volume fino a 200 percento. Invio su Pausa, o un clic,
  oppure Spazio fuori dall'elenco segnalibri, mette in pausa: il pulsante
  diventa Riprendi. Invio su Riprendi, o un clic, oppure Spazio, riparte.
  Invio su Ferma, o un clic, ferma. Se è già fermo: «Già fermo».
• La lettera S, fuori dai campi di testo, oppure un clic sullo stato,
  dice il punto. Due volte di seguito copia lo Stato.
  La lettera B, oppure un clic sulla scheda, dice titolo e autore.
  Due volte di seguito copia il brano.
• Un secondo riproduttore: di nuovo Strumenti, Riproduttore audio/video,
  Invio sulla voce o un clic. Si apre accanto. Quello che suonava va in
  pausa, a schermo e a voce: «L'altro riproduttore è in pausa.»
  Non suonano insieme. Per passare all'altro: un clic sulla sua finestra,
  o sulla sua icona nella barra di Windows, oppure Riduci a icona e poi
  un clic sull'altra. Alt+Tab fa la stessa cosa.
  Esc chiude solo quella finestra.
  La domanda Riprendere la riproduzione resta aperta: le altre finestre
  si usano. Invio su Riprendi da lì, o un clic, riparte dal punto.
  Invio su Dall'inizio, o un clic, oppure Esc, parte dall'inizio.
• Segnalibri: Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Pausa e Ferma non lo creano. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. Restano se chiudi e esci. Il pulsante non ha una lettera Alt.
  Sull'elenco, freccia su e giù. Alt+V, oppure Tab su Vai al segnalibro
  e Invio o un clic, oppure Spazio o Invio sull'elenco, riparte da lì
  senza crearne di nuovi. Rinomina lascia orario e nome. File:
  %AppData%\\Roaming\\RTAD\\media_marks.json.
• Nella Standalone installata: in Esplora, Cerca con Accesso Digitale,
  Riproduci con RTAD; Invia a, Riproduttore RTAD; Apri con e Sempre o
  Solo una volta; Strumenti, Imposta riproduttore predefinito in Windows
  apre le impostazioni di Windows. L'Add-on non registra Windows.


10c. Fotocamera, foto e video
-----------------------------
• Menu Strumenti, Fotocamera: Invio sulla voce, o un clic, apre la finestra.
  La mano legge il fotogramma e parla solo quando cambia qualcosa.
  Spazio sulla lista Misure, o Invio sul pulsante Com'è ora, o un clic,
  ripete tutto.
• Quando è pronto, a schermo e a voce: «Pronto. Luce giusta, nitido, volto
  al centro. Puoi scattare o registrare.» La casella Suono quando è pronto
  è spuntata: un breve suono.
• Alt+S, oppure Invio sul pulsante Scatta, o un clic, scrive nome-scatto.
  Alt+V, oppure Invio sul pulsante Registra video, o un clic, registra.
  Alt+V di nuovo, oppure Invio sul pulsante Ferma video, o un clic, chiude
  e dice com'è la ripresa. Durante la ripresa la mano non parla da sola:
  Alt+O dice dov'è il volto.
  Il file si chiama nome-ripresa. Il giudizio è un testo accanto, stesso nome.
  Se il nome c'è già, arriva il -2. L'originale resta. La cartella scelta
  resta memorizzata. Invio sul pulsante Cartella, o un clic, la cambia.
• Con la finestra davanti, il centro stretto dice «Il volto è proprio al centro.»
  Un piccolo spostamento dice «un filo». Il giudizio scritto, quando è pronto,
  resta «volto al centro».
• Nella lista Parametri, su e giù scelgono. Freccia a destra alza, freccia
  a sinistra abbassa. Home rimette automatico, se la fotocamera lo consegna.
  Se non lo consegna: «Questa fotocamera non consegna il fuoco.»
• Su una foto già salvata: nel menu del risultato, Com'è questa foto.
  Su un video: Com'è questo video. Gli stessi pulsanti stanno in Tutto
  sull'immagine e in Tutto sull'audio/video. Non spende la chiave.
  Tutto sull'immagine resta il racconto di che cosa c'è.
• Nella Standalone installata, in Esplora file, tasto destro o tasto
  Applicazioni, Cerca con Accesso Digitale: su una foto c'è Com'è questa foto;
  su un video, Com'è questo video. Sul vuoto del desktop o di una cartella:
  Fotocamera (Accesso Digitale). Invia a ha Mano sulla foto o video RTAD
  e Fotocamera RTAD. Portable e Add-on: niente menu di Esplora file automatico.
• Serve FFmpeg. Senza fotocamera: «Nessuna fotocamera. Collega la webcam
  e riapri.»


10d. Registratore video
-----------------------
• Menu Strumenti, Registratore video: Invio sulla voce, o un clic, apre la finestra.
  Il registratore audio resta. La fotocamera della 2.0.11 resta quella che dice l'inquadratura.
  Nel Registratore video, Spazio sulla casella Guida inquadratura, o un clic, la accende o la spegne.
  Invio sul pulsante Com'è ora, o un clic, dice l'inquadratura. A schermo e a voce.
  La voce non entra nel file. In questa finestra Alt+O registra. Com'è ora non ha una lettera Alt.
  Nella Fotocamera Alt+O resta Com'è ora.
  Con Video da Schermo la guida dice che l'inquadratura è per la fotocamera.
  Video da: Fotocamera, oppure Schermo.
  Fotocamera: l'elenco delle webcam. RTAD prende la misura più alta.
  Schermo: Tutto lo schermo, alla misura nativa, con i fotogrammi dello schermo, fino a 60.
  RTAD legge la scheda video di questo PC e la usa se ffmpeg la sa usare.
  Alt+K resta la cattura di un'immagine dello schermo.
  Da dove: Microfono, oppure Ciò che senti, stereo, come il registratore audio.
  Formato: MP4 è già scelto. Anche MKV. Serve ffmpeg.
  Alt+O registra. Spazio o Alt+U pausa. Alt+D riprende. Alt+E ferma.
  Dopo Ferma si apre la finestra Salva di RTAD. Il fuoco è già su Nome file, e il nome proposto è selezionato.
  Si scrive il nome. Tab e Maiusc+Tab passano da un campo all'altro.
  Invio sul pulsante Salva, o un clic, scrive il file. Esc, oppure Invio sul pulsante Annulla, o un clic, lascia la registrazione da salvare.
  Alt+Tab non serve. Chi vede: un clic su Nome file, si scrive il nome, un clic su Salva.
  S dice il tempo. Alt+X salva. Poi chiede se riprodurre subito.
  Se restano in attesa programmazioni sia del registratore audio sia del registratore video, alla riapertura si aprono tutte e due le finestre. Ciascuna parte alla sua ora.
  Invio sul pulsante Metti segnalibro, o un clic, salva il punto.
  Registrazione programmata: data, ora di inizio e ora di fine, come il registratore audio.
  In attesa, Alt+O, oppure Invio sul pulsante Registra, o un clic, registra lo stesso.
  Nella Standalone installata, Invia a ha Registratore video RTAD. In Esplora file, sul vuoto del desktop
  o di una cartella, e sul tasto destro di una cartella: Registra video con RTAD.
  Invio sulla voce, o un clic, apre il Registratore video. Portable e Add-on: niente menu di Esplora file automatico.


11. Aggiornamenti
-----------------
Dal menu Strumenti puoi verificare se c’è una versione nuova (Ctrl+U),
anche mentre stai lavorando. Ti verrà proposta una finestra se c’è
qualcosa di più recente. Nello Standalone: se usi il Setup, scarica
il Setup; se usi la Portable, scarica la Portable. Per l’Add-on:
Store NVDA oppure il file .nvda-addon.


12. FFmpeg: un file audio già sul computer
------------------------------------------
FFmpeg serve quando il file è già sul computer, per esempio
un m4a in Musica. Serve a Whisper, e anche a unire audio e video
scaricati da Internet. Serve anche alla fotocamera: anteprima, scatto
e ripresa. Non è yt-dlp.

La frase del programma, se manca, inizia con
«Per questo formato serve ffmpeg».
L'esempio che il programma scrive è:
winget install Gyan.FFmpeg
Quel comando e il file zip qui sotto sono lo stesso pacchetto.
Non prendere un ffmpeg.exe singolo da un altro sito.

Nella guida HTML, da Aiuto → Guida completa, gli indirizzi
qui sotto sono link: Invio li apre.

A mano, dal browser:
1) Apri https://www.gyan.dev/ffmpeg/builds/
   e scarica ffmpeg-release-essentials.zip.
2) Apri lo zip. Dentro c'è una sola cartella.
   Il nome cambia con la data: per esempio
   ffmpeg-2026-10-25-git-46f23be8b1-essentials_build.
   Dentro quella ci sono altre cartelle. Quella che serve
   si chiama bin.
   Lì ci sono ffmpeg.exe e ffprobe.exe. Servono tutti e due.
   Se c'è anche ffplay.exe, si copia insieme e non dà fastidio.
3) In Esplora file, sul disco C:, crea la cartella ffmpeg
   e, dentro, la cartella bin.
   Copia in C:\\ffmpeg\\bin tutto il contenuto di quel bin,
   i file .exe.
4) Tasto Windows, scrivi variabili d'ambiente.
   La voce che appare è
   «Modifica le variabili di ambiente relative al sistema,
   Pannello di controllo».
   Apre le proprietà del sistema. Nella scheda Avanzate
   c'è il pulsante Variabili d'ambiente.
   Le liste sono due. Si lavora su quella in alto,
   «Variabili utente» dell'account.
   Seleziona Path, poi Modifica, poi Nuovo, e incolla
   C:\\ffmpeg\\bin.
   Conferma con OK fino a chiudere tutte le finestre.
5) Chiudi l'Installer di Ricerca Testuale Accesso Digitale
   e riaprilo.

Per capire se Windows lo vede: Tasto Windows e R insieme.
Nella casella scrivi ffmpeg e premi Invio.
• Se compare «Windows non trova il file», il percorso
  non è attivo. La finestra di Esegui non dà dettagli:
  non dice in quali cartelle ha cercato.
  In C:\\ffmpeg\\bin devono esserci ffmpeg.exe e ffprobe.exe.
  In Path, nella lista in alto, una riga sola con
  C:\\ffmpeg\\bin.
  Poi esci da Windows e rientra, e riapri l'Installer.
• Se lampeggia una finestra nera e si chiude, Windows
  lo ha trovato. Chiudi l'Installer con la X, riaprilo
  e riprova l'm4a o il file che vuoi.

Se Esegui non lo trova, con Internet acceso apri PowerShell,
incolla solo questa riga e dai Invio. Attendi la fine.
Poi chiudi PowerShell, chiudi l'Installer e riaprilo:
winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements

Aver messo FFmpeg e aver riavviato Windows non fa sparire
una frase che parla di yt-dlp. Quella è il paragrafo 13.


13. yt-dlp: scaricare da un indirizzo Internet
----------------------------------------------
yt-dlp serve per scaricare da un indirizzo Internet,
come YouTube. Un m4a già sul disco non ne ha bisogno.

Se lo scarico di un video da YouTube, o da un altro sito, dice «Download non riuscito», Spazio sulla casella «Usa il login del browser», o un clic, la accende, poi si riprova. All'avvio, Invio o un clic su «Autorizza». Succede più spesso su YouTube, meno sugli altri siti. I cookie restano sul tuo PC.
Se mentre scarichi un video scarichi anche un'immagine, o fai due lavori insieme, e una delle due finestre sembra non disponibile, Alt+Tab passa da una all'altra e ciascuna torna fruibile. Chi vede: un clic su ciascuna delle due finestre, o sulla sua icona nella barra di Windows.

La frase del programma inizia con «yt-dlp non trovato»
oppure dice «serve yt-dlp nel PATH».
Nello stesso testo il programma cita anche
winget install Gyan.FFmpeg.
Per questo i due nomi sembrano la stessa cosa.
Non lo sono. Prima di installare altro, la prova è
Esegui con ffmpeg, come nel paragrafo 12.
Poi si guarda la prima riga del programma:
• se inizia con «Per questo formato serve ffmpeg», è FFmpeg;
• se inizia con «yt-dlp non trovato» o «serve yt-dlp nel PATH»,
  è il programma per i link Internet.

Solo in quel secondo caso, con Internet acceso, in PowerShell
incolla solo questa riga e dai Invio. Attendi la fine.
Poi chiudi PowerShell, chiudi l'Installer e riaprilo:
winget install --id yt-dlp.yt-dlp -e --accept-source-agreements --accept-package-agreements


14. Crediti prepagati della chiave Gemini
-----------------------------------------
Se compare
«Gemini non ha risposto: i crediti prepagati di questa chiave
sono finiti. Si ricaricano in Google AI Studio.»
quella frase è del programma, non di Gemini.
La chiave è accettata e la domanda è arrivata a Google.
Google ha risposto che i crediti prepagati di questa chiave
sono finiti. In quel caso non si prova un altro modello.

Il tetto, per esempio da 25 euro, è un altro conteggio
ed è ancora a zero. Alzarlo non mette soldi nei crediti
prepagati. La carta e il tetto non li mettono da soli.
Vanno comprati i crediti prepagati, in Google AI Studio,
con lo stesso account Google della chiave.

1) Apri https://aistudio.google.com/billing
2) Scegli Buy credits. In italiano può chiamarsi
   Acquista crediti. Il minimo è 5 dollari.
3) Paga con la carta e attendi che il saldo dei crediti
   sia sopra zero.
«Modifica limite di spesa» è il tetto, non la ricarica.

Poi chiudi Ricerca Testuale, riaprilo e rifai la domanda.
Se il pulsante non c'è, nella lista dei progetti cerca
la scritta No credits o Set up Prepay e cliccaci sopra:
è il collegamento per la stessa ricarica.

Nella guida HTML, da Aiuto → Guida completa, l'indirizzo
di questa pagina è un link: Invio lo apre.


15. Dove approfondire (guida tecnica)
-------------------------------------
Questa pagina è solo l’ingresso semplice.
Per elenco comandi, dettagli e novità di versione:
• Aiuto → Guida completa (HTML, cercabile) — anche Vision e Gemini
• Aiuto → Guida ai Comandi (F1)
• Aiuto → Novità della Versione
• Aiuto → Pagina ufficiale GitHub
• Nell’Add-on: anche la guida HTML dal Gestore componenti aggiuntivi

Autore: Maurizio Barra (Accesso Digitale)
Progetto: Ricerca Testuale Accesso Digitale
"""


def get_guide_title() -> str:
    return GUIDE_TITLE


def get_guide_text() -> str:
    return GUIDE_TEXT
