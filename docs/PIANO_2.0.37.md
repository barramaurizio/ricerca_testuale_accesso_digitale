# Piano RTAD 2.0.37

Pubblicata il 24/12/2026. GitHub `v2.0.37` / `app-v2.0.37`, commit `920d36c`, DataStore #14187 via #14188 accettato. Sulla 2.0.36, pubblicata il 24/12/2026: GitHub `v2.0.36` / `app-v2.0.36`, commit `da688cb`, DataStore #14177 via #14178 accettato. Piano `docs/PIANO_2.0.36.md`. Non hotfixare la 2.0.36.

Una cosa, Standalone e Add-on. La stessa frase a voce e a schermo. Invio e un clic stanno nella stessa frase. Il numero è `2.0.37`.

## Prima il PIN, poi il registratore

1. Dopo un riavvio di Windows, NVDA e l'Add-on possono partire mentre la schermata di accesso è ancora davanti. Nella 2.0.36, se c'era una programmazione in attesa, il registratore si apriva subito, sopra il PIN. Il 24/12/2026, dopo il riavvio delle 17:15, si è aperto il Registratore video: c'era la programmazione di ogni giorno, 13:44–14:20. L'audio non aveva programmazioni in attesa. Chiuso il registratore, il fuoco non tornava sulla schermata di accesso.

2. Nella 2.0.37 il registratore audio e il registratore video aspettano il PIN. Sulla schermata di blocco non si apre nessuna finestra. Prima si inserisce il PIN, con la tastiera. Chi vede: il PIN si può inserire anche con il mouse, sulla schermata di Windows. Poi, se ci sono programmazioni in attesa, il registratore si apre come oggi. Se l'ora arriva mentre il PC è bloccato, il registratore aspetta lo sblocco. Vale per la Standalone e per l'Add-on.

3. Nell'editor, Esc poi Salva e chiudi scriveva il file e chiudeva la finestra. Il 24/12/2026 alle 17:13, `J:\Juve\Senza nome.txt`: NVDA non ha detto il percorso, e la frase sullo Stato dell'editor è sparita con la finestra. Nella 2.0.37, a schermo subito: «Testo salvato in …», con tutto il percorso. Se l'editor si chiude, la stessa frase resta sulla finestra principale. Nella Standalone la voce parte dopo quattro decimi di secondo. Nell'Add-on `rtad_speak` aspetta già quei quattro decimi. Vale anche per Ctrl+S e per Salva.

L'operatore resta monitorato e non è una versione.
Il controllo remoto resta dopo, se Maurizio vorrà.
