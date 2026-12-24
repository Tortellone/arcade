# Specifiche dell'Editor di Livelli

## Panoramica

L'**Editor di Livelli WYSIWYG** permette di modificare visivamente i livelli di Capitano Game.
Lavora su un [progetto](game_spec.md#progetti) alla volta; ogni livello ha il suo file nella cartella `livelli/` del progetto.

- `classes/project_view.py` — scelta e creazione dei progetti.
- `classes/editor_view.py` — vista, interazione, popup e cronologia.
- `classes/editor_ui.py` — tema grafico (colori, font) ed elementi disegnati.

## Avvio

```bash
cd C:\Progetti\arcade
editor.bat
```

L'editor si apre a schermo intero. `F11` passa a una finestra ridimensionabile (minimo 1024x600) e viceversa.

## Progetti

All'avvio l'editor mostra i progetti nella cartella `progetti/`, con l'ultimo aperto già selezionato.

| Azione | Effetto |
|--------|---------|
| `Invio`, doppio clic o **Apri** | Apre il progetto selezionato |
| Frecce su / giù, clic | Selezionano un progetto |
| **Nuovo progetto** (`Ctrl+N`) | Chiede il nome e crea una copia del progetto selezionato (impostazioni, livelli e grafica, senza i backup e i livelli eliminati), poi la apre |
| `Esc` | Chiude l'editor o, se si sta cambiando progetto, torna a quello aperto |

- Il nome può contenere lettere senza accenti, numeri, spazi, `-` e `_`, fino a 40 caratteri.
- Se un progetto contiene errori non si apre, e il messaggio indica il file da correggere.
- Con un progetto aperto, `Ctrl+O` o il valore **Progetto** in cima al pannello tornano all'elenco. Se ci sono modifiche non salvate viene chiesto se salvarle.
- **Prova** (`F5`) avvia il progetto aperto.
- I progetti non si eliminano dall'editor: basta cancellare la cartella.

## Interfaccia

1. **Barra** in alto: comandi principali e scelta del livello.
2. **Area livello** al centro.
3. **Pannello** a destra: oggetti da inserire, selezione e livello. Si scorre con la rotellina.
4. **Barra di stato** in basso: suggerimento per ciò che è sotto il mouse, coordinate, zoom e stato del salvataggio.

I messaggi (salvataggio, annullamenti, errori) compaiono per qualche secondo in basso al centro; gli errori sono in rosso.

### Barra

| Pulsante | Tasto | Effetto |
|----------|-------|---------|
| Seleziona | `1` | Seleziona, sposta e ridimensiona gli oggetti |
| Annulla / Ripeti | `Ctrl+Z` / `Ctrl+Y` | Cronologia delle ultime 100 modifiche, su tutti i livelli |
| Magnete | `N` | Attiva o disattiva l'allineamento |
| Griglia | `H` | Mostra o nasconde la griglia |
| Adatta | `F` | Inquadra il livello intero, poi di nuovo la sua larghezza |
| Salva | `Ctrl+S` | Salva tutti i livelli; è evidenziato se ci sono modifiche non salvate |
| Prova | `F5` | Salva e avvia il gioco dal livello corrente |
| `<` / `>` | `PagSu` / `PagGiù` | Livello precedente / successivo |
| `?` | `F1` | Mostra tutte le scorciatoie |
| Esci | `Esc` | Chiude l'editor |

### Area livello

- **Griglia**: linee ogni 100 pixel, più marcate ogni 500. Con lo zoom ridotto restano solo queste ultime.
- **Oggetto selezionato**: contorno blu; con i quadratini per il ridimensionamento.
- **Nome**: appare passando il mouse su uno sprite o selezionandolo. Per gli oggetti indica anche le azioni.
- **UFO selezionato**: mostra il raggio visivo.
- **Anteprima**: con uno strumento di inserimento attivo, l'oggetto appare semitrasparente dove verrà messo.
- **Contorno delle piattaforme**: arancione se distruttibili, azzurro se sono solo decorazioni.
- Le piattaforme `TRANSPARENT` senza texture appaiono come un velo chiaro; nel gioco non si vedono.

### Pannello

Le sezioni si aprono e chiudono con un clic sul titolo.

#### NPC e OGGETTI

Riquadri con anteprima, nome e tasto rapido.

| Oggetto | Tasto | Note |
|---------|-------|------|
| Capitano | `5` | Uno solo per livello: inserirlo di nuovo sposta quello esistente |
| Sergente | `6` | |
| Sniper | `0` | |
| Maresciallo | `M` | |
| UFO | `3` | |
| Carro armato | `7` | |
| Piattaforma | `2` | 200x20 pixel |
| Ascensore | `V` | 200x20 pixel, arrivo 200 pixel più in alto |
| Oggetto | `O` | Immagine e [logica](#oggetti-e-logiche) si scelgono in SELEZIONE |
| Portale | `4` | Un oggetto già pronto, con la logica *Portale*: porta il Capitano al livello successivo |
| Porta | `R` | Un oggetto già pronto, con la logica *Porta*: il Capitano la apre con il tasto azione, poi lo porta al livello successivo. L'immagine è `sprites/sprite_porta_scifi_1x10.png` |
| Meteorite | `8` | Indica il punto di caduta |
| Anello | `9` | |
| TrapFire | `T` | Mostrata con la fiamma accesa; nel gioco a riposo si vede solo la griglia |

Un clic nel livello inserisce l'oggetto e torna a **Seleziona**. Con `Maiusc` lo strumento resta attivo, per inserirne più di uno.

#### SELEZIONE

Mostra i valori dell'oggetto; un clic su un valore apre il popup su quel campo. Per le piattaforme ci sono anche la texture (il clic apre la [scelta della texture](#scelta-della-texture)) e i colori predefiniti, per gli oggetti l'immagine. Oggetti, nemici, piattaforme e ascensori hanno anche la [logica](#oggetti-e-logiche). I pulsanti **Flip orizzontale** e **Flip verticale** riflettono l'oggetto (vedi [Flip](#flip)). **Secondo**, **Centrale** e **Primo** scelgono il [piano](game_spec.md#piani-di-disegno) di qualsiasi elemento, personaggi compresi: l'area livello e le anteprime li mostrano come nel gioco. Le zone senza immagine non hanno piano. Pulsanti **Modifica**, **Duplica**, **Elimina**.

#### LIVELLO

I pulsanti per [creare ed eliminare i livelli](#creare-ed-eliminare-livelli), il nome e le dimensioni del livello corrente: un clic su un valore apre il popup del livello. **Imposta come livello iniziale** fa partire il gioco da qui; **Prova** avvia comunque il livello aperto. Sotto si sceglie lo [sfondo](#sfondo-del-livello).

## Creare ed eliminare livelli

Dal pannello, sezione LIVELLO:

- **Nuovo livello** aggiunge un livello in fondo e lo apre: 1920x1080, lo stesso sfondo di quello corrente, un pavimento, il Capitano e un portale da collegare. Si chiama "Livello" seguito dal primo numero libero. Per arrivarci serve un `goto` da un altro livello.
- **Elimina livello** toglie quello corrente (deve restarne almeno uno). Gli oggetti che ci portavano restano al loro posto, con il `goto` da collegare: il messaggio indica in quali livelli. Se era il livello iniziale, il gioco riparte dal primo dell'elenco.

Entrambi si annullano con `Ctrl+Z` e cambiano i file solo al salvataggio: il livello nuovo riceve il suo file in `livelli/`, quello eliminato viene spostato in `eliminati/`, nella cartella del progetto. Per recuperarlo dopo aver chiuso l'editor si riporta il file in `livelli/` e lo si riscrive nell'elenco in `settings.md`.

### Nome del livello

Il nome identifica il livello ed è unico: l'editor rifiuta un nome già usato, vuoto, con virgole o parentesi graffe o oltre i 40 caratteri. Rinominando un livello, i `goto` che ci portano si aggiornano da soli, nelle logiche e nei parametri degli oggetti; al salvataggio cambia nome anche il file.

## Mappa dei livelli

Il pulsante **Mappa dei livelli** in cima al pannello, o `Ctrl+M`, mostra tutti i livelli del progetto, comprese le modifiche non salvate.

- **Riquadri**: anteprima, nome, dimensioni e numero di nemici, oggetti e piattaforme. **INIZIO** segna il livello iniziale, **Vittoria** quelli con un oggetto che fa vincere.
- **Punti di collegamento**: sul lato destro, uno per ogni `goto` degli oggetti del livello. Pieno se è collegato, vuoto e arancione se è da collegare. Con il mouse sopra, la barra in basso indica l'oggetto e la sua logica.
- **Frecce**: una per ogni `goto`, azzurra in avanti e viola all'indietro. Quelle del livello selezionato, o sotto il mouse, sono in primo piano; la barra in basso ne descrive uscite e ingressi.
- **Disposizione**: automatica, una colonna per ogni passaggio dal livello iniziale. I livelli che non si possono raggiungere stanno sotto, a parte.
- **Avvisi**, in arancione: *Non raggiungibile*, *Senza uscita* (nessun `goto` verso altri livelli e nessun `win`), *Goto da collegare*, *Goto inesistente*.

| Azione | Effetto |
|--------|---------|
| Clic, frecce | Selezionano un livello |
| Trascinare un punto su un livello | Collega il `goto` a quel livello. Rilasciandolo altrove non cambia nulla. Se il livello è scritto nella logica, e non in un parametro, cambia per tutti gli oggetti che la usano: l'editor chiede conferma |
| Clic destro su un punto | Lo scollega |
| **Nuovo livello**, `Ctrl+N` | Aggiunge un livello con lo sfondo di quello selezionato |
| **Elimina livello**, `Canc` | Elimina il livello selezionato |
| **Annulla**, `Ctrl+Z`, `Ctrl+Y` | Annulla e ripete, come nell'editor |
| **Salva**, `Ctrl+S` | Salva il progetto |
| Doppio clic, `Invio` | Aprono il livello nell'editor |
| Trascinamento, rotellina | Spostano la vista, zoom |
| `F` o **Adatta** | Inquadra tutti i livelli |
| `Esc`, `Ctrl+M` o **Torna all'editor** | Tornano al livello da cui si è partiti |

## Oggetti e logiche

Il funzionamento è descritto nelle [specifiche del gioco](game_spec.md#oggetti-e-logiche). Con un oggetto selezionato, dal pannello:

- **Immagine** apre la scelta tra i file di `sprites/`, `texture/` e `images/`; l'oggetto ne prende le dimensioni. **Nessuna** lo rende una zona invisibile, che nell'editor appare come un riquadro viola.
- Se l'immagine ha più fotogrammi, **Animazione continua** la ripete sempre, **Avviata dalla logica** la tiene ferma finché non la avvia un nodo **Avvia sprite**.
- **Logica** sceglie cosa fa l'oggetto: nessuna, una logica del progetto o una nuova. Sotto compaiono i suoi parametri, validi solo per questo oggetto; quelli da completare sono in arancione. **Testo dell'azione** è ciò che appare sulla testa del Capitano con il [tasto azione](game_spec.md#tasto-azione).
- **Modifica logica** apre il grafo; **Duplica per questo** dà all'oggetto una copia della logica, da cambiare senza toccare gli altri.
- **Logica**, i suoi parametri e i due pulsanti compaiono anche per nemici, piattaforme e ascensori. I nodi che lì non hanno effetto sono elencati in arancione.
- **Spola** spento (`auto:false`) tiene fermo un ascensore finché la sua logica non lo comanda.
- L'elenco delle logiche e l'editor a nodi sono descritti nelle [specifiche delle logiche](logiche_spec.md#editor).
- Le dimensioni si cambiano trascinando i quadratini, con i tasti `A` `D` `W` `S` o dai campi **Larghezza** e **Altezza**. Gli avvii scattano sulla nuova dimensione.
- `G` porta al livello successivo dell'elenco il primo parametro che ne indica uno.
- Il magnete appoggia la base dell'oggetto alle piattaforme.

## Flip

`X` riflette in orizzontale, `Y` in verticale; premuti di nuovo tolgono il flip.

- **Durante l'inserimento** agiscono sull'anteprima: l'oggetto viene inserito come appare. Con `Maiusc`+clic il flip vale per tutte le copie; scegliendo un altro strumento si riparte senza.
- **Su un oggetto selezionato** valgono i tasti, i pulsanti del pannello e, per gli sprite, i campi del popup.
- I personaggi guardano a destra: con il flip orizzontale guardano a sinistra e nel gioco cominciano a camminare in quel verso.
- Piattaforme e ascensori si riflettono solo se hanno una texture, dopo averli inseriti.

## Comportamento degli NPC

Per Sergente, Sniper, Maresciallo e Carro armato il pannello ha due pulsanti (`P` passa dall'uno all'altro):

- **Patrol** (predefinito): cammina sulla piattaforma e spara quando vede il Capitano.
- **Guard**: sta fermo e si gira a intervalli; se vede il Capitano passa a Patrol. Il valore **Si gira ogni (secondi)** compare sotto i pulsanti ed è diverso per ogni NPC.

Gli stessi campi sono nel popup. Il nome di un NPC di guardia è seguito da "(guard)".

## Piattaforme solide, distruttibili e decorazioni

Per piattaforme e ascensori il pannello ha due pulsanti indipendenti:

- **Platform** (attivo all'inizio): è solida. Se spento è solo una decorazione: non regge, non blocca e il magnete la ignora.
- **Destructible** (spento all'inizio): il Capitano può distruggerla. Sotto compare **Colpi per distruggerla** (un numero intero, almeno 1).

Gli stessi campi sono nel popup. Nel file del livello diventano `platform`, `destructible` e `hits`, scritti solo se diversi dai valori predefiniti.

## Ascensore

Si inserisce con `V` e si modifica come una piattaforma (dimensioni, colore, texture). In più ha:

- **Partenza** e **Arrivo**: la linea mostra il percorso, la sagoma trasparente il punto di arrivo. Il percorso può essere verticale, orizzontale o obliquo.
- **Velocità** in pixel per frame (maggiore di 0, fino a 20; all'inizio 2).

Trascinando l'ascensore si sposta tutto il percorso; trascinando la sagoma di arrivo solo quella. Nel popup partenza e arrivo sono indipendenti. Con il magnete attivo partenza e arrivo si allineano alla quota delle piattaforme vicine: serve perché gli NPC possano salire e scendere.

## Magnete

Attivo all'avvio. Agisce quando si inserisce, sposta, incolla o ridimensiona con il mouse:

- le posizioni si allineano a multipli di 10 pixel (per le piattaforme il bordo sinistro e quello superiore);
- i personaggi a terra si appoggiano alla piattaforma più vicina ai piedi, se è entro 14 pixel dello schermo.

Tenendo premuto `Alt` il magnete viene ignorato. Gli oggetti già presenti si allineano solo quando vengono spostati.

## Controlli

### Mouse

| Azione | Effetto |
|--------|---------|
| Clic su un oggetto | Lo seleziona |
| Doppio clic su un oggetto | Apre le proprietà |
| Trascinare un oggetto | Lo sposta |
| Trascinare un quadratino | Ridimensiona l'elemento, Capitano e nemici compresi; il lato opposto resta fermo. Dagli angoli i personaggi, gli UFO, le trappole, gli anelli e i meteoriti conservano le proporzioni, piattaforme e oggetti no; per tutti tranne le piattaforme `Maiusc` inverte |
| Trascinare lo sfondo | Sposta la vista |
| Trascinare con il tasto destro o centrale | Sposta la vista con qualsiasi strumento |
| Rotellina | Zoom sul cursore; sul pannello lo scorre |

### Tastiera

Oltre ai tasti già indicati:

| Tasto | Effetto |
|-------|---------|
| Frecce | Spostano l'oggetto di 10 px (`Maiusc`: 1 px) o, senza selezione, la vista. Si possono tenere premute |
| `Ctrl+C` / `Ctrl+V` | Copia / incolla sotto il mouse, anche in un altro livello |
| `Ctrl+D` | Duplica l'oggetto accanto all'originale (anche con **Duplica** nella barra o nel pannello) |
| `Canc` | Elimina l'oggetto |
| `E` / `L` | Proprietà dell'oggetto / del livello |
| `A` / `D`, `W` / `S` | Riduce / aumenta la larghezza e l'altezza; gli sprite restano appoggiati alla loro base |
| `C` | Cambia il colore della piattaforma |
| `X` / `Y` | [Flip](#flip) orizzontale / verticale |
| `K` | Passa al piano successivo: secondo, centrale, primo |
| `P` | [Comportamento](#comportamento-degli-npc) dell'NPC: Patrol / Guard |
| `G` | Scorre i livelli nel primo parametro dell'oggetto che ne indica uno |
| `Ctrl+M` | [Mappa dei livelli](#mappa-dei-livelli) |
| `Ctrl+L` | [Logiche](logiche_spec.md#editor) |
| `+` / `-` | Zoom |
| `F11` | Schermo intero / finestra |
| `Esc` | In ordine: lascia lo strumento, deseleziona, chiude l'editor |

## Popup Proprietà

- `Tab` e `Maiusc+Tab` passano da un campo all'altro, `Invio` applica, `Esc` annulla.
- Se un valore non è valido non viene applicato nulla: il popup resta aperto e indica il campo da correggere.
- Vengono scritti solo i campi modificati.

**Piattaforma**: posizione, dimensioni, colore (nome di `arcade.color` o `TRANSPARENT`), texture, [dimensioni della texture](#dimensioni-della-texture), [solidità e distruzione](#piattaforme-solide-distruttibili-e-decorazioni).

**Ascensore**: come la piattaforma, con posizione di partenza e di arrivo, velocità e spola automatica.

**Sprite**: tipo, posizione, dimensioni, flip; per gli NPC terrestri il comportamento. Per gli [oggetti](#oggetti-e-logiche): posizione e dimensioni.

Per tutti gli elementi con una logica seguono i suoi parametri e il testo dell'azione.

**Livello**: nome (fino a 40 caratteri), larghezza e altezza (almeno 100), tipo di sfondo e, per ogni tipo, il file (un pulsante apre la scelta); per la texture anche le [dimensioni](#dimensioni-della-texture).

## Sfondo del livello

Tre pulsanti nel pannello, sezione LIVELLO, scelgono il tipo (`backgroundtype` nel file del livello):

| Pulsante | Valore | Cosa si sceglie |
|----------|--------|-----------------|
| **Parallasse** | `parallax` | La prima immagine di una serie nella cartella `images/` |
| **Texture** | `texture` | Un'immagine della cartella `texture/`, ripetuta |
| **Immagine** | `image` | Un'immagine della cartella `images/` |

- Se per quel tipo non c'è ancora un file si apre subito la finestra di scelta; altrimenti viene ripreso quello già impostato. Un clic sul tipo attivo, o sul valore **File**, permette di cambiarlo.
- **Serie di parallasse**: i file con lo stesso nome seguito da un numero (`city_1.png`, `city_2.png`, ...). Scelta la prima immagine, tutte le altre vengono aggiunte in ordine di numero, dalla più lontana alla più vicina. L'anteprima mostra gli strati sovrapposti e quanti sono.
- Lo sfondo è visibile nel livello, leggermente scurito per far risaltare gli oggetti. Gli strati di parallasse scorrono a velocità diverse spostando la vista, come nel gioco.
- `B` o **Sfondo** nella barra lo nascondono (solo nell'editor).

## Scelta della texture

Si apre dal valore **Texture** nel pannello, o dal pulsante della texture nei popup della piattaforma e del livello.

- Mostra l'anteprima di tutte le immagini nella cartella `texture/` (`png`, `jpg`, `jpeg`, `bmp`, `webp`); quella in uso è evidenziata.
- Un clic la applica. **Nessuna** toglie la texture. `Esc`, **Annulla** o un clic fuori chiudono senza cambiare nulla.
- La cartella viene riletta a ogni apertura: per aggiungere una texture basta copiarvi l'immagine.
- Non compaiono i file con virgola, due punti o uguale nel nome, perché nel file del livello questi caratteri separano le proprietà.
- Nel file del livello viene scritto `texture/nome-file`. I vecchi riferimenti `images/...` alle texture spostate restano validi.
- Nel popup del livello, scegliere una texture imposta anche il tipo di sfondo `texture`.

## Dimensioni della texture

Sotto la texture di una piattaforma, o dello sfondo del livello, il pannello mostra larghezza e altezza di ogni ripetizione. Gli stessi campi sono nei popup.

- All'inizio valgono le dimensioni dell'immagine. Un clic su un valore permette di cambiarlo (almeno 10 pixel).
- **Dimensioni originali** nel pannello, o **Reimposta dimensioni originali** nel popup, riporta a quelle dell'immagine.
- Scegliendo un'altra texture si riparte dalle sue dimensioni.
- Nel file del livello diventano `texturewidth` e `textureheight`, scritti solo se diversi dalle dimensioni dell'immagine.

## Uscita e modifiche non salvate

Se ci sono modifiche non salvate, `Esc`, **Esci** e il pulsante di chiusura della finestra chiedono conferma: **Annulla**, **Esci senza salvare** o **Salva ed esci**. Se il salvataggio non riesce l'editor resta aperto.

## Note e vincoli

- Gli sprite sono disegnati come nel gioco: per `CAPITANO`, `SERGENTE`, `SNIPER`, `MARESCIALLO` e `CARROARMATO` la `Y` indica i piedi, per `TRAPFIRE` la base, per gli altri il centro.
- Se più oggetti si sovrappongono, il clic seleziona quello in primo piano (gli sprite prima delle piattaforme).
- L'editor salva **tutti i livelli** modificati, non solo quello corrente, ognuno nel suo file. In `settings.md` riscrive solo l'elenco dei livelli, se è cambiato.
- Nel gioco gli sfondi `parallax` e `image` restano fermi in verticale e sono alti quanto lo schermo. L'editor li ripete ogni 1080 pixel, quindi nei livelli più alti la posizione verticale è indicativa.
