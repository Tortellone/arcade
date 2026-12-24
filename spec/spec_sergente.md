# Specifica Requisiti: Sergente NPC Module

## 1. Panoramica del Modulo (Overview)

* **ID Requisito:** SPEC-SERGEANT-001
* **Obiettivo:** Definire l'architettura e il comportamento della classe `Sergente`, un **NPC nemico** che pattuglia una piattaforma e spara al Capitano quando lo avvista in linea orizzontale.
* **Paradigma:** Spec-Driven Development (SDD)

---

## 2. Asset sprite

Il Sergente utilizza sprite sheet con lo stesso pattern del Capitano, tutti nella cartella `sprites/`:

| Azione | File | Dimensioni | Frame |
| :--- | :--- | :--- | :--- |
| `idle` | `sprite_sergente_idle_1x10.png` | 1x10 | 10 |
| `idle_shot` | `sprite_sergente_idle_shot_1x5.png` | 1x5 | 5 |
| `walk` | `sprite_sergente_walk_1x10.png` | 1x10 | 10 |
| `walk_shot` | `sprite_sergente_walk_shot_1x10.png` | 1x10 | 10 |
| `run` | `sprite_sergente_run_1x10.png` | 1x10 | 10 |
| `run_shot` | `sprite_sergente_run_shot_1x10.png` | 1x10 | 10 |
| `jump` | `sprite_sergente_jump_1x10.png` | 1x10 | 10 |
| `jump_shot` | `sprite_sergente_jump_shot_1x10.png` | 1x10 | 10 |
| `crouch` | `sprite_sergente_crouch_1x10.png` | 1x10 | 10 |
| `crouch_shot` | `sprite_sergente_crouch_shot_1x5.png` | 1x5 | 5 |
| `death` | `sprite_sergente_death_1x10.png` | 1x10 | 10 |

---

## 3. Requisiti funzionali

### REQ-01: Caricamento animazioni
La classe `Sergente` deve caricare tutti gli sprite sheet sopra elencati e riprodurli in loop. La velocità di animazione segue le costanti globali (`IDLE_FPS`, `WALK_FPS`, `RUN_FPS`, `JUMP_FPS`, `CROUCH_FPS`, `SHOOT_FPS`) o valori sovrascritti da `settings.md`.

### REQ-02: Posizionamento e dimensioni
* Posizione iniziale definita dallo sprite `SERGENTE` in `settings.md`.
* Dimensioni configurabili tramite la sezione `## SERGENTE` in `settings.md` (`width`, `height`).
* Default: 100x100 pixel.

### REQ-03: Fisica base
* Gravità `GRAVITY` applicata a `change_y`.
* Atterraggio sulle piattaforme come per il Capitano (se cade nel vuoto sparisce): il piede del Sergente deve attraversare la superficie superiore dall'alto verso il basso.
* Il Sergente non viene controllato dal giocatore.

### REQ-04: Pattugliamento (PATROL)
* Il Sergente cammina avanti e indietro sulla piattaforma su cui è posizionato.
* I limiti di patrol sono determinati dai bordi sinistro e destro della piattaforma di appartenenza.
* Se non è sopra una piattaforma, usa un range orizzontale centrato sulla posizione iniziale (`patrol_range`).
* Se incontra una piattaforma all'altezza del corpo la tratta come un muro e inverte la direzione.
* Velocità di patrol configurabile (`speed`).
* Comincia a camminare nella direzione in cui guarda: destra, o sinistra se nel livello ha `flipx:true`.
* All'inversione di direzione, il Sergente si gira (`scale_x` positivo/negativo).

### REQ-04b: Guardia (GUARD)
* Con `behavior:guard` nel livello il Sergente sta fermo e si gira ogni `guardinterval` secondi.
* Quando avvista il Capitano passa al pattugliamento (REQ-04) fino al riavvio del livello.

