## logic
name: Portale
description: Porta a un altro livello quando il Capitano lo tocca

### param destinazione
type: level

### node tocco
type: hitcapitano
pos: 100, 200
next: vai

### node vai
type: goto
pos: 350, 200
level: {destinazione}
