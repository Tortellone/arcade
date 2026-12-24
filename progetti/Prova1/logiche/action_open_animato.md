## logic
name: Action open animato
description: Creata dagli eventi semplici dell'oggetto

### node tasto
type: action
pos: 300, -460
label: Apri
next: anima_action

### node anima_action
type: sprite
pos: 540, -530
next: open_action

### node open_action
type: set
pos: 790, -470
var: object.aperta
value: 1
next: messaggio

### node messaggio
type: message
pos: 980, -310
text: Porta aperta
next: tasto_2

### node tasto_2
type: action
pos: 1210, -180
label: ENTRA
next: vai

### node vai
type: goto
pos: 1510, -190
level: Livello 2

### node controllo
type: if
pos: 0, -290
if: object.aperta = 0
yes: tasto
no: anima

### node anima
type: sprite
pos: 290, -50
end: loop
next: open_action_2

### node open_action_2
type: set
pos: 730, 80
var: object.aperta
value: 0

### node tocco
type: hitcapitano
pos: -87, -641
next: controllo