### REQ-05: Avvistamento e sparo
* Il Sergente "vede" il Capitano se:
  * è davanti a lui, entro `view_range_x`;
  * è dentro il cono che parte dagli occhi (`shoot_height`), ampio `view_angle` gradi;
  * la differenza verticale dagli occhi è entro `view_range_y`;
  * nessuna piattaforma copre la visuale.
* Quando avvista il Capitano:
  * si ferma o rallenta;
  * si gira verso il Capitano;
  * entra in stato di sparo (`idle_shot` o `walk_shot`) per `SHOOT_DURATION`;
  * emette un proiettile nemico (`BulletEnergy`) ogni `shoot_interval` secondi, diretto orizzontalmente verso il Capitano.
* Il proiettile ha velocità `bullet_speed`, parte a `shoot_height` pixel dai piedi ed esplode contro le piattaforme. Un nemico terrestre con `aims_at_target = True` (lo Sniper) spara invece verso il Capitano, anche in obliquo.

### REQ-05b: Risposta al Capitano accovacciato
* Se il Sergente vede il Capitano accovacciato, si accovaccia anche lui (`crouch`, `crouch_shot`) e spara da `crouch_shoot_height` pixel dai piedi, così il colpo raggiunge il Capitano.
* Si rialza appena il Capitano si rialza o esce dalla visuale.
* Da accovacciato la sua area colpibile segue la sagoma abbassata; gli occhi restano a `shoot_height`, quindi il cono visivo non cambia.
* Il comportamento vale per ogni nemico terrestre che ha le animazioni `crouch` e `crouch_shot`. Oltre al Sergente le ha lo Sniper; Maresciallo e Carro armato no.

### REQ-06: Morte
* Il Sergente muore se colpito da un proiettile del Capitano.
* Alla morte: `is_dead = True`, azione `death`, `change_x = change_y = 0`.
* Dopo la fine dell'animazione di morte, il Sergente viene rimosso dalla lista.

### REQ-07: Collisione corpo a corpo
* Se il Capitano collide con il Sergente, il Capitano muore (come per l'UFO).

---

## 4. Configurazione in `settings.md`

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

* `width`, `height`: dimensioni di default.
* `speed`: velocità di pattugliamento (pixel/frame).
* `patrol_range`: range orizzontale di fallback quando il Sergente non è sopra una piattaforma.
* `shoot_interval`: tempo minimo tra un colpo e l'altro.
* `bullet_speed`: velocità del proiettile.
* `view_range_x`: lunghezza del cono visivo.
* `view_range_y`: altezza massima del cono sopra e sotto gli occhi.
* `view_angle`: ampiezza del cono in gradi.
* `shoot_height`: altezza dello sparo dai piedi.
* `crouch_shoot_height`: altezza dello sparo da accovacciato.
* `score`: punti assegnati alla distruzione.

---

## 5. Editor

* Tool dedicato `sergente` (scelta rapida tastiera `6`).
* Il Sergente è posizionabile con un clic nell'area livello.
* Pannello proprietà mostra: `Name`, `X`, `Y`, `Width`, `Height`.
* Texture preview se disponibile, altrimenti cerchio colorato con etichetta `SERGENTE`.

---

## 6. Tracciabilità

| Requisito ID | Componente | Test Associato | Stato |
| :--- | :--- | :--- | :--- |
| REQ-01 | `_load_textures()` | caricamento sprite sergente | Draft |
| REQ-02 | `__init__()` | dimensioni da `settings.md` | Draft |
| REQ-03 | `handle_platforms()` | atterraggio piattaforme | Draft |
| REQ-04 | `ai()` / `patrol()` | pattugliamento su piattaforma | Draft |
| REQ-05 | `ai()` / `maybe_shoot()` | avvistamento e sparo | Draft |
| REQ-05b | `ai()` / `set_crouching()` | risposta al Capitano accovacciato | Draft |
| REQ-06 | `die()` / `update()` | animazione morte e rimozione | Draft |
| REQ-07 | `game_view.py` | collisione corpo a corpo | Draft |
