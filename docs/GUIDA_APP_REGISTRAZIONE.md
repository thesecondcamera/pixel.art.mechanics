# Paddock: guida all'app di registrazione

Il Paddock gira sul tuo PC Windows. Legge i commenti dei tuoi Reel con l'API ufficiale di Instagram e dà un kart
a chi commenta un colore. Poi prepara la griglia (`roster.json`) per i video degli episodi.

## Cosa fa e cosa non fa

| Fa | Non fa |
|---|---|
| Legge i commenti (e le risposte) dei post che gli indichi | Non sa chi ha messo like: Instagram non lo dice a nessuna app |
| Riconosce il colore in qualsiasi lingua, con emoji (🔴🔵…) e codici colore (#ff0000) | Non controlla chi ti segue |
| 1 account = 1 kart; il **primo** colore commentato è quello definitivo | Non usa password, cookie o trucchi: solo l'API ufficiale |
| Assegna il numero del kart in ordine di commento e stampa sul kart il nome utente | Non pubblica nulla senza che tu lo decida (le risposte sono manuali finché non le metti automatiche) |
| Dà a ogni pilota un codice invito (`PKC-XXXXXX`) e conta gli inviti validi | Non regala punti a chi tagga e basta: l'amico deve prendersi il kart |
| Mette da parte i casi dubbi in «Da rivedere» | Non decide al posto tuo nei casi dubbi |
| Registra like, commenti e visualizzazioni totali del Reel (per i bonus di gruppo) | Non attribuisce like ai singoli piloti |

Nel pannello ogni pilota ha «like: non verificato» e «follow: non verificato». Se li controlli tu a mano puoi
segnarli: resta scritto «controllato a mano», mai «verificato».

## 1. Installa Python (una volta)

1. Vai su <https://www.python.org/downloads/> e scarica l'ultima versione per Windows.
2. Avvia l'installazione e **spunta «Add python.exe to PATH»** in basso, poi «Install Now».

Non serve installare altro: l'app usa solo Python.

## 2. Scarica il progetto (una volta, e per gli aggiornamenti)

1. Apri <https://github.com/thesecondcamera/pixel.art.mechanics>.
2. Premi il pulsante verde **Code → Download ZIP**.
3. Estrai lo ZIP dove vuoi, per esempio in `Documenti\pixel.art.mechanics`.

I tuoi dati **non** stanno in quella cartella ma in `Documenti\PixelKart Paddock`: database, chiave cifrata,
esportazioni, log e copie di sicurezza. Per aggiornare l'app scarichi un nuovo ZIP e lo estrai al posto del
vecchio: i dati restano.

## 3. Crea l'app Meta e la chiave d'accesso (una volta)

Serve un'app gratuita su Meta for Developers. È tua, legge solo il tuo account e non va pubblicata.
I nomi qui sotto sono quelli di Meta a dicembre 2026; se una schermata è un po' diversa, cerca le stesse parole.

**Crea l'app** (se non l'hai già fatto): su <https://developers.facebook.com/apps> premi **Crea app**, collegala
al tuo **portfolio business** e scegli il caso d'uso per Instagram (**Gestisci messaggi e contenuti su
Instagram**, o simile).

Nel menu a sinistra, sotto **Prodotti → Instagram**, le app nuove mostrano **API setup with Unified login** e
**Configurazione dell'API con Facebook login**. Usa **API setup with Unified login**. Il Paddock accetta anche
le chiavi della vecchia «API setup with Instagram login», se la tua app ce l'ha.

**3a. La configurazione**
1. Apri **API setup with Unified login**.
2. Nel passo **Configure your app** premi **Create new configuration**.
3. Premi **Edit permissions** e lascia: `instagram_basic` (account e post), `instagram_manage_comments` (leggere i
   commenti e rispondere), `instagram_manage_insights` (visualizzazioni e altri totali; aggiungilo se manca).
   Gli altri (messaggi, pubblicazione, inserzioni) non servono: toglili se la pagina lo permette.
4. Premi **Use this configuration**. In **Redirect URL** scrivi l'indirizzo del tuo sito, che inizi con
   `https://`. Il Paddock non lo usa, ma Meta lo chiede. Premi **Save**.
5. Nell'anteprima della configurazione Meta mostra il tipo di chiave e la sua scadenza: guardala, ti serve al
   passo 5.

**3b. La chiave**
1. Nel passo **Generate access tokens** premi **Add account** e aggiungi **@pixel.art.mechanics** (deve essere
   pubblico e professionale). Meta lo invita come tester.
