# Specifiche del progetto Capitano Game

Questa cartella contiene le specifiche tecniche e di design del videogioco **Capitano Game** e del suo **Level Editor**.

## File disponibili

### Specifiche aggiornate (panoramiche)

- [`game_spec.md`](game_spec.md) — Specifiche generali del videogioco: meccaniche, controlli, livelli, camera, HUD, hot-reload.
- [`editor_spec.md`](editor_spec.md) — Specifiche dell'editor di livelli WYSIWYG integrato in Arcade (con pannello ad accordion).
- [`logiche_spec.md`](logiche_spec.md) — Logiche a nodi con un nome, assegnabili a oggetti, nemici, piattaforme e ascensori, e relativo editor grafico.

### Specifiche storiche per componente

- [`spec_capitano.md`](spec_capitano.md) — Requisiti dettagliati del modulo `Capitano` (animazioni, fisica, sparo). *Nota: alcuni valori numerici potrebbero essere obsoleti rispetto alle costanti attuali in `classes/config.py`.*
- [`spec_ufo.md`](spec_ufo.md) — Requisiti dettagliati del modulo `UFO` (sprite sheet, AI, confini). *Nota: da integrare con `game_spec.md` per i valori aggiornati.*
- [`spec_sergente.md`](spec_sergente.md) — Requisiti dettagliati del modulo `Sergente` (animazioni, pattugliamento, avvistamento e sparo).
- [`spec_sniper.md`](spec_sniper.md) — Sprite, valori e differenze dello `Sniper` rispetto al Sergente.
- [`spec_maresciallo.md`](spec_maresciallo.md) — Sprite, valori e differenze del `Maresciallo` rispetto al Sergente.
- [`spec_livello.md`](spec_livello.md) — Bozza storica della definizione di un livello. *Nota: il formato attuale dei livelli è descritto in `game_spec.md`.*

## Scopo

Questi documenti vengono aggiornati ogni volta che il progetto evolve, in modo da mantenere traccia delle scelte implementative, dei comportamenti attesi e dei vincoli del sistema.

Per modifiche future al gioco o all'editor, aggiornare prima o insieme i file `game_spec.md` / `editor_spec.md` in modo da mantenere la documentazione allineata al codice.

---

*Ultimo aggiornamento: 24/12/2026*
