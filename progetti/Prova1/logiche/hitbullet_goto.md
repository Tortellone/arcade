## logic
name: Hitbullet goto
description: Creata dagli eventi semplici dell'oggetto

### param destinazione
type: level

### node colpo
type: hitbullet
pos: 100, 200
next: goto_hitbullet

### node goto_hitbullet
type: goto
pos: 350, 200
level: {destinazione}