2. Accetta l'invito: su **instagram.com dal computer** vai in **Impostazioni → Autorizzazioni dei siti web →
   App e siti web → Inviti tester** e premi **Accetta**.
3. Torna su Meta e premi **Generate token** accanto all'account, accedi se richiesto e **copia la chiave**.
   Meta la mostra **una volta sola**: se la perdi, ne generi un'altra.

Per un'app che usa solo il tuo account basta l'**accesso standard**: non serve la revisione di Meta (App Review)
né la modalità Live. Se Meta ti chiede altro prima di darti la chiave, scrivimi cosa vedi.

La chiave di «Unified login» è legata al tuo portfolio business: in genere non scade (dipende dalla
configurazione), e il Paddock ti dice se Meta ha indicato una scadenza. Smette di funzionare se togli l'app dal
portfolio: in quel caso ne generi una nuova.

**La chiave è come una password.** Non incollarla in chat, email o messaggi: va solo nel Paddock (passo 5).

## 4. Avvia il Paddock

Fai doppio clic su **`Avvia Paddock.bat`** nella cartella del progetto. Si apre una finestra nera (lasciala
aperta: è il motore) e il pannello nel browser su `http://127.0.0.1:8765`. Il pannello si vede solo da questo
computer.

Per fermare tutto chiudi la finestra nera.

## 5. Collega l'account

Nel pannello apri **Account**, incolla la chiave e premi **Collega**. Il Paddock la controlla con Meta, trova
l'account e la salva cifrata con il tuo utente Windows: copiata su un altro PC non funziona. Se alla chiave manca
un permesso, o se non vede l'account (invito tester non accettato), te lo dice subito.

## 6. Scegli il Reel da leggere

Apri **Post**. In fondo vedi i tuoi ultimi post: accanto al Reel del trailer scrivi un nome (es. `Trailer`) e
premi **Leggi questo**. In alternativa incolla il link del Reel in «Aggiungi».

- Un post **senza** numero di episodio è un post d'**iscrizione**: chi commenta un colore riceve il kart.
- Un post **con** il numero di episodio conta per l'impegno dei piloti (prossima fase). Lì le iscrizioni sono
  chiuse, a meno che non le apri tu con «Apri iscrizioni».

Da quel momento il Paddock controlla i commenti nuovi ogni 2 minuti e rilegge tutto una volta all'ora.

## 7. Ogni giorno

Tieni aperta la finestra nera quando vuoi che i kart vengano assegnati. Se il PC è spento non si perde nulla:
alla riaccensione il Paddock legge i commenti arrivati nel frattempo, in ordine di orario.

**Panoramica.** Piloti, commenti letti, casi da rivedere, inviti, risposte in attesa. Con **Controlla ora** legge
subito.

**Da rivedere.** I casi in cui il Paddock non decide da solo:

| Caso | Cosa fai |
|---|---|
| Più colori nello stesso commento («rosso o blu?») | Di solito niente: gli risponde chiedendo un solo colore e il primo commento con un solo colore gli dà il kart. Oppure scegli tu il colore. |
| Solo cuori o emoji («❤️») | Assegni il colore se ti sembra una scelta, altrimenti **Ignora**. |
| Un commento precedente aveva un altro colore | Succede se Instagram consegna in ritardo un commento più vecchio. Decidi tu quale colore tenere. |
| Codice invito scritto male o inesistente | Se capisci quale codice intendeva lo scrivi tu, altrimenti **Ignora**. Il kart l'ha già avuto. |
| Invito sospetto | Il kart resta all'amico; decidi solo se l'invito conta per chi l'ha invitato. |
| Commento d'iscrizione nascosto | Hai nascosto (o Instagram ha nascosto) il commento che gli aveva dato il kart: **Sospendi** o **Ignora**. |

**Risposte.** Per ogni kart il Paddock prepara una risposta pubblica sotto il commento, in inglese:

> 🏁 @nome kart #001 is yours: RED! Bring your rivals: they comment a color + your code PKC-XXXXXX. See you on the grid!

All'inizio le risposte sono **manuali**: le leggi e premi **Invia tutte** (al massimo 60 all'ora, per non
sembrare spam). Quando ti fidi, puoi renderle automatiche: in `config\paddock.toml` cambia `mode = "manual"` in
`mode = "auto"` e riavvia. Nello stesso file cambi il testo delle risposte.

