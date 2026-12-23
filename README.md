# Capitano Game 🚀

Un platform game 2D side-scroller sviluppato con **Python Arcade**, ambientato in una foresta aliena con effetto parallasse.

## 🎮 Caratteristiche

- **Grafica 1080p Fullscreen** con effetto parallasse a 7 strati
- **Supporto Controller Xbox** via XInput (Windows API)
- **Animazioni complete**: idle, walk, run, jump, crouch + varianti con sparo
- **Sistema di proiettili plasma** con animazione
- **Fisica**: gravità, salti e collisioni con il terreno
- **Input multipli**: Tastiera + Controller simultaneamente
- **Modalità debug** (tasto 0): FPS, campo visivo dei nemici e hitbox

## 🕹️ Controlli

### Tastiera
| Tasto | Azione |
|-------|--------|
| ← / → oppure A / D | Movimento sinistra/destra |
| Shift | Correre |
| Spazio | Salto |
| ↓ | Accovacciarsi (evita i proiettili alti) |
| Z / X / Ctrl | Sparo |
| G / C | Granata |
| 0 | Attiva/disattiva il debug |
| ESC | Chiudi gioco |

### Controller Xbox
| Pulsante | Azione |
|----------|--------|
| Stick sinistro | Movimento |
| A | Salto |
| RT (grilletto destro) o RB | Sparo |
| B | Granata |
| Stick sinistro ↓ | Accovacciarsi |

## 📁 Struttura del Progetto

```
C:\Users\rober\OneDrive\dev\py\arcade\
├── game.py                 # Entry point del gioco
├── README.md               # Questo file
├── classes/                # Moduli del gioco
│   ├── __init__.py         # Esportazioni principali
│   ├── config.py           # Costanti di gioco
│   ├── xinput_reader.py    # Lettura controller Xbox
│   ├── background_parallax.py  # Sfondo parallasse 7 strati
│   ├── bullet.py           # Proiettile plasma
│   ├── capitano.py         # Personaggio giocatore
│   └── game_view.py        # Logica principale (View Arcade)
├── sprites/                # Sprite sheet del personaggio
│   ├── captain_idle.png
│   ├── captain_idle_shot.png
│   ├── captain_walk.png
│   ├── captain_walk_shot.png
│   ├── captain_run.png
│   ├── captain_run_shot.png
│   ├── captain_jump.png
│   ├── captain_jump_shot.png
│   ├── captain_crouch.png
│   ├── captain_crouch_shot.png
│   └── sprite_bullet_plasma.png
├── texture/                # Texture di piattaforme e sfondi
└── images/                 # Sfondi parallasse
    ├── parallax_forest_1.png
    ├── parallax_forest_2.png
    ├── parallax_forest_3.png
    ├── parallax_forest_4.png
    ├── parallax_forest_5.png
    ├── parallax_forest_6.png
    └── parallax_forest_7.png
```

## ⚙️ Requisiti

- Python 3.12+
- Arcade Library
- Pyglet (dipendenza di Arcade)
- Windows (per il supporto XInput del controller)

## 🚀 Avvio

```bash
cd C:\Progetti\arcade
python game.py
```

Oppure esegui il file `run.bat`.

## 🧩 Editor di livelli

Esegui `editor.bat` (o `python editor.py`). Scegli un oggetto dal pannello di destra e fai clic nel livello per inserirlo; `F5` salva e prova il livello, `F1` mostra tutte le scorciatoie.

## 📦 Eseguibile Windows

Esegui `genera_exe.bat`: crea `output\game.exe`, un unico file che contiene gioco, livelli, immagini e librerie. Funziona su altri PC Windows a 64 bit senza installare Python.

- I livelli sono una copia di `settings.md` al momento della generazione: dopo aver modificato livelli, immagini o codice bisogna rigenerare l'exe.
- La prima generazione richiede Internet: scarica [PyInstaller](https://pyinstaller.org) e Arcade in `build\venv`, separati dal Python di sistema.
- `game.exe --level N` parte da un livello preciso (il primo è 0).

## 🛠️ Tecnologie

- **Arcade** — Game framework Python 2D
- **XInput API** — Lettura nativa controller Xbox via ctypes
- **Parallasse** — Scrolling a velocità diverse per profondità

## 📜 Licenza

Progetto personale per sviluppo e test.

---

*Creato con ❤️ e Python*
