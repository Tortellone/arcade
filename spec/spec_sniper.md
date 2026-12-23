# Specifica Requisiti: Sniper NPC Module

NPC nemico terrestre (`classes/sniper.py`). Deriva da `NemicoTerrestre`: fisica, pattugliamento, cono visivo, sparo, morte e contatto con il Capitano sono quelli descritti in [`spec_sergente.md`](spec_sergente.md) (REQ-03 – REQ-07). Qui sono indicate solo le differenze.

## Differenze dal Sergente

* Vede più lontano, in un cono più ampio e senza il taglio in altezza: `view_range_y` è maggiore dell'altezza che il cono raggiunge.
* Mira direttamente al Capitano: il proiettile parte dalla canna verso il centro del suo corpo (più basso se è accovacciato), anche in obliquo. La direzione è decisa al momento dello sparo; il proiettile non insegue. Se il Capitano è a ridosso della canna il colpo è orizzontale.
* I proiettili sono più veloci, ma spara più di rado.
* Risponde al Capitano accovacciato come il Sergente (REQ-05b).

## Asset sprite

| Azione | File | Frame | Usata nel gioco |
| :--- | :--- | :--- | :--- |
| `idle` | `sprite_sniper_idle_1x10.png` | 10 | sì |
| `idle_shot` | `sprite_sniper_idle_shot_1x5.png` | 5 | sì |
| `walk` | `sprite_sniper_walk_1x10.png` | 10 | sì |
| `crouch` | `sprite_sniper_crouch_1x10.png` | 10 | sì |
| `crouch_shot` | `sprite_sniper_crouch_shot_1x5.png` | 5 | sì |
| `death` | `sprite_sniper_death_1x10.png` | 10 | sì |
| `walk_shot` | `sprite_sniper_walk_shot_1x10.png` | 10 | no |
| `run` | `sprite_sniper_run_1x10.png` | 10 | no |
| `run_shot` | `sprite_sniper_run_shot_1x10.png` | 10 | no |
| `jump` | `sprite_sniper_jump_1x10.png` | 10 | no |
| `jump_shot` | `sprite_sniper_jump_shot_1x10.png` | 10 | no |

I fogli hanno uno spazio vuoto sotto i piedi, diverso da un'azione all'altra. `config.load_grounded_sheets()` li allinea al bordo inferiore del frame durante il caricamento, senza modificare i file.

## Configurazione in `settings.md`

```markdown
## SNIPER
width:125
height:100
speed:1.5
patrol_range:300
shoot_interval:2.5
bullet_speed:12
view_range_x:1350
view_range_y:780
view_angle:60
shoot_height:52
crouch_shoot_height:34
score:250
```

Il significato delle proprietà è in [`spec_sergente.md`](spec_sergente.md), sezione 4.

## Editor

* Tool dedicato `sniper` (scelta rapida `0`).
* La `y` dello sprite `SNIPER` indica i piedi.
