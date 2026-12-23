# Editor Dear PyGui

Questo documento descrive l'editor di livelli alternativo basato su [Dear PyGui](https://github.com/hoffstadt/DearPyGui).
L'editor e' una **finestra separata** rispetto al gioco e offre un'interfaccia piu' sofisticata rispetto all'editor integrato in Arcade.

## File coinvolti

- `editor_dpg.py` — codice principale dell'editor.
- `editor_dpg.bat` — avvio rapido su Windows.
- `classes/config.py` — caricamento/salvataggio di `settings.md` (condiviso con il gioco).

## Avvio

```bash
cd C:\Progetti\arcade
editor_dpg.bat
```

Oppure direttamente:

```bash
C:\Users\rober\AppData\Local\Python\bin\python.exe editor_dpg.py
```

## Interfaccia

La finestra si divide in tre aree:

1. **Pannello sinistro** — accordion con i tool.
2. **Area centrale** — canvas del livello (griglia, piattaforme, sprite, bordo rosso).
3. **Pannello destro** — proprieta' dell'oggetto selezionato o del livello.

### Menu

- **File**
  - `Salva (Ctrl+S)` — scrive `settings.md`.
  - `Playtest (F5)` — salva e avvia `game.py --level N`.
  - `Esci` — chiude l'editor.
- **Livello**
  - `Precedente` / `Successivo` — cambia livello.

### Pannello sinistro (accordion)

Ogni sezione puo' essere espansa o compressa cliccando sull'intestazione.

- **PERSONAGGI**
  - `Capitano` — posizione di spawn del giocatore.
  - `Sergente` — NPC nemico terrestre.
  - `UFO` — nemico volante.
- **OGGETTI**
  - `Piattaforma` — superficie di appoggio.
  - `Portale` — cambio livello (`goto:N`).
- **LIVELLO**
  - `Seleziona livello` — popup per saltare a un livello specifico.
  - `Reset Pan/Zoom` — riporta la camera alla vista iniziale.

### Pannello destro

- Se **nessun oggetto e' selezionato**: mostra le proprieta' del livello corrente:
  - `Width`, `Height`
  - `BgType` (`parallax`, `image`, `texture`)
  - `BgImage`, `BgTexture`
  - `Parallax` (elenco immagini, una per riga)
- Se **un oggetto e' selezionato**: mostra i campi modificabili.
  - **Piattaforma**: `X`, `Y`, `Width`, `Height`, `Color`.
  - **Sprite**: `X`, `Y`, `Width`, `Height`; per i portali anche `Goto`.
  - Pulsante **Elimina**.

## Controlli

| Azione | Input |
|---|---|
| Pan camera | Drag con tasto centrale del mouse, oppure drag sinistro in modalita' Select su area vuota |
| Zoom | Rotellina del mouse |
| Selezionare oggetto | Tool `Select` + clic sinistro |
| Inserire oggetto | Selezionare tool dall'accordion + clic sinistro sul canvas |
| Spostare oggetto | Clic e trascina l'oggetto selezionato |
| Cambiare livello | Menu *Livello* o `PgUp` / `PgDn` |
| Salvare | `Ctrl+S` o menu *File > Salva* |
| Playtest | `F5` o menu *File > Playtest* |
| Chiudere editor | `Esc`? no — usa il menu *File > Esci* |

## Note

- I valori di `X`/`Y` seguono la convenzione del gioco: per le piattaforme `Y` e' il bordo superiore; per gli sprite `Y` e' la posizione di riferimento (generalmente i piedi).
- Quando si inserisce un nuovo **Capitano**, il vecchio Capitano del livello viene rimosso automaticamente (ne e' permesso uno solo per livello).
- Il salvataggio riscrivte completamente `settings.md` usando `config.save_levels_to_md`, preservando la sezione iniziale delle impostazioni sprite.
- L'editor non modifica le costanti di gioco: per cambiare velocita', dimensioni dei personaggi, ecc., si continua a modificare `settings.md` a mano o tramite l'editor Arcade.
