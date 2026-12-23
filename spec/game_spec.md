# Specifiche del videogioco Capitano Game

## Panoramica

**Capitano Game** è un platform game 2D side-scroller sviluppato in Python con la libreria **Arcade**.
Il protagonista, "Capitano", può muoversi orizzontalmente, saltare, correre, accovacciarsi e sparare proiettili.
I livelli sono descritti in un file di configurazione markdown (`settings.md`) e supportano scorrimento orizzontale, verticale o entrambi.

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
├── settings.md             # Definizione livelli, sprite e opzioni di gioco
├── README.md               # Documentazione utente
├── spec/                   # Specifiche tecniche (questa cartella)
├── classes/
│   ├── __init__.py
│   ├── config.py           # Costanti, caricamento/salvataggio settings.md
│   ├── game_view.py        # Logica principale del gioco
│   ├── capitano.py         # Personaggio giocatore
│   ├── bullet_plasma.py    # Proiettile del capitano
│   ├── bullet_energy.py    # Proiettile nemico (UFO)
│   ├── ufo.py              # Nemico volante
│   ├── portal.py           # Portale per cambio livello
│   ├── piattaforma.py      # Piattaforma statica
│   ├── explosion.py        # Effetto esplosione
│   ├── background_parallax.py  # Sfondo parallasse
│   ├── xinput_reader.py    # Lettura controller Xbox
│   └── editor_view.py      # Vista dell'editor
├── sprites/                # Sprite sheet del capitano, UFO, portale, proiettili
└── images/                 # Sfondi parallasse, texture, immagini livelli
```

## Meccaniche di gioco

### Fisica

- **Gravità**: `GRAVITY = 0.6`
- **Velocità salto**: `JUMP_SPEED = 14.0`
- **Velocità camminata**: `WALK_SPEED = 5.0` (da `settings.md`)
- **Velocità corsa**: `RUN_SPEED = 10.0` (da `settings.md`)
- Atterraggio su piattaforme quando il piede del personaggio le attraversa dall'alto verso il basso.
- Il personaggio non scivola: quando `change_x` viene azzerato, l'azione torna a `idle`.

### Personaggio

- Nome: **Capitano**
- Sprite sheet con animazioni: `idle`, `walk`, `run`, `jump`, `crouch`, `death` e varianti `_shot`.
- Dimensioni configurabili da `settings.md` (default `100×100`).
- Direzione gestita con `scale_x` positivo/negativo per evitare problemi di flip.

### Proiettili

- **Proiettile plasma** (Capitano): velocità `BULLET_SPEED`, direzione in base alla faccia del personaggio.
- **Proiettile energia** (UFO): velocità configurabile.
- I proiettili vengono rimossi se escono dai limiti del livello.

### Nemici

- **UFO**: nemico volante con AI che insegue il giocatore e spara a intervalli regolari.
- **Sergente**: NPC terrestre che pattuglia la piattaforma su cui è posizionato.
  - Cammina avanti e indietro tra i bordi della piattaforma (o entro un range di fallback).
  - Quando avvista il Capitano in linea orizzontale (entro `view_range_x` e `view_range_y`), si ferma, si gira verso il bersaglio e spara proiettili nemici (`BulletEnergy`) ogni `shoot_interval`.
  - Se il Capitano lo colpisce con un proiettile, muore con animazione `death` ed esplosione.
  - Collisione corpo a corpo con il Sergente vivo uccide il Capitano.
- I proiettili del Capitano distruggono sia gli UFO che i Sergenti con un'esplosione.

### Portali

- Sprite `PORTAL` con attributo `goto` / `extra` che indica il livello di destinazione (1-based).
- Al contatto, il giocatore viene teletrasportato al livello indicato.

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
| `Z` / `X` | Sparo |
| `Esc` | Chiudi gioco |

### Controller Xbox

| Input | Azione |
|-------|--------|
| Stick sinistro orizzontale | Movimento |
| `A` | Salto |
| Stick sinistro giù | Accovacciarsi |
| `RT` (Right Shoulder) | Sparo |
| Stick oltre soglia | Corsa automatica |


## Sistema dei livelli

### Configurazione in `settings.md`

Ogni livello è descritto da una sezione `## level` con:

