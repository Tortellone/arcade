# Specifiche delle logiche

> **Stato: realizzate tutte le fasi**, dal motore ai nemici, alle piattaforme e agli ascensori. Le scelte sono riassunte in fondo, in [Decisioni prese](#decisioni-prese).

## Panoramica

Una **logica** è un comportamento con un nome, disegnato come un grafo di nodi collegati e assegnato a uno o più elementi del livello. Modificandola cambiano tutti gli elementi che la usano.

In passato ogni evento di un `OGGETTO` eseguiva una sola azione, scritta nell'oggetto stesso ([eventi semplici](game_spec.md#eventi-semplici-dei-progetti-precedenti)). Una logica permette invece sequenze, attese, condizioni e variabili. Le logiche sostituiscono gli eventi semplici, che vengono [convertiti](#conversione-degli-eventi-semplici).

```
[Tocco del Capitano] → [IF game.chiave = 1] ─ sì → [Sprite, 3 cicli] → [GOTO {destinazione}]
                                            └ no → [Messaggio "Serve la chiave"]
```

| Termine | Significato |
|---------|-------------|
| **Logica** | Grafo di nodi con un nome, salvato in un file del progetto |
| **Nodo** | Un passo: un avvio, un'azione o un controllo del flusso |
| **Uscita** | Punto di un nodo da cui parte il collegamento al nodo successivo |
| **Parametro** | Valore che la logica lascia decidere a ogni oggetto, per esempio il livello di destinazione |
| **Variabile** | Valore che cambia durante il gioco, per esempio il numero di chiavi |
| **Esecuzione** | Il percorso in corso da un avvio, per un singolo oggetto |

Le logiche si assegnano agli sprite `OGGETTO` e a [nemici, piattaforme e ascensori](#nemici-piattaforme-e-ascensori). Fino a quella sezione il documento parla di oggetti; salvo dove indicato, le stesse regole valgono poi per tutti gli elementi.

## File di una logica

Le logiche stanno in `progetti/<nome>/logiche/`, un file per logica. Il gioco legge tutti i file `.md` della cartella: non serve un elenco in `settings.md`. Se la cartella manca, il progetto non ha logiche.

```markdown
## logic
name: Portale con chiave
description: Si apre solo con la chiave, poi porta a un altro livello

### param destinazione
type: level

### param cicli
type: number
default: 3

### node tocco
type: hitcapitano
pos: 100, 300
next: controllo

### node controllo
type: if
pos: 350, 300
if: game.chiave = 1
yes: anima
no: avviso

### node anima
type: sprite
pos: 600, 200
cycles: {cicli}
next: vai

### node vai
type: goto
pos: 850, 200
level: {destinazione}

### node avviso
type: message
pos: 600, 400
text: Serve la chiave, cercala nel livello
```

- Il file contiene una sola sezione `## logic`. `name` è obbligatorio, al massimo 40 caratteri, senza virgole e unico nel progetto, maiuscole a parte. `description` è facoltativa.
- Come per i livelli, al salvataggio l'editor dà al file il nome della logica: `Portale con chiave` diventa `logiche/portale_con_chiave.md`.
- Ogni proprietà sta su una riga, `chiave: valore`. Il valore arriva fino a fine riga, quindi i testi possono contenere virgole e due punti.
- I nomi di nodi, parametri, variabili e segnali usano lettere minuscole senza accenti, numeri e `_`, e iniziano con una lettera.
- `pos` è la posizione del nodo nell'editor. Il gioco la ignora.
- Un'uscita indica il nome del nodo di arrivo. Se manca, il percorso finisce lì.
- Da un'uscita parte un solo collegamento; a un nodo possono arrivarne molti. I nodi di avvio non hanno ingressi, tranne il [tasto azione](#tasto-azione-a-metà-percorso).

## Assegnazione a un oggetto

```markdown
SPRITE name:OGGETTO, x:900, y:120, image:sprites/porta_1x8.png, animation:event, logic:Portale con chiave, p.destinazione:Livello 2
SPRITE name:OGGETTO, x:2400, y:120, image:sprites/porta_1x8.png, animation:event, logic:Portale con chiave, p.destinazione:Livello 3, p.cicli:1
```

- `logic` è il nome della logica. Un oggetto ne ha al massimo una.
- `p.nome` è il valore di un parametro. Il prefisso evita conflitti con le proprietà dello sprite, come `width`. Come tutte le proprietà dei livelli, non può contenere virgole.
- Se un oggetto ha sia `logic` sia eventi semplici (`hitcapitano`, `hitnpc`, `hitbullet`, `action`) vale la logica. Gli eventi vengono segnalati in console e tolti al salvataggio.
- Un oggetto senza `logic` e senza eventi semplici è solo un'immagine.
- Prima che un nodo `sprite` la cambi, l'animazione segue `animation`: continua, oppure ferma sul primo fotogramma con `animation:event`. Con una logica, `animation:event` non fa partire l'animazione da sola.

## Parametri

| `type` | Valore | Nell'editor |
|--------|--------|-------------|
| `level` | Nome di un livello | Elenco con le anteprime |
| `number` | Numero | Campo numerico |
| `text` | Testo senza virgole | Campo di testo |
| `image` | File di `sprites/`, `texture/` o `images/` | Scelta dell'immagine |
| `signal` | Nome di un [segnale](#segnali) | Elenco dei segnali già usati, o un nome nuovo |

- `default` è facoltativo. Un parametro senza valore e senza `default` è **da completare**: il nodo che lo usa non ha effetto, il percorso finisce e la console lo segnala.
- Un parametro si usa scrivendo `{nome}` al posto del valore di una proprietà o dentro un testo.
- I parametri non cambiano durante il gioco: per quello ci sono le variabili.

## Variabili

| Prefisso | Vale per | Torna a 0 |
|----------|----------|-----------|
| `object.` | Il singolo oggetto | Quando il livello viene ricreato |
| `level.` | Tutti gli oggetti del livello | Quando il livello viene ricreato |
| `game.` | Tutta la partita | A inizio partita |

- Il livello viene ricreato quando ci si entra, dopo una morte e con l'hot-reload.
- Una variabile non si dichiara: finché nessuno la imposta vale `0`. Contiene un numero o un testo.
- `player.lives`, `player.score`, `player.x` e `player.y` si possono leggere ma non impostare.
- Nei testi, `{game.monete}` mostra il valore della variabile.
- Le variabili `game.` sopravvivono alla morte, gli oggetti raccolti no: ricompaiono con il livello. Un oggetto da prendere una volta sola va quindi nascosto all'avvio con `levelstart`, come nell'[esempio della chiave](#chiave-da-raccogliere).

### Condizioni

Una condizione confronta due valori, che possono essere variabili, parametri, numeri o testi:

```
game.chiave = 1
game.monete >= {prezzo} and object.usato = 0
```

- Operatori: `=`, `!=`, `<`, `<=`, `>`, `>=`.
- Più confronti si uniscono con `and` oppure con `or`, non mischiati nella stessa condizione. Per i casi più complessi si collegano più nodi `if`.
- Due valori numerici si confrontano come numeri. Altrimenti `=` e `!=` confrontano i testi, maiuscole a parte, e gli altri operatori danno falso.

## Nodi

I nodi `behavior` e `lift` e gli avvii `sight` e `arrive` sono nella sezione su [nemici, piattaforme e ascensori](#nemici-piattaforme-e-ascensori). Le proprietà tra parentesi sono facoltative.

### Avvio

Hanno solo l'uscita `next`. Una logica può averne più di uno.

| `type` | Parte quando | Proprietà |
|--------|--------------|-----------|
| `hitcapitano` | Il Capitano tocca l'oggetto | (`when`) |
| `hitnpc` | Lo tocca un nemico terrestre o un UFO | (`when`) |
| `hitbullet` | Lo colpisce il Capitano, con un proiettile o una granata | |
| `action` | Il Capitano lo tocca e si preme il tasto azione | (`label`) |
| `timer` | È passato un tempo dall'inizio del livello | `after`, (`every`), in secondi |
| `levelstart` | Il livello è stato creato | |
| `near` | Il Capitano entra nel raggio, misurato tra i centri | `radius`, in pixel |
| `signal` | Arriva un [segnale](#segnali) | `signal` |
| `destroyed` | L'oggetto viene distrutto | |

- `when` vale `enter` (predefinito: solo all'inizio del contatto), `stay` (anche finché il contatto dura) o `exit` (alla fine del contatto).
- `label` è il testo sulla testa del Capitano, al massimo 24 caratteri; `actionlabel` dell'oggetto ha la precedenza. Se mancano entrambi compare "Usa".
- `near` scatta una volta per ogni ingresso nel raggio, anche se l'oggetto è nascosto: serve per le apparizioni.
- `timer` senza `every` scatta una volta; con `every` si ripete a quell'intervallo, che deve essere maggiore di 0.

Tutti gli avvii accettano inoltre:

| Proprietà | Effetto |
|-----------|---------|
| `if` | [Condizione](#condizioni) che deve essere vera, altrimenti l'evento viene ignorato |
| `once: yes` | Scatta una volta sola, fino a quando il livello viene ricreato |

Un avvio `action` o `hitbullet` che non può scattare è come se non ci fosse: l'avviso del tasto non compare e i proiettili attraversano l'oggetto. Fa eccezione `hitbullet` con l'esecuzione già in corso: il proiettile viene fermato, ma l'evento è ignorato.

#### Tasto azione a metà percorso

`action` è l'unico avvio a cui si può collegare un'uscita. Cambia ruolo da solo:

- **scollegato** è un avvio, come gli altri;
- **collegato** a un percorso che parte da un altro avvio è un'attesa: il percorso arriva lì e si ferma, finché il Capitano tocca l'oggetto e preme il tasto.

Così lo stesso tasto fa cose diverse in momenti diversi, per esempio prima "Apri" e poi "Entra" nella [porta con due azioni](#porta-con-due-azioni).

- Il testo sulla testa è il `label` del nodo in attesa. `actionlabel` dell'oggetto vale solo per gli avvii, altrimenti "Apri" ed "Entra" avrebbero lo stesso testo.
- Una pressione fa una cosa sola: se un percorso aspetta il tasto, riprende quello e gli avvii `action` non scattano.
- L'attesa non scade: il Capitano può allontanarsi e tornare.
- Con `if` il tasto è disponibile solo quando la condizione è vera. `once` vale solo per gli avvii: l'editor lo toglie collegando il nodo.
- L'avviso non compare se il tasto porterebbe soltanto a un `goto` da collegare.
- Se dei tasti azione formano un giro, come "Apri" → "Chiudi" → "Apri", è un avvio il primo nel file.

### Oggetto

Agiscono sull'oggetto a cui è assegnata la logica. Uscita: `next`.

| `type` | Effetto | Proprietà | Dura |
|--------|---------|-----------|------|
| `sprite` | Ripete l'animazione dal primo fotogramma | (`cycles`, 1), (`fps`), (`end`), (`reverse`, `no`) | Sì |
| `explosion` | L'oggetto esplode e sparisce | (`radius`, 0) | No |
| `hide` | Non si vede e non reagisce a contatti e colpi | | No |
| `show` | Annulla `hide` | | No |
| `image` | Cambia immagine, mantenendo le dimensioni | `image` | No |
| `move` | Si sposta rispetto alla posizione attuale | `dx`, `dy`, (`seconds`, 0) | Sì |

- `cycles` è un numero intero da 1 in su. `fps` senza valore è quello della sezione `## OGGETTO`.
- `end` dice come resta l'oggetto dopo l'ultimo ciclo: `last` (predefinito, ultimo fotogramma), `first` (primo) o `loop` (continua ad animarsi mentre il percorso prosegue).
- `reverse: yes` riproduce i fotogrammi dall'ultimo al primo, per esempio per chiudere una porta. `first` e `last` seguono l'ordine in cui scorrono: con il valore predefinito l'oggetto resta sul primo fotogramma dell'immagine.
- Su un oggetto senza animazione, `sprite` passa subito al nodo successivo.
- `explosion` con `radius` colpisce anche ciò che sta attorno, come l'azione `explosion R` attuale. L'oggetto resta distrutto finché il livello non viene ricreato.
- `hide` non ferma i nodi in corso, né gli avvii `timer`, `near` e `signal`.
- `image` senza un file, o con un file che non esiste, non cambia nulla. `dy` di `move` è positivo verso l'alto.

### Gioco

Uscita: `next`, tranne `goto` e `win` che non ne hanno.

| `type` | Effetto | Proprietà | Dura |
|--------|---------|-----------|------|
| `goto` | Porta a un altro livello | `level` | No |
| `win` | La partita è vinta | | No |
| `message` | Mostra un testo in basso al centro | `text`, (`seconds`, 3), (`wait`, `no`) | Con `wait: yes` |
| `score` | Aggiunge punti, o li toglie se negativi | `points` | No |
| `lives` | Aggiunge vite, o le toglie se negative | `amount` | No |
| `kill` | Uccide il Capitano | | No |
| `teleport` | Sposta il Capitano nel livello | `x`, `y` | No |
| `spawn` | Crea un nemico vicino all'oggetto | `name`, (`dx`, 0), (`dy`, 0) | No |
| `sound` | Riproduce un suono | `file` | No |

- `goto` senza `level` è da collegare. Se il livello non esiste non succede nulla e la console lo segnala, come oggi.
- `goto` e `win` non hanno effetto se nello stesso momento il Capitano muore.
- Un nuovo messaggio sostituisce quello visibile.
- Il punteggio non scende sotto 0. Se `lives` porta le vite a 0 la partita finisce.
- I punti di `score` compaiono nella schermata finale alla riga "Bonus".
- `teleport`: `x` è il centro e `y` i piedi del Capitano, come nel livello.
- `spawn` crea `SERGENTE`, `SNIPER`, `MARESCIALLO`, `CARROARMATO`, `UFO` o `METEORITE`, rivolto verso il Capitano. `dx` e `dy` si misurano dal centro dell'elemento; un nemico terrestre parte dalla sua base, o dal bordo superiore di una piattaforma.
- `sound` usa un file `.wav` o `.mp3` della cartella `suoni/` del progetto, per esempio `suoni/porta.wav`.

### Flusso

| `type` | Effetto | Proprietà | Uscite | Dura |
|--------|---------|-----------|--------|------|
| `if` | Sceglie il percorso secondo una [condizione](#condizioni) | `if` | `yes`, `no` | No |
| `wait` | Aspetta | `seconds` | `next` | Sì |
| `stop` | Ferma l'esecuzione | (`all`, `no`) | | No |
| `repeat` | Ripete un percorso | `times` | `body`, `next` | No |
| `random` | Sceglie a caso | `chance`, percentuale per `yes` | `yes`, `no` | No |

- Il percorso di `body` torna al suo `repeat` quando finisce, o quando un collegamento lo riporta lì. Dopo `times` volte si prosegue da `next`.
- `stop` interrompe tutto il percorso, compresi i `repeat` che lo contengono. Con `all: yes` ferma anche le altre esecuzioni dello stesso oggetto.

### Memoria e segnali

Uscita: `next`.

| `type` | Effetto | Proprietà |
|--------|---------|-----------|
| `set` | Imposta una variabile | `var`, (`op`, `=`), `value` |
| `send` | Invia un [segnale](#segnali) | `signal` |

- `op` è `=`, `+` o `-`. Con `+` e `-`, un testo conta come 0.

### Segnali

Un segnale fa comunicare gli oggetti dello stesso livello: una leva invia `apri_a` e tutte le porte in ascolto di `apri_a` si aprono. Usando un parametro di tipo `signal`, la stessa coppia di logiche serve per molte coppie leva-porta.

- Arriva a tutti gli elementi del livello, compreso chi lo invia, nel fotogramma successivo.
- Non resta in memoria: chi non è in ascolto in quel momento lo perde. Per uno stato che dura si usa una variabile `level.`.

## Nemici, piattaforme e ascensori

```markdown
SPRITE name:SERGENTE, x:3450.0, y:550.0, logic:Guardiano
PIATTAFORMA x:900, y:210, width:200, height:40, color:GRAY, logic:Ponte che crolla, p.attesa:1
ASCENSORE x:300, y:175, endx:300, endy:715, width:200, height:20, color:GRAY, auto:false, logic:Ascensore a chiamata, p.segnale:sali_a
```

- **Nemici**: `SERGENTE`, `SNIPER`, `MARESCIALLO`, `CARROARMATO` e `UFO`. La logica si aggiunge al loro comportamento, non lo sostituisce: continuano a pattugliare, vedere e sparare.
- **Esclusi**: `CAPITANO`, `METEORITE`, `TRAPFIRE` e `ANELLO`.
- Le variabili `object.` valgono per il singolo elemento, qualunque sia.

### Avvii

| `type` | Oggetti | Nemici | Piattaforme e ascensori |
|--------|---------|--------|-------------------------|
| `hitcapitano` | Sì | Il Capitano lo tocca | Il Capitano ci sta sopra; se è una decorazione, la tocca |
| `hitnpc` | Sì | No | Come sopra, per un nemico terrestre |
| `hitbullet` | Sì | No: muoiono al primo colpo, si usa `destroyed` | A ogni colpo del Capitano, anche se non è distruttibile |
| `action` | Sì | No | Come `hitcapitano`, premendo il tasto azione |
| `timer`, `levelstart`, `near`, `signal` | Sì | Sì | Sì |
| `destroyed` | Quando viene distrutto | Quando viene ucciso, da chiunque | Quando si rompe |
| `sight` | No | Quando vede il Capitano, all'inizio dell'avvistamento | No |
| `arrive` | No | No | Solo ascensori: arriva a un capolinea |

- `arrive` accetta `end`: `any` (predefinito), `start` (partenza) o `end` (arrivo).
- Un nemico che cade nel vuoto non fa scattare `destroyed`.
- Per i punti ([regola 10](#regole-di-esecuzione)), `sight` conta come avvio del Capitano, `destroyed` segue chi ha distrutto l'elemento e `arrive` non dà punti.
- A una decorazione non distruttibile con `hitbullet` i proiettili continuano a passare attraverso, ma l'avvio scatta.

### Nodi

I nodi delle categorie Gioco, Flusso e Memoria valgono per tutti. Per gli altri:

| `type` | Oggetti | Nemici | Piattaforme | Ascensori |
|--------|---------|--------|-------------|-----------|
| `sprite`, `image` | Sì | No | No | No |
| `explosion` | Sì | Muore esplodendo | Si rompe, anche se non è distruttibile | Come le piattaforme |
| `hide`, `show` | Sì | Nascosto non si muove, non vede, non spara e non si può colpire | Nascosta non è più solida: chi ci stava sopra cade | Come le piattaforme, e si ferma |
| `move` | Sì | No | Sì: trasporta chi ci sta sopra, come un ascensore | No: si usa `lift` |
| `behavior` | No | Solo terrestri | No | No |
| `lift` | No | No | No | Sì |

| `type` | Effetto | Proprietà | Dura |
|--------|---------|-----------|------|
| `behavior` | Cambia il [comportamento](game_spec.md#comportamento-degli-npc) del nemico | `mode`: `patrol` o `guard` | No |
| `lift` | Comanda l'ascensore | `do`: `go`, `stop` o `auto`; (`to`) | Con `do: go` |

- `lift` con `do: go` porta al capolinea indicato da `to`: `start`, `end` o `other` (predefinito, quello opposto all'ultimo raggiunto). All'arrivo l'ascensore resta fermo. `stop` lo ferma dove si trova, `auto` fa riprendere la spola.
- `auto:false` su un `ASCENSORE` lo fa iniziare fermo, in attesa della sua logica. Se manca, fa la spola come oggi.
- I nemici non aspettano un ascensore che non fa la spola.
- Assegnando una logica a un elemento che non accetta tutti i suoi nodi o avvii, l'editor lo segnala. Nel gioco quegli avvii non scattano, quei nodi non hanno effetto e il percorso prosegue, ma si ferma a un tasto azione a metà percorso, che nessuno potrebbe premere; la console lo indica al caricamento.

## Regole di esecuzione

1. **Ogni oggetto è indipendente.** Due oggetti con la stessa logica hanno esecuzioni e variabili `object.` separate.
2. **Un'esecuzione per avvio.** Finché il percorso partito da un avvio è in corso, lo stesso avvio ignora gli altri eventi. Avvii diversi dello stesso oggetto procedono invece insieme: un oggetto che si muove a tempo può essere colpito.
3. **Nodi che durano.** `sprite`, `move`, `wait`, `action` a metà percorso, `lift` con `do: go` e `message` con `wait: yes` fermano il percorso fino alla fine. Gli altri si eseguono tutti nello stesso fotogramma.
4. **Conflitti.** Se due esecuzioni animano o muovono lo stesso oggetto vale l'ultima: il nodo precedente termina subito e il suo percorso prosegue.
5. **Contatti.** `enter` scatta una volta per contatto. Chi si trova già sull'oggetto quando il livello viene creato conta come appena entrato.
6. **Allontanarsi non interrompe.** Un percorso iniziato arriva in fondo anche se il Capitano si allontana.
7. **Morte del Capitano.** Gli avvii legati al Capitano non scattano più; i percorsi in corso continuano finché il livello non viene ricreato.
8. **Oggetto distrutto.** Le sue altre esecuzioni si fermano e i suoi avvii non scattano più. Il percorso che l'ha distrutto prosegue, per esempio per dare punti o inviare un segnale; i nodi della categoria Oggetto non hanno più effetto.
9. **Cambio di livello.** `goto` e `win` agiscono a fine fotogramma. Il primo raggiunto vale, gli altri sono ignorati. Poi terminano tutte le esecuzioni del livello.
10. **Punti.** I nemici uccisi da un'esplosione danno punti se il percorso è partito da un avvio del Capitano (`hitcapitano`, `hitbullet`, `action`, `near`) o se il Capitano ha premuto un tasto azione a metà percorso. Con `hitnpc`, `timer` e `levelstart` non ne danno. Un `signal` vale come il percorso che l'ha inviato, un `hitbullet` causato da un'esplosione a catena come l'esplosione.
11. **Cicli.** Un collegamento può tornare indietro, ma il giro deve contenere almeno un nodo che dura. Inoltre un'esecuzione si ferma, con un avviso in console, dopo 1000 nodi nello stesso fotogramma.

L'ordine in un fotogramma è: avanzamento delle esecuzioni in corso, segnali del fotogramma precedente, nuovi avvii, `goto` o `win`.

## Errori e controlli

| Problema | Effetto |
|----------|---------|
| File scritto male, `type` o proprietà sconosciuti, valore non valido | Il progetto non si apre, con un messaggio che indica file e nodo |
| Nome di logica ripetuto, o di nodo o parametro ripetuto nella stessa logica | Come sopra |
| Uscita verso un nodo che non esiste, o verso un avvio diverso da `action` | Come sopra |
| Ciclo senza nodi che durano | Come sopra |
| Elemento con una logica che non esiste | Si vede ma non reagisce; i nemici si comportano come senza logica. Avviso in console |
| Parametro da completare, o `p.nome` che la logica non ha | Avviso in console |
| Nodo o avvio che l'elemento non accetta | Non ha effetto. Avviso nell'editor e in console |
| Nodo irraggiungibile, logica senza avvii, immagine o suono da scegliere | Solo avviso nell'editor |

Con l'[hot-reload](game_spec.md#hot-reload) anche i file delle logiche, compresi quelli aggiunti o tolti, vengono controllati una volta al secondo. Se contengono errori resta valida la versione precedente.

## Editor

### Elenco delle logiche

Il pulsante **Logiche** in cima al pannello, accanto a **Mappa dei livelli**, o `Ctrl+L`, mostra le logiche del progetto con nome, descrizione e numero di elementi che le usano. Da qui si creano, aprono, duplicano, rinominano ed eliminano.

- **Nuova logica** parte vuota o da un modello: *Portale*, *Portale con chiave*, *Porta*, *Porta Apri ed Entra*, *Chiave*, *Barile*, *Leva*, *Porta a distanza*, *Ascensore a chiamata*, *Ponte che crolla*, *Segnale alla morte*. Il modello viene copiato nel progetto e si può modificare.
- Rinominare una logica aggiorna gli oggetti di tutti i livelli.
- Eliminare una logica in uso chiede conferma, indicando quanti oggetti la usano. Gli oggetti restano senza logica e il file passa in `eliminati/`.

### Schermata di una logica

- **Al centro** il grafo. I nodi hanno un colore per categoria e mostrano le proprietà principali, per esempio "Sprite, 3 cicli".
- **A sinistra** l'elenco dei nodi per categoria: si trascinano nel grafo; un clic li aggiunge al centro.
- **A destra** le proprietà del nodo selezionato oppure, senza selezione, nome, descrizione e parametri della logica.
- In arancione le uscite di un `goto` da collegare, i nodi irraggiungibili e gli altri problemi, spiegati nella barra in basso.

| Azione | Effetto |
|--------|---------|
| Trascinare da un'uscita a un nodo | Collega, sostituendo il collegamento precedente |
| Trascinare da un'uscita al vuoto | Apre l'elenco dei nodi e collega quello scelto |
| Clic destro su un'uscita | La scollega |
| Doppio clic su un nodo, `Invio` | Ne apre le proprietà |
| `Maiusc` + clic, `Maiusc` + trascinamento, `Ctrl+A` | Selezionano più nodi |
| Trascinare un nodo | Lo sposta a passi di 10 pixel; con `Alt` senza passi |
| `Canc` | Elimina i nodi selezionati e i loro collegamenti |
| `Ctrl+D` | Duplica i nodi selezionati |
| `Ctrl+Z`, `Ctrl+Y`, `Ctrl+S` | Annulla, ripete, salva, come nel resto dell'editor |
| Trascinamento, rotellina, `F` | Spostano la vista, zoom, inquadra tutto |
| `Esc` | Deseleziona, poi torna alla schermata precedente |

La cronologia di Annulla è unica per livelli e logiche.

### Elemento selezionato

Vale per oggetti, nemici, piattaforme e ascensori.

- Il campo **Logica** prende il posto degli eventi nel pannello: **Nessuna**, una logica dell'elenco oppure **Nuova logica**. Sotto compaiono i suoi parametri; quelli da completare sono in arancione.
- **Modifica logica** apre il grafo e ricorda quanti altri oggetti cambieranno.
- **Duplica per questo** crea una copia usata solo da lui, per cambiarlo senza toccare gli altri.
- Il **Testo dell'azione** resta una proprietà dell'oggetto.
- I pulsanti che inseriscono un portale o una porta assegnano la logica del modello corrispondente, aggiungendola al progetto se manca: un portale resta veloce da creare come oggi.
- Se la logica ha nodi che l'elemento non accetta, compaiono in arancione sotto **Nodi senza effetto qui**.
- **Spola**, per gli ascensori, corrisponde ad `auto`: spento, l'ascensore aspetta la sua logica.

### Mappa dei livelli

- La mappa ricava le uscite dai `goto` e dai `win` delle logiche assegnate, con i parametri già sostituiti. Contano solo i nodi raggiungibili da un avvio.
- Se `level` è un parametro, collegare un punto cambia solo quell'oggetto.
- Se `level` unisce testo e parametri, come `Livello {n}`, si cambia solo nella logica.
- Se `level` è un nome fisso, il collegamento cambia la logica e quindi tutti gli oggetti che la usano: l'editor chiede conferma.
- Rinominare o eliminare un livello aggiorna anche i nomi fissi nelle logiche e i parametri di tipo `level`, compresi i loro `default`.

## Esempi

### Porta che si apre con il tasto

Il primo avvio apre la porta una volta sola, il secondo fa passare solo quando è aperta. `when: stay` serve perché, a porta appena aperta, il Capitano la sta già toccando.

```markdown
## logic
name: Porta

### param destinazione
type: level

### node tasto
type: action
pos: 100, 200
label: Apri
once: yes
next: anima

### node anima
type: sprite
pos: 350, 200
next: aperta

### node aperta
type: set
pos: 600, 200
var: object.aperta
value: 1

### node passa
type: hitcapitano
pos: 100, 400
when: stay
if: object.aperta = 1
next: vai

### node vai
type: goto
pos: 350, 400
level: {destinazione}
```

### Porta con due azioni

Il Capitano preme `E` su "Apri", la porta si apre, poi preme di nuovo `E` su "Entra". Il secondo tasto azione è [collegato](#tasto-azione-a-metà-percorso), quindi compare solo a porta aperta.

```markdown
## logic
name: Porta Apri ed Entra
description: Il tasto azione prima apre la porta, poi fa entrare in un altro livello

### param destinazione
type: level

### node apri
type: action
pos: 100, 200
label: Apri
next: anima

### node anima
type: sprite
pos: 350, 200
next: entra

### node entra
type: action
pos: 600, 200
label: Entra
next: vai

### node vai
type: goto
pos: 850, 200
level: {destinazione}
```

### Chiave da raccogliere

`levelstart` nasconde la chiave se è già stata presa prima di morire o di cambiare livello.

```markdown
## logic
name: Chiave

### node inizio
type: levelstart
pos: 100, 200
if: game.chiave = 1
next: nascondi

### node tocco
type: hitcapitano
pos: 100, 400
once: yes
next: prendi

### node prendi
type: set
pos: 350, 400
var: game.chiave
value: 1
next: avviso

### node avviso
type: message
pos: 600, 400
text: Hai trovato la chiave!
next: nascondi

### node nascondi
type: hide
pos: 850, 300
```

### Barile che esplode dopo tre colpi

```markdown
## logic
name: Barile

### param raggio
type: number
default: 150

### node colpo
type: hitbullet
pos: 100, 300
next: conta

### node conta
type: set
pos: 350, 300
var: object.colpi
op: +
value: 1
next: controllo

### node controllo
type: if
pos: 600, 300
if: object.colpi >= 3
yes: esplode

### node esplode
type: explosion
pos: 850, 300
radius: {raggio}
```

### Ascensore a chiamata

Parte quando riceve il segnale di una leva, si ferma due secondi all'arrivo e torna alla partenza. L'`ASCENSORE` ha `auto:false`.

```markdown
## logic
name: Ascensore a chiamata

### param segnale
type: signal

### node chiamata
type: signal
pos: 100, 200
signal: {segnale}
next: sale

### node sale
type: lift
pos: 350, 200
do: go
to: end
next: sosta

### node sosta
type: wait
pos: 600, 200
seconds: 2
next: torna

### node torna
type: lift
pos: 850, 200
do: go
to: start
```

### Leva e porta a distanza

La leva invia un segnale, la porta lo aspetta. A ogni coppia si dà lo stesso valore di `segnale`; la stessa *Leva* comanda anche l'ascensore qui sopra.

```markdown
## logic
name: Leva
description: Con il tasto azione invia un segnale a porte, ascensori e altri elementi del livello

### param segnale
type: signal

### node tasto
type: action
pos: 100, 200
label: Tira
next: anima

### node anima
type: sprite
pos: 350, 200
next: invia

### node invia
type: send
pos: 600, 200
signal: {segnale}
```

```markdown
## logic
name: Porta a distanza
description: Si apre quando riceve un segnale; da aperta porta a un altro livello

### param segnale
type: signal

### param destinazione
type: level

### node segnale
type: signal
pos: 100, 200
signal: {segnale}
once: yes
next: anima

### node anima
type: sprite
pos: 350, 200
next: entra

### node entra
type: action
pos: 600, 200
label: Entra
next: vai

### node vai
type: goto
pos: 850, 200
level: {destinazione}
```

### Ponte che crolla

Per una piattaforma: crolla poco dopo che il Capitano ci è salito.

```markdown
## logic
name: Ponte che crolla
description: Per una piattaforma: si rompe poco dopo che il Capitano ci è salito

### param attesa
type: number
default: 1

### node passo
type: hitcapitano
pos: 100, 200
next: attesa

### node attesa
type: wait
pos: 350, 200
seconds: {attesa}
next: crolla

### node crolla
type: explosion
pos: 600, 200
```

### Segnale alla morte

Per un nemico: quando muore invia un segnale, per esempio a una *Porta a distanza*.

```markdown
## logic
name: Segnale alla morte
description: Per un nemico: quando viene ucciso invia un segnale, per esempio a una porta

### param segnale
type: signal

### node ucciso
type: destroyed
pos: 100, 200
next: invia

### node invia
type: send
pos: 350, 200
signal: {segnale}
```

## Conversione degli eventi semplici

Gli eventi semplici si possono ancora leggere, ma non si scrivono più.

- **Alla lettura** gli oggetti con eventi semplici ricevono la logica equivalente, in memoria. Così il gioco usa un solo sistema, anche con un progetto mai riaperto nell'editor. Vale anche per i vecchi `PORTAL`. Il gioco non modifica i file.
- **Al primo salvataggio** l'editor scrive le logiche in `logiche/` e aggiorna tutti i livelli con eventi semplici, anche quelli non modificati. Prima copia i file originali in `eliminati/prima_delle_logiche/` e avvisa di quanti oggetti ha convertito.

| Evento semplice | Logica |
|-----------------|--------|
| `hitcapitano:goto X` | `hitcapitano` → `goto` |
| `hitnpc:goto X` | `hitnpc` → `goto` |
| `hitbullet:explosion R` | `hitbullet` → `explosion` |
| Qualunque evento con `win` | avvio → `win` |
| Un evento con `open` | avvio con `once: yes` → `sprite` → `set object.aperta = 1`. Un `hitcapitano` con un'altra azione riceve `when: stay` e `if: object.aperta = 1`, come nella [porta](#porta-che-si-apre-con-il-tasto) |
| Un evento con `animation:event` | avvio → `sprite` → azione, solo la prima volta; poi avvio → azione |

Con `animation:event` l'animazione è una sola per tutto l'oggetto, qualunque evento la faccia partire. Se può farlo un solo evento, il suo avvio ha `once: yes`. Se sono di più, la logica ne tiene conto con `object.animata`: 0 mai partita, 1 in corso, 2 finita. Gli avvii hanno `if: object.animata != 1`.

**Una logica comune.** Gli oggetti con gli stessi eventi, le stesse azioni e la stessa scelta di animazione condividono una logica. Ciò che cambia tra loro diventa un parametro:

- la destinazione di ogni `goto`: `destinazione`, oppure `destinazione_action`, `destinazione_hitnpc` e così via se i `goto` sono più di uno;
- il raggio di ogni `explosion`: `raggio`, con la stessa regola.

Dieci portali verso livelli diversi usano quindi la stessa logica *Portale*, ognuno con la sua destinazione. Per separarne uno c'è **Duplica per questo**.

**Nomi.** *Portale* per `hitcapitano:goto`, *Porta* per `action:open` con `hitcapitano:goto`; negli altri casi eventi e azioni, per esempio *Hitbullet explosion*. Se nel progetto c'è già una logica identica viene riusata; se il nome è occupato da una diversa si aggiunge un numero.

**Differenza accettata.** Mentre un oggetto si sta animando, o se il colpo porta a un `goto` da collegare già usato, i proiettili lo attraversano invece di fermarsi. Tutto il resto deve funzionare come prima.

## Parti del progetto coinvolte

| Parte | Modifica |
|-------|----------|
| `classes/config.py` | Lettura e salvataggio delle logiche nel progetto; `logic` e `p.*` degli oggetti; `level_links` e `replace_goto` estesi alle logiche; `project_stamp` con i file di `logiche/` |
| `classes/logiche.py` (nuovo) | Formato, tipi di nodo, controlli, modifiche al grafo, modelli e conversione, senza grafica |
| `classes/esecutore.py` (nuovo) | Esecuzione delle logiche, separata dal disegno per poterla provare senza finestra |
| `classes/elemento.py` (nuovo) | Ciò che hanno in comune gli elementi con una logica: nascosto, distrutto, spostamento |
| `classes/oggetto.py` | Animazione comandata dai nodi, cambio di immagine |
| `classes/game_view.py` | Avvii, effetti dei nodi, messaggi, variabili della partita |
| `classes/logic_view.py` (nuovo) | Elenco e grafo delle logiche |
| `classes/editor_page.py` (nuovo) | Parti comuni a mappa dei livelli e logiche |
| `classes/editor_view.py`, `classes/map_view.py` | Campo Logica e parametri; collegamenti nella mappa |
| `classes/nemico_terrestre.py`, `classes/ufo.py`, `classes/piattaforma.py`, `classes/ascensore.py` | Elementi nascosti, avvistamento, comandi dell'ascensore, piattaforme mobili |
| `game_spec.md`, `editor_spec.md` | Aggiornate alla fine di ogni fase |
| `genera_exe.bat` | Aggiunta delle cartelle `logiche/` e `suoni/`, se esistono, altrimenti l'exe ne sarebbe privo |

La creazione di un progetto copia già tutte le cartelle, tranne `backup` ed `eliminati`: le logiche sono comprese.

## Fasi di realizzazione

Tutte completate.

| Fase | Contenuto | È finita quando |
|------|-----------|-----------------|
| **1. Motore** | File, assegnazione, parametri, variabili e nodi di fase 1. Logiche scritte a mano. Gli eventi semplici funzionano ancora con il codice attuale; l'editor conserva `logic` e `p.*` quando salva | *Portale con chiave*, *Porta*, *Chiave* e *Barile* funzionano in un livello di prova; i progetti esistenti si comportano come prima; l'exe contiene le logiche |
| **2. Editor** | Elenco, grafo, modelli, campo Logica, mappa dei livelli. Conversione degli eventi semplici ed eliminazione del codice che li eseguiva | Le stesse quattro logiche si creano senza aprire i file; salvare e riaprire non cambia nulla; i progetti `test` e `Prova1`, convertiti, si giocano come prima |
| **3. Estensioni** | Segnali e altri nodi di fase 3, anche uno alla volta | Una leva apre una porta tramite un parametro `signal` |
| **4. Nemici e piattaforme** | Logiche per nemici, piattaforme e ascensori, con i loro avvii e nodi | Una leva chiama un ascensore; la morte di un nemico apre una porta; un ponte crolla dopo che il Capitano ci è salito |

La conversione sta nella fase 2 e non nella 1: prima di allora l'editor non saprebbe modificare gli oggetti convertiti.

## Decisioni prese

Confermate il 24/12/2026.

| Domanda | Scelta |
|---------|--------|
| Le variabili `game.` sopravvivono alla morte? | Sì, come il punteggio |
| Quante logiche per elemento? | Una, con tutti gli avvii che servono |
| Gli eventi semplici restano? | No, vengono convertiti in logiche al salvataggio |
| Come si convertono oggetti con gli stessi eventi? | Una logica comune, con le differenze nei parametri |
| Logiche anche per nemici, piattaforme e ascensori? | Sì, nella fase 4, dopo motore ed editor |
| Come dare a un oggetto due azioni una dopo l'altra? | Il tasto azione accetta un ingresso: collegato, aspetta il tasto a metà percorso |
| Logiche condivise tra progetti? | No, ogni progetto ha le sue. Un progetto nuovo copia quelle del progetto di partenza |

---

*Ultimo aggiornamento: 24/12/2026*