**Piloti.** Cerca, sospendi o riattiva un pilota. Con **Kart a mano** dai un kart a chi si iscrive in un altro
modo (es. in DM): quando quella persona commenterà, il kart si collegherà al suo account.

**Inviti.** La classifica «Recruitment King». Un invito conta quando l'amico commenta un colore **con il codice**
(anche in un secondo commento, entro 24 ore). Il Paddock segnala da rivedere: troppi inviti in pochi minuti, nomi
utente quasi uguali, inviti reciproci, chi invita sospeso. I punti degli inviti arrivano con il campionato
(prossima fase).

**Esporta.** **Crea i file adesso** produce:
- `roster.json`: la griglia per il prossimo video (numero, nome sul kart, colore). È il file che mi serve per
  renderizzare l'episodio con i piloti veri;
- `participants.csv`, `referrals.csv`, `referral_ranking.csv`, `comments.csv`: si aprono con Excel.

## 8. Regole che il Paddock applica

- Un kart per account Instagram. Il primo colore valido è definitivo, anche se poi commenta altri colori.
- Il nome stampato sul kart è il nome utente al momento dell'iscrizione. Se il pilota lo cambia, il pannello
  mostra il nuovo nome e il kart tiene quello vecchio (lo vedi in «Piloti»).
- I tuoi commenti e quelli nascosti non danno kart.
- Se imposti una chiusura delle iscrizioni (`closes_at` in `config\paddock.toml`), i commenti dopo quell'ora non
  danno kart.
- Il codice del pilota non vale per sé stesso; un account può essere invitato una sola volta.

## 9. Sicurezza e privacy

- La chiave è cifrata con il tuo utente Windows e non compare mai nei log. **Account → Scollega** la cancella.
- Ogni giorno il Paddock salva una copia del database in `Documenti\PixelKart Paddock\backups` (tiene le ultime 14).
- I dati sono nomi utente pubblici e commenti pubblici. Pubblica sul sito una breve informativa privacy
  (quali dati, perché, per quanto tempo) e cancella i dati quando il campionato finisce. Te la preparo io.
- Se un giorno il premio diventasse un oggetto o un valore economico, in Italia servono le regole dei concorsi a
  premio: chiedi prima a un esperto.

## 10. Problemi comuni

| Messaggio | Soluzione |
|---|---|
| «Python non trovato» | Reinstalla Python spuntando «Add python.exe to PATH». |
| «Meta ha rifiutato la chiave» / «rifai il login» | Genera una nuova chiave (passo 3b) e incollala in **Account**. |
| «Meta accetta la chiave, ma non le ha collegato nessun account» | Accetta l'invito tester su instagram.com (passo 3b.2), poi genera una nuova chiave. Sotto, in **Account**, c'è la **diagnosi** (la chiave non compare): fotografala e mandamela. |
| «alla chiave mancano i permessi…» / «Permesso mancante» | Nella configurazione (passo 3a) aggiungi i permessi indicati, poi genera una nuova chiave. |
| «Instagram asks to slow down» nella finestra nera | Nulla: il Paddock aspetta il tempo che chiede Instagram e riprende da solo. |
| «non trovo questo post tra gli ultimi 50» | Usa «Leggi questo» dall'elenco dei tuoi post, o l'ID del post. |
| Il pannello non si apre | Apri a mano `http://127.0.0.1:8765` nel browser (o `8766`, se la 8765 era occupata). |

## 11. Comandi (facoltativi)

Tutto si fa dal pannello. Per controlli veloci apri `windows\Comandi Paddock.bat` e scrivi, per esempio:

| Comando | Cosa fa |
|---|---|
| `py -m pkc_paddock stato` | riepilogo |
| `py -m pkc_paddock prova "voglio il kart rosso"` | prova il riconoscimento colori su un testo |
| `py -m pkc_paddock controlla` | legge i commenti una volta |
| `py -m pkc_paddock rivedi` / `risolvi ID azione` | casi da rivedere |
| `py -m pkc_paddock kart nomeutente oro` | kart a mano |
| `py -m pkc_paddock pilota nomeutente sospendi` | sospende un pilota |
| `py -m pkc_paddock esporta` | crea roster.json e i CSV |
| `py -m pkc_paddock login` | collega l'account dalla riga di comando |
| `py -m pkc_paddock backup` | copia del database adesso |
| `py -m pkc_paddock diagnosi` | cosa dice Meta di una chiave, senza mostrarla |
