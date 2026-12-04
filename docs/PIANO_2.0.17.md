# Piano RTAD 2.0.17

**Pubblicata** il 03/12/2026. GitHub `v2.0.17` / `app-v2.0.17`, commit `9a93d47`, DataStore #13468 via #13469 accettato. Vale per Standalone e Add-on. Non si tocca la `2.0.16` pubblicata il 02/12/2026 (GitHub `v2.0.16` / `app-v2.0.16`, commit `dadab5b`, DataStore #13456 via #13457 accettato).

Riconoscimento del brano. La 2.0.16 legge la scheda già scritta nel file, e i capitoli se ci sono. Questa versione riconosce il brano anche quando i file sono messi insieme, e anche quando nel file non ci sono titolo né autore.

Due strade, nella stessa scheda del riproduttore. La lettera B, oppure un clic sulla riga Brano, la dice. La lettera S dice il punto e, se ci sono, titolo e autore. A schermo e a voce, la stessa frase.

1. Unione fatta qui. In Taglia e unisci, ogni pezzo tiene titolo e autore, se il file li aveva. Mentre l'unione suona, la scheda dice il brano in cui sei: «Adesso: …. Autore: ….» Resta sul PC, senza rete. Un file unito prima di questa versione ha una sola scheda, finché non si rifà l'unione qui, oppure finché non interviene la strada 2.

2. Dal suono, con AcoustID. Se titolo e autore non ci sono, e c'è la chiave dell'utente e c'è `fpcalc`, il programma ascolta un tratto e chiede al servizio titolo e autore. Vale per un file solo, e per un file lungo messo insieme fuori da qui: si guarda il tratto in cui sei, non tutto il file come se fosse un brano unico. Serve la rete. Se lo trova, a schermo e a voce: «Il servizio dice: …. Autore: …. Nel file non è scritto un titolo né un autore. Nome del file: ….». Se non lo conosce: «Questo brano non è nel servizio.» e poi la stessa frase sul file. Se nel file c'è già un titolo, la scheda inizia con «Titolo:» e il servizio non è chiamato. Una registrazione di casa, un parlato, un brano che non sta nel catalogo, restano sul nome del file. Senza chiave, o senza `fpcalc`, resta la scheda della 2.0.16.

La chiave dell'applicazione è nel programma. Chi usa RTAD incolla solo la chiave dell'utente, come la chiave Gemini: sta sul PC, nella cartella comune, la stessa per Standalone e Add-on. Dal 1° gennaio 2027 il servizio rifiuta una ricerca senza la chiave dell'utente. Senza quella chiave non si chiama il servizio. Il servizio gratuito è per un uso non commerciale: RTAD è libero. Se un giorno ci sarà un abbonamento, quella parte si ridiscute con AcoustID prima.

`fpcalc` resta esterno, come ffmpeg. Non entra nell'Add-on e non entra nell'exe.

Nella Standalone, dopo Salva video, Salva audio o Salva testo, la frase «salvato in…» si dice quando il focus è tornato sul pulsante. Prima il nome del pulsante la copriva, se il file era breve o era un testo. A schermo la riga c'è subito. Nell'Add-on era già così. Provato da Maurizio il 02/12/2026 sul sorgente: un video breve e il suo testo salvato. In tutti e due i casi la frase arriva, dopo il nome del pulsante. Non si riprova stasera.

Poi, una versione ciascuna, non iniziate: confronto del parlato (`2.0.18`), e in più l'audio o il video scaricati che restano finché il resoconto è aperto, e l'aggiornamento della Standalone che può durare quanto serve; dettatura vocale (`2.0.19`); operatore integrato (`2.0.20`).
