# -*- coding: utf-8 -*-
"""Guida HTML completa RTAD — cercabile nel browser, con indice.

Manutenzione (ogni rilascio):
  1) Aggiorna la sezione «Novità di questa versione» in build_guida_html().
  2) Se aggiungi funzioni, inserisci un paragrafo con id= e voce nell'indice.
  3) Gemello opzionale: copia in addon/.../lib/ se serve anche all'Add-on.
"""

from __future__ import annotations


def build_guida_html(
    app_title: str,
    app_version: str,
    donation_url: str = "https://paypal.me/AccessoDigitale",
    github_url: str = "https://github.com/barramaurizio/ricerca_testuale_accesso_digitale",
) -> str:
    """Restituisce HTML UTF-8 completo (IT) della guida."""
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Guida completa — {app_title} v{app_version}</title>
<style>
  body {{
    font-family: "Segoe UI", Tahoma, sans-serif;
    line-height: 1.55;
    margin: 0 auto;
    padding: 1.25rem 1.5rem 3rem;
    max-width: 52rem;
    color: #1a1a1a;
    background: #f7f8fa;
  }}
  h1 {{ color: #005a9c; border-bottom: 2px solid #005a9c; padding-bottom: .4rem; }}
  h2 {{ color: #003d6b; margin-top: 2rem; scroll-margin-top: 1rem; }}
  h3 {{ color: #222; margin-top: 1.25rem; scroll-margin-top: 1rem; }}
  nav#indice {{
    background: #eef6fc;
    border: 1px solid #b8d4ea;
    border-radius: 6px;
    padding: 1rem 1.25rem;
    margin: 1.25rem 0 1.75rem;
  }}
  nav#indice ol {{ margin: .5rem 0 0 1.2rem; padding: 0; }}
  nav#indice li {{ margin: .25rem 0; }}
  a {{ color: #005a9c; }}
  code, kbd {{
    background: #e8e8e8;
    padding: .1rem .35rem;
    border-radius: 3px;
    font-size: .95em;
  }}
  .box {{
    background: #eef6fc;
    border-left: 5px solid #005a9c;
    padding: .85rem 1rem;
    margin: 1rem 0;
  }}
  .note {{
    background: #fff8e6;
    border-left: 5px solid #c90;
    padding: .85rem 1rem;
    margin: 1rem 0;
  }}
  .ok {{
    background: #e8f5e9;
    border-left: 5px solid #2e7d32;
    padding: .85rem 1rem;
    margin: 1rem 0;
  }}
  ol.passi > li {{ margin: .55rem 0; }}
  ul {{ margin-left: 1.2rem; }}
  footer {{
    margin-top: 2.5rem;
    padding-top: 1rem;
    border-top: 1px solid #ccc;
    font-size: .95em;
    color: #444;
  }}
  .top {{ font-size: .9em; margin-top: .5rem; }}
</style>
</head>
<body>

<h1>{app_title}</h1>
<p><strong>Guida completa</strong> (versione {app_version}) — Maurizio Barra (Accesso Digitale)</p>
<p>Puoi <strong>cercare in questa pagina</strong> in due modi tipici:</p>
<ul>
  <li><kbd>Ctrl</kbd>+<kbd>F</kbd> — ricerca del browser (comoda soprattutto
    se si vede lo schermo; con lo screen reader i risultati si sentono, ma
    spesso è meno agevole leggerli uno per uno);</li>
  <li>con <strong>NVDA</strong>: <kbd>NVDA</kbd>+<kbd>Ctrl</kbd>+<kbd>F</kbd>
    (di solito il tasto NVDA è <kbd>Insert</kbd>, quindi
    <kbd>Insert</kbd>+<kbd>Ctrl</kbd>+<kbd>F</kbd>) — ricerca nel testo della
    pagina più pratica da navigare con lo screen reader.</li>
</ul>
<p>Altri screen reader possono avere un comando simile di «trova» nella pagina.
Usa anche l’indice qui sotto per saltare alle sezioni.</p>

<nav id="indice" aria-label="Indice della guida">
  <h2 style="margin-top:0;font-size:1.15rem;">Indice</h2>
  <ol>
    <li><a href="#novita">Novità di questa versione</a></li>
    <li><a href="#riconoscimento">Riconoscere un brano</a></li>
    <li><a href="#cos-e">Cos’è e a chi serve</a></li>
    <li><a href="#prima-ricerca">Prima ricerca in quattro passi</a></li>
    <li><a href="#sfoglia">Sfoglia: cartella o singolo file</a>
      (anche <a href="#incolla-percorso">Incolla dagli Appunti</a>)</li>
    <li><a href="#ocr">Testo nelle immagini (OCR)</a></li>
    <li><a href="#vision">Chiave API Google Cloud Vision (passo-passo)</a></li>
    <li><a href="#gemini">Chiave API Gemini / Google AI Studio (passo-passo)</a>
      (anche <a href="#crediti">crediti prepagati finiti</a>,
      <a href="#chat">conversazione sul file</a>
      e <a href="#confronto">confronto tra più file</a>)</li>
    <li><a href="#immagini">Descrivere immagini e «Tutto sull’immagine»</a></li>
    <li><a href="#media">Audio e video</a>
      (anche <a href="#media-ricerca">cercare parole nel parlato</a>,
      <a href="#ffmpeg">FFmpeg per un file già sul computer</a>
      e <a href="#ytdlp">yt-dlp per un indirizzo Internet</a>)</li>
    <li><a href="#documenti">Documenti, PDF, Excel, lettore</a>
      (anche <a href="#pagina-html">pagina HTML nel lettore</a>
      e <a href="#capitolo-epub">capitolo EPUB nel lettore</a>)</li>
    <li><a href="#explorer">Menù contestuale di Esplora file (solo Standalone)</a></li>
    <li><a href="#cd-audio">CD audio, DVD e file .cda</a></li>
    <li><a href="#aggiornamenti">Aggiornamenti: Installer e Portable</a></li>
    <li><a href="#copie">Trova altre copie sul PC (evitare doppioni)</a></li>
    <li><a href="#scorciatoie">Scorciatoie principali</a></li>
    <li><a href="#addon">Differenze con l’Add-on NVDA</a></li>
    <li><a href="#aiuto">Altre voci di Aiuto e supporto</a></li>
  </ol>
</nav>

<div class="box" id="riconoscimento">
  <h2 style="margin-top:0;">Riconoscere un brano</h2>
  <p>La scheda dice il nome del file, sempre. Se nel file ci sono titolo e autore, li dice anche. Non dice «Cerco il brano.» da sola. Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt. La lettera B, fuori dai campi di testo, oppure un clic sulla riga, dice la scheda. La lettera S, oppure un clic sullo stato, dice il punto in cui sei e il nome del file. La B due volte, o un secondo clic sulla scheda, copia la scheda. La S due volte, o un secondo clic sullo stato, copia lo Stato.</p>
  <ol>
    <li>Se la scheda inizia con «Titolo:» o con «Adesso:», quelle parole sono già nel file, o nel pezzo dell'unione. Poi dice il nome del file.</li>
    <li>Se titolo e autore non ci sono, la lettera B, o un clic sulla scheda, dice: «Questo file non ha titolo né autore. Nome del file: ….». Vale per un parlato e per un brano, anche rap o canto a cappella.</li>
    <li>Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt. Se il servizio lo conosce, la scheda dice «Il servizio dice», poi titolo e autore, e il nome del file. Se non lo conosce: «Questo brano non è nel servizio», e il nome del file. Senza chiave, o senza fpcalc, lo dice e non parte.</li>
  </ol>
  <p>Il nome del file si dice sempre, a voce e a schermo. Un'unione fatta in Taglia e unisci, mentre quel pezzo suona, dice «Adesso:» e «Autore:» se quei pezzi li avevano, e poi il nome del file. Gli originali restano com'erano.</p>
</div>

<div class="box" id="novita">
  <h2 style="margin-top:0;">1. Novità di questa versione ({app_version})</h2>
  <ul>
                <li>Nella Standalone installata, in Esplora file, su un file .bat, .cmd, .ps1 o .py, tasto destro o tasto Applicazioni: Apri con RTAD. Invio sulla voce, o un clic, apre il file nell'editor. Si legge e si può modificare. Il doppio clic su un .bat o un .cmd resta l'esecuzione. Nell'editor, Invio su Esegui, o un clic, lo lancia dopo la conferma. Annulla non lo esegue. L'Installer non mette RTAD in Apri con per i .bat e i .cmd, così il doppio clic continua a partire. Con Ctrl+Alt+V, trascinando il file sulla finestra, o con Sfoglia, il file va in elenco: Invio sul file lo apre nell'editor e non lo lancia. Poi Esegui, dopo la conferma. Portable e Add-on non hanno il menu di Esplora file: da lì si apre da Sfoglia, da Ctrl+Alt+V, o dall'elenco, poi Esegui. Un file .exe non si apre nell'editor. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.37: Dopo un riavvio di Windows, o se la schermata di accesso è ancora davanti, il registratore audio e il registratore video aspettano il PIN. Prima si inserisce il PIN, con la tastiera. Chi vede: il PIN si può inserire anche con il mouse, sulla schermata di Windows. Poi, se ci sono programmazioni in attesa, il registratore si apre come oggi. Se l'ora arriva mentre il PC è bloccato, il registratore aspetta lo sblocco. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.37: Nell'editor, se il testo è cambiato e premi Esc, Invio su Salva e chiudi, o un clic, scrive il file. A schermo, subito: «Testo salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se l'editor si chiude, la stessa frase resta sulla finestra principale. Vale anche per Ctrl+S e per Invio su Salva, o un clic. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.36: Dopo l'installazione del Setup, in Windows, tra i programmi predefiniti, compare un solo RTAD: Ricerca Testuale Accesso Digitale. Prima c'erano quattro voci: RTAD Riproduttore, RTAD PDF, RTAD Testo e RTAD Documenti. Il solo RTAD tiene audio, video, PDF, testi, documenti Word, RTF, ODT e .xlsx, e anche EPUB, pagine HTML e immagini. Ogni tipo continua ad aprirsi come oggi: un audio o un video nel riproduttore, un PDF o un documento nel lettore, un testo semplice nell'editor, un'immagine in Tutto sull'immagine. Apri con e la finestra «Come vuoi aprire questo file?» mostrano Ricerca Testuale Accesso Digitale: puoi scegliere Sempre o Solo una volta. Da Strumenti, Imposta riproduttore predefinito in Windows, oppure Imposta RTAD predefinito per i PDF, oppure Imposta RTAD predefinito per i testi e i documenti: Invio sulla voce, o un clic, apre le impostazioni di Windows sulle app predefinite. Portable e Add-on non registrano le associazioni di Windows.</li>
                <li>Resta dalla 2.0.36: Nella Standalone installata, il Registratore video sta negli stessi posti dove c'è già quello audio. Invia a ha Registratore video RTAD: Invio sulla voce, o un clic, apre il Registratore video. In Esplora file, sul vuoto del desktop o di una cartella, e sul tasto destro di una cartella: Registra video con RTAD. Invio sulla voce, o un clic, apre il Registratore video. Il registratore audio resta: Invia a Registratore RTAD, e Registra con RTAD. Il disco non ha queste voci. Portable e Add-on: niente menu di Esplora file automatico.</li>
                <li>Resta dalla 2.0.36: All'apertura, se ci sono programmazioni in attesa e l'altro RTAD era già aperto, a schermo e a voce: «All'apertura, le programmazioni le segue l'altro RTAD, che era già aperto.» Se all'ora detta questo RTAD non le segue perché l'altro le ha già prese, resta la stessa frase. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.36: Se lo scarico di un video da YouTube, o da un altro sito, dice «Download non riuscito», Spazio sulla casella «Usa il login del browser», o un clic, la accende, poi si riprova. All'avvio, Invio o un clic su «Autorizza». Succede più spesso su YouTube, meno sugli altri siti. I cookie restano sul tuo PC. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.36: Se mentre scarichi un video scarichi anche un'immagine, o fai due lavori insieme, e una delle due finestre sembra non disponibile, Alt+Tab passa da una all'altra e ciascuna torna fruibile. Chi vede: un clic su ciascuna delle due finestre, o sulla sua icona nella barra di Windows. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.35: In Strumenti, Invio sulla voce Registratore video, o un clic, apre la finestra. Il registratore audio resta. La fotocamera della 2.0.11 resta quella che dice l'inquadratura. Nel Registratore video, Spazio sulla casella Guida inquadratura, o un clic, la accende o la spegne. Invio sul pulsante Com'è ora, o un clic, dice l'inquadratura. A schermo e a voce. La voce non entra nel file. In questa finestra Alt+O registra. Com'è ora non ha una lettera Alt. Nella Fotocamera Alt+O resta Com'è ora. Con Video da Schermo la guida dice che l'inquadratura è per la fotocamera. Video da: Fotocamera, oppure Schermo. Fotocamera: l'elenco delle webcam. RTAD prende la misura più alta che quella fotocamera consegna, con i fotogrammi di quella misura. Schermo: Tutto lo schermo, alla misura nativa, con i fotogrammi dello schermo, fino a 60. Se lo schermo va più veloce, 60. Se ci sono più schermi, l'elenco ha anche Schermo 1, Schermo 2, e così via. Il puntatore del mouse entra nel video. RTAD legge la fotocamera, lo schermo e la scheda video di questo PC. Se c'è una scheda NVIDIA, Intel o AMD che ffmpeg sa usare, la usa. Altrimenti il processore. Alt+K resta la cattura di un'immagine dello schermo. Da dove: Microfono, oppure Ciò che senti, stereo, come il registratore audio. Il microfono, gli altoparlanti o le cuffie si scelgono nell'elenco Dispositivo. Formato: MP4 è già scelto. Freccia su e freccia giù scelgono anche MKV. Serve ffmpeg. Il video è H.264, qualità alta. L'audio è AAC stereo a 48 kHz. Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. Video e audio partono insieme. In registrazione il pulsante Pausa è già pronto, in cima. Spazio, Alt+U, oppure Invio su Pausa, o un clic, mette in pausa. Un Tab porta a Ferma. In pausa il pulsante è Riprendi: Spazio, Alt+D, Invio, o un clic, riparte. In pausa, Video da, Fotocamera o Schermo, Da dove e Dispositivo restano disponibili. Mentre registri, senza pausa, restano fermi. Pausa non apre il salvataggio. Invio su Ferma, un doppio clic, Alt+E, o un clic, ferma del tutto e apre la finestra per salvare. Si apre la finestra Salva di RTAD. Il fuoco è già su Nome file, e il nome proposto è selezionato. Si scrive il nome. Tab e Maiusc+Tab passano da un campo all'altro. Invio sul pulsante Salva, o un clic, scrive il file. Esc, oppure Invio sul pulsante Annulla, o un clic, lascia la registrazione da salvare. Alt+Tab non serve. Chi vede: un clic su Nome file, si scrive il nome, un clic su Salva. La lettera S, o un clic sullo Stato, dice il tempo. Alt+P legge lo Stato. Due volte di seguito lo copia. Invio sul pulsante Metti segnalibro, o un clic, salva il punto. Pausa e Ferma non lo creano. Dopo il salvataggio i segnalibri restano nel riproduttore. Alt+X, oppure Invio su Salva, o un clic, scrive il file. A schermo, subito: «Video salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se quel nome c'è già, la finestra propone nome (1). Il nome resta entro 255 caratteri. La cartella è l'ultima usata dal registratore video. Al salvataggio il livello dell'audio sale verso -1 dB, senza arrivare al taglio. Poi chiede se riprodurre subito. Invio su Riproduci subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude la domanda. Esc resta sul registratore. Registrazione programmata: data, ora di inizio e ora di fine, come il registratore audio. In attesa, Alt+O, oppure Invio sul pulsante Registra, o un clic, registra lo stesso. Se all'ora detta c'è già una registrazione, o una registrazione ferma e non ancora salvata, la programmata non parte. A schermo e a voce: «C'è già una registrazione. La registrazione programmata non parte.» All'ora detta parte da sola. All'ora di fine ferma e salva. Le registrazioni programmate si chiamano Prima Programmazione, Seconda Programmazione, e così via. Le programmazioni in attesa restano se chiudi RTAD o riavvii Windows. Spazio o Invio sul pulsante Modifica programmazione, o un clic, porta nei campi quella scelta nell'elenco. Invio sulla riga dell'elenco, o un doppio clic, fa la stessa cosa. Il fuoco va su Data, giorno. Cambi ciò che serve. Poi Invio sul pulsante Aggiorna programmazione, o un clic, la riscrive al suo posto. Se chiudi solo il registratore e lasci l'attesa, circa 30 secondi prima dell'ora il registratore si riapre da solo. Se la Standalone e l'Add-on sono aperti insieme, le programmazioni le segue uno solo. Se restano in attesa programmazioni sia del registratore audio sia del registratore video, alla riapertura si aprono tutte e due le finestre. Ciascuna parte alla sua ora. Non c'è un timer che ferma una registrazione a mano. L'audio temporaneo può andare oltre le 6 ore. Il video temporaneo non ha quel tetto. Il tetto vero è lo spazio sul disco. Mentre aspetta e mentre registra, lo schermo resta acceso. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.35: Nel registratore audio, in attesa di una programmazione, Alt+O, oppure Invio sul pulsante Registra, o un clic, registra lo stesso. Se all'ora detta c'è già una registrazione, o una registrazione ferma e non ancora salvata, la programmata non parte. A schermo e a voce: «C'è già una registrazione. La registrazione programmata non parte.» Spazio o Invio sul pulsante Modifica programmazione, o un clic, porta nei campi quella scelta nell'elenco. Invio sulla riga dell'elenco, o un doppio clic, fa la stessa cosa. Il fuoco va su Data, giorno. Cambi ciò che serve. Poi Invio sul pulsante Aggiorna programmazione, o un clic, la riscrive al suo posto. Se chiudi solo il registratore e lasci l'attesa, circa 30 secondi prima dell'ora il registratore si riapre da solo. Se la Standalone e l'Add-on sono aperti insieme, le programmazioni le segue uno solo. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.34: Nel registratore audio, Registrazione programmata: data, ora di inizio e ora di fine, in ore, minuti e secondi. La durata la calcola RTAD. Spazio sulla casella Ogni giorno, o un clic, la accende o la spegne. Invio sul pulsante Programma, o un clic, la mette in elenco e in attesa. Si possono mettere più programmazioni. L'elenco le mostra. Il riepilogo dice ciò che è già avvenuto, quella in corso e ciò che è ancora in attesa. Se c'è già qualcosa in elenco, dopo dice solo: Per aggiungerne un'altra. Completa data, ora di inizio e ora di fine. In attesa, lo Stato dice quanto manca alla prossima, e si aggiorna da solo. Alt+P, oppure la lettera S, oppure un clic sullo Stato, lo dice a voce. All'ora detta parte da sola. All'ora di fine ferma e salva, senza la finestra Salva. A schermo e a voce: «Audio salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Le registrazioni programmate si chiamano Prima Programmazione, Seconda Programmazione, e così via, nell'ordine in cui si salvano. Poi la data e l'ora. Il conto riparte ogni giorno. Il Nome del file vale per la registrazione a mano. Poi chiede se ascoltare subito. La domanda dice il nome e il percorso di quel file. Invio su Ascolta subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude questa domanda. Esc chiude questa domanda. Il file resta salvato. Se finisce un'altra registrazione, si apre un'altra domanda, con il nome e il percorso di quel file. La domanda di prima resta aperta. Le programmazioni in attesa restano anche se chiudi RTAD o riavvii Windows. Alla riapertura RTAD le riprende. La Standalone deve essere aperta all'ora detta. Nell'Add-on NVDA deve essere aperto. Se Ogni giorno è acceso, dopo il salvataggio la stessa programmazione torna per il giorno dopo. Se chiudi solo il registratore, Invio su Lascia in attesa e chiudi, o un clic, lascia l'attesa. Il salvataggio lungo ha il tempo che serve, più dei 10 minuti di prima. Il file temporaneo può andare oltre le 6 ore. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.33: Se il commento di un post è una sola emoji, come 🫂 o 🎯, il nome del file è quell'emoji. Prima un testo di un carattere restava il nome dell'indirizzo, e a schermo e a voce: «La pagina non consegna il testo del post. Il nome resta quello dell'indirizzo.» Vale per Salva immagine e per il video. I due post di prova sono https://x.com/ilbianconerocom/status/2134381744115872037 (commento 🫂) e https://x.com/juventusfc/status/2134423545513951557 (commento 🎯). Un nome di sito o un invito ad accedere non diventa il nome. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.33: In Strumenti, Invio sulla voce Registratore audio, o un clic, apre la finestra. Da dove: Microfono, oppure Ciò che senti, come la dettatura. Ciò che senti usa il Missaggio stereo degli altoparlanti, non le cuffie. Il microfono, gli altoparlanti o le cuffie si scelgono nell'elenco Dispositivo. Formato: MP3 è già scelto. Freccia su e freccia giù scelgono anche M4A, WAV, FLAC, OGG, Opus o WMA. Per un formato diverso da WAV serve ffmpeg. Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. In registrazione il pulsante Pausa è già pronto, in cima. Spazio, oppure Invio su Pausa, o un clic, mette in pausa. Un Tab porta a Ferma. In pausa il pulsante è Riprendi: Spazio, Invio, o un clic, riparte. In pausa, Da dove e Dispositivo restano disponibili. Freccia su e freccia giù, oppure un clic, cambiano il microfono, Ciò che senti, o il dispositivo. Riprendi continua la stessa registrazione da lì. Mentre registri, senza pausa, Da dove e Dispositivo restano fermi. Pausa non apre il salvataggio. Invio su Ferma, un doppio clic, o un clic, ferma del tutto e apre la finestra per salvare. Mentre registri, le altre finestre di RTAD restano utilizzabili. Dopo il salvataggio il registratore resta aperto e i pulsanti restano. Il riproduttore può restare aperto. Se la finestra è ridotta a icona, Alt+Tab, oppure Invio sull'icona Registratore audio, o un clic, la riporta. Invio su Registra, o un clic, inizia un'altra registrazione. La lettera S, o un clic sullo Stato, dice il tempo. Invio sul pulsante Metti segnalibro, o un clic, salva il punto. Pausa e Ferma non lo creano. Alt+X, oppure Invio su Salva, o un clic, scrive il file. A schermo, subito: «Audio salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se quel nome c'è già, la finestra propone nome (1). Il nome resta entro 255 caratteri. La cartella è l'ultima usata dal registratore. Al salvataggio il livello sale verso -1 dB, dal microfono e da Ciò che senti, senza arrivare al taglio. Poi chiede se ascoltare subito. Invio su Ascolta subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude la domanda. Esc resta sul registratore. Il file resta salvato e in elenco. La dettatura resta quella che scrive il testo. Nella Standalone installata, in Esplora file, sul vuoto o su una cartella: Registra con RTAD. Invia a ha Registratore RTAD. Dalla 2.0.36, negli stessi posti, c'è anche il Registratore video: Invia a Registratore video RTAD, e Registra video con RTAD. Portable e Add-on: niente menu di Esplora file automatico. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.32: Dalla notte tra il 18 e il 19 dicembre 2026 la pagina normale di un post di X non consegna più la foto. Con Ctrl+Alt+V, o Descrivi da URL, si incolla l'indirizzo del post. RTAD chiede la pagina come l'anteprima di un link. Le foto tornano, fino a 40, con le caselle, come dalla 2.0.3. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate. Il nome del file è il commento del post, anche se è corto, come dalla 2.0.31. Un post con solo il video consegna anche la copertina, l'immagine che si vede accanto al video. A schermo e a voce: «Il post ha un video e un'immagine. L'indirizzo resta in elenco, come per un video: dopo lo scarico il menu del tasto applicazioni o del tasto destro ha tutte le voci, compreso Audio/video e Tutto sull'audio/video. Ora la descrizione dell'immagine.» Se il post non ha una foto sua né la copertina del video, e la pagina consegna l'immagine del collegamento, si prende quella. Se la pagina non consegna ancora la foto, a schermo e a voce: «La pagina non consegna un'immagine.» L'indirizzo resta in elenco. Il nome del video è il commento intero. Vale per la Standalone e per l'Add-on.</li>
                <li>Salva immagine, Salva video, Salva audio e gli altri scarichi: se quel nome c'è già nella cartella, la finestra propone nome (1), poi (2). Vale anche quando un'immagine o un video nuovo torna con lo stesso nome. Invio sul pulsante Salva immagine, Salva video o Salva audio, o un clic, salva con il nome proposto. Si può ancora scrivere il nome di prima e sostituirlo. Se il nome ha già (1), il successivo è (2). Il testo resta accanto al file appena salvato. Nella finestra: «Se quel nome c'è già, la finestra propone nome (1). Si può ancora scrivere il nome di prima e sostituirlo.» Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.31: Se la pagina di un post consegna un testo corto, come «#RomaJuve 🔜», il nome del file è quel testo. Prima un testo più corto di 12 caratteri restava il nome dell'indirizzo. Un nome di sito o un invito ad accedere non diventa il nome. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.31: Nell'editor, la prima volta che riapri un testo già salvato e, con Ctrl+Fine, sei già in fondo, Invio va a capo. Prima il primo Invio restava fermo e il secondo andava a capo. In mezzo al testo Invio va a capo, come già fa. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.31: Nel lettore PDF, se la pagina non ha un testo suo, a schermo e a voce: «Questa pagina non ha un testo suo. Invio sul pulsante Leggi le parole, o un clic, mette nel lettore le parole del disegno.» Le parole stanno nel riquadro: Cerca nel testo le trova, Copia testo le copia, il punto di lettura ci si può posare. Se accanto al PDF c'è già nome-pagina-N.rtad.txt, si usano quelle parole, senza rileggere il disegno. Se la pagina ha già un testo suo, si sente «Questa pagina ha già un testo suo.» Il pulsante non ha una lettera Alt. L'elenco Figure del PDF resta quello della 2.0.21. Il PDF sul disco resta com'è. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.31: In Scrivi nel PDF, la casella compare sulla riga dov'è il quadrato. Sul reso del 28/11, la casella a metà pagina accanto ai 30 euro, Spazio sulla riga la accende o la spegne, e un clic sulla casella fa la stessa cosa. A schermo e a voce: «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».» Nella 2.0.13 restava spenta, perché il nome del campo non è quella riga. Una casella già accesa dalla 2.0.13, accanto alla sua frase, resta così. Un quadrato lontano da ogni riga non compare. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.31: Nel lettore PDF, se la pagina è una tabella, a schermo e a voce: «Questa pagina è una tabella. Invio sul pulsante Leggi le righe, o un clic, legge le righe.» La prima riga è l'intestazione, poi ogni riga con le colonne separate da « | ». Cerca nel testo trova una cella. Salva testo scrive quelle righe. Se le parole non stanno in colonne, si sente «Questa pagina non è una tabella.» Il pulsante non ha una lettera Alt e sta accanto a Leggi le parole. Il PDF sul disco resta com'è. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.31: Nel lettore PDF, Invio sul pulsante Salva testo, o un clic, scrive il testo del riquadro. A schermo, subito: «Testo salvato in …», con tutto il percorso. La voce parte dopo quattro decimi di secondo, nella Standalone e nell'Add-on, così il nome del pulsante non la copre. Se quel nome c'è già, la finestra propone nome (1).rtad.txt. Si può ancora scrivere il nome di prima e sostituirlo. Vale anche per le parole messe nel lettore da Leggi le parole e da Leggi le righe. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.30: Nel lettore PDF, se il file ha una pagina sola, il campo Pagina mostra già 1. A schermo e a voce: «Questo PDF ha una pagina sola. Invio sul pulsante Figura di questa pagina, o un clic, apre il disegno. Il numero è già 1.» Se si scrive un altro numero, si sente che quella pagina non è nel file. Con più pagine si scrive il numero, oppure si sceglie una sezione che indica la pagina, come dalla 2.0.10. Se il sommario indica una pagina di un volume e questo file ne ha una sola, si apre la 1. L'elenco Figure del PDF resta quello della 2.0.21. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.29: Nel lettore di pagina, se il file è un .html o uno .htm sul disco, Invio sul pulsante Modifica il testo com'è, o un clic, apre quel file nell'editor, con i tag. Il lettore resta aperto e non scrive il file. Nell'editor, Invio su Salva, o un clic, oppure Ctrl+S, scrive il file. Poi, nel lettore, Invio su Ricarica, o un clic, mostra il testo nuovo. Il pulsante non ha una lettera Alt. Una pagina Internet, un capitolo EPUB, il corpo di un messaggio e un articolo di un feed non hanno questo pulsante: i loro link si aprono già nel lettore, con Invio o con un doppio clic. Un link che è un altro .html sul disco, una volta aperto, ha il pulsante. Invio sul file .html nell'elenco, o un doppio clic, resta il lettore di pagina. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.28: Con più finestre dello stesso tipo, per esempio più editor, più lettori di pagina o più riproduttori, Ctrl+Tab passa alla successiva. Ctrl+Maiusc+Tab torna alla precedente. Vale solo mentre sei già in RTAD. A schermo, nel titolo della finestra, e a voce, si legge il nome e quante sono, per esempio «Editor di testo — nome — 2 di 3.». Se ce n'è una sola, si sente «C'è solo questa finestra.» Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. Alt+Tab resta quello di Windows. Dalla finestra principale, da un editor e dal lettore del documento, Ctrl+T resta l'editor vuoto. Ctrl+Tab non è Ctrl+T e non è Alt+Tab. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.28: Dalla finestra in cui stai, Ctrl+T apre un'altra finestra vuota dello stesso tipo. Invio sulla stessa voce in Strumenti, o un clic, fa la stessa cosa. Vale per il riproduttore, Taglia e unisci audio/video, Taglia e unisci immagini, Converti audio e video, PDF e testo, Scrivi nel PDF e Confronta file. Quella in cui stai resta com'è. Nel riproduttore, quello che suonava va in pausa. In Converti, Alt+T resta Converti tutti. In Taglia e unisci audio/video, Alt+T resta Tieni. In Taglia e unisci immagini, Alt+T resta Tieni questo taglio. In PDF e testo, Alt+T resta Tieni queste pagine. Ctrl+T non è Alt+T. Nella dettatura, Ctrl+T dice «La dettatura è già aperta.» La fotocamera resta da sola, finché la si chiude. Tutto sull'audio/video e Tutto sull'immagine si avviano una alla volta: finché scegli, le altre finestre aspettano; dopo Avvia la principale torna libera, e una seconda analisi dice «Analisi già in corso. Attendi il risultato, poi potrai avviarne un'altra.» Alt+T, sulla finestra principale, resta Tutto il PC. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.28: In Confronta file, Alt+C chiude. Alt+C, oppure Invio sul pulsante Chiudi, o un clic, chiude. Anche Esc chiude. Alt+O, oppure Invio sul pulsante Confronta, o un clic, confronta. Nella scelta dei file, Alt+C cambia cartella: lì non chiude. Alt+C non è Alt+O. Alt+A aggiunge e Alt+L toglie, come prima. Copia non ha una lettera: Invio sul pulsante, o un clic. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.27: Nel lettore di pagina, il testo dice i titoli, il grassetto e gli elenchi, a schermo e a voce. Un titolo è «Titolo 1.» con il suo livello, poi le parole. Un grassetto è «grassetto:» e le parole. Un elenco è «Elenco.» e ogni riga «Voce.». Un elenco numerato è «Elenco numerato.» e le righe 1., 2., 3. Vale per una pagina Internet, un file .html sul disco, un capitolo EPUB, il corpo HTML di un messaggio e un articolo di un feed. Invio sul file .html, o un clic, non apre l'editor. Il tetto della pagina è 8 MB. Sopra, si sente «La pagina supera 8 MB. Aprila nel browser di Windows.» Le parti che il sito disegna solo dopo restano in quel browser. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.26: Invio su una voce, o un clic, apre la finestra e la porta in primo piano una volta. Il focus va sul primo controllo, e solo se non c'è già una domanda. Vale per l'editor, le immagini, i file, l'audio e il video, e per le altre finestre di lavoro. Il ritorno sulla chat resta com'è. Lo scarico e la stampa, che si aggiornano da soli, non si alzano. Se a scarico finito un'altra finestra trattiene il resoconto, si sente «Il resoconto è dietro. Alt+Tab, o un clic sulla barra che lampeggia, lo porta davanti.» La stessa frase resta scritta nel resoconto. Vale per la Standalone e per l'Add-on. Se mentre scarichi un video scarichi anche un'immagine, o fai due lavori insieme, e una delle due finestre sembra non disponibile, Alt+Tab passa da una all'altra e ciascuna torna fruibile. Chi vede: un clic su ciascuna delle due finestre, o sulla sua icona nella barra di Windows.</li>
                <li>Resta dalla 2.0.26: Nel resoconto di audio, video e immagini, Invio sul pulsante Modifica testo, o un clic, apre quel testo nell'editor. Qui non si scrive. Invio sul pulsante Glossario, o un clic, apre Glossario trascrizioni, lo stesso di Strumenti. Una correzione nel glossario vale per le prossime trascrizioni. Una nota solo in questo testo resta nel file, quando salvi nell'editor. Questo resoconto resta com'è finché non lo riapri. I due pulsanti non hanno una lettera Alt. Nel lettore del file .rtad.txt questi pulsanti c'erano già dalla 2.0.23. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.26: Nel riproduttore, la lettera B, o un clic sulla scheda, dice il nome del file, sempre. Se nel file ci sono titolo e autore, li dice anche. Non dice «Cerco il brano.» da sola. Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt. La lettera S, o un clic sullo stato, dice il punto in cui sei e il nome del file. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.26: Nel riproduttore, Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Pausa e Ferma non lo creano da soli. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. I segnalibri restano se chiudi e esci. Dopo Ferma, Invio su Riprendi, o un clic, riparte da quel punto. Il pulsante non ha una lettera Alt. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.25: Aprendo un file che c'è già, testo o Word, RTF, DOC, ODT, la cartella proposta è quella del file. Invio su Sfoglia, o un clic, ne propone un'altra. L'ultima cartella ricordata resta il punto di partenza per un file nuovo e per Salva con nome senza un file sotto. Salvare sul posto non la sostituisce. Salvare in un'altra cartella sì. Immagini, audio, video e dettatura tengono le loro cartelle. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.25: In chat, Invio su un file .eml, o un clic, lo allega. Gemini riceve il testo del messaggio, intestazioni e corpo, come nel lettore. Non il MIME grezzo. Se non c'è testo, si dice «non c'è testo da leggere.» Non entrano le caselle Thunderbird senza estensione, i file .mbox interi e i .msg di Outlook. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.25: Tutti i file, nel nome. Nell'elenco Estensione, la voce Tutti i file si sceglie con le frecce, o con un clic. Salvando, il nome può finire con l'estensione scritta, anche .html o .htm. Si salva il testo, con i tag. Il .html e lo .htm aperti dall'elenco restano il lettore di pagina: Invio sul file non apre l'editor. I resoconti .rtad.txt e .chat.txt restano nel lettore. Esegui resta solo su .cmd, .bat, .ps1 e .py. L'elenco delle estensioni non guadagna una voce HTML. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.24: Modifica Word, RTF, DOC e ODT nell'editor, come i file di testo. Invio sul file, o un doppio clic con RTAD predefinito, li apre qui. Nel menu del risultato, Invio sulla voce Apri e modifica testo, o un clic, fa la stessa cosa. La cartella è in vista e ricorda l'ultima usata. Invio su Sfoglia, o un clic, ne sceglie un'altra. Il nome resta entro 255 caratteri: se è più lungo, lo Stato dice «Il nome resta entro 255 caratteri.» Invio su Salva, o un clic, oppure Ctrl+S, scrive in quella cartella. Se il file c'è già, si può salvare lì. Invio su Salva con nome, o un clic, cambia nome e cartella e scrive una copia. La codifica non si sceglie. Il file di partenza resta com'è finché non salvi su quel percorso. Un vecchio .doc si salva come .docx accanto; il .doc resta com'è. Se chiudi il programma e un testo è cambiato, anche uno solo, la domanda chiede: Salva e chiudi, Non salvare, oppure Annulla. Se sono più di uno, li elenca tutti, poi si chiede uno per uno. Invio sul pulsante, o un clic. Stili, link, allineamento e giustificazione non sono il Word completo: al salvataggio i paragrafi si riscrivono. L'operatore integrato viene dopo. La voce Apri in sola lettura con l'app predefinita resta a parte: Invio, o un clic, apre una copia e non scrive qui. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.24: Al ritorno sulla chat, dopo Alt+Tab o dopo l'icona, il cursore torna nel campo «La tua domanda», nel punto in cui stavi scrivendo. Le lettere si scrivono subito. Il lettore e la dettatura restano come sono. Se tornando sulla chat NVDA dice riquadro, o le lettere non si scrivono, Tab e poi Maiusc+Tab, oppure prima Maiusc+Tab e poi Tab, rimettono il cursore nel campo della domanda. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.24: Nel lettore PDF, Invio sul pulsante Stampa il PDF, o un clic, oppure Alt+Y, stampa tutto il file, com'è l'originale, con il giro che il PDF ha già. Non si sceglie una pagina. Anche dal menu del risultato, su un PDF, Invio sulla voce Stampa il PDF, o un clic, stampa tutto il file. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è Stampa il PDF. Invio sulla voce, o un clic, stampa tutto il file. Portable e Add-on: niente menu di Esplora file. Il menu dentro RTAD, sull'elenco, resta. Invio sul pulsante Stampa una scelta, o un clic, oppure Alt+J, apre la finestra: si scelgono pagine, sezioni o capitoli, ciò che il file ha davvero. Invio sul pulsante Stampa questa scelta, o un clic, stampa solo quella scelta, dal file originale. Se si chiede qualcosa che non c'è, a voce e a schermo si dice che cosa c'è e che cosa non c'è. Stampa immagine resta la figura, dalla 2.0.10. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.24: Nel riproduttore, un file di sole parole, lungo e senza titolo né autore nel file, non viene cercato come brano a ogni pausa. La lettera S, oppure un clic sullo Stato, dice il punto in cui sei e il nome del file. Alt+P, o Invio sul pulsante Pausa, o un clic, mette in pausa o riprende: in questa finestra non è lo Stato della finestra principale. In pausa il pulsante diventa Riprendi. La lettera B, o un clic sulla scheda, dice il nome del file e non cerca il brano. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.23: Ctrl+T apre un editor vuoto, dalla finestra principale, da un editor già aperto e dal lettore del documento. Quello in cui stai resta com'è. Il nuovo dice «Nuovo testo, senza nome.» Invio sulla voce Editor di testo in Strumenti, o un clic, fa la stessa cosa. Alt+T resta Tutto il PC. Ctrl+T non è Alt+T. Esc chiude solo la finestra che ha il focus: se il testo non è cambiato, il file resta com'è; se è cambiato, resta la domanda Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. L'applicazione resta aperta. Vale per la Standalone e per l'Add-on.</li>
                <li>Un doppio clic su un file .rtad.txt, o su un file .chat.txt, apre il resoconto, con la trascrizione. A schermo e a voce: «Apro il resoconto, con la trascrizione. Il file sul disco resta com'è.» Il file sul disco resta intero. Vale per la Standalone e per l'Add-on.</li>
                <li>Nel resoconto, Invio sul pulsante Modifica testo, o un clic, apre quel testo nell'editor. Qui non si scrive. Invio su Salva, o un clic, scrive il file. Se annulli, il file resta com'è. Il resoconto che stai leggendo resta com'è finché non lo riapri. Invio sul pulsante Glossario, o un clic, apre Glossario trascrizioni, lo stesso di Strumenti. I due pulsanti non hanno una lettera Alt. Se chiudi il programma e un editor ha il testo cambiato, la domanda è la stessa di Esc: Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. Il nome del file è nella domanda. Salva e chiudi apre nome e cartella, anche se il file c'è già. Il nome si può lasciare o cambiare. Invio su Sfoglia, o un clic, cambia la cartella. Poi Invio, oppure Invio su Salva, o un clic, scrive il file. Annulla resta nel programma. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.22: In Strumenti, Invio sulla voce Editor di testo, o un clic, apre l'editor, come il Blocco note. La finestra principale resta utilizzabile. Puoi tenere aperti due testi. Scrivi nel riquadro. Invio va a capo. Ctrl+Z annulla l'ultima scrittura nel riquadro. La cartella ricorda l'ultima usata. Invio su Sfoglia, o un clic, ne sceglie un'altra. Il nome del file resta entro 255 caratteri: se è più lungo, lo Stato dice «Il nome resta entro 255 caratteri.» Invio su Salva, o un clic, oppure Ctrl+S, scrive in quella cartella, con la codifica e l'estensione scelte. Codifica: UTF-8, UTF-8 con BOM, ANSI (Windows), UTF-16. Se ANSI non tiene un carattere, lo Stato lo dice e il file si salva in UTF-8. Estensione: testo, log, csv, md, ini, cmd, bat, ps1, json, xml, py. Il .html resta il lettore di pagina. I resoconti .rtad.txt e .chat.txt restano nel lettore. Invio sul file, in elenco, lo apre qui e non lo lancia. Invio su Esegui, o un clic, lancia un comando .cmd, .bat, .ps1, oppure uno script .py. Prima chiede. Il pulsante già pronto è Annulla. Tab su Esegui, poi Invio, oppure un clic, lo lancia. Resta aperta la finestra, così leggi l'esito. Invio su Salva con nome, o un clic, porta sul nome: si può cambiare, poi Salva. Il file di prima resta com'è. I punti di lettura sono quelli del lettore, nella cartella comune. Si possono segnare anche prima di salvare: Ctrl+B, oppure Invio su Segna punto di lettura, o un clic. Si scrivono sul file con Salva. Alla riapertura riprendi dall'ultimo. Ctrl+Maiusc+B torna all'ultimo. Nell'elenco, frecce e Invio, oppure un doppio clic, vanno a quel punto. Un clic solo seleziona. Se il nome del file cambia in Windows, i punti restano sul nome di prima. Salva con nome li porta sul nome nuovo. Invio su Copia testo, o un clic, copia il testo. Se c'è una selezione, copia quella. Invio su Incolla, o un clic, incolla gli appunti. Invio su Cerca, o un clic, oppure Ctrl+F, cerca nel testo. F3, oppure Invio su Trova successivo, o un clic, trova la parola dopo. Maiusc+F3, oppure Invio su Trova precedente, o un clic, trova la parola prima. Invio su Stampa, o un clic, oppure Ctrl+P, manda il testo alla stampante predefinita. Puoi scegliere «Microsoft Print to PDF» se serve un PDF. Ctrl+P sulla finestra principale resta la stampa dei risultati. Alt+P legge lo Stato. Due volte di seguito lo copia. Un clic sull'etichetta Stato fa la stessa cosa. Chiudi, se il testo è cambiato, chiede: Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. In Strumenti, Imposta RTAD predefinito per i testi e i documenti… apre le app predefinite di Windows: con il Setup installato RTAD compare per i .txt e per i documenti Word e RTF. Il .txt si modifica qui. Word, RTF e simili si aprono in sola lettura: Invio sul pulsante Apri in sola lettura, o un clic, apre una copia con l'app predefinita. Il file di partenza resta com'è. Sempre lo scegli tu. Portable e Add-on aprono le impostazioni e non registrano. Modificarli come Word viene dopo. Vale per la Standalone e per l'Add-on.</li>
<li>Un corso si scarica con Firefox aperto, dalla lezione che stai guardando. Ctrl+Alt+V, oppure incolla, oppure trascina l'indirizzo: «L'indirizzo è in elenco» e lo scarico non parte. Invio sulla voce Audio/video da questo URL, o un clic, apre Tutto sull'audio/video. Lo scarico parte con Invio su Avvia analisi, o un clic. Se il corso ha più lezioni: «Il corso ha più lezioni. In Firefox apri la lezione da scaricare, poi Avvia di nuovo.» Se Firefox non consegna il video: «Il corso non ha consegnato il video. In Firefox la pagina del corso deve essere aperta, poi Autorizza di nuovo.» Chrome, Edge, Brave, Opera e Vivaldi non usano questo metodo. «Contenuto protetto (DRM). Resta non scaricabile.» Annulla resta sulla finestra anche mentre Gemini sale. Nella dettatura, dopo Alt+Tab il focus torna sul controllo dov'eri. Con Pause e punteggiatura, una pausa chiude la frase e una pausa lunga va a capo. Se un tratto non è stato letto, lo Stato lo dice: «Un tratto non è stato letto.» Alt+P lo ridice. A testo finito: «Il testo è arrivato in fondo. L'audio resta finché non salvi.» Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.21: Nel lettore PDF, sotto il pulsante Figura di questa pagina, l'elenco Figure del PDF elenca le figure disegnate nel file, nell'ordine delle pagine. Dopo qualche secondo senti quante ce ne sono, per esempio Figure: 98. Invio o doppio clic sulla riga apre Tutto sull'immagine. Un clic solo seleziona. Salva immagine è il primo pulsante dopo il report, quando arrivi dall'elenco: Invio, con Salva immagine attivo, e un clic salvano la copia accanto al PDF, con nome PDF-pagina-N-figura-M. Salva testo propone lo stesso nome con .rtad.txt. La riga Esito salvataggio e la voce, nella Standalone dopo quattro decimi di secondo, dicono «salvato in» con tutto il percorso. Nell'Add-on la frase è detta subito. Alt+Tab dal lettore torna sull'elenco figure, sul campo Pagina o su Figura di questa pagina, non sul riquadro del testo. Figura di questa pagina resta com'era dalla 2.0.10: pagina intera, Salva testo e Salva immagine accanto al PDF, con Salva testo prima di Salva immagine in quella finestra. Anche la copertina a tavolozza entra nell'elenco, in grigio o a colori. I segni più piccoli di 48 pixel restano fuori: per quelli, e per la pagina intera, resta Figura di questa pagina. Nella finestra Salva della Standalone, l'etichetta Tipo di file sta prima della casella, e Maiusc+Tab dal tipo di file torna sul nome del file. In Strumenti, Imposta RTAD predefinito per i PDF… apre le app predefinite di Windows: con il Setup installato RTAD compare tra le app PDF; Sempre lo scegli tu. Portable e Add-on aprono le impostazioni e non registrano il programma. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.20: In Strumenti, Invio sulla voce Dettatura vocale, o un clic, apre la finestra e la lascia aperta, come il riproduttore e i documenti. La finestra principale resta utilizzabile: mentre il testo finisce di scriversi puoi cercare, leggere e scaricare. Invio sulla voce un'altra volta, o un clic, riporta sulla dettatura già aperta. Ctrl+F porta al campo Cerca nel testo. Invio, o Alt+Y, oppure Invio sul pulsante Trova ancora, o un clic, trova la parola dopo. Alt+Maiusc+Y, oppure Invio sul pulsante Trova precedente, o un clic, trova la parola prima. Alt+Y resta Trova ancora. Alt+Maiusc+Y non è Alt+Y. Ciò che senti prende il Missaggio stereo degli altoparlanti, non le cuffie. La lezione resta sugli altoparlanti. In NVDA imposti l'uscita audio sulle cuffie: i comandi li senti tu, e non entrano nel testo. Non c'è un secondo mixer. Dopo Ferma la registrazione è già chiusa: anche con NVDA sugli altoparlanti, quello che dici da lì in poi non entra. I minuti di attesa sono solo la scrittura del testo, e con la finestra libera li usi per il resto. Salva video ricorda la cartella dei video. Salva audio ricorda la cartella degli audio. Salva immagine ricorda la cartella delle immagini. La dettatura ricorda la sua, e non cambia le altre. Un documento già sul PC propone la cartella del file. Un allegato PDF ricorda la sua. Una conversazione ricorda la sua. Nell'Add-on il microfono si apre senza gli effetti di Windows: la voce di NVDA non prende il posto del parlato. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.19: In Strumenti, Invio sulla voce Dettatura vocale, o un clic, apre la finestra. Nell'elenco Da dove: Microfono, oppure Ciò che senti. Ciò che senti usa il Missaggio stereo: registra ciò che sta suonando, senza prendere gli altoparlanti, così il video può continuare e la lezione si può scrivere mentre la si ascolta. Il microfono si sceglie nell'elenco Dispositivo. Con Ciò che senti quell'elenco non si usa. Ascolta, con Invio o un clic, parte subito. La prima volta Windows chiede il microfono: nell'Add-on compare NVDA, nella Standalone installata il programma. Python lo chiede solo a chi avvia dal sorgente. Dopo Consenti si è già in ascolto. Durante l'ascolto Precisione è spenta e torna dopo Ferma. Whisper non è dentro l'Add-on: sta sul PC, insieme alla Standalone. Se c'è già, non chiede. Se manca, chiede prima di scaricarlo. Nell'elenco Lingua: Italiano, English, oppure Rileva da solo. Parole della lezione, separate da virgole: il modello le tiene presenti. Per esempio irisina, ippocampo, ufficio. Al primo ascolto il campo può restare vuoto: il modello indovina da solo e non lo riempie. Serve quando si riascolta, o quando i termini si sanno già. La casella Pause e punteggiatura, con Spazio o un clic, accende o spegne: una pausa nel parlato chiude la frase, una pausa lunga va a capo. Per correggere una parola: parmigiano = Parmisano. Si cambia solo quella coppia, anche nel testo già scritto: sessuale da sola non diventa testuale. Le coppie stanno nello stesso campo, separate da virgola, punto e virgola o a capo. Il campo è una riga sola. Restano su questo PC per le dettature successive, nella Standalone e nell'Add-on, e non dentro il file salvato. Il tempo dell'avanzamento parte da Ascolta, non è il punto del video. Salva si può premere anche mentre scrive: il file tiene il testo di quel momento, e si salva di nuovo al 100 per cento. La casella Segna l'ora, con Spazio o un clic, mette l'orario all'inizio di un tratto. L'orario parte da quando inizi ad ascoltare e non conta la pausa. Nome del file: il titolo va prima della data, giorno, mese, anno e ora, per esempio Lezione spalla-05-12-2026-1156. Il titolo arriva a 234 caratteri. Data e .txt restano, e il nome intero resta entro i 255 di Windows. Se il campo resta vuoto, il file si chiama Dettatura. Alt+O, oppure Invio sul pulsante Ascolta, o un clic, inizia. Alt+U mette in pausa. Alt+D riprende. Alt+E ferma e chiede: Salva e azzera, oppure Tieni il testo. Invio sul pulsante, o un clic. Salva e azzera lo archivia e il prossimo ascolto parte vuoto. Tieni il testo lo conserva anche se chiudi: alla riapertura resta qui. Esc, oppure Annulla, continua. Nel testo si scrive e si corregge. Ctrl+F porta al campo Cerca nel testo: Invio, o Alt+Y, trova la parola dopo. Alt+X salva il testo. Alt+J copia tutto il testo. Alt+W cancella il testo, dopo la domanda. Avanzamento: la frase e la barra dicono la percentuale. 100 per cento vuol dire che il testo è arrivato dove è arrivato l'audio. Alt+P legge lo Stato e l'avanzamento. Due volte di seguito lo copia e lo rilegge. Un clic sullo Stato, o sull'avanzamento, fa la stessa cosa. Con Ciò che senti, per quel momento la cattura si ferma, così quella voce non entra nel testo. Invio sul pulsante Chiudi, o un clic, chiude. Esc fa lo stesso. Se il testo non è salvato, lo chiede. Nell'elenco Precisione: Veloce, oppure Grande. Veloce pesa circa 487 MB. Grande pesa circa 3 GB e si scarica solo se si dice sì. Se il modello scelto è già sul PC, si usa quello e non si scarica di nuovo. Se manca, si chiede prima. La voce di questo programma, e quella di NVDA, se escono dagli altoparlanti, possono finire nel testo, anche dal microfono. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.18: In Confronta file, un audio o un video si trascrive e poi si confrontano le frasi, come già per i testi dalla 1.8.9. Invio sul pulsante Confronta, o un clic, mostra e dice solo le parti diverse, con il nome del file davanti. Se accanto al file c'è già la trascrizione, si usa quella. Se Whisper è già sul PC, si usa quello. Se c'è la chiave Gemini, a schermo e a voce: «Trascrizione con Gemini di nome. Attendere.» Se non c'è né Whisper né la chiave: «Per confrontare il parlato serve Whisper sul PC, oppure la chiave Gemini, da Strumenti.» e su quel file «Nessun parlato letto.» Un'immagine resta con l'OCR già scelto. Se non ci sono lettere: «Nessun testo letto.» Vale per la Standalone e per l'Add-on.</li>
<li>L'audio o il video scaricati restano finché il resoconto è aperto. Sfoglia, il trascinamento, «Apri con» di un altro file, o una ricerca nuova, non li cancellano. Invio sul pulsante Salva audio, o un clic, e Invio sul pulsante Salva Video, o un clic, li trovano. Quando il resoconto si chiude, se il file non è più in elenco, il temporaneo si toglie. Un documento o un'immagine già sul PC non rientrano: aprirne un altro non li toglie. Vale per la Standalone e per l'Add-on.</li>
<li>Nella Standalone, l'aggiornamento può durare quanto serve. Invio su Sì nella domanda, o un clic, scarica la Portable o il Setup anche se il file è grosso: non si ferma più a due minuti. Se la rete si interrompe, a schermo e a voce: «Errore download.» e il file a metà viene tolto. L'Add-on apre la pagina di download, come prima.</li>
<li>Nella cronologia di Gemini, dopo che la conversazione ha il nome nuovo, se riguarda un'immagine ancora sul PC, una finestra chiede il nome del file. La stessa frase è a schermo e a voce. Invio sul pulsante Il file resta com'è, o un clic, lascia il nome dell'immagine. Invio sul pulsante Il file prende il nome della conversazione, o un clic, rinomina anche il file, nella stessa cartella. Se quel nome c'è già, si aggiunge (1). Esc lascia il nome dell'immagine. Il contenuto della conversazione resta com'è. La stessa finestra si apre anche quando la stessa immagine riprende una conversazione che ha già un nome suo, diverso da quello del file. Invio sul pulsante Salva, o un clic, propone quel nome per il testo della chat. Se il testo della chat ha già quel nome, si aggiunge (1). Vale per la Standalone e per l'Add-on.</li>
<li>In Confronta file, Invio sul pulsante Salva testo, o un clic, propone un nome con i file confrontati, nella cartella del primo file. Con due file: Confronto-nome1-e-nome2. Da tre file in su restano i primi due nomi e si aggiunge e-N: N è quanti file sono. Se i nomi sono lunghi, resta il principio di entrambi. Se quel nome c'è già, si aggiunge (1). Vale per audio, video, immagini e testi, nella Standalone e nell'Add-on.</li>
<li>Resta dalla 2.0.17: Se nel file non ci sono titolo né autore, il servizio può darti titolo e autore, quando quel brano è nel suo catalogo. In Strumenti, Invio sulla voce Chiave AcoustID…, o un clic, apre la finestra dove si incolla la chiave. Anche il pulsante Chiave AcoustID…: Invio, o un clic. Nel riproduttore, un'unione fatta in Taglia e unisci tiene il titolo e l'autore di ogni pezzo. Mentre quel pezzo suona, la scheda dice «Adesso: …. Autore: ….». La lettera B, fuori dai campi di testo, oppure un clic su quella riga, dice la scheda. La lettera S dice il punto in cui sei e, se ci sono, titolo e autore. La lettera B due volte, o un secondo clic sulla scheda, copia il brano. La lettera S due volte, o un secondo clic sullo stato, copia lo Stato. Se nel file c'è già un titolo, la scheda inizia con «Titolo:»: quelle parole sono scritte nel file, e il servizio non è chiamato. Se titolo e autore non ci sono, la scheda dice «Questo file non ha titolo né autore. Nome del file: ….». Non dice «Cerco il brano.». Non dipende dal resoconto salvato. Un file unito prima di questa versione ha una scheda sola, finché non lo riunisci qui: gli originali restano com'erano. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.17: La chiave da incollare è una sola, la chiave dell'utente. La chiave dell'applicazione è già nel programma. In Strumenti, Invio sulla voce Chiave AcoustID…, o un clic, apre la finestra. Anche il pulsante Chiave AcoustID…: Invio, o un clic. Si incolla la chiave. Invio su Salva, o un clic, la tiene. Esc annulla. Se il campo è vuoto, Invio su Salva, o un clic, la toglie. La chiave sta sul PC, in %AppData%\\Roaming\\RTAD, la stessa per la Standalone e per l'Add-on. Su https://acoustid.org/login si scrive il proprio indirizzo e-mail. Il sito manda un link e un codice: si apre il link, oppure si incolla il codice. Poi, nella pagina della chiave API, si copia la prima, la chiave dell'utente. Non si crea un'applicazione. fpcalc non è dentro il programma: si scarica https://github.com/acoustid/chromaprint/releases/download/v1.6.2/chromaprint-fpcalc-1.6.2-windows-x86_64.zip , si apre lo zip e si copia fpcalc.exe nella stessa cartella di ffmpeg.exe. Se ffmpeg sta in C:\\ffmpeg\\bin, fpcalc.exe sta lì. Il servizio gratuito è per un uso non commerciale. Dal 1° gennaio 2027 la chiave dell'utente è obbligatoria. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.17: Conversazioni Gemini resta aperta, come il lettore del documento, Scrivi nel PDF, il riproduttore, Taglia e unisci, Converti, le immagini e PDF e testo. Si possono tenere insieme: la finestra principale resta utilizzabile. Esc, oppure Invio sul pulsante Annulla o un clic, chiude solo Conversazioni. Una domanda breve resta davanti finché si risponde; poi le altre finestre tornano utilizzabili. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.16: Nel riproduttore, sotto il nome del file, la scheda dice titolo, autore, album, anno e genere, se il file li ha. La lettera B, fuori dai campi di testo, oppure un clic su quella riga, la dice. La lettera S dice il punto in cui sei e, se ci sono, titolo e autore. Se il file ha dei capitoli, mentre suona la scheda diventa il capitolo in cui sei, a schermo e a voce. Se titolo e autore non ci sono: «Questo file non ha titolo né autore. Nome del file: ….» La lettera S due volte, o un secondo clic sullo stato, copia lo Stato. La lettera B due volte, o un secondo clic sulla scheda, copia il brano. Un secondo riproduttore si apre accanto: quello che suonava va in pausa, e lo dice. Per passare all'altro, Ctrl+Tab passa al successivo. Ctrl+Maiusc+Tab torna al precedente. Vale solo mentre sei già in RTAD. Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. Alt+Tab resta quello di Windows. La domanda Riprendere la riproduzione resta aperta: le altre finestre si usano. Vale per la Standalone e per l'Add-on.</li>
<li>Sulla scelta delle immagini di una pagina o di un post, la casella Deseleziona tutto. Spazio, o un clic, le spegne tutte. Spazio di nuovo, o un clic, le riaccende. Il resto resta: tutte accese all'apertura, Solo la prima, Scarica e descrivi. Invio sul pulsante Annulla, o un clic, chiude e l'indirizzo resta in elenco. Esc fa lo stesso. Da quell'indirizzo, nel menu del tasto destro o del tasto applicazioni: Audio/video da questo URL. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.15: Una ricevuta PDF con le lettere in una lista, come quella di Yoast del 30/11/2026, si legge: Invoice, Yoast, Torino e €101.46. Invio sul pulsante Leggi documento, o un clic, apre il lettore, e Salva testo scrive quelle parole. Prima il testo salvato iniziava con opqrstu. La stessa lista, in un altro PDF scritto allo stesso modo, si legge senza un intervento nuovo. L'euro e le lettere accentate escono da quella lista. Una pagina che è solo una scansione resta una scansione: lì serve l'OCR. Vale per la Standalone e per l'Add-on.</li>
<li>In Confronta file, già dalla 1.8.9, un'immagine si legge con l'OCR già scelto. Invio sul pulsante Confronta, o un clic, mostra e dice solo le parti diverse, con il nome del file davanti. Se sull'immagine non ci sono lettere, a schermo e a voce: «Nessun testo letto.» Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.14: Nella ricerca, un PDF e un EPUB elencano ogni punto in cui stanno le parole, come già fa un documento. In un PDF la riga dell'elenco dice «Testo PDF, riga N». In un EPUB dice «Testo EPUB, paragrafo N». Invio o un doppio clic apre il file nel lettore. Un clic solo seleziona la riga. Nel lettore, Ctrl+F, oppure Invio sul pulsante Cerca nel testo, o un clic, scorre il testo già aperto, un punto alla volta. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.14: Nel riproduttore, la lettera S, fuori dai campi di testo, oppure un clic sull'etichetta Stato, dice il punto in cui sei adesso. Mentre il file suona, è l'orario vero. Quando l'audio arriva in fondo da solo, a schermo e a voce: «Fermo. La riproduzione è finita. Sei a …, su ….» I due tempi sono la durata del file. La S lo ridice. Pausa e Ferma non creano il segnalibro. Dalla 2.0.26, Invio sul pulsante Metti segnalibro, o un clic, lo salva. A file finito, il punto è la durata. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.13: Un PDF con un byte vuoto tra le lettere, come una ricevuta, ha le righe nel lettore. Invio sul pulsante Leggi documento, o un clic, lo apre. Prima le righe erano zero. A schermo e a voce ci sono le parole, la data e il numero. Descrivi immagine resta sul marchio. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.13: Il riproduttore, Scrivi nel PDF, Taglia e unisci, Converti, le immagini e PDF e testo restano finestre a sé. La musica continua. Alt+Tab torna alla finestra principale, oppure un clic su di essa. NVDA non dice che non è disponibile. Non c'è un numero massimo di finestre. Il programma è uno solo, dalla 1.7.4: un secondo avvio consegna il file a quello già aperto. Una sola analisi alla volta: «Analisi già in corso. Attendi il risultato, poi potrai avviarne un'altra.» Una domanda breve ferma le altre finestre solo finché si risponde. La fotocamera resta da sola, finché la si chiude. Nel riproduttore, la lettera S, fuori dai campi di testo, oppure un clic sull'etichetta Stato, dice a che punto sei, sulla durata: «In riproduzione. Sei a …, su ….» Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.13: In Scrivi nel PDF, se a destra della voce c'è un riquadro vuoto, la prima lettera lo dice subito, a voce e a schermo: «Il dato è nel riquadro a destra della voce.» Il dato va in quel riquadro. Due scritte distanti pochi punti restano due righe. Se la riga esce dalla pagina, due bip e lo Stato dice: «La riga esce dalla pagina. Non si vede: «…».» Alt+P lo ridice, due volte di seguito lo copia. Un clic sull'etichetta Stato fa la stessa cosa. Se accorci finché entra: «Ora la riga entra nella pagina.» oppure «Ora il dato entra nel riquadro a destra della voce.» Il conto dei caratteri arriva dopo Firma o Riscrivi, non mentre si scrive. La misura è quella scelta nell'elenco Misura. Alt+E, oppure Invio sul pulsante Riscrivi, o un clic, salva la pagina e non accende le caselle. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.13: Se la casella di un modulo sta accanto alla sua frase, compare come casella. Tab dalla pagina in sola lettura ci arriva. Maiusc+Tab dalla pagina in modifica ci arriva, poi alla pagina in sola lettura. Spazio sulla riga della frase, nella pagina in sola lettura e in quella in modifica, la accende o la spegne e non scrive uno spazio. Un clic sulla casella fa la stessa cosa. Lo Stato dice «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».» Se il quadrato non sta accanto alla frase, non compare e resta spento. Vale per la Standalone e per l'Add-on.</li>
<li>Resta dalla 2.0.12: In Strumenti, Invio sulla voce Scrivi nel PDF, o un clic, apre la finestra. Anche dal menu del risultato, su un PDF: Scrivi nel PDF. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è Scrivi nel PDF. Invia a ha Scrivi nel PDF RTAD. Portable e Add-on: niente menu di Esplora file automatico. Pagina 1 è la prima del file. La pagina, in sola lettura, mostra il testo di questa pagina. Le frecce e un clic scelgono la riga. Pagina su e Pagina giù cambiano pagina. Invio sul pulsante Pagina precedente o Pagina successiva, o un clic, fa la stessa cosa. Invio o doppio clic sulla pagina porta sulla pagina in modifica. Tab fa la stessa cosa. La pagina in modifica è la stessa pagina, tutta. Invio va a capo: si può scrivere tra una riga e l'altra. Backspace cancella il carattere prima del cursore, Canc quello dopo. Le frecce e un clic si muovono nel testo. Pagina, riga e carattere non si dicono da soli. La lettera S, fuori dalla pagina in modifica, oppure Alt+P, li legge. Un clic sull'etichetta Stato fa la stessa cosa di Alt+P. Nella pagina in modifica la lettera S scrive la esse. La pagina in sola lettura si aggiorna subito, a schermo. Maiusc+Tab torna sulla pagina. Se la pagina è modificata e non ancora scritta, lo Stato lo dice. Nell'elenco Posto, freccia su e giù scelgono dove scrivere: sotto la riga, in alto a sinistra, in alto al centro, a metà pagina a sinistra, in basso a sinistra, in basso a destra, oppure su una pagina bianca nuova. Nell'elenco Carattere: Helvetica normale o grassetto, Times normale o grassetto, Courier a spaziatura fissa. Nell'elenco Misura: piccolo 10, normale 12, grande 16, titolo 22. Alt+E, oppure Invio sul pulsante Riscrivi, o un clic, salva sempre questa pagina. Lo Stato dice Salvato, e il nome del file. C'è tutto quello che è in questa pagina. Dopo una nota, un segno o la firma, il cursore resta dove hai finito. Lo Stato dice prima quello che hai appena fatto, poi la pagina e la riga. Chiudi non scrive: se c'è qualcosa da scrivere, la prima volta lo dice. Se il carattere del PDF lo permette, la riga di prima viene sostituita. Altrimenti un rettangolo bianco la copre e sopra resta la scritta nuova: lo Stato lo dice, perché un lettore potrebbe ancora leggere la riga di prima sotto il bianco. Invio sul pulsante Scritta nuova, o un clic, oppure Alt+U, aggiunge la riga del cursore nel posto scelto nell'elenco Posto. Il posto di partenza è sotto la riga selezionata. Invio sul pulsante Collegamento web, o un clic, oppure Alt+W, mette il nome del sito dove sta il cursore, nella pagina in modifica. Se quel nome è già sulla riga, resta lì e diventa il collegamento. Nel campo Nome del sito si scrive il nome, per esempio Juventus. Nel campo Indirizzo si scrive l'http. Sono il collegamento, non la firma. Nel PDF salvato quelle parole sono cliccabili. Invio sul pulsante Apri collegamento, o un clic, apre l'indirizzo nel browser e questa finestra resta aperta. Alt+J, oppure Invio sul pulsante Annotazione, o un clic, scrive Nota dove sta il cursore, davanti al testo già scritto. Se il cursore è su una riga vuota, Nota sta prima di quel testo, e non spezza una parola. Alt+J un'altra volta, senza spostarsi, oppure Invio sul pulsante Annotazione, o un clic, scrive Fine nota in fondo a questa riga. Se la frase continua, si va sull'ultimo carattere da includere, anche più sotto, anche sul punto, e Alt+J, oppure Invio sul pulsante Annotazione, o un clic, scrive Fine nota dopo quel carattere. Il cursore resta dopo Fine nota. Alt+Maiusc+M, oppure Invio sul pulsante Nota mia, o un clic, apre una finestra. Invio va a capo, così la nota sta su più righe e con le frecce si scorre. L'ultima riga è Fine nota. Invio sul pulsante Inserisci, o un clic, la mette dove sta il cursore. È una nota tua, senza segnare il testo che segue. Nella pagina in modifica si può cambiare, poi Alt+E la riscrive. Alt+M resta Strumenti, nella finestra principale. Questa combinazione vale solo in questa finestra. Il collegamento, la nota, la firma, evidenzia, sottolinea e barra usano il punto dove hai lasciato il cursore nella pagina in modifica, anche dopo Tab o un clic su un pulsante. Se tra due righe non c'è spazio per una riga a sé, il testo sta all'inizio della riga dopo, prima di ciò che c'era, e lo Stato lo dice. Alt+X, oppure Invio sul pulsante Evidenzia, o un clic, segna l'inizio dove sta il cursore. Alt+X un'altra volta, sul carattere dove vuoi arrivare, anche più sotto, colora di giallo da quella parola fino a quel carattere, incluso. Se non ti sposti, il giallo arriva in fondo a questa riga. Il carattere dopo resta fuori. Per escludere il punto, fermati sulla lettera prima del punto. Alt+Y Sottolinea e Alt+Maiusc+Z Barra fanno lo stesso. Alt+Z la prende NVIDIA, la sovrapposizione. Lo Stato dice la prima parola e l'ultimo carattere. La lettera S, o Alt+P, lo ridice. Nella pagina in sola lettura la stessa parola sta in fondo alla riga, così si legge anche scorrendo. Nel campo Nome e cognome si scrive la firma, per esempio Maurizio Barra. Non è il collegamento. Invio sul pulsante Firma, o un clic, oppure Alt+D, la scrive dove sta il cursore, in corsivo. Nell'elenco Posto, se si sceglie un punto, per esempio in basso a sinistra, la firma va lì. Se una firma c'è già, lo Stato la dice. Nella Standalone, Tab sul pulsante Scegli immagine, poi Invio, o un clic, sceglie un'immagine della firma e la mette in basso a destra. Sull'Add-on l'immagine non entra: manca Pillow. Il nome scritto entra lo stesso. La firma elettronica p7m resta di Aruba Sign. Se il PDF di partenza ha una firma elettronica, il file nuovo non la porta. Il file si chiama nome-scritto. Se c'è già, si aggiorna quello: non ne nasce un altro. Esc non scrive. Il file di partenza resta com'è. Lo Stato, la barra di stato e la frase detta sono la stessa. Alt+P legge lo Stato: premuto due volte di seguito lo copia. Nella finestra, Alt e la lettera del pulsante fa la stessa cosa: O Apri documento, E Riscrivi, U Scritta nuova, W Collegamento web, J Annotazione, X Evidenzia, Y Sottolinea, D Firma. Alt+Maiusc+Z è Barra. Alt+Z la prende NVIDIA. In Esplora, Control+C sul PDF, poi qui Control+Alt+V. Trascinare il PDF sulla finestra fa la stessa cosa. Esc chiude. Una scansione senza testo non ha righe: si scrive lo stesso, nel posto scelto o su una pagina bianca. Se un carattere non entra nel font scelto, lo Stato dice quale e non lo scrive. Vale per la Standalone e per l'Add-on.</li>
        <li>Resta dalla 2.0.12: Con Ctrl+Alt+V, o Descrivi da URL, se il post ha più immagini, l'elenco con le caselle mostra tutte le foto che la pagina consegna. Dalla 2.0.3 il post si fermava a quattro: il 26/11/2026 un post ne aveva 6 e ne entravano 4. Dalla 2.0.12 entrano tutte, nello stesso elenco delle pagine web, fino a 40. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra. Invio su Solo la prima, o un clic, prende solo la prima. Il nome resta il testo del post, con 1, 2, 3… Il navigatore dell'Add-on resta per la figura sotto il focus. Vale per la Standalone e per l'Add-on.</li>
                <li>Resta dalla 2.0.11: In Strumenti, Invio sulla voce Fotocamera, o un clic, apre la fotocamera. La mano dice luce, contrasto, colore, nitidezza, volto, distanza e stabilità, e parla solo quando qualcosa cambia. Spazio sulla lista Misure, o Invio sul pulsante Com'è ora, o un clic, ripete tutto. Quando è pronto dice: «Pronto. Luce giusta, nitido, volto al centro. Puoi scattare o registrare.» Se non c'è un volto: «Pronto. Luce giusta, nitido. Nessun volto. Puoi scattare o registrare.» Se l'immagine è pronta e la ripresa no: «Pronto. Luce giusta, nitido, volto al centro. Puoi scattare. Per registrare, fermo.» Se l'audio non va: «Puoi scattare. Per registrare, non sento l'audio.» La casella Suono quando è pronto è spuntata: un breve suono quando diventa pronto. Alt+S, oppure Invio sul pulsante Scatta, o un clic, salva nome-scatto. Alt+V, oppure Invio sul pulsante Registra video, o un clic, registra. Alt+V di nuovo, oppure Invio sul pulsante Ferma video, o un clic, chiude e dice com'è la ripresa. Durante la ripresa la mano non parla da sola: Alt+O dice dov'è il volto. Con la finestra davanti, il centro stretto dice «Il volto è proprio al centro.» Un piccolo spostamento dice «un filo». Il file si chiama nome-ripresa. Il giudizio sta accanto, stesso nome, testo. Se il nome c'è già, arriva il -2. L'originale resta. Senza fotocamera: «Nessuna fotocamera. Collega la webcam e riapri.» Se è occupata: «La fotocamera è già in uso.» Se si stacca: «La fotocamera si è staccata.» Senza FFmpeg: «Per la fotocamera serve ffmpeg.» Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su una foto c'è Com'è questa foto; su un video, Com'è questo video. Sul vuoto del desktop o di una cartella: Fotocamera (Accesso Digitale). Invia a ha Mano sulla foto o video RTAD e Fotocamera RTAD. Portable e Add-on: niente menu di Esplora file automatico. Vale per la Standalone e per l'Add-on.</li>
        <li>Nella lista Parametri, su e giù scelgono. Freccia a destra alza, freccia a sinistra abbassa, e la mano dice il valore nuovo. Home rimette automatico, se la fotocamera lo consegna. Agli estremi: «Sei al massimo.» «Sei al minimo.» Se il valore è fisso: «Questo valore è fisso.» Se un parametro non arriva: «Questa fotocamera non consegna il fuoco.» Stessa frase per gli altri, con l'articolo. Vale per la Standalone e per l'Add-on.</li>
        <li>Nel menu del risultato, Invio sulla voce Com'è questa foto, o un clic, giudica la foto già salvata. Com'è questo video fa lo stesso sul video: campiona i fotogrammi e l'audio, e dice se è fermo, se si muove o se traballa, se la luce cala o sfarfalla, se l'audio è silenzio, basso, giusto, troppo alto o saturo. Se il video è muto, la riga lo dice. Gli stessi pulsanti stanno in Tutto sull'immagine e in Tutto sull'audio/video. Non spende la chiave. Tutto sull'immagine resta il racconto di che cosa c'è. Vale per la Standalone e per l'Add-on.</li>
        <li>Resta dalla 2.0.10: In PDF e testo, Invio sul pulsante Scrivi il PDF, o un clic, scrive le pagine da-a del PDF selezionato. Pagina 1 è la prima del file. Se scrivi solo A, parte dalla prima. Se scrivi solo Da, arriva fino all'ultima. Il file si chiama nome-pagine-3-8. Con almeno due PDF, Invio sul pulsante Unisci i PDF, o un clic, li mette nell'ordine dell'elenco: il file si chiama nome1-pagine-1-13-unione-nome2-pagine-1-8-9-20. Da tre file in su: i primi due, con le loro pagine, e e-N. Se su una riga tieni più intervalli, restano tutti: Invio sul pulsante Tieni queste pagine, o un clic, aggiunge il blocco e non cancella i precedenti. Unisci i PDF e Unisci i testi usano tutti gli intervalli della riga, nell'ordine in cui li hai tenuti. Nell'elenco PDF, nell'ordine, il nome resta quello del file caricato, intero. Dopo Scrivi o Unisci, le pagine tenute si staccano da quella riga. Il nome nuovo sta solo in Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco, se vuoi unire quel file nuovo. Invio sul pulsante Metti da parte, o un clic, toglie la riga dall'elenco di lavoro e la lascia in Da parte. Il file sul disco resta. Invio o doppio clic su una riga di Da parte la rimette nell'elenco. Un clic solo seleziona la riga. Invio sul pulsante Unisci i testi, o un clic, scrive un testo: ogni file è un titolo, sotto ci sono le pagine tenute, per esempio pagine 9-20 di 115. Lo Stato dice le stesse pagine. Vale anche con un solo PDF. Se la pagina non c'è: «La pagina 40 non c'è: questo file ne ha 12.» Un PDF di sole scansioni resta un PDF di quelle pagine. Il testo si crea lo stesso, e dentro c'è solo: «Nessun testo in queste pagine.» Se il PDF di partenza ha una firma, lo Stato dice che il file nuovo non la porta. Il file di partenza resta com'è. Se il nome c'è già, si aggiunge -2. Lo Stato, la barra di stato e Fatti dicono la stessa frase. Nella finestra, Control+Alt+V, oppure Invio sul pulsante Incolla, o un clic, mette il file o la cartella copiati. Le cartelle dentro non si aprono. Sul risultato PDF, nel menu: PDF e testo…. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è PDF e testo. Invia a ha PDF e testo RTAD. Portable e Add-on: niente Invia a automatico. Nella Standalone installata, in Apri con, c’è Ricerca Testuale Accesso Digitale: Sempre lo rende il lettore predefinito dei PDF. Lo scegli tu, nelle app predefinite di Windows. Portable e Add-on non possono.</li>
        <li>Resta dalla 2.0.10: Nel lettore, Invio sul pulsante Salva la selezione, o un clic, scrive solo il testo selezionato: nome-selezione. Nel riquadro, Shift e le frecce, oppure NVDA+F9 e poi NVDA+F10 una volta sola. Se non c'è una selezione: «Nessun testo selezionato. Nel riquadro, Shift e le frecce, oppure NVDA+F9 e poi NVDA+F10 una volta sola. Poi Invio sul pulsante Salva la selezione, o un clic.» Salva testo resta tutto il documento. Vale per ogni documento aperto con Leggi documento, nella Standalone e nell'Add-on.</li>
        <li>Resta dalla 2.0.10: Nel lettore, Invio o doppio clic su una sezione del sommario resta qui: va al testo di quella sezione. Non apre l'app predefinita. A schermo e a voce dice la sezione e, se c'è, la pagina di questo file. La figura della pagina si apre qui: con più pagine, scrivi il numero, oppure seleziona una sezione che indica la pagina, poi Invio sul pulsante Figura di questa pagina, o un clic. Se il PDF ha una pagina sola, dalla 2.0.30, il campo Pagina mostra già 1. La pagina si vede nella finestra e il testo disegnato è nel riquadro sotto. Invio sul pulsante Tutto sull'immagine, o un clic, la descrive. Salva testo e Salva immagine scrivono accanto a questo PDF, con il nome del PDF e il numero di pagina: Invio sul pulsante, o un clic. Stampa testo e Stampa immagine mandano alla stampante: Invio sul pulsante, o un clic. Vale per ogni PDF aperto con Leggi documento, nella Standalone e nell'Add-on.</li>
        <li>Resta dalla 2.0.9: In Taglia e unisci immagini, Invio sul pulsante In un PDF, o un clic, scrive le immagini dell'elenco in un solo PDF, una per pagina, nell'ordine. Se sulla riga c'è un taglio o un giro, nel PDF entra quello. Con una immagine il file si chiama nome-pdf. Con più immagini si chiama Unito-pdf. Se il nome c'è già, si aggiunge -2. Il file di partenza resta com'è. Lo Stato, la barra di stato e Fatti dicono la stessa frase, con il nome e quante pagine. Nella finestra, Control+Alt+V, oppure Invio sul pulsante Incolla, o un clic, mette il file o la cartella copiati. Le cartelle dentro non si aprono. Sul risultato immagine, nel menu: In un PDF…. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su un'immagine c'è In un PDF; su una cartella, In un PDF (Accesso Digitale). Invia a ha In un PDF RTAD. Portable e Add-on: niente Invia a automatico.</li>
    <li>Nel capitolo EPUB, l'elenco Figure sta sotto i link. Invio o doppio clic sulla riga apre Tutto sull'immagine. Un clic solo seleziona. Una figura a sé dice Figura, oppure Figura senza didascalia. Una formula dentro la frase dice formula; in elenco, Formula oppure Formula senza didascalia. Un segno ripetuto dice simbolo e non entra in elenco. Senza figure: Nessuna figura in questo capitolo. Lo stato del capitolo dice anche quante figure. Il report salvato prende il nome dell'immagine nel libro e sta accanto al libro. Vale nella Standalone e nell'Add-on.</li>
<li>Resta dalla 2.0.8: Strumenti, Riproduttore audio/video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Riproduci con RTAD. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.8: Nel riproduttore: mentre suona, freccia destra e sinistra avanti e indietro di 5 secondi; freccia su e giù regolano il volume fino a 200 percento. Invio sul pulsante Pausa, o un clic, oppure Spazio fuori dall'elenco segnalibri, mette in pausa: il pulsante diventa Riprendi. Invio su Riprendi, o un clic, oppure Spazio, riparte da lì. Invio sul pulsante Ferma, o un clic, ferma. Se è già fermo: a schermo e a voce «Già fermo».</li>
    <li>Resta dalla 2.0.8: Segnalibri di posizione del file: dalla 2.0.26, Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Il nome è l'orario. Pausa e Ferma non lo creano. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. I segnalibri restano se chiudi e esci. Il pulsante non ha una lettera Alt. Non se ne creano andando a un segnalibro già presente, né con Tab o Alt+V sul pulsante Vai al segnalibro. Sull'elenco, freccia su e giù scelgono. Alt+V, oppure Tab sul pulsante Vai al segnalibro e poi Invio o un clic, oppure Spazio o Invio sull'elenco, riparte da quel punto. Invio sul pulsante Rinomina, o un clic, cambia il nome: in elenco restano orario e nome. I segnalibri stanno in %AppData%\\Roaming\\RTAD\\media_marks.json. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.8: Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un audio o un video: in cima c'è Riproduci con RTAD; restano Apri/analizza, Tutto sull'audio/video, Riassunto, Scheda, Taglia e unisci, Converti. Invio sulla voce Riproduci con RTAD, o un clic, apre il riproduttore su quel file. L'Add-on non aggiunge voci in Esplora file.</li>
    <li>Resta dalla 2.0.8: Nella Standalone installata, Invia a ha anche Riproduttore RTAD: sul file audio o video apre il riproduttore. Resta il collegamento Ricerca Testuale Accesso Digitale per analizzare. Portable e Add-on: niente Invia a automatico.</li>
    <li>Resta dalla 2.0.8: Nella Standalone installata, Apri con e la finestra «Come vuoi aprire questo file?» mostrano Ricerca Testuale Accesso Digitale, un solo RTAD: puoi scegliere Sempre o Solo una volta. Da Strumenti, Imposta riproduttore predefinito in Windows: Invio sulla voce, o un clic, apre le impostazioni di Windows sulle app predefinite. L'Add-on non registra associazioni di Windows.</li>
    <li>Resta dalla 2.0.7: In Taglia e unisci audio/video, con un video e un audio in elenco, Invio sul pulsante Audio sul video, o un clic, apre le scelte: Sostituisci (come nella 2.0.6) oppure Mix con volumi da 0 a 200 percento, in modo pulito. Due caselle indipendenti, Tutto il video e Tutto l'audio: Spazio sulla casella, o un clic, le accende o le spegne. Se una casella è spenta, subito sotto ci sono ore, minuti e secondi di quel pezzo, regolabili con le frecce su e giù. A fine lavoro, a schermo e a voce, dice le durate del video e dell'audio scelti e del risultato. Il file si chiama nomevideo-con-audio-nomeaudio. Il file di partenza resta com'è. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.7: In Taglia e unisci audio/video, Spazio sull'elenco di lavoro o sui Fatti ascolta il pezzo; Spazio di nuovo mette in pausa e dice l'orario a schermo e a voce; Spazio ancora riparte da lì. Mentre suona o in pausa, freccia destra e sinistra avanti e indietro di 5 secondi; mentre suona, freccia su e giù regolano il volume fino a 200 percento, senza strappi. Ogni file ricorda punto e volume finché la finestra resta aperta. Spazio sulla casella Ascolto solo i primi 20 secondi, o un clic, oppure Alt+S, accende o spegne l'anteprima corta; disattivata, si ascolta tutto il pezzo. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.6: Con Ctrl+Alt+V, o Descrivi da URL, se il post o la pagina ha un video e anche immagini, RTAD riconosce entrambi. Si apre la descrizione dell'immagine come prima. L'indirizzo resta in elenco con lo scarico, come per YouTube: dopo, il menu del tasto applicazioni o del tasto destro ha tutte le voci, compreso Audio/video e Tutto sull'audio/video. Non si apre da solo l'hub. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.6: In Taglia e unisci audio/video, con un video e un audio in elenco, Invio sul pulsante Audio sul video, o un clic, scrive un video nuovo con quell'audio al posto di quello del video (sostituzione). Utile anche se il video è muto. Una copertina dentro un mp3 non conta come video. Il file di partenza resta com'è. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.6: In Taglia e unisci audio/video, Spazio sull'elenco di lavoro o sui Fatti ascolta il pezzo; se sta già suonando, Spazio di nuovo ferma. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro, come prima. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.5: Con Ctrl+Alt+V, o Descrivi da URL, su una pagina qualsiasi con più immagini appare l'elenco con una casella accanto a ciascuna. Spazio sulla casella Nascondi icone piccole, o un clic, la spegne e mostra anche le icone; se è accesa, le lascia fuori. Spazio sulla casella di ciascuna immagine, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra: ogni foto ha il suo report in una finestra a parte. Alt+Tab passa da una all'altra. Invio sul pulsante Solo la prima, o un clic, prende solo la prima. Se la pagina consegna titolo o commento, il nome del file usa quel testo; con più foto si aggiunge 1, 2, 3… I post con più immagini restano come nella 2.0.3. Vale nella Standalone e nell'Add-on. Il navigatore dell'Add-on resta per la figura sotto il focus.</li>
    <li>Resta dalla 2.0.4: Salva immagine e le descrizioni da post: se la pagina consegna il testo del post, il nome del file usa quel testo il più lungo possibile, fino a circa 240 caratteri, come già per i video. Prima era un pezzo breve a 80. Se nel testo c'è un URL insieme alle parole, può restare. Un testo che è solo un indirizzo non diventa il nome. Con più foto dello stesso post restano 1, 2, 3 o 4. Vale nella Standalone e nell'Add-on.</li>
    <li>Dopo Salva video o Salva audio, Taglia e unisci, o Converti, dal risultato usano il file già salvato: stessa cartella e stesso titolo, non il file temporaneo in Temp. Sul report, Invio sul pulsante Taglia e unisci, o un clic, oppure Invio sul pulsante Converti, o un clic, apre quella finestra sul file salvato. Il file tagliato si chiama titolo-taglio. Se il risultato resta in Temp, Stato e Fatti dicono il percorso intero.</li>
    <li>Unione audio o video: con due file, Invio sul pulsante Unisci, o un clic, scrive nome1-unione-nome2. Se i titoli sono lunghi, resta il principio di entrambi. Da tre file in su: i primi due nomi e e-N. Se il nome c'è già, si aggiunge -2. Il file di partenza resta com'è.</li>
    <li>Nella Standalone installata, l'Installer mette il collegamento in Invia a (shell:sendto). Punta all'exe installato e segue gli aggiornamenti. Non è la copia dell'exe intero. Portable e Add-on: niente Invia a automatico.</li>
    <li>Resta dalla 2.0.3: Con Ctrl+Alt+V, o Descrivi da URL, se il post ha più immagini (su X fino a quattro), appare l'elenco con una casella accanto a ciascuna, tutte accese. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra: ogni foto ha il suo report in una finestra a parte. Alt+Tab passa da una all'altra; sul titolo si sente «Descrizione immagine (2 di 4)». Invio sul pulsante Solo la prima, o un clic, prende solo la prima. Il nome del file resta il testo del post; con più foto si aggiunge 1, 2, 3 o 4. Vale nella Standalone e nell'Add-on. Il navigatore dell'Add-on resta per la figura sotto il focus.</li>
    <li>Resta dalla 2.0.2: Salva immagine, se la pagina consegna il testo del post, propone il testo del post come nome del file. Invio sul pulsante Salva immagine, o un clic, salva con quel nome. Se la pagina non consegna il testo, il nome resta quello di oggi. Il testo disegnato dentro la foto resta fuori. Con Ctrl+Alt+V, o Descrivi da URL, puoi incollare l'indirizzo del post oppure l'indirizzo della foto: con il post, il nome è il commento; con solo la foto, se l'hai già descritta con la pagina, il nome resta quello del post. Vale per X e per le altre pagine che consegnano il commento, nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.2: Le chat di Gemini, i punti di lettura e i profili di ricerca della Standalone e dell'Add-on stanno nella cartella comune %AppData%\\Roaming\\RTAD. Portable, Installer e Add-on leggono la stessa cartella. Se la stessa conversazione è stata cambiata in tutte e due, a schermo e a voce: «Questa conversazione è stata cambiata anche nell'altra copia. Non l'ho sovrascritta. Restano tutte e due.» Se all'avvio le due copie erano diverse, a schermo e a voce: «Due copie di una conversazione sono diverse. Le tengo tutte e due. Non ne ho sovrascritta una.»</li>
    <li>Resta dalla 2.0.1: Taglia e unisci immagini: l'anteprima è più alta, così la foto si vede meglio mentre si lavora. Il file scritto resta a misura intera: una foto 900 per 900 resta 900 per 900. Invio sul pulsante Un quarto a destra, o un clic, gira l'immagine di un quarto verso destra. Invio sul pulsante Un quarto a sinistra, o un clic, la gira dall'altra parte. Invio sul pulsante Mezzo giro, o un clic, la capovolge. Il file di partenza resta com'è. Invio sul pulsante Esegui, o un clic, scrive il file nuovo: si chiama nome-giro-un-quarto-a-destra, nome-giro-un-quarto-a-sinistra o nome-giro-mezzo-giro. Il file unito si chiama Unito-uno-sotto-l-altro oppure Unito-uno-accanto-all-altro. Se il nome c'è già, si aggiunge -2. Dall'elenco, Alt e la lettera: B un quarto a destra, J un quarto a sinistra, N mezzo giro. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su un'immagine c'è Taglia e unisci; su un audio o un video ci sono Taglia e unisci e Converti. Invio sulla voce, o un clic, apre la finestra con quel file già in elenco. L'Add-on non aggiunge voci in Esplora file. Nella cronologia di Gemini, Invio sul pulsante Rinomina, o un clic, dà un nome nuovo alla conversazione. Il contenuto resta com'è. Vale nella Standalone e nell'Add-on.</li>
    <li>Resta dalla 2.0.0: Strumenti, Taglia e unisci audio/video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Taglia e unisci. Invio sul pulsante Aggiungi, o un clic, mette i file in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. L'ordine dell'elenco è l'ordine del risultato. Invio sul pulsante Sposta su o Sposta giù, o un clic, cambia l'ordine. Invio o doppio clic su una riga ascolta quel pezzo. Un clic solo seleziona la riga. Due numeri, 1:20, sono un minuto e 20 secondi. Tre numeri, 01:20:50, sono un'ora, 20 minuti e 50 secondi. Se scrivi solo la Fine, il tratto parte dall'inizio. Se scrivi solo l'Inizio, il tratto arriva fino alla fine del file. Il file unito si chiama nome1-unione-nome2. Da tre file in su: i primi due e e-N. Se il nome c'è già, si aggiunge -2. Lo Stato, la barra di stato e Fatti dicono la stessa frase, con il nome di ogni file. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi, K Aggiungi cartella, S Sposta su, G Sposta giù, M Rimuovi, C Ascolta, F Ferma, T Tieni, O Togli, L Altro tratto, E Esegui, U Unisci. Invio sul pulsante Tieni da qui a qui, o un clic, tiene quel tratto. Invio sul pulsante Togli questo tratto, o un clic, toglie quel tratto e tiene il prima e il dopo. Invio sul pulsante Ferma, o un clic, ferma l'ascolto o il lavoro. Invio sul pulsante Altro tratto, o un clic, aggiunge quel tratto senza cambiare la riga. Con un file solo, Invio sul pulsante Esegui, o un clic, taglia la riga selezionata e scrive un file nuovo. Con almeno due file, Invio sul pulsante Unisci, o un clic, unisce l'elenco: il file intero, oppure il tratto già scelto. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Un clic solo seleziona la riga. Il file di partenza resta com'è. Se i file non sono uguali, a schermo e a voce: «I file non sono uguali: li converto, ci vuole più tempo.» Se manca ffmpeg: «Per questo formato serve ffmpeg». A schermo e a voce: «Creato nome, durata, nella stessa cartella.»</li></li>
    <li>Resta dalla 2.0.0: Strumenti, Taglia e unisci immagini. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un'immagine: Taglia e unisci. Invio sul pulsante Aggiungi file, o un clic, mette le immagini in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette le immagini di quella cartella. Le cartelle dentro non si aprono. L'ordine dell'elenco è l'ordine del risultato. Invio sul pulsante Sposta su o Sposta giù, o un clic, cambia l'ordine. Invio o doppio clic su una riga dice quel taglio. Un clic solo seleziona la riga. I quattro numeri sono sinistra, alto, larghezza e altezza. Invio sul pulsante Metà sinistra, Metà destra, Metà sopra, Metà sotto o Centro, o un clic, scrive quei numeri e li tiene sulla riga. Col mouse, trascina un rettangolo sull'immagine: al rilascio i quattro numeri si riempiono e il taglio è sulla riga. Invio sul pulsante Tieni questo taglio, o un clic, tiene i quattro numeri sulla riga selezionata. Invio sul pulsante Esegui, o un clic, scrive il taglio di quella riga. Il file si chiama nome-taglio, poi nome-taglio-2. Con almeno due immagini, Invio sul pulsante Uno sotto l'altro, o un clic, le mette una sotto l'altra. Invio sul pulsante Uno accanto all'altro, o un clic, le mette una accanto all'altra. Si unisce l'immagine intera, oppure il taglio già scelto. Il file unito si chiama nome1-unione-nome2. Da tre file in su: i primi due e e-N. Se il nome c'è già, si aggiunge -2. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi file, K Aggiungi cartella, S Sposta su, G Sposta giù, M Rimuovi, I metà sinistra, D metà destra, P metà sopra, O metà sotto, C centro, T tieni questo taglio, E esegui, V uno sotto l'altro, Q uno accanto all'altro. Il file di partenza resta com'è. A schermo e a voce: «Creato nome, nella stessa cartella.»</li>
    <li>Resta dalla 2.0.0: Strumenti, Converti audio e video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Converti. Invio sul pulsante Aggiungi file, o un clic, mette i file in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. In lettura entrano anche M4B, AIFF, MKA, FLV, MTS e M2TS. Invio o doppio clic su una riga dice quel file. Un clic solo seleziona la riga. Nell'elenco Formato, freccia su e freccia giù scelgono: MP3, M4A, WAV, FLAC, OGG, Opus, WMA, MP4 e MKV. Vale per Converti la riga e per Converti tutti. Invio sul pulsante Converti la riga, o un clic, scrive il file selezionato. Invio sul pulsante Converti tutti, o un clic, scrive ogni riga. Da un video a un formato audio si tiene solo l'audio. Un audio non diventa un video. Il file di partenza resta com'è. Il file nuovo sta nella stessa cartella, con la nuova estensione. Se il nome c'è già, si chiama nome-2. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Un clic solo seleziona la riga. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi file, K Aggiungi cartella, M Rimuovi, C Converti la riga, T Converti tutti, F Ferma. Invio sul pulsante Ferma, o un clic, ferma il lavoro. A schermo e a voce: «Creato nome, durata, nella stessa cartella.» Se manca ffmpeg: «Per questo formato serve ffmpeg».</li>
    <li>Resta dalla 1.9.10: Ctrl+E, oppure Invio sul pulsante Esporta Risultati, o un clic, apre la finestra. Spazio sulla casella, o un clic, sceglie il formato: testo, pagina web, tabella. Puoi accenderne più di una. Invio sul pulsante Esporta, o un clic, scrive tutti i file scelti, con lo stesso nome, nella cartella. Invio sul pulsante Sfoglia cartella, o un clic, cambia la cartella. Nella Standalone, con la voce di RTAD accesa, Salva e Sfoglia sono finestre di RTAD. Con la voce di RTAD spenta, sono le finestre di Windows, come nell'Add-on: le legge NVDA. La cartella proposta è quella da cui hai preso i file. La ricerca successiva non rilegge quei file di risultati: in elenco restano i documenti. Se quei file ci sono già, una domanda ha tre pulsanti. Invio sul pulsante Sì a tutti, o un clic, li sostituisce. Invio sul pulsante No a tutti, o un clic, torna alla finestra. A schermo e a voce: «Niente è stato scritto. I file già presenti restano.» Invio sul pulsante Scegli uno per uno, o un clic, chiede per ogni file: Invio sul pulsante Sì, o un clic, lo sostituisce; Invio sul pulsante No, o un clic, lo lascia. Esc annulla. Con la voce di RTAD, sull'elenco si sente il posto, per esempio «1 di 65». Su un pulsante si sente la parola Pulsante. Con la voce di RTAD, Ctrl+E dice «Esporta risultati, finestra di dialogo». La tabella si apre in Excel con lettere e simboli al loro posto. Esc annulla. A schermo e a voce: «Esportati 3 file: testo, pagina web e tabella. Cartella: nome.»</li>
    <li>Nell'Add-on, se la finestra di ricerca è ridotta a icona, Alt+Tab la riapre e il focus torna sul campo.</li>
    <li>Resta dalla 1.9.9, con la voce di RTAD accesa: Nella Standalone, Salva e Sfoglia sono finestre di RTAD, al posto di quelle di Windows. L'elenco Unità scorre solo i dischi, con freccia su e freccia giù oppure con la lettera iniziale. Invio o un doppio clic apre il disco e il focus resta su quell'elenco. Tab mostra solo le cartelle di quel disco: la lettera iniziale porta alla cartella, Invio o un doppio clic la apre. Shift+Tab torna all'elenco delle unità. I file della cartella aperta sono i più recenti in cima: Home va al primo, la lettera iniziale porta al file, Invio o un doppio clic lo sceglie. Il tipo di file si sente col nome prima: Immagini casella combinata. Freccia giù cambia. Alt+freccia giù apre l'elenco e le frecce restano sui tipi. Su Solo Audio e Video, il campo in cui incollare l'URL si apre dopo 4 secondi: se prima scegli un altro tipo, non si apre. Invio sul filtro già su Audio e Video lo apre subito. Invio sul pulsante Indietro, o un clic, oppure Alt+freccia sinistra, torna al percorso precedente. Invio sul pulsante Apri, Salva o Seleziona, o un clic, conferma. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Con la voce di RTAD le dice RTAD. Con NVDA acceso e la voce di RTAD spenta, le dice NVDA. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows. I 4 secondi su Solo Audio e Video ci sono anche lì: Freccia su o freccia giù, prima, sceglie un altro tipo e il campo non si apre. Invio sul filtro già su Audio e Video lo apre subito.</li>
    <li>Nella Standalone, Alt+P e la lettera S dicono lo stato per intero, anche con «Pronuncia i tasti di spostamento» acceso: il nome del tasto non copre la frase. Dopo una copia, la frase resta circa 2 secondi, a schermo e a voce, poi la barra torna alla riga della ricerca. S, F8 e Alt+P rileggono quella riga. Nell'Add-on la lettera S e Alt+P restano come nella 1.9.8.</li>
    <li>Nella Standalone, se esci con Alt+Tab, la voce dice «Non sei nel programma?». Quando torni e rilasci Alt, già sulla finestra di ricerca, dice il controllo, per esempio Elenco. Se ti fermi sul lettore, quello resta davanti. La casella Stato riprende la riga di prima: il download, la ricerca o l'ultimo esito. Se Alt+Tab si ferma sull'Add-on aperto accanto, dice «Add-on di NVDA, versione» e il numero di quella finestra. Nell'Add-on, se la finestra di ricerca resta aperta e ferma per alcuni minuti, al ritorno con Alt+Tab il focus torna su un campo.</li>
    <li>Nella Standalone, Invio su un risultato, o un doppio clic, resta nel programma quando RTAD può aprirlo. Un documento: «Apro «nome» nel lettore di Ricerca Testuale. La voce resta qui.» Se c'è un numero di riga, il cursore va lì. Un'immagine: «Apro «nome» in Tutto sull'immagine. La voce di RTAD resta in questa finestra.» Se accanto al testo c'è un video, la domanda dice Apri testo, che resta nel lettore, oppure Apri nel lettore di Windows, che fa partire il video: da lì segue NVDA. Esc chiude la domanda. Nell'Add-on, Invio apre il file come prima: l'editor, Word, il lettore di Windows, e NVDA segue quella finestra. Se accanto al testo c'è un video, la domanda dice Apri testo, che apre il testo come prima, oppure Apri nel lettore di Windows, che fa partire il video: da lì segue NVDA. Esc chiude la domanda.</li>
    <li>Nella Standalone, Apri cartella apre i file in RTAD: «Cartella di «nome». I file sono nell'elenco Elementi, i più recenti in cima. Freccia su e freccia giù scorrono. Invio o un doppio clic apre il file. Esc o Annulla torna ai risultati. La voce resta qui.» Nell'Add-on, Apri Cartella Contenitore apre Esplora file, come prima.</li>
    <li>Nella Standalone, Ordinamento è una voce del menu. Invio sulla voce, o un clic, apre l'elenco: Dal più recente, Dal meno recente, Alfabeticamente (A-Z). «Ordinamento dei risultati. Freccia su e freccia giù scelgono. Invio o un doppio clic applica. Esc chiude.» Nell'Add-on, Ordinamento Risultati resta il sottomenù di prima: lo legge NVDA.</li>
    <li>Resta dalla 1.9.8: In «Tutto sull'audio/video», Spazio sulla casella «Usa il login del browser», o un clic, la accende. All'avvio, Invio o un clic su «Autorizza» legge i cookie, solo per questo download. I cookie restano sul tuo PC. Su Windows la chiave di Edge, Chrome, Brave, Opera e Vivaldi spesso non si decifra, anche a programma chiuso. Firefox, se è aperto e sei entrato nel sito, si legge con la finestra aperta. Se il sito consegna video e audio separati, ffmpeg li unisce. Un flusso con protezione DRM resta non scaricabile: Netflix, Sky, DAZN, Prime e gli altri con Widevine, PlayReady o FairPlay restano chiusi. Se lo scarico di un video da YouTube, o da un altro sito, dice «Download non riuscito», Spazio sulla casella «Usa il login del browser», o un clic, la accende, poi si riprova. All'avvio, Invio o un clic su «Autorizza». Succede più spesso su YouTube, meno sugli altri siti. I cookie restano sul tuo PC.</li>
    <li>Una pagina audio di RaiPlay Sound, come il GR1, porta al file e lo mette in elenco. Il file resta nel formato consegnato da Rai, anche se il nome finisce in .mp4 e dentro c'è solo l'audio. A schermo e a voce si dice che è l'audio.</li>
    <li>Resta dalla 1.9.7: In «Tutto sull'audio/video», il riassunto breve è già scelto.
      Freccia giù, o un clic, passa alla descrizione dettagliata:
      in cima resta il riassunto e sotto il racconto scena per scena,
      una sola richiesta a Gemini. I timestamp del racconto sono spenti.
      Spazio sulla casella, o un clic, li accende. Se accesi, avanzano
      con le scene, sullo stesso orologio del video.
      Solo ciò che si vede o si sente. A schermo e a voce.
      Su una pagina che tiene video e audio separati, per esempio RaiPlay,
      si scaricano entrambi e ffmpeg li unisce.
      Il file scaricato da un indirizzo resta in vista nell'elenco.
      Insert+Tab dice quella riga, senza «invisibile» e senza «fuori schermo».</li>
    <li>Resta dalla 1.9.6: Nella Standalone, menu Voce, «Solo la voce di questo programma»:
      Ctrl+Shift+S, oppure Invio sulla voce, o un clic, accende o spegne la modalità. Tab e Shift li dice la voce in uso.
      Dentro RTAD questa voce dice anche dove sei: la casella, il pulsante,
      la riga dell'elenco con le frecce, la casella combinata, la voce di menu, e il simbolo che scrivi. Con Alt e le frecce dice il menu: Menu File, Menu Segnalibri, Menu Cronologia, Menu Profili, Menu Voce, Menu Strumenti, Menu Aiuto. «Pronuncia i tasti di spostamento» è spento. Invio sulla voce, o un clic, lo accende: allora dice anche Tab, Shift Tab, Shift, Control, Control A, Alt, le frecce, Inizio, Fine, Pagina su, Pagina giù, Insert, Canc, Backspace, Esc, Invio, i tasti da F1 a F12, e il tastierino numerico. Blocca maiuscole e Num Lock dicono attivato o disattivato. Se esci con Alt+Tab, o con un clic fuori dalla finestra, oppure un comando apre un'altra finestra, la voce dice: Non sei nel programma? Tieni premuto Alt e premi Tab: lo ripete a ogni finestra. Quando Tab torna sul programma, dice dove eri. Lo ripete anche a ogni clic fuori, finché non torni. Stampa schermo, Blocco scorrimento e Pausa si dicono se arrivano al programma. Stampa schermo spesso resta a Windows. Con le frecce sul menu, insieme al nome dice la scorciatoia scritta accanto. Invio sulla voce, o un clic, esegue quel comando. F8, oppure menu Voce, Dove sei: Invio sulla voce, o un clic. Dice la finestra in primo piano e il controllo: pulsante, campo di testo, elenco. «Pronuncia le lettere mentre scrivi» è spento. Invio sulla voce, o un clic, lo accende. I simboli si dicono lo stesso: punto, virgola, punto interrogativo.
      Se NVDA è acceso, spegni il sintetizzatore con NVDA+S, altrimenti senti due voci. Se la spegni con Ctrl+Shift+S, oppure Invio sulla voce, o un clic, Spazio, F4 e gli esiti li dice NVDA. F7, oppure Invio sulla voce, o un clic, mette in pausa la voce di RTAD: quelle frasi le dice NVDA. F7 di nuovo, oppure Invio sulla voce, o un clic, la riaccende.
      Le domande del programma, come Sì e No e le copie sul PC, le dice questa voce: il testo, i pulsanti, e su quale sei. Se la finestra è già aperta, Ctrl+Shift+S accende la voce e legge la domanda. Invio sul pulsante, o un clic, risponde. Tab passa all'altro. Esc chiude e viene detto. Nel menu del tasto applicazioni, insieme al nome dice il posto, per esempio 1 di 15. Esc, uscendo da un menu, viene detto. Nella Standalone, Salva e Sfoglia sono finestre di RTAD, dall'elenco Unità. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows.
      L'Add-on resta sulla voce di NVDA.</li>
    <li>Nella Standalone, menu Voce, «Scegli voce»: Invio sulla voce, o un clic,
      oppure Ctrl+Shift+V, apre l'elenco. Ci sono le voci di Windows (OneCore)
      e quelle già registrate come SAPI. Invio sul pulsante OK, o un clic,
      imposta la voce. Doppio clic sulla riga fa la stessa cosa.
      Un clic solo seleziona la riga. Velocità e tono del menu valgono
      anche per le voci di Windows. L'Add-on resta sulla voce di NVDA.</li>
    <li>Resta dalla 1.9.5: La ricerca, se incontra un DVD video (VIDEO_TS), lo dice a schermo e a voce:
      «La ricerca ha incontrato un DVD video (VIDEO_TS).
      RTAD cerca i file dati sul disco (mp3, pdf, foto), non copia il film.»
      I file dati nelle altre cartelle restano.</li>
    <li>La conversazione di Gemini usa il nome del file già salvato.
      Salva conversazione propone quello stesso nome.
      Invio sul pulsante, e un clic.</li>
    <li>Salva Immagine sull'elenco ricorda l'ultima cartella,
      la stessa della finestra di analisi.
      Invio sul pulsante, e un clic.</li>
    <li>Nella Standalone, aprendo Salva video o Salva immagine, a volte il nome
      non viene letto subito. Tab e poi Shift+Tab lo legge sempre:
      la voce si riattiva. Salva testo di solito lo legge da solo.
      Nell'Add-on il nome si sente subito.</li>
    <li>Nel menu Aiuto, «Apri le guide»: Invio sulla voce, o un clic,
      apre le guide sul web, la pagina con i due link.
      L'indirizzo è
      <a href="https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/">https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/</a>.</li>
    <li>Resta dalla 1.9.4: In Word, Invio o doppio clic su un link interno va a quel titolo, qui.
      A schermo e a voce: «Titolo “nome”, qui nel testo.»
      Se il titolo non c'è: «Il titolo di destinazione non c'è.»
      Un clic solo seleziona la riga.</li>
    <li>In un file ODT, Leggi documento mostra i titoli e i link, come in Word.
      Invio o doppio clic su un titolo del sommario, o su un link interno,
      va a quel titolo, qui. Un clic solo seleziona la riga.
      Un sito web si apre fuori.</li>
    <li>Salva immagine, se la pagina consegna il testo del post, propone il testo del post il più lungo possibile, fino a circa 240 caratteri. Se non lo consegna, propone il nome della pagina, il più lungo che Windows accetta. Con Ctrl+Alt+V, o Descrivi da URL, l'indirizzo del post oppure l'indirizzo della foto: con il post, il nome è il commento; con solo la foto, se l'hai già descritta con la pagina, il nome resta quello del post. Salva audio o Salva video propone il nome della pagina,
      il più lungo che Windows accetta per un file.
      Se lo cambi, anche solo qualche carattere, Salva testo propone
      lo stesso nome, con .rtad.txt. Invio sul pulsante, e un clic.</li>
    <li>La guida del menu e la guida pratica sono anche sul web,
      lo stesso testo di chi ha il programma, aggiornate a ogni versione.
      L'indirizzo è
      <a href="https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/">https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/</a>.</li>
    <li>Resta dalla 1.9.3: Il corpo HTML di un'e-mail, l'articolo di un feed e una fonte
      della chat si aprono nel lettore di pagina.
      Invio o doppio clic su un'intestazione o su un link
      della stessa pagina va a quel punto, qui.
      Invio su Apri nel browser di Windows apre la pagina anche lì,
      e un clic sullo stesso pulsante.
      Word e PDF restano sul lettore di prima.</li>
    <li>Se l'immagine viene da Internet, la scheda tecnica
      e la descrizione avanzata dicono
      «Indirizzo immagine: https://….».
      Se la pagina è un altro indirizzo, anche «Pagina: https://….».
      Solo un'area dello schermo:
      «Immagine dallo schermo. Un indirizzo non c'è.»
      Invio su Salva immagine, e un clic, tengono la copia.
      A schermo e a voce il punto in cui il file è stato scritto.</li>
    <li>Salva video, o Salva audio se è arrivata solo la traccia,
      tiene il file già scaricato per l'analisi.
      Se video e audio sono due tracce, salva entrambi.
      Invio sul pulsante, e un clic.
      A schermo e a voce il punto in cui il file è stato scritto.
      Un link diretto scrive «Indirizzo file: https://….».
      Su YouTube, X e le altre pagine l'indirizzo temporaneo
      non si scrive. Ogni pagina passa da yt-dlp,
      anche una playlist .m3u8 o .mpd.
      Un contenuto protetto resta non scaricabile.
      Il login del browser, con il consenso, è in questa versione.</li>
    <li><strong>Resta dalla 1.9.2 — Leggi documento</strong> su un EPUB apre un capitolo
      nel lettore dentro RTAD. A schermo e a voce:
      «Capitolo: titolo. N intestazioni, M link. Passo 1 di 1.»
      Il sommario del libro è nella finestra: Invio apre quel capitolo, qui.
      Invio su un’intestazione va a quel punto, qui.
      Invio su un link interno resta nel libro.
      Indietro e Avanti tornano al capitolo di prima.
      Anche Alt+freccia sinistra e Alt+freccia destra.
      Un link http esce nel browser di Windows:
      «Apertura sito web esterno: titolo.»
      Senza intestazioni: «Nessuna intestazione in questa pagina.»
      Senza link: «Nessun link in questa pagina.»
      Senza sommario: «Nessuna voce di sommario.»
      Word e PDF restano sul lettore di prima.</li>
    <li><strong>Leggi documento</strong> su una pagina HTML, o su un
      indirizzo Internet già scaricato come pagina, apre il lettore
      dentro RTAD. A schermo e a voce:
      «Pagina: titolo. N intestazioni, M link. Passo 1 di 1.»
      Invio su un’intestazione va a quel punto, qui.
      Invio su un link della stessa pagina va a quel punto.
      Invio su un link di un altro sito apre quella pagina, qui.
      Indietro e Avanti tornano al punto di prima:
      un’altra intestazione della stessa pagina, o un altro sito.
      Anche Alt+freccia sinistra e Alt+freccia destra.
      «Apri nel browser di Windows» apre il link selezionato.
      Per un’intestazione, prima Invio nel lettore, poi lo stesso pulsante:
      il browser si apre su quel punto. Invio resta nel lettore.
      Senza intestazioni: «Nessuna intestazione in questa pagina.»
      Senza link: «Nessun link in questa pagina.»
      Word e PDF restano sul lettore di prima.</li>
    <li><strong>Nelle guide,</strong> il procedimento per FFmpeg
      (un file già sul computer), per yt-dlp (un indirizzo Internet)
      e per i crediti prepagati di Gemini.</li>
    <li><strong>Resta dalla 1.9.0 — Chiedi a Gemini…</strong> su ogni risultato che ha un file,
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
      «Per conversare con Gemini serve la chiave personale, da Strumenti.»</li>
    <li><strong>Ctrl+H e Ctrl+Shift+H</strong> ricordano fino a 200 testi
      e 200 percorsi. L'ultimo usato sta in cima.
      I venti già salvati restano: il ventunesimo si aggiunge
      quando cerchi o scegli un percorso nuovo.</li>
    <li><strong>Ctrl+Alt+V</strong>, se negli Appunti non c'è un file,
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
      «Apri nel lettore di pagina». Invio sulla voce, oppure un clic.</li>
    <li><strong>Resta dalla 1.8.9. Confronta file…:</strong> da due a dodici file, in Strumenti
      e nel menu del risultato. Confronta, senza chiave, mostra e dice
      solo le parti diverse, con il nome del file davanti.
      Le parti uguali non si rileggono.
      In cima a ogni file, solo se non coincidono in tutti: tipo,
      dimensione, ultima modifica e, per un audio o un video, la durata.
      Alt+A aggiunge, anche sull’elenco. Alt+L toglie il file sotto
      il cursore, anche mentre ne aggiungi altri. Canc sull’elenco
      fa lo stesso. Nella scelta: i più recenti in cima, riga con
      nome, data, tipo e dimensione, primo file già selezionato.
      Shift+freccia giù prende un gruppo di fila. Control+freccia
      salta e quelli già presi restano. Poi di nuovo Shift+freccia giù:
      un altro gruppo. Control+Spazio aggiunge o toglie un file solo.
      Alt+C cambia cartella. La finestra di Windows resta.
      Sotto, i file già nel confronto: Alt+L ne toglie uno prima di Invio.
      Senza file: «Nessun file nel confronto.»
      Con meno di due: «Servono almeno due file.»
      La stessa lista, con la scritta «Allegati», è nella scelta di Gemini.
      Senza allegati: «Nessun allegato presente.»
      Sulla conversazione, Alt+L toglie un allegato già messo.
      Sulla finestra principale Alt+L resta la chiave Google.
      Chiedi a Gemini spiega quelle differenze, non i file interi.
      Senza la chiave il confronto resta:
      «Per conversare con Gemini serve la chiave personale, da Strumenti.»
      Se non hai ancora confrontato: «Prima fai Confronta.»
      Copia e Salva testo. Salva propone un nome con i file confrontati, nella cartella del primo file: Confronto-nome1-e-nome2. Da tre file in su restano i primi due nomi e si aggiunge e-N. Se i nomi sono lunghi, resta il principio di entrambi. Se quel nome c'è già, si aggiunge (1).
      Un nome .chat.txt diventa nome (1).chat.txt.
      Un'immagine si legge con l'OCR già scelto.
      Invio sul pulsante Confronta, o un clic, confronta quel testo.
      Se non ci sono lettere, a schermo e a voce: «Nessun testo letto.»
      Un audio o un video si trascrive e poi si confrontano le frasi. Se accanto al file c'è già la trascrizione, si usa quella. Se Whisper è già sul PC, si usa quello. Se c'è la chiave Gemini, a schermo e a voce: «Trascrizione con Gemini di nome. Attendere.» Se non c'è né Whisper né la chiave: «Per confrontare il parlato serve Whisper sul PC, oppure la chiave Gemini, da Strumenti.» Su quel file: «Nessun parlato letto.»</li>
    <li><strong>PDF firmati con DocuSign:</strong> ogni font trova la sua
      tabella anche se il collegamento sta in uno stream compresso.
      Il sommario dice «Spett.le» e «PREMESSO». Virgolette, «sub-licenze»
      e «proporVi» restano a posto. «trascriv iamo» resta con lo spazio.</li>
    <li><strong>Resta dalla 1.8.8:</strong> scheda video anche con l’indice
      in fondo, glossario nel lettore, pagine HTML senza tag,
      indirizzo Internet in elenco.</li>
    <li><strong>Resta dalla 1.8.7:</strong> punti di lettura con Control+B,
      «Copia testo del documento» copia sommario, link e capitoli,
      nel PDF 202 7 torna 2027, negli EPUB i codici diventano lettere,
      il file aperto da Esplora file resta in elenco, Apri con apre solo
      questo programma.</li>
    <li><strong>Resta dalla 1.8.6 — Whisper sul mio PC:</strong> nell’analisi audio/video, insieme a
      «Trascrizione parlato», la casella «Sul mio PC (Whisper)» è spenta.
      Se la accendi, al primo uso scarica il modello e trascrive anche
      senza chiave Gemini. Un file fino a 20 minuti. In una cartella,
      fino a 5 file: «Whisper: 5 file su N. Non entrati: …».
      Il testo diventa <code>nome.rtad.txt</code> se accanto non c’era già.
      Se c’era, resta com’era. Un secondo avvio mentre lavora interrompe,
      a voce e a schermo: «Interruzione richiesta. Attendi la chiusura.»
      Gemini resta la trascrizione quando la casella è spenta.
      Un file già sul disco, come un m4a, può chiedere FFmpeg:
      <a href="#ffmpeg">come si installa</a>.
      Un indirizzo Internet, come YouTube, chiede yt-dlp:
      <a href="#ytdlp">è un altro programma</a>.</li>
    <li><strong>Resta dalla 1.8.5 — Traduci</strong> il testo già aperto:
      trascrizione, resoconto o documento nel lettore. Pulsante Traduci
      (Alt+U). L’originale resta, la traduzione si aggiunge sotto e nel
      video restano i timestamp. La lingua di arrivo si sceglie,
      l’italiano è già selezionato. Un testo lungo va a pezzi fino
      alla fine, a schermo e a voce. Non parte da sola: nell’analisi
      audio/video la casella «Traduci la trascrizione» è spenta.
      Salva testo propone lo stesso <code>nome.rtad.txt</code>:
      se si sovrascrive, l’originale resta e sotto c’è la traduzione.
      Dal resoconto già salvato propone <code>nome.rtad.rtad.txt</code>.</li>
    <li><strong>Resta dalla 1.8.4 — dal resoconto già salvato:</strong> su un
      .rtad.txt, Chiedi a Gemini usa quel testo e non rifà l’analisi. Se la
      foto, il video o il documento con lo stesso nome è ancora accanto,
      quello resta il file di partenza. Se non c’è più, la chat resta sul
      testo salvato e lo dice, a voce e a schermo.</li>
    <li><strong>Resta dalla 1.8.4 — elenchi vuoti:</strong> una riga vera,
      a schermo e in voce. «Nessuna ricerca avviata.», «Nessun risultato
      con questo filtro.», «Ancora nessuna fonte.», «Nessuna correzione
      nel glossario.» NVDA dice anche il percorso impostato, il testo
      salvato e i risultati esportati.</li>
    <li>Restano Alt+A, fino a 12 allegati, e Shift+Invio. In Esplora file,
      solo nel programma Windows, la voce c’è anche sul .rtad.txt.</li>
  </ul>
  <p class="top"><a href="#indice">↑ Indice</a></p>
</div>

<h2 id="cos-e">2. Cos’è e a chi serve</h2>
<p>Ricerca Testuale Accesso Digitale ti aiuta a trovare parole e frasi nei file
del computer e, se lo attivi, a leggere o descrivere immagini, PDF scansionati,
audio e video.</p>
<p>Esiste in due forme:</p>
<ul>
  <li><strong>Standalone</strong> — programma Windows a sé (Installer o Portable);</li>
  <li><strong>Add-on NVDA</strong> — le stesse ricerche dentro lo screen reader.</li>
</ul>
<p>Le funzioni principali sono allineate. Questa guida descrive soprattutto
lo Standalone; le differenze con l’Add-on sono in fondo.</p>
<p>Dalla versione 2.0.8 la Standalone, Portable e Installer, è costruita con Python 3.13. Su Windows 7 non parte: manca il punto di ingresso PssQuerySnapshot in KERNEL32, e la finestra dice che python313.dll non si carica. Non è una funzione rotta. Chi resta su Windows 7 tiene la Portable 2.0.7. Dalla 2.0.8 in poi serve Windows 8.1 o successivo.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="prima-ricerca">3. Prima ricerca in quattro passi</h2>
<ol class="passi">
  <li>Indica <strong>dove</strong> cercare: cartella, unità, oppure un singolo file
    (vedi <a href="#sfoglia">Sfoglia</a>). Oppure «Tutto il PC».
    Più posti insieme si scrivono nel campo percorso: un percorso, poi il punto e virgola attaccato, poi l'altro.
    Per esempio I:\\Juve;C:\\Documenti.
    Uno spazio prima o dopo il punto e virgola non dà fastidio: viene tolto.</li>
  <li>Scrivi <strong>cosa</strong> cercare nel campo testo.</li>
  <li>(Facoltativo) Scegli il tipo di file: tutti, immagini, audio/video, documenti…</li>
  <li>Premi <strong>Avvia ricerca</strong> oppure Invio nel campo testo.</li>
</ol>
<p>Durante la ricerca puoi seguire lo stato (Alt+P, Tab o S). Esc annulla la ricerca
in corso senza chiudere il programma.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="sfoglia">4. Sfoglia: cartella o singolo file</h2>
<p>Nella Standalone, Sfoglia e Salva aprono una finestra di RTAD.
L'elenco Unità scorre solo i dischi, con freccia su e freccia giù oppure con la lettera iniziale.
Invio o un doppio clic apre il disco e il focus resta su quell'elenco.
Tab mostra solo le cartelle di quel disco. La lettera iniziale porta alla cartella, Invio o un doppio clic la apre.
Shift+Tab torna all'elenco delle unità.
I file della cartella aperta sono i più recenti in cima: Home va al primo, la lettera iniziale porta al file, Invio o un doppio clic lo sceglie.
Il tipo di file si sente col nome prima: Immagini casella combinata. Freccia giù cambia. Alt+freccia giù apre l'elenco e le frecce restano sui tipi.
Invio sul pulsante Apri, Salva o Seleziona, o un clic, conferma.
Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato.
Nell'Add-on, Sfoglia e Salva restano le finestre di Windows: le legge NVDA.</p>
<p>Il pulsante <strong>Sfoglia…</strong> chiede:</p>
<ol>
  <li><strong>Cartella o unità</strong> — cerca in tutta la cartella;</li>
  <li><strong>Singolo file (qualsiasi tipo)</strong> — PDF, Word, Excel, immagini,
    audio/video, testo, oppure «Tutti i file».</li>
</ol>
<p>Se scegli un’immagine, un media o un documento, il programma può chiederti
se aprirlo subito (stesso spirito del menù contestuale di Esplora file).</p>
<h3 id="incolla-percorso">4.1 Incolla dagli Appunti e trascinamento</h3>
<p>In Esplora file seleziona un file (o una cartella) e premi <kbd>Ctrl</kbd>+<kbd>C</kbd>.
Poi in Ricerca Testuale:</p>
<ul>
  <li>pulsante <strong>Incolla…</strong> accanto a Sfoglia, oppure</li>
  <li>menu <strong>Strumenti</strong> → <strong>Incolla percorso dagli Appunti…</strong>, oppure</li>
  <li>scorciatoia <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>V</kbd>.</li>
</ul>
<p>Funziona anche se negli Appunti c’è un <strong>percorso testo</strong>
(«Copia come percorso» / Ctrl+V nel campo). Se il file è immagine, audio/video
o documento, può offrirti di aprirlo subito come con Sfoglia.</p>
<p>Se negli Appunti c’è il testo di un messaggio, non un file,
<strong>Ctrl+Alt+V</strong> lo mette in elenco e lo apre nel lettore di pagina.
A schermo e a voce:
«Messaggio incollato. È in elenco: titolo. Si apre ora. Invio o doppio clic sulla riga lo riapre.»
Da lì puoi chiedere a Gemini. Un testo di due parole non basta: senti e leggi
«Negli Appunti non c’è un file, un percorso o un messaggio.»</p>
<p>Solo Standalone: puoi anche <strong>trascinare</strong> un file o una cartella
sulla finestra del programma (stesso effetto). Dalla 1.7.6 il rilascio funziona
in qualunque punto della finestra (non solo sul titolo).</p>
<p>Se il file è un <strong>.eml</strong>, dopo la riga in elenco il programma chiede:
«Apri ora questo messaggio nel lettore di pagina?» Invio sul pulsante Sì, oppure un clic.
Se il messaggio ha un corpo HTML si apre nel lettore di pagina.
Se non ce l’ha, resta il lettore della posta.
Se rispondi no, la riga resta e da lì fai le altre operazioni.
Nel menu del tasto destro, o del tasto applicazioni, la voce è
«Apri nel lettore di pagina»: Invio sulla voce, oppure un clic.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="cd-audio">4.2 CD audio, DVD e file .cda</h2>
<p>«Tutto il PC» e Sfoglia accettano anche le unità CD/DVD quando il disco
è pronto. I file dati sul disco (mp3, pdf, foto nelle cartelle) si cercano
come su una chiavetta USB.</p>
<p>Un <strong>CD audio</strong> mostra tracce <code>Track01.cda</code>, ecc.:
non sono file audio veri sul disco, ma collegamenti di Windows alle tracce.
RTAD lo spiega con un messaggio e non può riprodurle né trascriverle da lì.</p>
<p><strong>Cosa fare per analizzare i brani del CD</strong> (senza installare
programmi extra, se hai Windows Media Player):</p>
<ol class="passi">
  <li>Inserisci il CD audio.</li>
  <li>Apri <strong>Windows Media Player</strong> (a volte «Lettore Windows Media
    classico» / Legacy).</li>
  <li>Usa <strong>Estrai</strong> / <strong>Copia da CD</strong> / <strong>Rip</strong>
    e salva i file (meglio mp3; altrimenti wma) nella cartella Musica.</li>
  <li>In RTAD apri quei file (Sfoglia, Incolla, trascinamento) e usa
    «Tutto sull’audio/video» come per qualsiasi altro brano.</li>
</ol>
<p>Non serve masterizzare un altro CD: i file sul disco fisso bastano.
Un DVD video commerciale (<code>VIDEO_TS</code>) non viene «rippato» da RTAD:
si cercano solo eventuali file dati presenti sul disco.
Se la ricerca incontra quella cartella, anche dentro un percorso più grande,
a schermo e a voce:
«La ricerca ha incontrato un DVD video (VIDEO_TS).
RTAD cerca i file dati sul disco (mp3, pdf, foto), non copia il film.»
I file dati nelle altre cartelle restano.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="ocr">5. Testo nelle immagini (OCR)</h2>
<p>Dalla 1.7.7, su tabelle e layout a colonne il testo OCR viene
riordinato <strong>riga per riga</strong> (quando il motore espone le
posizioni delle parole), così a schermo e con NVDA si legge in modo
più naturale. Dalla 1.7.5, se il motore grezzo restituisce una lettera
per riga (testo «in verticale»), il programma lo ricompone in parole
<strong>orizzontali</strong> prima di mostrarlo o leggerlo
(anche da «Leggi testo nell’immagine» nel menù Esplora / risultati).
La descrizione dell’immagine (Gemini) resta un percorso diverso e
di solito già in prosa naturale.</p>
<p>Per leggere testo «disegnato» in foto, screenshot o PDF scansionati:</p>
<ol>
  <li>Attiva la casella <em>Includi testo in immagini e PDF scansionati</em>.</li>
  <li>Scegli il motore OCR (Windows, EasyOCR se disponibile, oppure Google Vision).</li>
  <li>Avvia la ricerca come al solito.</li>
</ol>
<p>Google Cloud Vision è in genere il più forte sulle grafiche difficili, ma
richiede Internet e la <strong>tua</strong> chiave API (vedi sotto). Non c’è una
chiave condivisa nel programma: ognuno usa la propria.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="vision">6. Chiave API Google Cloud Vision (passo-passo)</h2>
<p>Serve per OCR avanzato e per il contenuto visivo (etichette/scene) quando
attivi le relative opzioni.</p>

<div class="note">
  <strong>Nota:</strong> serve un account Google. Google può chiedere una carta
  per attivare la fatturazione sul progetto Cloud; di solito Vision ha una
  quota gratuita mensile generosa per uso personale. Controlla sempre i costi
  sulla console Google. La chiave resta salvata solo su questo PC, in locale.
</div>

<ol class="passi">
  <li>Apri nel browser:
    <a href="https://console.cloud.google.com/" target="_blank" rel="noopener">
    Google Cloud Console</a>.</li>
  <li>Accedi con il tuo account Google.</li>
  <li>Crea un <strong>progetto</strong> (o selezionane uno esistente):
    menu progetto in alto → Nuovo progetto → nome a piacere (es. «RTAD») → Crea.</li>
  <li>Assicurati che il progetto sia selezionato (nome in alto nella barra).</li>
  <li>Vai su <strong>API e servizi</strong> → <strong>Libreria</strong>
    (oppure cerca «API Library»).</li>
  <li>Cerca <strong>Cloud Vision API</strong> → apri la scheda →
    <strong>Abilita</strong> / Enable.</li>
  <li>Vai su <strong>API e servizi</strong> → <strong>Credenziali</strong>.</li>
  <li>Clicca <strong>Crea credenziali</strong> → <strong>Chiave API</strong>.</li>
  <li>Copia la chiave (stringa lunga). Puoi anche limitarla solo a «Cloud Vision API»
    dalle opzioni della chiave (consigliato).</li>
  <li>In Ricerca Testuale Accesso Digitale:
    menu <strong>Strumenti</strong> → <strong>Chiave API Google Vision…</strong>
    (oppure il pulsante «Chiave Google» vicino al motore OCR).</li>
  <li>Incolla la chiave e conferma. Il programma può impostare da solo
    il motore OCR su Google Cloud Vision.</li>
</ol>

<div class="ok">
  <strong>Verifica:</strong> attiva OCR + (se vuoi) contenuto visivo, cerca
  qualcosa in una cartella con immagini. Se compare un messaggio sulla chiave
  mancante o non valida, ricontrolla di aver abilitato Cloud Vision API
  sul progetto giusto e di aver incollato tutta la chiave.
</div>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="gemini">7. Chiave API Gemini / Google AI Studio (passo-passo)</h2>
<p>Serve per la descrizione avanzata delle immagini, riassunti e trascrizioni
audio/video, e — dalla 1.8.0 — per la
<a href="#chat">conversazione sul file già aperto</a>.</p>

<div class="note">
  <strong>Importante:</strong> l’abbonamento Gemini Plus/Pro dell’app chat
  <em>non</em> sostituisce la chiave API. Serve una chiave creata in
  Google AI Studio. Usa una chiave dedicata a questo programma, se possibile.
</div>

<ol class="passi">
  <li>Apri:
    <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">
    https://aistudio.google.com/apikey</a>.</li>
  <li>Accedi con il tuo account Google.</li>
  <li>Clicca <strong>Create API key</strong> / Crea chiave API.</li>
  <li>Scegli un progetto Google Cloud (può essere lo stesso usato per Vision)
    oppure creane uno nuovo quando richiesto.</li>
  <li>Copia la chiave generata.</li>
  <li>In Ricerca Testuale Accesso Digitale:
    menu <strong>Strumenti</strong> →
    <strong>Chiave API Gemini (descrizione avanzata)…</strong>
    (oppure il pulsante «Chiave Gemini»).</li>
  <li>Incolla la chiave e conferma. Lascia vuoto e conferma per rimuoverla.</li>
</ol>

<div class="ok">
  <strong>Verifica:</strong> su un’immagine usa «Tutto sull’immagine» o
  «Descrivi» (serve connessione). Su un audio/video puoi provare riassunto
  o trascrizione (opt-in) dall’hub «Tutto sull’audio/video».
</div>

<h3 id="crediti">Crediti prepagati finiti</h3>
<p>Se compare questa frase:</p>
<div class="note">
  «Gemini non ha risposto: i crediti prepagati di questa chiave
  sono finiti. Si ricaricano in Google AI Studio.»
</div>
<p>Quella frase è del programma, non di Gemini.
La chiave è accettata e la domanda è arrivata a Google.
Google ha risposto che i crediti prepagati di questa chiave sono finiti.
In quel caso non si prova un altro modello.</p>
<p>Il tetto, per esempio da 25 euro, è un altro conteggio ed è ancora a zero.
Alzarlo non mette soldi nei crediti prepagati.
La carta e il tetto non li mettono da soli.
Vanno comprati i crediti prepagati, in Google AI Studio,
con lo stesso account Google della chiave.</p>
<ol class="passi">
  <li>Apri:
    <a href="https://aistudio.google.com/billing" target="_blank" rel="noopener">
    https://aistudio.google.com/billing</a>.</li>
  <li>Scegli <strong>Buy credits</strong>. In italiano può chiamarsi
    <strong>Acquista crediti</strong>. Il minimo è 5 dollari.</li>
  <li>Paga con la carta e attendi che il saldo dei crediti
    sia sopra zero.</li>
</ol>
<div class="note">
  <strong>Modifica limite di spesa</strong> è il tetto, non la ricarica.
</div>
<p>Poi chiudi Ricerca Testuale, riaprilo e rifai la domanda.
Se il pulsante non c’è, nella lista dei progetti cerca la scritta
<strong>No credits</strong> o <strong>Set up Prepay</strong> e cliccaci sopra:
è il collegamento per la stessa ricarica.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h3 id="chat">Conversazione con Gemini (dalla 1.8.0, ampliata in 1.8.4)</h3>
<p>Si può partire da un file già aperto, da zero, oppure da un
resoconto <code>.rtad.txt</code> già salvato. Il file, se c’è, resta.
In qualunque momento si allegano altri file.</p>
<ul>
  <li>Da un <code>.rtad.txt</code> già salvato: Chiedi a Gemini usa quel
    testo, senza rifare l’analisi. Se la foto, il video o il documento
    con lo stesso nome è ancora accanto, quello resta il file di partenza.
    Se non c’è più, la chat resta sul testo salvato e lo dice, a voce
    e a schermo.</li>
  <li>Pulsante <strong>Nuova conversazione</strong> (<kbd>Alt</kbd>+<kbd>Q</kbd>)
    e menù Strumenti → Nuova conversazione Gemini: nessuna foto
    e nessun documento aperti prima.</li>
  <li>Pulsante <strong>Conversazioni Gemini</strong> accanto ad Avvia ricerca,
    e menù Strumenti (<kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>G</kbd>).</li>
  <li>Sul resoconto immagine o audio/video, e nel lettore documento:
    <strong>Chiedi a Gemini</strong> (<kbd>Alt</kbd>+<kbd>G</kbd>).</li>
  <li>Nella chat, <strong>Allega file</strong> (<kbd>Alt</kbd>+<kbd>A</kbd>):
    elenco della cartella, i più recenti in cima. Ogni riga dice
    nome, data, tipo e dimensione. Su un audio o un video, fermandosi,
    si sente la durata. Il primo è già selezionato.
    Shift+freccia giù prende un gruppo di fila.
    Control+freccia salta, e quelli già presi restano.
    Poi di nuovo Shift+freccia giù: un altro gruppo, senza perdere i primi.
    Control+Spazio aggiunge o toglie un file solo.
    Il numero è a voce e a schermo. Invio allega, fino a 12:
    immagini, documenti, audio, video e un file .eml.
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
    prima della domanda. Sulla finestra principale Alt+L resta
    la chiave Google.
    Alt+C cambia cartella. La finestra di Windows resta per le
    cartelle piccole. <strong>Togli allegato</strong> ne leva uno.</li>
  <li>Tasto Applicazioni su un risultato: Chiedi, oppure Riprendi se
    la conversazione c’è già. Un file <code>.chat.txt</code> salvato
    si riapre qui, se il titolo coincide.</li>
</ul>
<p>Shift+Invio va a capo. Invio invia.
Esc annulla la richiesta in corso; a riposo chiude la finestra.
Ci sono domande pronte, Copia, Salva, Stampa, Nuova conversazione
e Cronologia.</p>
<p>La casella <strong>Consulta anche il web</strong> è accesa: puoi spegnerla.
Quando è accesa, la risposta separa «Nel file» da «Approfondimento».</p>
<div class="note">
  <strong>Aprire un link.</strong> L’elenco Fonti e link non apre la pagina
  con Invio né con il doppio clic. Per aprirne una: Tab fino al pulsante
  <strong>Apri fonte</strong>, poi Invio, oppure un clic sullo stesso pulsante.
  Alt+F fa lo stesso, anche se sei sull’elenco.
  La fonte si apre nel lettore di pagina.
  Invio o doppio clic su un’intestazione o su un link della stessa pagina
  va a quel punto, qui.
  Invio su Apri nel browser di Windows apre la pagina anche lì,
  e un clic sullo stesso pulsante.
  Finché non c’è un link, l’elenco dice
  «Ancora nessuna fonte.»
</div>
<p>Se il file arriva da un indirizzo Internet, la conversazione resta
col <strong>titolo del video</strong> e con quell’indirizzo, non col nome
del file temporaneo. Salva propone l’ultima cartella che hai usato.</p>
<p>La cronologia sta su questo PC e non contiene la chiave API.
Il programma Windows e l’Add-on NVDA fanno la stessa cosa, ma
le conversazioni già fatte in uno non compaiono nell’altro.</p>
<p>Serve la tua chiave di Google AI Studio (sopra). RTAD non addebita
nulla: eventuali costi sono quelli del tuo account Google.
Il modello usato è Flash.
Se la frase dice che i crediti prepagati sono finiti, il procedimento
è in <a href="#crediti">Crediti prepagati finiti</a>.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h3 id="confronto">Confrontare più file (dalla 1.8.9)</h3>
<p>Strumenti → <strong>Confronta file…</strong>, oppure la stessa voce nel menu
del risultato (tasto Applicazioni). Da due a dodici file.
Il pulsante <strong>Confronta</strong> non usa la chiave: mostra e dice
solo le parti che non stanno in tutti i file, con il nome davanti.
Le parti uguali non si rileggono.</p>
<ul>
  <li><strong>Aggiungi file…</strong> (Alt+A), anche se sei sull’elenco.
    <strong>Togli</strong> (Alt+L) leva il file sotto il cursore,
    anche mentre ne aggiungi altri. Canc sull’elenco fa lo stesso.
    Sulla finestra principale Alt+L resta la chiave Google.</li>
  <li>Nella scelta i più recenti sono in cima. Ogni riga dice nome,
    data, tipo e dimensione. Il primo è già selezionato.
    Shift+freccia giù prende un gruppo di fila.
    Control+freccia salta, e quelli già presi restano.
    Poi di nuovo Shift+freccia giù: un altro gruppo, senza perdere i primi.
    Control+Spazio aggiunge o toglie un file solo.
    Il numero è a voce e a schermo. Invio conferma.
    Alt+C cambia cartella. La finestra di Windows resta.</li>
  <li>Sotto, i file già nel confronto: Alt+L ne toglie uno prima di Invio.
    Si può confermare anche solo una rimozione.
    Senza file, la riga selezionata dice «Nessun file nel confronto.»
    Con meno di due: «Servono almeno due file.»
    Mentre lavora: «Confronto in corso. Attendere.»</li>
  <li>La stessa lista, con la scritta «Allegati», è nella scelta di Gemini.
    Senza allegati: «Nessun allegato presente.»
    Sulla conversazione, Alt+L toglie un allegato già messo,
    prima della domanda.</li>
  <li>In cima a ogni file, solo se non coincidono in tutti:
    tipo, dimensione, ultima modifica e, per un audio o un video,
    la durata. Se sono uguali, quelle righe non si rileggono
    e non si mescolano alle frasi.</li>
  <li><strong>Chiedi a Gemini</strong> spiega quelle differenze, non i file interi.
    Senza la chiave il confronto resta, a schermo e a voce:
    «Per conversare con Gemini serve la chiave personale, da Strumenti.»
    Se non hai ancora confrontato: «Prima fai Confronta.»</li>
  <li><strong>Copia</strong> e <strong>Salva testo…</strong>. Salva propone un nome con i file confrontati, nella cartella del primo file: Confronto-nome1-e-nome2. Da tre file in su restano i primi due nomi e si aggiunge e-N. Se i nomi sono lunghi, resta il principio di entrambi. Se quel nome c'è già, si aggiunge (1).
    Un nome .chat.txt diventa nome (1).chat.txt.
    Lo stesso nome libero vale quando salvi una chat.</li>
  <li>Si legge il testo di PDF, Word, ODT, Excel, EPUB, HTML e file di testo.
    Un'immagine si legge con l'OCR già scelto.
    Invio sul pulsante Confronta, o un clic, confronta quel testo.
    Se non ci sono lettere, a schermo e a voce: «Nessun testo letto.»
    Un audio o un video si trascrive e poi si confrontano le frasi. Se accanto al file c'è già la trascrizione, si usa quella. Se Whisper è già sul PC, si usa quello. Se c'è la chiave Gemini, a schermo e a voce: «Trascrizione con Gemini di nome. Attendere.» Se non c'è né Whisper né la chiave: «Per confrontare il parlato serve Whisper sul PC, oppure la chiave Gemini, da Strumenti.» Su quel file: «Nessun parlato letto.»</li>
</ul>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="immagini">8. Descrivere immagini e «Tutto sull’immagine»</h2>
<ul>
  <li>Da Esplora file (Standalone): sottomenù
    <em>Cerca con Accesso Digitale</em> → Descrivi / Tutto sull’immagine / OCR…</li>
  <li>Dalla finestra: Strumenti o scorciatoie (URL, Appunti, cattura schermo).</li>
  <li>Il dialogo <strong>Tutto sull’immagine</strong> lascia scegliere cosa includere
    (alt-text, descrizione, etichette, scheda tecnica) prima di avviare.</li>
</ul>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="media">9. Audio e video</h2>
<ul>
  <li>Hub analisi da Strumenti / pulsante dedicato / menù Esplora file.</li>
  <li><strong>Tutto sull’audio/video</strong>: scheda tecnica, riassunto, trascrizione.
    Il riassunto breve è già scelto. Freccia giù, o un clic, passa alla
    descrizione dettagliata: in cima resta il riassunto e sotto il racconto
    scena per scena, una sola richiesta. I timestamp del racconto sono spenti.
    Spazio sulla casella, o un clic, li accende. Se accesi, avanzano con le scene,
    sullo stesso orologio del video. Solo ciò che si vede o si sente.
    Su una pagina che tiene video e audio separati, per esempio RaiPlay,
    si scaricano entrambi e ffmpeg li unisce.     Un contenuto protetto resta
    non scaricabile.
    Spazio sulla casella «Usa il login del browser», o un clic, la accende.
    Invio o un clic su «Autorizza» legge i cookie del browser già aperto
    su questo PC, solo per questo download. I cookie restano sul tuo PC.
     Se lo scarico di un video da YouTube, o da un altro sito, dice «Download non riuscito», Spazio sulla casella «Usa il login del browser», o un clic, la accende, poi si riprova. All'avvio, Invio o un clic su «Autorizza». Succede più spesso su YouTube, meno sugli altri siti. I cookie restano sul tuo PC.
    Se mentre scarichi un video scarichi anche un'immagine, o fai due lavori insieme, e una delle due finestre sembra non disponibile, Alt+Tab passa da una all'altra e ciascuna torna fruibile. Chi vede: un clic su ciascuna delle due finestre, o sulla sua icona nella barra di Windows.
    Una pagina audio di RaiPlay Sound, come il GR1, porta al file
    e lo mette in elenco. Anche se il nome finisce in .mp4 e dentro
    c'è solo l'audio, a schermo e a voce si dice che è l'audio.
    La trascrizione è opt-in, con Gemini. «Sul mio PC (Whisper)» è un’altra casella, spenta:
    al primo uso scarica il modello e trascrive senza chiave Gemini,
    un file fino a 20 minuti, in una cartella fino a 5 file.
    La casella «Traduci la trascrizione» è spenta:
    se la accendi, sotto la trascrizione compare la traduzione,
    con gli stessi timestamp. Salva testo propone lo stesso
    <code>nome.rtad.txt</code>: sovrascrivendo, l’originale resta
    e la traduzione si aggiunge sotto.
    Un file già sul disco, come un m4a, può chiedere FFmpeg:
    <a href="#ffmpeg">come si installa</a>.
    Un indirizzo Internet chiede yt-dlp:
    <a href="#ytdlp">è un altro programma</a>.</li>
  <li>Batch cartella: analizza più file e salva i report <code>.rtad.txt</code> accanto.</li>
  <li><strong>Trascrivi e cerca…</strong> (Ctrl+Shift+T): cerca parole nel parlato
    usando i report già fatti, oppure trascrive con Gemini (limite per sessione).</li>
  <li>Con filtro «Solo Audio e Video» trovi anche i <code>.rtad.txt</code> «orfani».</li>
</ul>

<h3 id="media-ricerca">9.1 Cercare parole nel parlato: come funziona davvero</h3>
<p>Quando cerchi una parola «dentro» un audio o un video, il programma
<strong>non ascolta di nuovo tutti i file a ogni ricerca</strong>
(sarebbe lentissimo e costoso). Cerca invece nel testo già salvato
nei file <code>.rtad.txt</code> accanto al media (la trascrizione / report).</p>
<div class="box">
  <strong>In pratica:</strong>
  <ol class="passi">
    <li>Prima crei i report (una sola volta per file), con una di queste vie:
      <ul>
        <li>«Tutto sull’audio/video» → trascrizione e salvataggio;</li>
        <li>«Analizza cartella audio/video…» (batch su una cartella);</li>
        <li>«Trascrivi e cerca…» (Ctrl+Shift+T): usa i
          <code>.rtad.txt</code> già presenti; se mancano, trascrive con Gemini
          (c’è un limite per sessione).</li>
      </ul>
    </li>
    <li>Poi cerchi la parola come fai con i documenti.</li>
  </ol>
</div>
<div class="ok">
  <strong>«Tutto il PC» funziona anche per audio/video?</strong>
  Sì, <em>se</em> i file <code>.rtad.txt</code> esistono già da qualche parte
  sul computer. Non serve conoscere la cartella: con percorso «tutto il PC»
  (o Alt+T) e filtro «Solo Audio e Video» (o tutti i tipi), le parole
  nei report vengono trovate ovunque siano.
  Se invece hai solo i file mp3/mp4 <em>senza</em> report accanto,
  la ricerca sul parlato non può inventare la trascrizione da sola:
  usa prima «Trascrivi e cerca…» o il batch sulla cartella che ti interessa.
</div>
<div class="note">
  <strong>Nome nel salvataggio, Standalone:</strong> aprendo Salva video
  o Salva immagine, a volte il nome non viene letto subito.
  Tab e poi Shift+Tab lo legge sempre: la voce si riattiva.
  Il nome proposto è già quello.
  Salva testo, la descrizione, di solito lo legge da solo.
  Nell'Add-on il nome si sente subito.
</div>
<div class="note">
  <strong>Differenza utile:</strong> sul <em>nome file</em> di un video
  la ricerca può funzionare subito (come per qualsiasi file).
  Sul <em>contenuto parlato</em> serve il <code>.rtad.txt</code>.
  I report «orfani» (testo senza il media gemello nella stessa cartella)
  restano cercabili con il filtro Solo Audio/Video.
</div>
<h3 id="ffmpeg">9.2 FFmpeg: un file audio già sul computer</h3>
<p>FFmpeg serve quando il file è già sul computer, per esempio
un m4a in Musica. Serve a Whisper, e anche a unire audio e video
scaricati da Internet. Non è yt-dlp.</p>
<p>La frase del programma, se manca, inizia con
«Per questo formato serve ffmpeg».
L’esempio che il programma scrive è
<code>winget install Gyan.FFmpeg</code>.
Quel comando e il file zip qui sotto sono lo stesso pacchetto.
Non prendere un ffmpeg.exe singolo da un altro sito.</p>
<ol class="passi">
  <li>Dal browser apri
    <a href="https://www.gyan.dev/ffmpeg/builds/" target="_blank" rel="noopener">
    https://www.gyan.dev/ffmpeg/builds/</a>
    e scarica <code>ffmpeg-release-essentials.zip</code>.</li>
  <li>Apri lo zip. Dentro c’è una sola cartella.
    Il nome cambia con la data: per esempio
    <code>ffmpeg-2026-10-25-git-46f23be8b1-essentials_build</code>.
    Dentro quella ci sono altre cartelle. Quella che serve si chiama
    <code>bin</code>.
    Lì ci sono <code>ffmpeg.exe</code> e <code>ffprobe.exe</code>.
    Servono tutti e due.
    Se c’è anche <code>ffplay.exe</code>, si copia insieme e non dà fastidio.</li>
  <li>In Esplora file, sul disco C:, crea la cartella <code>ffmpeg</code>
    e, dentro, la cartella <code>bin</code>.
    Copia in <code>C:\\ffmpeg\\bin</code> tutto il contenuto di quel bin,
    i file .exe.</li>
  <li>Tasto Windows, scrivi <strong>variabili d'ambiente</strong>.
    La voce che appare è
    «Modifica le variabili di ambiente relative al sistema,
    Pannello di controllo».
    Apre le proprietà del sistema. Nella scheda Avanzate
    c’è il pulsante <strong>Variabili d’ambiente</strong>.
    Le liste sono due. Si lavora su quella in alto,
    «Variabili utente» dell’account.
    Seleziona <strong>Path</strong>, poi <strong>Modifica</strong>, poi <strong>Nuovo</strong>,
    e incolla <code>C:\\ffmpeg\\bin</code>.
    Conferma con OK fino a chiudere tutte le finestre.</li>
  <li>Chiudi l’Installer di Ricerca Testuale Accesso Digitale e riaprilo.</li>
</ol>
<div class="box">
  <strong>Per capire se Windows lo vede:</strong> Tasto Windows e R insieme.
  Nella casella scrivi <code>ffmpeg</code> e premi Invio.
  <ul>
    <li>Se compare «Windows non trova il file», il percorso non è attivo.
      La finestra di Esegui non dà dettagli: non dice in quali cartelle
      ha cercato.
      In <code>C:\\ffmpeg\\bin</code> devono esserci
      <code>ffmpeg.exe</code> e <code>ffprobe.exe</code>.
      In Path, nella lista in alto, una riga sola con
      <code>C:\\ffmpeg\\bin</code>.
      Poi esci da Windows e rientra, e riapri l’Installer.</li>
    <li>Se lampeggia una finestra nera e si chiude, Windows lo ha trovato.
      Chiudi l’Installer con la X, riaprilo e riprova l’m4a
      o il file che vuoi.</li>
  </ul>
</div>
<p>Se Esegui non lo trova, con Internet acceso apri PowerShell,
incolla solo questa riga e dai Invio. Attendi la fine.
Poi chiudi PowerShell, chiudi l’Installer e riaprilo:</p>
<p><code>winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements</code></p>
<p>Aver messo FFmpeg e aver riavviato Windows non fa sparire
una frase che parla di yt-dlp. Quella è la sezione successiva.</p>

<h3 id="ytdlp">9.3 yt-dlp: scaricare da un indirizzo Internet</h3>
<p>yt-dlp serve per scaricare da un indirizzo Internet, come YouTube.
Un m4a già sul disco non ne ha bisogno.
Il programma può segnalare che yt-dlp manca e proporti l’aggiornamento.</p>
<p>Se lo scarico di un video da YouTube, o da un altro sito, dice «Download non riuscito», Spazio sulla casella «Usa il login del browser», o un clic, la accende, poi si riprova. All'avvio, Invio o un clic su «Autorizza». Succede più spesso su YouTube, meno sugli altri siti. I cookie restano sul tuo PC.</p>
<p>Se mentre scarichi un video scarichi anche un'immagine, o fai due lavori insieme, e una delle due finestre sembra non disponibile, Alt+Tab passa da una all'altra e ciascuna torna fruibile. Chi vede: un clic su ciascuna delle due finestre, o sulla sua icona nella barra di Windows.</p>
<p>La frase del programma inizia con «yt-dlp non trovato»
oppure dice «serve yt-dlp nel PATH».
Nello stesso testo il programma cita anche
<code>winget install Gyan.FFmpeg</code>.
Per questo i due nomi sembrano la stessa cosa.
Non lo sono. Prima di installare altro, la prova è Esegui con
<code>ffmpeg</code>, come nella sezione
<a href="#ffmpeg">FFmpeg</a>.
Poi si guarda la prima riga del programma:</p>
<ul>
  <li>se inizia con «Per questo formato serve ffmpeg», è FFmpeg;</li>
  <li>se inizia con «yt-dlp non trovato» o «serve yt-dlp nel PATH»,
    è il programma per i link Internet.</li>
</ul>
<p>Solo in quel secondo caso, con Internet acceso, in PowerShell
incolla solo questa riga e dai Invio. Attendi la fine.
Poi chiudi PowerShell, chiudi l’Installer e riaprilo:</p>
<p><code>winget install --id yt-dlp.yt-dlp -e --accept-source-agreements --accept-package-agreements</code></p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="documenti">10. Documenti, PDF, Excel, lettore</h2>
<h3 id="pagina-html">Pagina HTML nel lettore</h3>
<p>Su un file <code>.html</code> o <code>.htm</code>, e su un indirizzo
Internet già scaricato come pagina, <strong>Leggi documento</strong>
apre il lettore dentro RTAD. A schermo e a voce:
«Pagina: titolo. N intestazioni, M link. Passo 1 di 1.»</p>
<ul>
  <li>Invio su un’intestazione va a quel punto, qui.
    Invio su un link della stessa pagina va a quel punto.
    Invio su un link di un altro sito apre quella pagina, qui.</li>
  <li><strong>Indietro</strong> e <strong>Avanti</strong> tornano
    al punto di prima: un’altra intestazione della stessa pagina,
    o un altro sito. Anche Alt+freccia sinistra e Alt+freccia destra.
    Se non c’è un punto, la frase lo dice:
    «Non c’è un punto precedente.»
    «Non c’è un punto successivo.»</li>
  <li><strong>Apri nel browser di Windows</strong> apre il link
    selezionato nell’elenco Link.
    Per un’intestazione, prima Invio nel lettore, poi lo stesso pulsante:
    il browser si apre su quel punto.
    Invio resta nel lettore.
    Nel testo, un indirizzo https si attiva con Invio.
    Maiusc+Tab dal testo seleziona quel link nell’elenco.
    I tasti H e K di NVDA si usano in quel browser:
    qui si usano gli elenchi Intestazioni e Link.</li>
  <li>Senza intestazioni, la riga selezionata dice
    «Nessuna intestazione in questa pagina.»
    Senza link: «Nessun link in questa pagina.»</li>
  <li>Word e PDF restano sul lettore di prima:
    sommario, link e salto nel testo.</li>
</ul>
<h3 id="capitolo-epub">Capitolo EPUB nel lettore</h3>
<p>Su un file <code>.epub</code>, <strong>Leggi documento</strong>
apre un capitolo nella stessa finestra. A schermo e a voce:
«Capitolo: titolo. N intestazioni, M link. Passo 1 di 1.»</p>
<ul>
  <li>Il sommario del libro è nella finestra.
    Invio apre quel capitolo, qui, sul punto indicato.</li>
  <li>Invio su un’intestazione va a quel punto, qui.
    Invio su un link interno resta nel libro.</li>
  <li><strong>Indietro</strong> e <strong>Avanti</strong> tornano
    al capitolo di prima. Anche Alt+freccia sinistra e Alt+freccia destra.</li>
  <li>Un link http esce nel browser di Windows:
    «Apertura sito web esterno: titolo.»</li>
  <li>Senza sommario: «Nessuna voce di sommario.»
    Senza intestazioni: «Nessuna intestazione in questa pagina.»
    Senza link: «Nessun link in questa pagina.»</li>
  <li>La ricerca di una frase nel libro resta quella di sempre.
    Le figure restano nel file: questa versione legge il testo del capitolo.</li>
</ul>
<ul>
  <li>PDF con testo, Word, EPUB, HTML, testo, Excel <code>.xlsx</code>: ricerca nel contenuto.</li>
  <li><strong>Leggi documento…</strong> / lettore interno: cerca e titoli, dove supportato.</li>
  <li><strong>Punti di lettura:</strong> Control+B ne aggiunge uno, quanti ne vuoi.
    Control+Shift+B torna all’ultimo. Nell’elenco, Invio sceglie un altro.
    Vale per ogni documento aperto con Leggi documento, anche un txt.
    Non è il Segnalibro Ctrl+D.</li>
  <li>PDF solo immagine (scansione): usa Descrivi / OCR come per le immagini.</li>
  <li>Su risultato Excel: Invio può aprire Excel alla riga del risultato.</li>
</ul>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="explorer">11. Menù contestuale di Esplora file (solo Standalone)</h2>
<p>Dopo l’installazione con Setup, sul tasto destro (o tasto Applicazioni)
appare <strong>Cerca con Accesso Digitale</strong>:</p>
<ul>
  <li>su <strong>cartelle</strong>: cerca in quella cartella; batch immagini o audio/video;</li>
  <li>su <strong>immagini</strong>: Apri/analizza, Descrivi, OCR, etichette, scheda, Taglia e unisci. Invio sulla voce, o un clic, apre la finestra con quel file già in elenco. Chiedi a Gemini…;</li>
  <li>su <strong>audio/video</strong>: Riproduci con RTAD, Apri/analizza, Tutto sull’AV, scheda, Taglia e unisci e Converti. Invio sulla voce, o un clic, apre la finestra con quel file già in elenco. Chiedi a Gemini…;</li>
  <li>su <strong>documenti/PDF/xlsx</strong>: Apri, Leggi testo, Copia testo, Chiedi a Gemini…</li>
</ul>
<p>Se il programma è già aperto, il comando arriva alla finestra esistente
(niente seconda copia dispersiva).</p>
<p class="note">L’Add-on NVDA non scrive voci nel registro di Windows:
usa le scorciatoie NVDA (es. NVDA+Shift+G dove previsto) e i menu dell’Add-on.</p>
<p><strong>Invia a</strong>, nella Standalone installata. L’Installer mette da
solo il collegamento <code>.lnk</code> in Invia a (<code>shell:sendto</code>),
la stessa cartella di
<code>AppData\\Roaming\\Microsoft\\Windows\\SendTo</code>. Punta all’exe
installato e segue gli aggiornamenti. Non è la copia dell’exe intero: quella
è ferma a una versione e pesa quanto il programma. Se c’era l’exe intero,
cancellalo e lascia il <code>.lnk</code>. Su un file, tasto destro o tasto
Applicazioni, Invia a, Ricerca Testuale Accesso Digitale: il file si apre nel
programma. Portable e Add-on: niente Invia a automatico. Se serve a mano:
Tasto Windows e R, scrivi <code>shell:sendto</code>, Invio; dal Desktop, sul
collegamento del programma, <kbd>Ctrl</kbd>+<kbd>C</kbd>; nella cartella
Invia a, <kbd>Ctrl</kbd>+<kbd>V</kbd>.</p>
<p>Nella Standalone installata, Invia a ha Registratore RTAD e Registratore video RTAD. In Esplora file, sul vuoto del desktop o di una cartella, e sul tasto destro di una cartella: Registra con RTAD, e Registra video con RTAD. Invio sulla voce, o un clic, apre quel registratore. Il disco non ha queste voci. Portable e Add-on: niente menu di Esplora file automatico.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="aggiornamenti">12. Aggiornamenti: Installer e Portable</h2>
<p>Menu <strong>Strumenti</strong> → verifica aggiornamenti (<kbd>Ctrl</kbd>+<kbd>U</kbd>),
anche in automatico all’avvio in modo silenzioso.</p>
<ul>
  <li>Se hai installato con il <strong>Setup</strong> (di solito in Program Files):
    viene proposto il file <code>Setup_RicercaTestualeAccessoDigitale_v…exe</code>.</li>
  <li>Se usi la <strong>Portable</strong>: viene proposto solo
    <code>RicercaTestualeAccessoDigitale_Portable_v…exe</code>.</li>
</ul>
<p>Dalla 1.7.6 il download automatico non va più in Download: usa
<code>%LocalAppData%\\RTAD_Standalone\\updates\\</code> e il programma ripulisce
i vecchi Setup/Portable lì. I file scaricati a mano in Download restano
affare tuo (Trova copie può proporli come «sicuri» da rimuovere).</p>
<p>Così si evita di aggiornare «l’altra» copia se sullo stesso PC ce ne sono due.
Consiglio: tienine una sola (Setup <em>oppure</em> Portable) e aggiorna quella.</p>
<p>L’Add-on si aggiorna dallo store NVDA o scaricando il file
<code>.nvda-addon</code> dalla release GitHub con tag <code>v…</code> (non <code>app-v…</code>).</p>
<p>Se sospetti di avere più copie (Installer vecchio + Portable in Download,
scorciatoie diverse, ecc.), vedi la sezione successiva.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="copie">12b. Trova altre copie sul PC (evitare doppioni)</h2>
<p>A volte sul computer restano più versioni: Setup in Program Files,
un vecchio Installer non disinstallato, una Portable in Download,
un exe di aggiornamento scaricato e aperto per sbaglio.
Il risultato tipico: si aprono due finestre o si aggiorna «la copia sbagliata».</p>
<p>Menu <strong>Strumenti</strong> → <strong>Trova altre copie sul PC…</strong>:</p>
<ol class="passi">
  <li>Il programma <strong>elenca</strong> (non cancella da solo) cosa trova:
    voci Installer nel Registro, exe tipici in Download/Desktop/Documenti/
    Program Files, scorciatoie sul Desktop che puntano a RTAD.</li>
  <li>Puoi <strong>salvare un rapporto</strong> sul Desktop
    (<code>RTAD_copie_trovate.txt</code>) da rileggere con calma.</li>
  <li>Se vuoi ripulire: «Rimuovi copie sicure» propone solo pacchetti
    <em>Setup / Portable</em> lasciati direttamente in Download o Desktop
    (i file scaricati per aggiornare).
    <strong>Non</strong> tocca l’Installer installato, né le cartelle
    di compilazione del progetto (<code>build</code> / <code>dist</code>),
    né le chiavi API in
    <code>%AppData%\\Roaming\\RTAD_Standalone</code>.
    Serve sempre il tuo consenso esplicito.</li>
  <li>Un Installer registrato in Windows si disinstalla da
    Impostazioni → App (o da «Disinstalla» nel rapporto), non in silenzio
    dal programma.</li>
</ol>
<div class="ok">
  <strong>Amico, non demone:</strong> all’avvio può avvisarti se sembra
  ci siano più copie confuse, e proporti di aprire questo strumento.
  Puoi declinare e, se vuoi, chiedere di non ripetere l’avviso.
  L’istanza unica (già dalla 1.7.4) evita una seconda finestra se il
  programma è già aperto; questo strumento aiuta a capire <em>quale</em>
  copia stai usando e a tenere pulito il PC.
</div>
<div class="note">
  Esiste anche lo script di supporto
  <code>tools/rtad_trova_copie.ps1</code> (stesso spirito: elenca;
  cancellazione solo con conferma). Utile se il programma non parte.
</div>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="scorciatoie">13. Scorciatoie principali (Standalone)</h2>
<ul>
  <li><kbd>Ctrl</kbd>+<kbd>H</kbd> / <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>H</kbd> — cronologia testi / percorsi, fino a 200, l’ultimo in cima</li>
  <li>Nel lettore: <kbd>Ctrl</kbd>+<kbd>B</kbd> aggiunge un punto di lettura, quanti ne vuoi.
    <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>B</kbd> torna all’ultimo. Invio sull’elenco sceglie. Non è Ctrl+D.</li>
  <li><kbd>Ctrl</kbd>+<kbd>F</kbd> — filtro risultati</li>
  <li><kbd>Alt</kbd>+<kbd>T</kbd> — tutto il PC</li>
  <li><kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>V</kbd> — Incolla dagli Appunti un file, un percorso o il testo di un messaggio</li>
  <li><kbd>Ctrl</kbd>+<kbd>U</kbd> — verifica aggiornamenti</li>
  <li><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>T</kbd> — Trascrivi e cerca…</li>
  <li><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>G</kbd> — Conversazioni Gemini</li>
  <li><kbd>Alt</kbd>+<kbd>B</kbd> — Conversazioni Gemini (finestra principale)</li>
  <li><kbd>Alt</kbd>+<kbd>Q</kbd> — Nuova conversazione Gemini, anche senza un file</li>
  <li><kbd>Alt</kbd>+<kbd>A</kbd> — Allega file: elenco per data, i più recenti in cima</li>
  <li>Strumenti → Confronta file…, anche nel menu del risultato.
    Nella finestra: Alt+A aggiunge, Alt+L toglie, anche prima di Invio.
    Canc sull’elenco toglie. Nella scelta: Shift+freccia giù,
    Control+freccia, Control+Spazio, Alt+C cambia cartella.
    Sotto, Alt+L toglie un file già scelto prima di Invio.
    Sulla finestra principale Alt+L resta la chiave Google.
    Nella scelta allegati di Gemini la lista sotto si chiama Allegati.
    Sulla conversazione, Alt+L toglie un allegato già messo.</li>
  <li><kbd>Shift</kbd>+<kbd>Invio</kbd> — nella domanda della chat, va a capo</li>
  <li><kbd>Alt</kbd>+<kbd>L</kbd> — Chiave Google Vision</li>
  <li><kbd>Alt</kbd>+<kbd>H</kbd> — Chiave Gemini</li>
  <li><kbd>Alt</kbd>+<kbd>G</kbd> — Segnalibri. Sul report o nel lettore: Chiedi a Gemini</li>
  <li><kbd>Alt</kbd>+<kbd>U</kbd> — Traduci il testo già aperto (report o lettore)</li>
  <li><kbd>Alt</kbd>+<kbd>F</kbd> — Apri la fonte selezionata</li>
  <li><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>P</kbd> / <kbd>L</kbd> — salva / carica profilo</li>
  <li><kbd>F4</kbd> / Spazio — anteprima vocale del risultato</li>
  <li><kbd>F7</kbd> — Nella Standalone, oppure Invio sulla voce, o un clic: mette in pausa la voce di RTAD. Spazio, F4 e gli esiti li dice NVDA. F7 di nuovo, oppure Invio sulla voce, o un clic, la riaccende. Nell'Add-on silenzia gli annunci di RTAD: la voce resta quella di NVDA.</li>
  <li><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>V</kbd> — Scegli voce, solo Standalone.
    Ci sono le voci di Windows (OneCore) e quelle SAPI.
    Invio sul pulsante OK, o un clic, imposta la voce.
    Doppio clic sulla riga fa la stessa cosa. Un clic solo seleziona la riga.
    Velocità e tono del menu valgono anche per le voci di Windows.</li>
  <li>Menu Voce, «Solo la voce di questo programma»: Invio sulla voce, o un clic.
    Dentro RTAD questa voce dice anche dove sei: la casella, il pulsante,
    la riga dell'elenco con le frecce, la casella combinata, la voce di menu, e il simbolo che scrivi. Con Alt e le frecce dice il menu: Menu File, Menu Segnalibri, Menu Cronologia, Menu Profili, Menu Voce, Menu Strumenti, Menu Aiuto. «Pronuncia i tasti di spostamento» è spento. Invio sulla voce, o un clic, lo accende: allora dice anche Tab, Shift Tab, Shift, Control, Control A, Alt, le frecce, Inizio, Fine, Pagina su, Pagina giù, Insert, Canc, Backspace, Esc, Invio, i tasti da F1 a F12, e il tastierino numerico. Blocca maiuscole e Num Lock dicono attivato o disattivato. Se esci con Alt+Tab, o con un clic fuori dalla finestra, oppure un comando apre un'altra finestra, la voce dice: Non sei nel programma? Tieni premuto Alt e premi Tab: lo ripete a ogni finestra. Quando Tab torna sul programma, dice dove eri. Lo ripete anche a ogni clic fuori, finché non torni. Stampa schermo, Blocco scorrimento e Pausa si dicono se arrivano al programma. Stampa schermo spesso resta a Windows. Con le frecce sul menu, insieme al nome dice la scorciatoia scritta accanto. Invio sulla voce, o un clic, esegue quel comando. F8, oppure menu Voce, Dove sei: Invio sulla voce, o un clic. Dice la finestra in primo piano e il controllo: pulsante, campo di testo, elenco. «Pronuncia le lettere mentre scrivi» è spento. Invio sulla voce, o un clic, lo accende. I simboli si dicono lo stesso: punto, virgola, punto interrogativo.
    Se NVDA è acceso, spegni il sintetizzatore con NVDA+S, altrimenti senti due voci. Se la spegni con Ctrl+Shift+S, oppure Invio sulla voce, o un clic, Spazio, F4 e gli esiti li dice NVDA. F7, oppure Invio sulla voce, o un clic, mette in pausa la voce di RTAD: quelle frasi le dice NVDA. F7 di nuovo, oppure Invio sulla voce, o un clic, la riaccende.
    Le domande del programma, come Sì e No e le copie sul PC, le dice questa voce: il testo, i pulsanti, e su quale sei. Se la finestra è già aperta, Ctrl+Shift+S accende la voce e legge la domanda. Invio sul pulsante, o un clic, risponde. Tab passa all'altro. Esc chiude e viene detto. Nel menu del tasto applicazioni, insieme al nome dice il posto, per esempio 1 di 15. Esc, uscendo da un menu, viene detto. Nella Standalone, Salva e Sfoglia sono finestre di RTAD, dall'elenco Unità. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows. L'Add-on resta sulla voce di NVDA. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows.</li>
  <li><kbd>F1</kbd> — Guida ai Comandi; Aiuto → Guida completa HTML</li>
  <li>Nella guida HTML: <kbd>Ctrl</kbd>+<kbd>F</kbd> oppure, con NVDA,
    <kbd>NVDA</kbd>+<kbd>Ctrl</kbd>+<kbd>F</kbd></li>
  <li><kbd>Alt</kbd>+<kbd>F4</kbd> / <kbd>Ctrl</kbd>+<kbd>Q</kbd> — esci</li>
  <li>Tasto Applicazioni — menu contestuale sui risultati</li>
</ul>
<p>Elenco più lungo: Aiuto → Guida ai Comandi.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="addon">14. Differenze con l’Add-on NVDA</h2>
<ul>
  <li>Voce e velocità seguono NVDA. Il Mute (F7) riguarda gli annunci RTAD.
    «Solo la voce di questo programma» è solo nella Standalone:
    Invio sulla voce del menu, o un clic.
    Nella Standalone, Salva e Sfoglia sono finestre di RTAD, dall'elenco Unità. Alt+P legge lo stato, due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato.
    Nell'Add-on, Salva e Sfoglia restano le finestre di Windows.
    Su Solo Audio e Video, il campo per incollare l'URL aspetta 4 secondi, nella Standalone e nell'Add-on. Freccia su o freccia giù, prima, sceglie un altro tipo e il campo non si apre. Invio sul filtro già su Audio e Video lo apre subito.
    Nell'Add-on, se la finestra di ricerca resta aperta e ferma per alcuni minuti, al ritorno con Alt+Tab il focus torna su un campo.
    Nella Standalone, menu Voce, «Scegli voce»: Invio sulla voce, o un clic,
    oppure Ctrl+Shift+V. Ci sono le voci di Windows (OneCore) e quelle SAPI.
    Invio sul pulsante OK, o un clic, imposta la voce.
    Doppio clic sulla riga fa la stessa cosa. Un clic solo seleziona la riga.</li>
  <li>Niente menù contestuale nel registro di Esplora file.</li>
  <li>Scorciatoie tipiche NVDA (es. NVDA+Shift+G su figura/file, dove previsto).</li>
  <li>Installazione e aggiornamento tramite Gestore componenti aggiuntivi / DataStore.</li>
</ul>
<p>C’è anche la <strong>Guida pratica</strong> in linguaggio semplice
(Aiuto → Guida pratica), aggiornata a ogni versione.</p>
<p class="top"><a href="#indice">↑ Indice</a></p>

<h2 id="aiuto">15. Altre voci di Aiuto e supporto</h2>
<ul>
  <li>Aiuto → Guida pratica (ingresso semplice)</li>
  <li>Aiuto → Apri le guide: Invio sulla voce, o un clic, apre le guide sul web, la pagina con i due link. Non è una voce dello store NVDA.</li>
  <li>Aiuto → Guida ai Comandi / questa guida HTML</li>
  <li>Aiuto → Novità della Versione</li>
  <li>Pagina GitHub: <a href="{github_url}">{github_url}</a></li>
  <li>Sostieni il progetto: <a href="{donation_url}">{donation_url}</a></li>
</ul>

<footer>
  <p><strong>{app_title}</strong> v{app_version} — Maurizio Barra (Accesso Digitale)</p>
  <p>Documento generato dal programma. Per cercare: <kbd>Ctrl</kbd>+<kbd>F</kbd>
  (browser) oppure, con NVDA, <kbd>NVDA</kbd>+<kbd>Ctrl</kbd>+<kbd>F</kbd>.</p>
  <p class="top"><a href="#indice">↑ Torna all’indice</a></p>
</footer>

</body>
</html>
"""


def write_guida_html(path: str, **kwargs) -> str:
    """Scrive la guida su path e restituisce path. kwargs → build_guida_html."""
    html = build_guida_html(**kwargs)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
