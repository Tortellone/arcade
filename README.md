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
| E | Azione sull'oggetto toccato (per esempio aprire una porta) |
| 0 | Attiva/disattiva il debug |
| ESC | Chiudi gioco |

### Controller Xbox
| Pulsante | Azione |
|----------|--------|
| Stick sinistro | Movimento |
| A | Salto |
| RT (grilletto destro) o RB | Sparo |
| B | Granata |
| X | Azione sull'oggetto toccato |
| Stick sinistro ↓ | Accovacciarsi |

## 📁 Struttura del Progetto

```
C:\Progetti\arcade\
├── game.py, run.bat        # Avvio del gioco
├── editor.py, editor.bat   # Avvio dell'editor
├── genera_exe.bat          # Generazione dell'eseguibile
├── classes/                # Motore, comune a tutti i videogame
├── spec/                   # Specifiche
└── progetti/               # Un videogame per sottocartella
    └── test/
        ├── settings.md     # Parametri ed elenco dei livelli
        ├── livelli/        # Un file per livello
        ├── logiche/        # Un file per logica
        ├── suoni/          # Suoni delle logiche, se servono
        ├── sprites/        # Sprite sheet
        ├── images/         # Sfondi
        └── texture/        # Texture di piattaforme e sfondi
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

Oppure esegui il file `run.bat`. Parte l'ultimo progetto aperto nell'editor; per sceglierne un altro: `run.bat nome` o `python game.py --project nome`.

## 🧩 Editor di livelli

Esegui `editor.bat` (o `python editor.py`) e scegli il progetto, oppure creane uno nuovo come copia di uno esistente. Scegli un oggetto dal pannello di destra e fai clic nel livello per inserirlo; `F5` salva e prova il livello, `Ctrl+M` mostra la mappa dei livelli, dove si creano, si eliminano e si collegano, `Ctrl+L` le logiche, `F1` tutte le scorciatoie.

Una **logica** dice cosa fa un oggetto, un nemico, una piattaforma o un ascensore, con un grafo a nodi: per esempio *Tocco del Capitano* → *Avvia sprite* → *Goto*. Si disegna una volta e si assegna a quanti elementi si vuole; modificandola cambiano tutti. Il formato e i nodi disponibili sono in [`spec/logiche_spec.md`](spec/logiche_spec.md).

## 📦 Eseguibile Windows

Esegui `genera_exe.bat nome` (senza nome vale l'ultimo progetto aperto nell'editor): crea `output\nome.exe`, un unico file che contiene quel progetto con motore, livelli, immagini e librerie. Funziona su altri PC Windows a 64 bit senza installare Python.

- Contiene una copia del progetto al momento della generazione: dopo aver modificato livelli, immagini o codice bisogna rigenerare l'exe.
- La prima generazione richiede Internet: scarica [PyInstaller](https://pyinstaller.org) e Arcade in `build\venv`, separati dal Python di sistema.
- `nome.exe --level N` parte da un livello preciso (il primo è 0).

## 🛠️ Tecnologie

- **Arcade** — Game framework Python 2D
- **XInput API** — Lettura nativa controller Xbox via ctypes
- **Parallasse** — Scrolling a velocità diverse per profondità

## 📜 Licenza

Progetto personale per sviluppo e test.

---

*Creato con ❤️ e Python*