```markdown
## level
id=1
lenght: 1920          # larghezza del livello (nome legacy "lenght")
height: 4000          # altezza del livello
backgroundtype: texture
backgroundtexture: images\brick1.png

SPRITE name:CAPITANO, x:960.0, y:90.0, width:100.0, height:100.0
SPRITE name:PORTAL, x:960.0, y:3900.0, width:80.0, height:80.0, goto:2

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
  (Proprietà livello); al salvataggio vengono scritte in `settings.md`.

### Sprite supportati

- `CAPITANO` — posizione iniziale del giocatore.
- `PORTAL` — portale con `goto:N` per il livello N.
- `UFO` — nemico volante.
- `SERGENTE` — NPC nemico terrestre che pattuglia e spara.

### Piattaforme

- `x`, `y`: coordinate del centro (per le piattaforme `y` indica il bordo superiore).
- `width`, `height`: dimensioni.
- `color`: nome colore Arcade o `TRANSPARENT`. Se `color` e `texture` sono entrambi
  presenti, la texture ha la priorità e il colore viene ignorato nel rendering.
- `texture`: percorso relativo dell'immagine da usare come texture in tiling
  (es. `images/brick1.png` o semplicemente `brick1.jpg`). La texture viene
  ripetuta per coprire l'intera piattaforma.
- `texturex` / `texturey`: dimensioni in pixel di ogni tile della texture nel
  mondo di gioco. Se omessi vengono usate le dimensioni native dell'immagine.
  Esempio: `PIATTAFORMA x:100, y:50, width:400, height:40, color:GRAY, texture:brick2.jpg, texturex=50, texturey=50`.
  Il separatore chiave/valore può essere `:` oppure `=`.

### Opzioni globali

Nella sezione `## GAME` di `settings.md`:

```markdown
## GAME
show_legend: true
```

- `show_legend`: attiva/disattiva la legenda controlli in alto a sinistra durante il gioco (default `true`).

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
```

- `width`, `height`: dimensioni di default.
- `speed`: velocità di pattugliamento.
- `patrol_range`: range orizzontale di fallback quando non è sopra una piattaforma.
- `shoot_interval`: tempo tra due colpi.
- `bullet_speed`: velocità del proiettile.
- `view_range_x`: distanza massima di avvistamento orizzontale.
- `view_range_y`: tolleranza verticale di avvistamento.


## Camera

- La camera segue il giocatore con **smoothing** (lerp adattivo al framerate).
- Le coordinate vengono arrotondate a interi prima del disegno per ridurre il flickering, specialmente nello scrolling verticale.
- La camera è limitata ai bordi del livello corrente.

## HUD (Head-Up Display)

L'HUD viene disegnato in coordinate schermo tramite `ViewportProjector` per essere corretto anche in fullscreen.

### Elementi HUD

1. **Legenda controlli** — in alto a sinistra, box grigio scuro/nero opaco con testo bianco. Toggle via `settings.md` (`show_legend`).
2. **Info livello/FPS** — in basso a sinistra, sfondo nero, testo giallo: `FPS | LIV | LAR | ALT | POS`.

## Hot-reload

Il file `settings.md` viene controllato una volta al secondo. Se viene modificato:

- `LEVELS` e `SPRITES` vengono ricaricati.
- Le costanti derivate (velocità, `SHOW_LEGEND`, ecc.) vengono aggiornate.
- Lo sfondo del livello corrente viene ricaricato.

## Costanti principali

| Costante | Valore default | Descrizione |
|----------|---------------|-------------|
| `WINDOW_WIDTH` | 1920 | Larghezza finestra di gioco |
| `WINDOW_HEIGHT` | 1080 | Altezza finestra di gioco |
| `GROUND_Y` | 250 | Quota terreno di fallback |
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

