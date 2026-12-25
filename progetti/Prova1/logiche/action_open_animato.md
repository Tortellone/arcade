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
pos: 1070, -470
text: Porta aperta
next: tasto_2

### node tasto_2
type: action
pos: 1340, -470
label: ENTRA
next: vai

### node vai
type: goto
pos: 1690, -470
level: Livello 2

### node controllo
type: if
pos: 0, -290
if: object.aperta = 0
yes: tasto
no: tasto_3

### node anima
type: sprite
pos: 780, 60
reverse: yes
next: controllo

### node open_action_2
type: set
pos: 510, 10
var: object.aperta
value: 0
next: anima

### node tocco
type: hitcapitano
pos: -270, -290
next: controllo

### node tasto_3
type: action
pos: 240, -110
label: Chiudi
next: open_action_2

### node esce
type: hitcapitano
pos: -270, 200
when: exit
if: object.aperta = 1
next: ferma

### node ferma
type: stop
pos: 0, 200
all: yes
