## logic
name: Hitnpc goto action goto
description: Creata dagli eventi semplici dell'oggetto

### param destinazione_hitnpc
type: level

### param destinazione_action
type: level

### node tocco_npc
type: hitnpc
pos: 100, 200
next: goto_hitnpc

### node goto_hitnpc
type: goto
pos: 350, 200
level: {destinazione_hitnpc}

### node tasto
type: action
pos: 100, 350
label: Entra
next: goto_action

### node goto_action
type: goto
pos: 350, 350
level: {destinazione_action}
