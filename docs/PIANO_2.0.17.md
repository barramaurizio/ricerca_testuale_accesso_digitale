# Piano RTAD 2.0.17

**Non pubblicata.** Non iniziata. Vale per Standalone e Add-on. Non si tocca la `2.0.16` pubblicata il 02/12/2026 (GitHub `v2.0.16` / `app-v2.0.16`). Il commit corto e il numero DataStore della 2.0.16 si scrivono nelle tre note insieme a questa versione, non in un commit a parte.

Riconoscimento del brano. La 2.0.16 legge la scheda già scritta nel file, e i capitoli se ci sono. Questa versione riconosce il brano anche quando i file sono messi insieme, e anche quando nel file non ci sono titolo né autore.

Due strade, nella stessa scheda del riproduttore. La lettera B, oppure un clic sulla riga Brano, la dice. La lettera S dice il punto e, se ci sono, titolo e autore. A schermo e a voce, la stessa frase.

1. Unione fatta qui. In Taglia e unisci, ogni pezzo tiene titolo e autore, se il file li aveva. Mentre l'unione suona, la scheda dice il brano in cui sei: «Adesso: …. Autore: ….» Resta sul PC, senza rete. Un file unito prima di questa versione ha una sola scheda, finché non si rifà l'unione qui, oppure finché non interviene la strada 2.

2. Dal suono, con AcoustID. Se titolo e autore non ci sono, e c'è la chiave e c'è `fpcalc`, il programma ascolta un tratto e chiede al servizio titolo e autore. Vale per un file solo, e per un file lungo messo insieme fuori da qui: si guarda il tratto in cui sei, non tutto il file come se fosse un brano unico. Serve la rete. Se il servizio non lo conosce, a schermo e a voce: «Questo brano non è nel servizio.» Una registrazione di casa, un parlato, un brano che non sta nel catalogo, restano così. Senza chiave, o senza `fpcalc`, resta la scheda della 2.0.16.

La chiave sta sul PC, come la chiave Gemini. Due chiavi, tutte e due di AcoustID, incollate da Maurizio: la chiave dell'applicazione, e la chiave dell'utente. Dal 1° gennaio 2027 il servizio rifiuta una ricerca senza la chiave dell'utente. Senza le chiavi non si chiama il servizio. Il servizio gratuito è per un uso non commerciale: RTAD è libero. Se un giorno ci sarà un abbonamento, quella parte si ridiscute con AcoustID prima.

`fpcalc` resta esterno, come ffmpeg. Non entra nell'Add-on e non entra nell'exe.

Poi, una versione ciascuna, non iniziate: confronto del parlato (`2.0.18`); dettatura vocale (`2.0.19`); operatore integrato (`2.0.20`).
