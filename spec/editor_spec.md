# Specifiche dell'Editor di Livelli

## Panoramica

L'**Editor di Livelli WYSIWYG** permette di modificare visivamente i livelli di Capitano Game.
I livelli vengono letti e salvati nel file `settings.md`.
L'editor supporta pan, zoom, inserimento, spostamento, ridimensionamento ed eliminazione di piattaforme e sprite.

## Avvio

```bash
cd C:\Progetti\arcade
editor.bat
```

L'editor si avvia in una finestra ridimensionabile.
La dimensione iniziale viene adattata allo schermo effettivo (con margine di sicurezza) per evitare che i pannelli laterali o la toolbar escano dai bordi.

## Interfaccia

L'interfaccia è divisa in tre aree:

1. **Toolbar** — barra orizzontale in alto con i tool e i pulsanti RUN/EXIT.
2. **Area livello** — zona centrale dove viene disegnato il livello (con griglia, piattaforme e sprite).
3. **Pannello proprietà** — pannello verticale a destra con le informazioni sul livello, i controlli e le proprietà dell'oggetto selezionato.

### Toolbar

Dalla sinistra verso destra:

| Tool | Scelta rapida | Descrizione |
|------|---------------|-------------|
| Select | `1` | Seleziona, sposta e modifica oggetti esistenti |
| Platform | `2` | Clic per inserire una nuova piattaforma |
| UFO | `3` | Clic per inserire un UFO |
| Portal | `4` | Clic per inserire un portale |
| Capitano | `5` | Clic per posizionare il punto di spawn del Capitano |
| Sergente | `6` | Clic per inserire un Sergente (NPC pattuglia/spara) |

Pulsanti:

- **RUN (F5)** — salva i livelli e avvia il gioco in playtest dal livello corrente.
- **EXIT (Esc)** — chiude l'editor.

### Area livello

- **Griglia**: linee ogni 100 pixel.
- **Bordo livello**: rettangolo rosso che delimita `width × height` del livello.
- **Pan**: trascinare con il mouse in modalità Select su area vuota.
- **Zoom**: rotellina del mouse o tasti `+` / `-`.

### Pannello proprietà (destra)

Il pannello mostra:

- **Status**: messaggi temporanei (es. "Salvato!", "Livello caricato").
- **Info generali**: livello corrente, zoom, tool attivo.
- **Tools**: scelte rapide da tastiera.
- **Azioni**: comandi vari (salva, playtest, elimina, zoom, pan).
- **Oggetto selezionato**:
  - Per le piattaforme: `X`, `Y` (superiore), `Width`, `Height`, `Color`.
  - Per gli sprite: `Name`, `X`, `Y`, e per i portali anche `Goto`.
  - Per i Sergenti: `Name`, `X`, `Y`, `Width`, `Height`.

Il pannello si adatta automaticamente alla larghezza della finestra per non uscire dai bordi.

## Controlli

### Mouse

| Azione | Effetto |
|--------|---------|
| Clic sinistro su oggetto | Seleziona l'oggetto |
| Doppio clic su oggetto | Apre il popup Proprietà |
| Drag su oggetto selezionato | Sposta l'oggetto |
| Drag su handle d'angolo | Ridimensiona la piattaforma |
| Drag su area vuota (tool Select) | Pan della camera |
| Rotellina | Zoom in/out centrato sul cursore |

### Tastiera

| Tasto | Effetto |
|-------|---------|
| `1` | Tool Select |
| `2` | Tool Platform |
| `3` | Tool UFO |
| `4` | Tool Portal |
| `5` | Tool Capitano |
| `6` | Tool Sergente |
| `← ↑ → ↓` | Pan camera (se nessun oggetto è selezionato) o sposta oggetto di 10px |
| `Shift + frecce` | Sposta oggetto di 1px (precisione) |
| `A` / `D` (piattaforma selezionata) | Riduce/aumenta larghezza |
| `W` / `S` (piattaforma selezionata) | Riduce/aumenta altezza |
| `C` (piattaforma selezionata) | Cambia colore ciclicamente |
| `G` (portale selezionato) | Cambia destinazione ciclicamente |
| `E` | Apre popup Proprietà dell'oggetto selezionato |
| `L` | Apre popup Proprietà del livello corrente (width, height, background) |
| `Del` | Elimina oggetto selezionato |
| `Ctrl + S` | Salva `settings.md` |
| `F5` | Playtest (salva e avvia `game.py`) |
| `PgUp` / `PgDn` | Livello precedente/successivo |
| `Esc` | Chiude editor (o chiude popup) |
| `+` / `-` | Zoom in/out |


## Popup Proprietà

Aperto con doppio clic o tasto `E`, permette di modificare i valori numerici e testuali di un oggetto.

### Campi per piattaforma

- `X`
- `Y`
- `Width`
- `Height`
- `Color` (nome colore Arcade o `TRANSPARENT`)

### Campi per sprite

- `Name`
- `X`
- `Y`
- `Width`
- `Height`
- `Goto` (solo per i portali)

### Campi per livello

Aperto con il tasto `L`:

- `Width` — larghezza del livello (deve essere ≥ 100).
- `Height` — altezza del livello (deve essere ≥ 100).
- `BgType` — tipo di sfondo: `parallax`, `image` oppure `texture`.
- `BgImage` — percorso dell'immagine fissa (solo se `BgType` è `image`).
- `BgTexture` — percorso della texture in tiling (solo se `BgType` è `texture`).
- `Parallax` — elenco di immagini parallasse, una per riga (solo se `BgType` è `parallax`).

Le modifiche vengono salvate in `settings.md` con `Ctrl + S` (o automaticamente
prima di `F5` playtest).

Pulsanti:

- **Applica** — conferma le modifiche.
- **Annulla** — chiude il popup senza salvare.

## Flusso di lavoro tipico

1. Avviare l'editor con `editor.bat`.
2. Selezionare il livello con `PgUp` / `PgDn`.
3. Usare i tool numerici (`2`, `3`, `4`, `5`) per aggiungere elementi.
4. Selezionare e spostare/ridimensionare con il mouse.
5. Premere `Ctrl + S` per salvare su `settings.md`.
6. Premere `F5` per testare il livello nel gioco.

## Note e vincoli

- L'editor salva sempre **tutti i livelli** in `settings.md`, non solo quello corrente.
- Lo sfondo parallasse non viene renderizzato in editor per evitare confusione.
- Lo sfondo texture e image viene disegnato in tiling o centrato.
- I colori delle piattaforme sono vincolati a una lista predefinita, ma nel popup si può inserire qualsiasi nome colore valido di `arcade.color`.
- Il Capitano può esistere una sola volta per livello: inserirne uno nuovo sposta quello esistente.
- Se la finestra viene ridimensionata a una larghezza troppo piccola, il pannello di destra si restringe automaticamente fino a un minimo di 200 pixel.

