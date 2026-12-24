# Specifiche del videogioco Capitano Game

## Panoramica

**Capitano Game** è un platform game 2D side-scroller sviluppato in Python con la libreria **Arcade**.
Il protagonista, "Capitano", può muoversi orizzontalmente, saltare, correre, accovacciarsi e sparare proiettili.
I livelli sono descritti in file markdown e supportano scorrimento orizzontale, verticale o entrambi. Il motore è comune a più videogame: ognuno è un [progetto](#progetti).

## Tecnologie e dipendenze

- **Python 3.14** (interprete attuale: `C:\Users\rober\AppData\Local\Python\bin\python.exe`)
- **Arcade 3.3.3**
- **Pyglet 2.1.12** (dipendenza di Arcade, usata anche per display e input)
- **Pillow** (caricamento sprite sheet)
- **Windows**: supporto controller Xbox tramite XInput API via `ctypes`

## Struttura file rilevante

```
C:\Progetti\arcade\
├── game.py                 # Entry point del gioco
├── editor.py               # Entry point dell'editor
├── run.bat                 # Avvia il gioco
├── editor.bat              # Avvia l'editor
├── genera_exe.bat          # Genera l'eseguibile di un progetto
├── progetti/               # Un videogame per sottocartella (vedi Progetti)
│   └── test/
├── README.md               # Documentazione utente
├── spec/                   # Specifiche tecniche (questa cartella)
├── classes/
│   ├── __init__.py
│   ├── config.py           # Costanti, progetto aperto, caricamento/salvataggio dei livelli
│   ├── progetti.py         # Elenco e creazione dei progetti
│   ├── game_view.py        # Logica principale del gioco
│   ├── capitano.py         # Personaggio giocatore
│   ├── bullet_plasma.py    # Proiettile del capitano
│   ├── bullet_energy.py    # Proiettile nemico (UFO)
│   ├── ufo.py              # Nemico volante
│   ├── nemico_terrestre.py # Base comune dei nemici terrestri
│   ├── sergente.py         # Nemico terrestre
│   ├── sniper.py           # Nemico terrestre
│   ├── maresciallo.py      # Nemico terrestre
│   ├── carroarmato.py      # Nemico terrestre
│   ├── meteorite.py        # Pericolo che cade dall'alto
│   ├── trap_fire.py        # Trappola di fuoco
│   ├── anello.py           # Oggetto da raccogliere
│   ├── granata.py          # Granata del capitano
│   ├── geometria.py        # Visuale e collisioni con le piattaforme
│   ├── game_over_view.py   # Schermata di fine partita (game over o vittoria)
│   ├── oggetto.py          # Oggetto generico con eventi e azioni
│   ├── ascensore.py        # Piattaforma mobile
│   ├── piattaforma.py      # Piattaforma statica
│   ├── explosion.py        # Effetto esplosione
│   ├── background_parallax.py  # Sfondo parallasse
│   ├── xinput_reader.py    # Lettura controller Xbox
│   ├── editor_ui.py        # Tema grafico dell'editor
│   ├── map_view.py         # Mappa dei livelli nell'editor
│   ├── project_view.py     # Scelta del progetto all'avvio dell'editor
│   └── editor_view.py      # Vista dell'editor
```

## Progetti

Ogni sottocartella di `progetti/` che contiene un `settings.md` è un videogame:

```
progetti\test\
├── settings.md             # Parametri di sprite e gioco, elenco dei livelli
├── livelli/                # Un file per livello
├── sprites/                # Sprite sheet dei personaggi e degli oggetti
├── images/                 # Sfondi parallasse, immagini livelli
└── texture/                # Texture di piattaforme e sfondi
```

- Il codice in `classes/` è comune: personaggi, oggetti e comportamenti disponibili sono gli stessi per tutti i progetti. Grafica, parametri e livelli sono indipendenti.
- I percorsi in `settings.md` e nei livelli partono dalla cartella del progetto. Nelle specifiche, `settings.md`, `sprites/`, `images/` e `texture/` indicano sempre quelli del progetto aperto.
- Un parametro che manca in `settings.md` torna al valore predefinito del motore.

### Avvio

- `run.bat nome` o `python game.py --project nome` avviano un progetto. Senza nome parte l'ultimo aperto nell'editor (ricordato in `progetti/.ultimo`) o, se non c'è, il primo in ordine alfabetico. Si comincia dal [livello iniziale](#opzioni-globali) del progetto; `--level N` ne sceglie un altro per posizione nell'elenco (il primo è 0).
- `genera_exe.bat nome` crea `output\nome.exe`, che contiene solo quel progetto. Senza nome vale l'ultimo aperto nell'editor. Le sottocartelle di `sprites/`, come `backup`, restano fuori. I file dei livelli devono stare in `livelli/`.

### Elenco dei livelli

In fondo a `settings.md`, nell'ordine di gioco:

```markdown
# Levels settings

livelli/livello_1.md
livelli/livello_2.md
```

- Ogni file contiene una sola sezione `## level`. I `goto` degli [oggetti](#oggetti-con-eventi-e-azioni) usano il suo nome (`name`), che è unico nel progetto, maiuscole a parte, e non contiene virgole. L'ordine dell'elenco non conta.
- Al salvataggio l'editor dà a ogni file il nome del suo livello: `Città d'oro` diventa `livelli/citta_d_oro.md`.
- I livelli si [creano ed eliminano dall'editor](editor_spec.md#creare-ed-eliminare-livelli). Per copiarne uno a mano si duplica un file, gli si dà un `name` diverso e lo si scrive nell'elenco. Se un file manca, non è valido o ripete un nome, il progetto non si apre e il messaggio indica quale.
- I livelli scritti direttamente in `settings.md`, come in passato, vengono ancora letti; al primo salvataggio l'editor li sposta in `livelli/`.

## Meccaniche di gioco

### Fisica

- **Gravità**: `GRAVITY = 0.6`
- **Velocità salto**: `JUMP_SPEED = 14.0`
- **Velocità camminata**: `WALK_SPEED = 5.0` (da `settings.md`)
- **Velocità corsa**: `RUN_SPEED = 10.0` (da `settings.md`)
- Atterraggio su piattaforme quando il piede del personaggio le attraversa dall'alto verso il basso.
- **Muri**: il Capitano si ferma contro le piattaforme che incontra di lato. Quelle orizzontali si attraversano saltando dal basso; quelle più alte che larghe fermano anche la testa.
- **Vuoto**: chi esce dal fondo del livello muore. Il Capitano perde una vita, i nemici spariscono senza dare punti.
- Il personaggio non scivola: quando `change_x` viene azzerato, l'azione torna a `idle`.

### Personaggio

- Nome: **Capitano**
- Sprite sheet con animazioni: `idle`, `walk`, `run`, `jump`, `crouch`, `death` e varianti `_shot`.
- Dimensioni configurabili da `settings.md` (default `100×100`).
- **Accovacciarsi** (solo a terra) abbassa l'area colpibile a `crouch_height` pixel e dimezza la velocità di camminata: i proiettili di Carro armato, Maresciallo e Sergente in piedi passano sopra. Il Sergente e lo Sniper che lo vedono si accovacciano a loro volta e sparano basso: quei colpi si evitano saltando.
- **Granata**: segue una parabola ed esplode al primo contatto con piattaforme o nemici, colpendo tutti i nemici entro `radius`. Non ferisce il Capitano.
- Direzione gestita con `scale_x` positivo/negativo per evitare problemi di flip.

### Proiettili

- **Proiettile plasma** (Capitano): velocità `BULLET_SPEED`, direzione in base alla faccia del personaggio.
- **Proiettile energia** (UFO): velocità configurabile.
- I proiettili esplodono contro le piattaforme ([quelle distruttibili](#solidità-e-distruzione) possono rompersi) e vengono rimossi se escono dai limiti del livello.

### Nemici

- **Visuale**: nessun nemico vede attraverso le piattaforme, nemmeno quelle trasparenti.
- **UFO**: pattuglia il livello volando verso punti casuali raggiungibili senza urtare le piattaforme. Se il Capitano entra nel suo raggio visivo circolare (`view_radius`) lo insegue e gli spara finché lo vede, poi torna a pattugliare.
- **Carro armato**: pattuglia in orizzontale come il Sergente e spara quando vede il Capitano. Viene distrutto con un colpo.
- **Sniper**: si comporta come il Sergente, compresa la risposta al Capitano accovacciato. Vede più lontano (`view_range_x`), mira direttamente al Capitano anche in obliquo e i suoi proiettili sono più veloci, ma spara più di rado.
- **Maresciallo**: si comporta come il Sergente ma spara più spesso. Non ha le animazioni per accovacciarsi, quindi i suoi colpi passano sopra il Capitano accovacciato.
- **Meteorite**: cade dal punto in cui è posizionato ogni `interval` secondi, esplode sulle piattaforme e uccide al contatto. Se distrutto non ricompare fino al riavvio del livello.
- **TrapFire**: trappola a terra. Quando il Capitano ne raggiunge il centro in orizzontale, stando sulla trappola o saltandoci sopra a meno della sua altezza, l'animazione della fiamma parte e si ripete `cycles` volte; poi la trappola è di nuovo pronta.
  - Mentre la fiamma è alta uccide chiunque abbia il centro del corpo sulla trappola: il Capitano e i nemici, che però non la attivano. I nemici bruciati non danno punti. Scintille iniziali e fumo finale non fanno danni.
  - Con le impostazioni predefinite camminando si viene colpiti, correndo si riesce a superarla.
  - Non si può distruggere. Con `flipy` la griglia sta in alto e la fiamma scende.
- **Sergente**: NPC terrestre che pattuglia la piattaforma su cui è posizionato.
  - Davanti a una piattaforma all'altezza del corpo si gira, come davanti a un muro (vale per tutti i nemici terrestri).
  - Cammina avanti e indietro tra i bordi della piattaforma (o entro un range di fallback).
  - Quando avvista il Capitano in linea orizzontale (dentro il cono visivo davanti a sé), si ferma, si gira verso il bersaglio e spara proiettili nemici (`BulletEnergy`) ogni `shoot_interval`.
  - Se il Capitano lo colpisce con un proiettile, muore con animazione `death` ed esplosione.
  - Collisione corpo a corpo con il Sergente vivo uccide il Capitano.
- I proiettili e le granate del Capitano distruggono tutti i nemici con un'esplosione.

### Vite, punteggio e game over

- La partita inizia con `lives` vite (sezione `## GAME`). A ogni morte se ne perde una e il livello riparte; il punteggio resta.
- Ogni nemico distrutto e ogni anello raccolto vale i punti della proprietà `score` della sua sezione. I nemici ricreati al riavvio di un livello danno di nuovo punti.
- Finite le vite compare la schermata di game over, con quantità e punti per tipo di sprite e il totale. `Invio` o il pulsante `A` ricomincia dal livello iniziale, `Esc` chiude il gioco.
- L'azione `win` di un oggetto conclude la partita con la stessa schermata, intitolata "HAI VINTO!".

### Oggetti con eventi e azioni

Lo sprite `OGGETTO` ha un'immagine e, per ogni evento, l'azione che ne segue:

```markdown
SPRITE name:OGGETTO, x:900, y:120, image:sprites/porta_1x8.png, hitcapitano:goto Livello 2, hitbullet:explosion 150
```

- `image`: file di `sprites/`, `texture/` o `images/`. Se il nome finisce con `_RxC` (righe e colonne) l'oggetto è animato, a `fps` fotogrammi al secondo (sezione `## OGGETTO`, default 12). Con `animation:event` resta invece fermo sul primo fotogramma: al primo evento si anima una volta, si ferma sull'ultimo e solo allora parte l'azione, anche se intanto il Capitano si è allontanato. Serve per esempio per una porta che si apre. Gli eventi successivi, durante l'animazione, vengono ignorati.
- Senza immagine è una zona invisibile di 100x100 pixel, che reagisce agli stessi eventi.
- Senza `width` e `height` vale la dimensione dell'immagine, o del suo fotogramma.
- Un oggetto non è solido: non regge e non blocca. Il Capitano e i nemici gli passano davanti, se non si cambia il suo [piano](#piani-di-disegno).

| Evento | Quando |
|--------|--------|
| `hitcapitano` | Il Capitano lo tocca |
| `hitnpc` | Lo tocca un nemico terrestre o un UFO |
| `hitbullet` | Lo colpisce il Capitano, con un proiettile o una granata. Senza questo evento i proiettili lo attraversano; quelli dei nemici lo attraversano sempre |
| `action` | Il Capitano lo tocca e si preme il [tasto azione](#tasto-azione) |

| Azione | Effetto |
|--------|---------|
| `goto Nome` | Porta al livello con quel nome. Senza nome, `goto` è da collegare. Se il livello manca o non esiste non succede nulla e viene segnalato in console |
| `explosion` | L'oggetto esplode e sparisce, fino al riavvio del livello |
| `explosion R` | In più colpisce tutto ciò che si trova entro `R` pixel: il Capitano, i nemici, le piattaforme distruttibili e gli altri oggetti con `hitbullet`, che possono esplodere a catena |
| `win` | La partita è vinta |
| `open` | L'oggetto si apre: se ha più fotogrammi si anima una volta e resta sull'ultimo, anche senza `animation:event`. Finché è chiuso, `hitcapitano` non ha effetto |

- I nemici uccisi da un'esplosione danno punti solo se l'ha causata il Capitano, non un NPC.
- `goto` e `win` non hanno effetto se nello stesso momento il Capitano muore.
- Un'azione scritta male impedisce di aprire il progetto, con un messaggio che indica il file.
- Il **portale** è un oggetto con l'immagine `sprite_portal` e `hitcapitano:goto Nome`.
- I progetti precedenti, con gli `id` numerici dei livelli e gli sprite `PORTAL`, vengono ancora letti: un livello senza nome si chiama "Livello" seguito dal suo `id`. Al primo salvataggio l'editor li riscrive nel formato nuovo.

#### Tasto azione

`SPRITE name:OGGETTO, x:900, y:120, image:sprites/porta_1x8.png, action:open, hitcapitano:goto Livello 2, actionlabel:Apri`

- Quando il Capitano tocca un oggetto con `action`, sopra la sua testa compaiono il tasto da premere (`E`, oppure `X` se si sta usando il controller) e il testo dell'azione. Tra più oggetti vale il più vicino.
- `actionlabel` è il testo, al massimo 24 caratteri senza virgole. Se manca: "Apri" per `open`, "Entra" per `goto`, "Fai esplodere" per `explosion`, "Usa" per `win`.
- L'avviso non compare se il tasto non avrebbe effetto: oggetto già aperto, animazione in corso, `goto` da collegare.
- Il tasto agisce una volta per pressione. Premuto lontano dagli oggetti non fa nulla.
- Una porta aperta resta aperta fino al riavvio del livello. Nell'esempio, il Capitano la apre con il tasto e passa al Livello 2 appena la tocca da aperta.

### Sfondi

Tre modalità supportate per livello:

1. **parallax**: sfondo a più strati con velocità diverse.
2. **image**: immagine fissa ripetuta orizzontalmente.
3. **texture**: pattern ripetuto in tiling su tutto il livello.


## Controlli

### Tastiera

| Tasto | Azione |
|-------|--------|
| `←` / `→` oppure `A` / `D` | Movimento sinistra/destra |
| `Shift` | Corsa |
| `Spazio` / `W` | Salto |
| `↓` / `S` | Accovacciarsi |
| `Z` / `X` / `Ctrl` | Sparo |
| `G` / `C` | Granata |
| `E` | Azione sull'oggetto toccato, se disponibile |
| `0` | Attiva/disattiva la modalità debug |
| `Esc` | Chiudi gioco |

### Controller Xbox

| Input | Azione |
|-------|--------|
| Stick sinistro orizzontale | Movimento |
| `A` | Salto |
| Stick sinistro giù | Accovacciarsi |
| `RT` (grilletto) oppure `RB` (dorsale) | Sparo |
| `B` | Granata |
| `X` | Azione sull'oggetto toccato, se disponibile |
| Stick oltre soglia | Corsa automatica |


## Sistema dei livelli

### File di un livello

Ogni livello è descritto da una sezione `## level` con:

```markdown
## level
name: Torre
lenght: 1920          # larghezza del livello (nome legacy "lenght")
height: 4000          # altezza del livello
backgroundtype: texture
backgroundtexture: texture/brick1.png
texturewidth: 200     # dimensioni di ogni ripetizione della texture di sfondo
textureheight: 200    # (facoltative: se mancano valgono quelle dell'immagine)

SPRITE name:CAPITANO, x:960.0, y:90.0, width:100.0, height:100.0
SPRITE name:OGGETTO, x:960.0, y:3900.0, width:80.0, height:80.0, image:sprites/sprite_portal_1x9.png, hitcapitano:goto Livello 2

PIATTAFORMA x:960.0, y:20.0, width:1920.0, height:40.0, color:BLUE
```

**Note sulle dimensioni e sul fullscreen:**
- Il gioco e l'editor caricano esattamente le stesse chiavi `lenght`
  (larghezza) e `height` (altezza) dal livello.
- La camera del gioco usa questi valori per limitare lo scrolling e posizionare
  il bordo del livello, mentre l'editor usa gli stessi valori per disegnare la
  griglia e il bordo rosso.
- In fullscreen il gioco calcola la camera e disegna lo sfondo usando le
  **dimensioni effettive** della finestra (`window.width` / `window.height`),
  non le costanti `WINDOW_WIDTH` / `WINDOW_HEIGHT`. Questo evita che lo scaling
  DPI di Windows faccia apparire il livello più stretto o più largo del reale.
- `game.py` e `editor.py` chiamano `SetProcessDPIAware()` su Windows prima di
  creare la finestra, così i pixel logici coincidono con i pixel fisici.
- Le dimensioni possono essere modificate anche dall'editor con il tasto `L`
  (Proprietà livello); al salvataggio vengono scritte nel file del livello.

### Sprite supportati

Per `CAPITANO`, `SERGENTE`, `SNIPER`, `MARESCIALLO` e `CARROARMATO` la `y` indica i piedi, per `TRAPFIRE` la base; per gli altri il centro.

- `CAPITANO` — posizione iniziale del giocatore.
- `OGGETTO` — oggetto generico [con eventi e azioni](#oggetti-con-eventi-e-azioni), portali compresi.
- `UFO` — nemico volante.
- `SERGENTE` — NPC nemico terrestre che pattuglia e spara.
- `SNIPER` — nemico terrestre che pattuglia e spara da lontano.
- `MARESCIALLO` — nemico terrestre che pattuglia e spara con cadenza rapida.
- `CARROARMATO` — nemico terrestre che pattuglia e spara.
- `METEORITE` — cade a ripetizione dal punto indicato.
- `TRAPFIRE` — trappola di fuoco, attivata dal passaggio del Capitano.
- `ANELLO` — oggetto da raccogliere per ottenere punti.

### Flip

`flipx:true` e `flipy:true` riflettono uno sprite, o la texture di una piattaforma o di un ascensore, in orizzontale e in verticale. Se mancano non c'è riflessione.

`SPRITE name:SERGENTE, x:3450.0, y:550.0, flipx:true`

- Gli sprite dei personaggi sono disegnati rivolti a destra: con `flipx` guardano a sinistra. Il verso è quello iniziale: i nemici terrestri cominciano a pattugliare nella direzione in cui guardano, poi si girano come sempre. L'UFO fa il primo volo da quel lato, se c'è spazio.
- Il Capitano inizia il livello nel verso indicato, anche dopo aver perso una vita.
- `flipy` capovolge il disegno e l'area colpibile, senza cambiare la fisica: un personaggio capovolto resta appoggiato alla piattaforma. I nemici terrestri sparano dalla quota dell'arma capovolta.
- Sulle piattaforme il flip riguarda ogni ripetizione della texture; senza texture non ha effetto.

### Comportamento degli NPC

`SPRITE name:SNIPER, x:2370.0, y:500.0, behavior:guard, guardinterval:2.0`

Vale per `SERGENTE`, `SNIPER`, `MARESCIALLO` e `CARROARMATO`:

- `behavior:patrol` (predefinito, si può omettere): cammina avanti e indietro sulla piattaforma e, quando vede il Capitano, si ferma e spara.
- `behavior:guard`: sta fermo e si gira ogni `guardinterval` secondi, partendo dal verso indicato da `flipx`. Appena vede il Capitano passa a `patrol`, e ci resta fino al riavvio del livello.
- `guardinterval`: se manca vale `guard_interval` della sezione dell'NPC (per esempio `## SNIPER`), altrimenti 3 secondi.

### Piattaforme

- `x`, `y`: coordinate del centro (per le piattaforme `y` indica il bordo superiore).
- `width`, `height`: dimensioni.
- `color`: nome colore Arcade o `TRANSPARENT`. Se `color` e `texture` sono entrambi
  presenti, la texture ha la priorità e il colore viene ignorato nel rendering.
- `texture`: percorso relativo dell'immagine da usare come texture in tiling
  (es. `texture/brick1.png` o semplicemente `brick1.jpg`: il nome viene cercato
  in `texture/`, `images/` e `sprites/`). La texture viene
  ripetuta per coprire l'intera piattaforma.
- `texturewidth` / `textureheight`: dimensioni in pixel di ogni tile della texture nel
  mondo di gioco. Se omessi vengono usate le dimensioni native dell'immagine.
  Esempio: `PIATTAFORMA x:100, y:50, width:400, height:40, color:GRAY, texture:brick2.jpg, texturewidth=50, textureheight=50`.
  Il separatore chiave/valore può essere `:` oppure `=`. I vecchi nomi `texturex` e
  `texturey` vengono ancora letti; l'editor salva sempre quelli nuovi.
- `platform`, `destructible`, `hits`: vedi sotto.

#### Piani di disegno

`layer` indica il piano di qualsiasi elemento, `SPRITE`, `PIATTAFORMA` o `ASCENSORE`:

- `back`, secondo piano: predefinito per piattaforme, ascensori e oggetti;
- `middle`, piano centrale: predefinito per il Capitano, i nemici, le trappole, gli anelli e i meteoriti;
- `front`, primo piano.

Nello stesso piano, dal fondo: piattaforme, oggetti, trappole, Capitano, UFO, nemici terrestri, anelli, meteoriti. Proiettili e granate stanno tra il piano centrale e il primo, le esplosioni davanti a tutto. Per esempio, un nemico dietro a una porta davanti a cui passa il Capitano: nemico e porta in secondo piano non bastano, perché il nemico vi sta davanti; serve la porta nel piano centrale e il nemico in secondo.

Cambia solo il disegno: contatti, solidità ed eventi restano gli stessi.

#### Dimensioni

`width` e `height` di uno `SPRITE` valgono per tutti, Capitano compreso, e solo in quel livello. Per il Capitano e i nemici terrestri cambiano in proporzione anche l'altezza dello sparo, quella da accovacciato e le esplosioni; velocità, salto, portata della vista e proiettili restano gli stessi. Un nemico molto più grande del normale può quindi sparare sopra la testa del Capitano.

#### Solidità e distruzione

`PIATTAFORMA x:900, y:210, width:80, height:160, color:GRAY, destructible:true, hits:3`

- `platform` (predefinito `true`): con `platform:false` è solo una decorazione. Si disegna, ma non regge, non blocca, non ferma proiettili e meteoriti e non copre la visuale.
- `destructible` (predefinito `false`): con `true` il Capitano può distruggerla.
- `hits` (predefinito 1): colpi necessari. Vale solo se è distruttibile; a ogni colpo si scurisce.

Le due proprietà sono indipendenti e valgono anche per gli ascensori:

| `platform` | `destructible` | Uso |
|---|---|---|
| `true` | `false` | Piattaforma normale |
| `true` | `true` | Muro o cassa da abbattere, ponte che crolla |
| `false` | `false` | Decorazione |
| `false` | `true` | Decorazione che si rompe |

- Contano i proiettili del Capitano e le sue granate: ogni granata vale un colpo per tutto ciò che è entro `radius`. I colpi dei nemici, i meteoriti e le trappole non la danneggiano.
- Quando si rompe chi ci stava sopra cade, la visuale si libera e gli UFO possono passare. Trappole, oggetti e anelli restano dove sono. Non dà punti e torna intera al riavvio del livello.
- I proiettili attraversano le decorazioni distruttibili: ognuno conta un colpo. Le granate esplodono solo contro piattaforme solide e nemici.
- Un ascensore con `platform:false` si muove senza trasportare nessuno e senza guida.

### Ascensori

`ASCENSORE x:300, y:175, endx:300, endy:715, speed:2, width:200, height:20, color:GRAY`

Piattaforma mobile: accetta le stesse proprietà delle piattaforme, più:

- `x`, `y`: partenza; `endx`, `endy`: arrivo (centro del bordo superiore). Il percorso è una linea retta.
- `speed`: pixel per frame a 60 FPS (se manca, 2).

Comportamento:

- Fa la spola tra i due capolinea, con una sosta di 2 secondi a ciascuno. Una guida disegnata sullo sfondo mostra il percorso.
- Trasporta il Capitano e i nemici terrestri che ci stanno sopra; da fermi o in movimento si può camminare, saltare e sparare. Un ascensore che sale a più di circa 13 pixel per frame è più veloce del salto (14): da lì non ci si stacca.
- **NPC**: un nemico terrestre che passa dove ferma un ascensore, in mezzo alla sua piattaforma o accanto al bordo, decide una volta su due di prenderlo: lo aspetta, sale, viaggia fermo e scende sulla piattaforma dell'altro capolinea, che poi pattuglia. L'ascensore non riparte mentre un NPC sta salendo o scendendo. Se vede il Capitano si ferma e spara, come sempre.
- Perché un NPC lo usi, a quel capolinea l'ascensore deve essere alla stessa quota della piattaforma (entro 2 pixel), a non più di 40 pixel dal bordo, e largo almeno quanto l'NPC.
- Come le altre piattaforme ferma proiettili e visuale, e gli UFO lo evitano.

### Opzioni globali

Nella sezione `## GAME` di `settings.md`:

```markdown
## GAME
start_level: Livello 2
show_legend: true
lives: 3
```

- `start_level`: nome del livello da cui parte il gioco. Se manca, o se il livello non esiste, si parte dal primo dell'elenco. Si sceglie anche dall'editor.

- `show_legend`: attiva/disattiva la legenda controlli in alto a sinistra durante il gioco (default `true`).
- `lives`: vite a inizio partita (default 3).

Proprietà aggiuntive delle sezioni degli sprite:

| Sezione | Proprietà |
|---------|-----------|
| `## CAPITANO` | `crouch_height`: altezza dell'area colpibile da accovacciato |
| `## UFO` | `view_radius`: raggio visivo; `vertical_speed`: velocità verticale in inseguimento; `score` |
| `## SERGENTE`, `## SNIPER`, `## MARESCIALLO`, `## CARROARMATO` | `shoot_height`: altezza dello sparo dai piedi; `crouch_shoot_height`: altezza da accovacciato (solo Sergente e Sniper); `score`; le altre come per il Sergente qui sotto |
| `## METEORITE` | `speed`: velocità di caduta; `interval`: secondi tra due cadute; `score` |
| `## ANELLO` | `score` |
| `## TRAPFIRE` | `cycles`: animazioni complete a ogni attivazione (default 3); `fps`: fotogrammi al secondo (default 15); `width`, `height` |
| `## GRANATA` | `speed`, `lift`: velocità orizzontale e verticale; `radius`: raggio dell'esplosione; `interval`: secondi tra due lanci |

Nella sezione `## SERGENTE` di `settings.md`:

```markdown
## SERGENTE
width:100
height:100
speed:2
patrol_range:300
shoot_interval:1.5
bullet_speed:7
view_range_x:600
view_range_y:80
view_angle:40
shoot_height:65
crouch_shoot_height:30
score:150
```

- `width`, `height`: dimensioni di default.
- `speed`: velocità di pattugliamento.
- `patrol_range`: range orizzontale di fallback quando non è sopra una piattaforma.
- `shoot_interval`: tempo tra due colpi.
- `bullet_speed`: velocità del proiettile.
- `view_range_x`: lunghezza del cono visivo.
- `view_angle`: ampiezza del cono in gradi. Alle spalle il nemico non vede.
- `view_range_y`: altezza massima del cono sopra e sotto gli occhi.


## Camera

- La camera segue il giocatore con **smoothing** (lerp adattivo al framerate).
- Le coordinate vengono arrotondate a interi prima del disegno per ridurre il flickering, specialmente nello scrolling verticale.
- La camera è limitata ai bordi del livello corrente.

## HUD (Head-Up Display)

L'HUD viene disegnato in coordinate schermo tramite `ViewportProjector` per essere corretto anche in fullscreen.

### Elementi HUD

1. **Legenda controlli** — in alto a sinistra, box grigio scuro/nero opaco con testo bianco. Toggle via `settings.md` (`show_legend`).
2. **Info livello/FPS** — solo in modalità debug, in basso a sinistra, sfondo nero, testo giallo: `FPS | LIV (id) | WIN | LV | POS`.
3. **Vite e punteggio** — in alto a destra.

### Modalità debug

Il tasto `0` la attiva e disattiva; all'avvio è spenta. Mostra:

- la barra con FPS, livello, dimensioni e posizione;
- in **giallo** l'area di avvistamento dei nemici (cono frontale per i nemici terrestri, cerchio per l'UFO) e, se il Capitano è nell'area, un vettore verso di lui. Se una piattaforma lo copre il vettore si ferma lì;
- in **rosso** le hitbox di personaggi, proiettili, oggetti e piattaforme.

## Hot-reload

`settings.md` e i file dei livelli vengono controllati una volta al secondo. Se uno viene modificato:

- I file vengono prima validati: se contengono errori il gioco continua con la configurazione precedente e segnala il problema in console.
- `LEVELS` e `SPRITES` vengono ricaricati.
- Le costanti derivate (velocità, `SHOW_LEGEND`, ecc.) vengono aggiornate.
- Il livello corrente viene ricreato (sfondo, piattaforme, oggetti e nemici, che ripartono dalla posizione iniziale); il giocatore resta dove si trova.

## Costanti principali

| Costante | Valore default | Descrizione |
|----------|---------------|-------------|
| `WINDOW_WIDTH` | 1920 | Larghezza finestra di gioco |
| `WINDOW_HEIGHT` | 1080 | Altezza finestra di gioco |
| `GROUND_Y` | 250 | Quota iniziale del Capitano se il livello non lo contiene |
| `GRAVITY` | 0.6 | Gravità |
| `JUMP_SPEED` | 14.0 | Impulso salto |
| `WALK_SPEED` | 5.0 | Velocità camminata |
| `RUN_SPEED` | 10.0 | Velocità corsa |
| `BULLET_SPEED` | 20.0 | Velocità proiettile plasma |
| `SERGENTE_SPEED` | 2.0 | Velocità pattugliamento Sergente |
| `SERGENTE_PATROL_RANGE` | 300.0 | Range di fallback del Sergente |
| `SERGENTE_SHOOT_INTERVAL` | 1.5 | Intervallo di sparo del Sergente |
| `SERGENTE_BULLET_SPEED` | 7.0 | Velocità proiettile del Sergente |
| `SERGENTE_VIEW_RANGE_X` | 600.0 | Distanza di avvistamento del Sergente |
| `SERGENTE_VIEW_RANGE_Y` | 80.0 | Tolleranza verticale di avvistamento del Sergente |

## Note e vincoli

- Il gioco si avvia in **fullscreen** (`fullscreen=True` in `game.py`).
- L'HUD deve usare `ViewportProjector` invece di un semplice reset della `view_matrix` per essere corretto su schermi con risoluzione diversa da `WINDOW_HEIGHT`.
- Il personaggio viene posizionato inizialmente dove indicato dallo sprite `CAPITANO` nel livello; se manca, viene usato il centro della finestra a `GROUND_Y`.

