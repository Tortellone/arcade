# Specifica Requisiti: UFO Sprite Module

## 1. Panoramica del Modulo (Overview)
* **ID Requisito:** SPEC-UFO-001
* **Obiettivo:** Definire l'architettura e il comportamento della classe `UFO` per la gestione, l'animazione e l'intelligenza artificiale (AI) del nemico UFO nel gioco.
* **Paradigma:** Spec-Driven Development (SDD)

---

## 2. Requisiti Funzionali (Requirements)

### REQ-01: Caricamento e Gestione Sprite Sheet
* **Sorgente Asset:** `sprites/sprite_ufo_4x5.png`
* **Dimensioni Frame:** $96 \times 96$ pixel per ciascun frame.
* **Layout Grid:** 5 righe e 4 colonne ($5 \times 4 = 20$ frame totali).
* **Indicizzazione:** 
  * Il frame `0` corrisponde all'angolo in alto a sinistra (Riga 1, Colonna 1).
  * Il frame `19` corrisponde all'angolo in basso a destra (Riga 5, Colonna 4).
* **Comportamento Animazione:** Riproduzione ciclica (loop) dei 20 frame.

### REQ-02: Comportamento AI e Movimento
* **Interfaccia:** `ai(target, platforms, delta_time)` muove l'UFO e restituisce l'eventuale proiettile.
* **Raggio visivo:** cerchio di raggio `view_radius` (sezione `## UFO` di `settings.md`) centrato sull'UFO. Le piattaforme coprono la visuale.
* **Pattugliamento:** vola verso punti casuali raggiungibili in linea retta senza toccare le piattaforme e senza uscire dal livello. Il primo volo è verso destra, o verso sinistra con `flipx:true`, se da quel lato c'è spazio.
* **Inseguimento:** finché vede il Capitano si porta sopra di lui e gli spara ogni `shoot.interval` secondi. Se una piattaforma blocca la strada ci scivola accanto. Persa la visuale, torna a pattugliare.

---

## 3. Architettura e Design della Classe (Class Specification)

### Struttura Modello (UFO Class Diagram Spec)

```text
+-------------------------------------------------------+
|                         UFO                           |
+-------------------------------------------------------+
| - image: Texture / Surface                            |
| - frames: Array[20] of Frame                          |
| - current_frame: Integer                              |
| - position: Vector2 (x, y)                            |
| - velocity: Vector2 (vx, vy)                          |
| - screen_bounds: Rect (min_x, max_x)                  |
+-------------------------------------------------------+
| + __init__(start_x, start_y, bounds)                  |
| + load_spritesheet(filepath: String)                  |
| + update(delta_time: Float)                           |
| + AI() : Void                                         |
| + render(canvas)                                      |
+-------------------------------------------------------+
```

---

## 4. Criteri di Accettazione e Test (Acceptance Criteria / BDD)

### Scenario 1: Caricamento corretto dei Frame
* **GIVEN** il file `sprites/sprite_ufo_4x5.png`
* **WHEN** la classe `UFO` viene inizializzata
* **THEN** la griglia $5 \times 4$ deve generare esattamente 20 ritagli di dimensione $96 \times 96$ px.

### Scenario 2: Pattugliamento senza urti
* **GIVEN** un UFO che non vede il Capitano
* **WHEN** pattuglia il livello
* **THEN** non si sovrappone mai a una piattaforma e resta entro i limiti del livello.

### Scenario 3: Avvistamento
* **GIVEN** il Capitano entro `view_radius` e nessuna piattaforma in mezzo
* **WHEN** viene eseguita `ai()`
* **THEN** l'UFO lo insegue e spara, finché non lo perde di vista.

---

## 5. Tracciabilità (Traceability Matrix)

| Requisito ID | Componente | Test Associato | Stato |
| :--- | :--- | :--- | :--- |
| **REQ-01** | `load_spritesheet()` | `test_sprite_frame_extraction()` | Draft |
| **REQ-02** | `AI()` | pattugliamento e inseguimento | Draft |