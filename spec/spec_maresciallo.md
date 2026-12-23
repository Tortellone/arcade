# Specifica Requisiti: Maresciallo NPC Module

NPC nemico terrestre (`classes/maresciallo.py`). Deriva da `NemicoTerrestre`: fisica, pattugliamento, cono visivo, sparo, morte e contatto con il Capitano sono quelli descritti in [`spec_sergente.md`](spec_sergente.md) (REQ-03 – REQ-07). Qui sono indicate solo le differenze.

## Differenze dal Sergente

* È più grande e spara più spesso.
* Non ha le animazioni `crouch` e `crouch_shot`: non si accovaccia e il Capitano accovacciato evita i suoi colpi.

## Asset sprite

| Azione | File | Frame | Usata nel gioco |
| :--- | :--- | :--- | :--- |
| `idle` | `sprite_maresciallo_idle_1x10.png` | 10 | sì |
| `idle_shot` | `sprite_maresciallo_idle_shot_1x5.png` | 5 | sì |
| `walk` | `sprite_maresciallo_walk_1x10.png` | 10 | sì |
| `death` | `sprite_maresciallo_death_1x10.png` | 10 | sì |
| `walk_shot` | `sprite_maresciallo_walk_shot_1x10.png` | 10 | no |
| `jump` | `sprite_maresciallo_jump_1x10.png` | 10 | no |

I fogli hanno uno spazio vuoto sotto i piedi, diverso da un'azione all'altra. `config.load_grounded_sheets()` li allinea al bordo inferiore del frame durante il caricamento, senza modificare i file.

## Configurazione in `settings.md`

```markdown
## MARESCIALLO
width:170
height:110
speed:2
patrol_range:300
shoot_interval:1.2
bullet_speed:8
view_range_x:600
view_range_y:90
view_angle:40
shoot_height:69
score:400
```

Il significato delle proprietà è in [`spec_sergente.md`](spec_sergente.md), sezione 4.

## Editor

* Tool dedicato `maresciallo` (scelta rapida `M`).
* La `y` dello sprite `MARESCIALLO` indica i piedi.
