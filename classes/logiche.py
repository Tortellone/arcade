"""Logiche: grafi di nodi con un nome, assegnati agli elementi dei livelli.

Qui ci sono il formato dei file, i controlli, i modelli e la conversione dei vecchi eventi
semplici. Non dipende da arcade: chi esegue le logiche e' esecutore.py.

Una logica e' un dizionario: name, description, params (elenco di name, type, default), nodes
(elenco di id, type, x, y, props, links) e, quando appartiene a un progetto, file.
"""

import copy
import math
import re
from collections import namedtuple

NAME_MAX = 40
LABEL_MAX = 24
PARAM_TYPES = {"level": "Livello", "number": "Numero", "text": "Testo", "image": "Immagine", "signal": "Segnale"}
ENEMIES = ("SERGENTE", "SNIPER", "MARESCIALLO", "CARROARMATO", "UFO", "METEORITE")  # quelli che spawn puo' creare
# Elementi a cui si assegna una logica
ELEMENTS = {"object": "un oggetto", "ground": "un nemico terrestre", "ufo": "un UFO",
            "platform": "una piattaforma", "lift": "un ascensore"}
PLAYER_VALUES = ("lives", "score", "x", "y")

_NAME = re.compile(r"[a-z][a-z0-9_]*")
_VARIABLE = re.compile(r"(object|level|game)\.[a-z][a-z0-9_]*")
_REFERENCE = re.compile(r"\{([^{}]*)\}")
_COMPARISON = re.compile(r"(.+?)\s*(!=|<=|>=|=|<|>)\s*(.+)")


class Incomplete(Exception):
    """Un parametro che serve non ha un valore."""


# ---------------------------------------------------------------------------
# Tipi di nodo
# ---------------------------------------------------------------------------

# `default` vale se la proprieta' manca (None: e' obbligatoria), `new` e' il valore di un nodo appena creato.
# `kind`: number, text, label, level, condition, variable, value, signal, image, sound o choice (con `options`)
Prop = namedtuple("Prop", "key label kind default new options low above whole hint high",
                  defaults=("", "", (), None, False, False, "", None))
# `on` sono gli elementi per cui ha effetto; vuoto: tutti
NodeType = namedtuple("NodeType", "label category props outputs hint on", defaults=((), ("next",), "", ()))

YES_NO = (("no", "No"), ("yes", "Sì"))
CATEGORIES = {"start": "AVVIO", "object": "OGGETTO", "game": "GIOCO", "flow": "FLUSSO", "memory": "MEMORIA"}

_START_PROPS = (
    Prop("if", "Solo se", "condition", hint="Condizione, per esempio game.chiave = 1. Vuoto: sempre"),
    Prop("once", "Una volta sola", "choice", "no", options=YES_NO, hint="Scatta una volta, fino al riavvio del livello"),
)
_WHEN = Prop("when", "Quando", "choice", "enter",
             options=(("enter", "All'inizio"), ("stay", "Durante"), ("exit", "Alla fine")),
             hint="All'inizio del contatto, finché dura o quando finisce")
_SIGNAL = Prop("signal", "Segnale", "signal", None, "segnale",
               hint="Un nome in minuscolo, o un parametro per sceglierlo elemento per elemento")
_TOUCHED = ("object", "platform", "lift")  # contatti e colpi: i nemici usano destroyed

NODE_TYPES = {
    "hitcapitano": NodeType("Tocco del Capitano", "start", (_WHEN, *_START_PROPS),
                            hint="Il Capitano tocca l'oggetto"),
    "hitnpc": NodeType("Tocco di un NPC", "start", (_WHEN, *_START_PROPS),
                       hint="Un nemico terrestre o un UFO tocca l'oggetto", on=_TOUCHED),
    "hitbullet": NodeType("Colpo del Capitano", "start", _START_PROPS,
                          hint="Il Capitano lo colpisce con un proiettile o una granata", on=_TOUCHED),
    "action": NodeType("Tasto azione (E)", "start", (
        Prop("label", "Testo sulla testa", "label", hint=f"Al massimo {LABEL_MAX} caratteri. Vuoto: Usa"),
        *_START_PROPS), hint="Tocco e tasto azione. Collegato a un'uscita, il percorso aspetta lì il tasto", on=_TOUCHED),
    "timer": NodeType("A tempo", "start", (
        Prop("after", "Dopo (secondi)", "number", None, "3", low=0, hint="Tempo dall'inizio del livello"),
        Prop("every", "Poi ogni (secondi)", "number", low=0, above=True, hint="Vuoto: scatta una volta sola"),
        *_START_PROPS), hint="È passato un tempo dall'inizio del livello"),
    "levelstart": NodeType("Inizio livello", "start", _START_PROPS, hint="Il livello è appena stato creato"),
    "near": NodeType("Capitano vicino", "start", (
        Prop("radius", "Raggio (pixel)", "number", None, "300", low=0, above=True, hint="Distanza tra i centri"),
        *_START_PROPS), hint="Il Capitano entra nel raggio, anche se l'elemento è nascosto"),
    "signal": NodeType("Segnale ricevuto", "start", (_SIGNAL, *_START_PROPS),
                       hint="Un elemento del livello ha inviato il segnale"),
    "destroyed": NodeType("Distrutto", "start", _START_PROPS,
                          hint="L'oggetto esplode, il nemico viene ucciso o la piattaforma si rompe"),
    "sight": NodeType("Vede il Capitano", "start", _START_PROPS,
                      hint="Il nemico avvista il Capitano", on=("ground", "ufo")),
    "arrive": NodeType("Arrivo al capolinea", "start", (
        Prop("end", "Capolinea", "choice", "any",
             options=(("any", "Tutti"), ("start", "Partenza"), ("end", "Arrivo"))),
        *_START_PROPS), hint="L'ascensore arriva a un capolinea", on=("lift",)),

    "sprite": NodeType("Avvia sprite", "object", (
        Prop("cycles", "Cicli", "number", "1", low=1, whole=True, hint="Quante volte ripetere l'animazione"),
        Prop("fps", "Fotogrammi/s", "number", low=0, above=True, hint="Vuoto: la velocità dell'oggetto"),
        Prop("end", "Alla fine resta", "choice", "last",
             options=(("last", "Ultimo"), ("first", "Primo"), ("loop", "Continua")),
             hint="Fotogramma su cui si ferma, oppure continua ad animarsi"),
        Prop("reverse", "Al contrario", "choice", "no", options=YES_NO,
             hint="Dall'ultimo fotogramma al primo, per esempio per chiudere una porta"),
    ), hint="Ripete l'animazione, poi prosegue", on=("object",)),
    "explosion": NodeType("Esplosione", "object", (
        Prop("radius", "Raggio (pixel)", "number", "0", low=0, hint="0: esplode solo l'oggetto"),
    ), hint="L'oggetto esplode e sparisce"),
    "hide": NodeType("Nascondi", "object", hint="Non si vede e non reagisce a contatti e colpi"),
    "show": NodeType("Mostra", "object", hint="Annulla Nascondi"),
    "image": NodeType("Cambia immagine", "object", (
        Prop("image", "Immagine", "image", hint="Mantiene le dimensioni dell'oggetto"),
    ), hint="Sostituisce l'immagine dell'oggetto", on=("object",)),
    "move": NodeType("Sposta", "object", (
        Prop("dx", "In orizzontale", "number", "0", "100", hint="Pixel verso destra; negativi verso sinistra"),
        Prop("dy", "In verticale", "number", "0", hint="Pixel verso l'alto; negativi verso il basso"),
        Prop("seconds", "Secondi", "number", "0", "1", low=0, hint="Durata del movimento. 0: subito"),
    ), hint="Si sposta da dove si trova. Una piattaforma trasporta chi ci sta sopra", on=("object", "platform")),
    "behavior": NodeType("Comportamento", "object", (
        Prop("mode", "Comportamento", "choice", "patrol", options=(("patrol", "Patrol"), ("guard", "Guard"))),
    ), hint="Il nemico pattuglia o resta di guardia", on=("ground",)),
    "lift": NodeType("Comanda ascensore", "object", (
        Prop("do", "Comando", "choice", "go", options=(("go", "Vai"), ("stop", "Ferma"), ("auto", "Spola")),
             hint="Vai a un capolinea e resta lì, fermati dove sei o riprendi la spola"),
        Prop("to", "Capolinea", "choice", "other",
             options=(("other", "Opposto"), ("start", "Partenza"), ("end", "Arrivo")), hint="Serve solo con Vai"),
    ), hint="Muove o ferma l'ascensore", on=("lift",)),

    "goto": NodeType("Goto", "game", (
        Prop("level", "Livello", "level", hint="Un livello, o un parametro per sceglierlo oggetto per oggetto"),
    ), (), hint="Porta a un altro livello"),
    "win": NodeType("Vittoria", "game", (), (), hint="La partita è vinta"),
    "message": NodeType("Messaggio", "game", (
        Prop("text", "Testo", "text", None, "Messaggio", hint="{game.monete} mostra il valore di una variabile"),
        Prop("seconds", "Secondi", "number", "3", low=0, above=True),
        Prop("wait", "Aspetta la fine", "choice", "no", options=YES_NO),
    ), hint="Mostra un testo in basso"),
    "score": NodeType("Punti", "game", (
        Prop("points", "Punti", "number", None, "100", whole=True, hint="Negativi: li toglie. Non si scende sotto 0"),
    ), hint="Aggiunge o toglie punti"),
    "lives": NodeType("Vite", "game", (
        Prop("amount", "Vite", "number", None, "1", whole=True, hint="Negative: le toglie. A 0 la partita finisce"),
    ), hint="Aggiunge o toglie vite"),
    "kill": NodeType("Uccidi il Capitano", "game", hint="Il Capitano muore"),
    "teleport": NodeType("Teletrasporto", "game", (
        Prop("x", "X (centro)", "number", None, "500"),
        Prop("y", "Y (piedi)", "number", None, "300", hint="Come nelle proprietà del Capitano"),
    ), hint="Sposta il Capitano in un punto del livello"),
    "spawn": NodeType("Crea nemico", "game", (
        Prop("name", "Nemico", "choice", "SERGENTE", options=tuple((name, name.capitalize()) for name in ENEMIES)),
        Prop("dx", "In orizzontale", "number", "0", "200", hint="Pixel a destra dell'elemento; negativi a sinistra"),
        Prop("dy", "In verticale", "number", "0", hint="Pixel sopra l'elemento; negativi sotto"),
    ), hint="Fa comparire un nemico vicino all'elemento"),
    "sound": NodeType("Suono", "game", (
        Prop("file", "File", "sound", hint="Un file .wav o .mp3 della cartella suoni del progetto"),
    ), hint="Riproduce un suono"),

    "if": NodeType("If", "flow", (
        Prop("if", "Condizione", "condition", None, "game.chiave = 1",
             hint="= != < <= > >=, uniti da and oppure da or"),
    ), ("yes", "no"), hint="Sceglie il percorso secondo una condizione"),
    "wait": NodeType("Attendi", "flow", (
        Prop("seconds", "Secondi", "number", None, "1", low=0),
    ), hint="Aspetta, poi prosegue"),
    "stop": NodeType("Ferma", "flow", (
        Prop("all", "Anche gli altri avvii", "choice", "no", options=YES_NO,
             hint="Ferma tutti i percorsi in corso dell'oggetto"),
    ), (), hint="Interrompe il percorso"),
    "repeat": NodeType("Ripeti", "flow", (
        Prop("times", "Volte", "number", None, "3", low=1, whole=True),
    ), ("body", "next"), hint="Esegue più volte il percorso ripeti, poi prosegue da poi"),
    "random": NodeType("A caso", "flow", (
        Prop("chance", "Probabilità di sì (%)", "number", "50", low=0, high=100),
    ), ("yes", "no"), hint="Sceglie a caso tra due percorsi"),

    "set": NodeType("Imposta variabile", "memory", (
        Prop("var", "Variabile", "variable", None, "object.contatore",
             hint="object. vale per l'oggetto, level. per il livello, game. per la partita"),
        Prop("op", "Operazione", "choice", "=", options=(("=", "="), ("+", "+"), ("-", "-"))),
        Prop("value", "Valore", "value", None, "1", hint="Numero, testo, variabile o parametro"),
    ), hint="Cambia il valore di una variabile"),
    "send": NodeType("Invia segnale", "memory", (_SIGNAL,), hint="Lo ricevono tutti gli elementi del livello in ascolto"),
}
OUTPUT_LABELS = {"next": "", "yes": "sì", "no": "no", "body": "ripeti"}


def output_label(kind, output):
    return "poi" if kind == "repeat" and output == "next" else OUTPUT_LABELS[output]


def is_start(node):
    """True per i nodi della categoria Avvio. Un tasto azione puo' stare anche a meta' percorso: vedi start_ids."""
    return NODE_TYPES[node["type"]].category == "start"


def has_input(node):
    """True se un'uscita si puo' collegare a questo nodo."""
    return not is_start(node) or node["type"] == "action"


def supports(element, kind):
    """True se un nodo ha effetto su un elemento, uno di ELEMENTS."""
    on = NODE_TYPES[kind].on
    return not on or element in on


def find_prop(kind, key):
    return next((prop for prop in NODE_TYPES[kind].props if prop.key == key), None)


def prop_text(node, key):
    """Valore di una proprieta' come e' scritto, o quello predefinito."""
    return node["props"].get(key) or find_prop(node["type"], key).default or ""


def lasts(node):
    """True se il nodo ferma il percorso almeno per un fotogramma."""
    kind = node["type"]
    return (kind in ("sprite", "wait", "move", "action") or kind == "message" and prop_text(node, "wait") == "yes"
            or kind == "lift" and prop_text(node, "do") == "go")


# ---------------------------------------------------------------------------
# Valori, riferimenti e condizioni
# ---------------------------------------------------------------------------

def is_variable(text):
    """True per il nome di una variabile, o di un valore del Capitano che si puo' solo leggere."""
    scope, _, name = text.partition(".")
    return bool(_VARIABLE.fullmatch(text)) or (scope == "player" and name in PLAYER_VALUES)


def to_number(value):
    """Il valore come numero finito, o None se non lo e'."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def to_text(value):
    """Il valore come testo: 3.0 diventa 3."""
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else f"{value:.10g}"
    return str(value)


def references(text):
    """Nomi tra parentesi graffe in un testo."""
    return _REFERENCE.findall(text)


def fill(text, params, variable):
    """Sostituisce i nomi tra graffe. `params` sono i valori, `variable` legge una variabile."""
    def value(match):
        name = match[1]
        if name in params:
            if params[name] in (None, ""):
                raise Incomplete(name)
            return params[name]
        return to_text(variable(name))

    return _REFERENCE.sub(value, text)


def parse_condition(text):
    """Condizione come (unione, [(sinistra, operatore, destra)]). Solleva ValueError."""
    parts = re.split(r"\s+(and|or)\s+", text.strip(), flags=re.IGNORECASE)
    joins = {part.lower() for part in parts[1::2]}
    if len(joins) > 1:
        raise ValueError("and e or non si possono mischiare: usa due nodi If")
    comparisons = []
    for part in parts[::2]:
        match = _COMPARISON.fullmatch(part.strip())
        if not match:
            raise ValueError(f"condizione non valida '{text}'")
        for side in (match[1], match[3]):
            if any(c in side for c in "<>=!"):
                raise ValueError(f"condizione non valida '{text}'")
            if re.match(r"(object|level|game|player)\.", side) and not is_variable(side):
                raise ValueError(f"variabile non valida '{side}'")
        comparisons.append(match.groups())
    return (joins.pop() if joins else "and"), comparisons


def compare(left, operator, right):
    a, b = to_number(left), to_number(right)
    if a is None or b is None:
        if operator not in ("=", "!="):
            return False
        a, b = to_text(left).casefold(), to_text(right).casefold()
    return {"=": a == b, "!=": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[operator]


def check_value(prop, text, param_names):
    """Solleva ValueError se il testo non va bene per la proprieta'."""
    if "\n" in text or "\r" in text:
        raise ValueError("deve stare su una riga")
    if "{" in text or "}" in text:
        if prop.kind in ("choice", "variable"):
            raise ValueError("qui non si possono usare parametri")
        if set(_REFERENCE.sub("", text)) & set("{}"):
            raise ValueError("parentesi graffe non valide")
        for name in references(text):
            if name not in param_names and not is_variable(name):
                raise ValueError(f"il parametro '{name}' non esiste")
        if prop.kind == "condition":
            parse_condition(text)
        return
    if prop.kind == "number":
        number = to_number(text)
        if number is None:
            raise ValueError(f"'{text}' non è un numero")
        if prop.low is not None and (number < prop.low or prop.above and number == prop.low):
            raise ValueError(f"deve essere {'maggiore di' if prop.above else 'almeno'} {prop.low}")
        if prop.high is not None and number > prop.high:
            raise ValueError(f"deve essere al massimo {prop.high}")
        if prop.whole and not number.is_integer():
            raise ValueError("deve essere un numero intero")
    elif prop.kind == "choice":
        if text not in [value for value, _ in prop.options]:
            raise ValueError(f"valore non valido '{text}'")
    elif prop.kind == "condition":
        parse_condition(text)
    elif prop.kind == "variable":
        if not _VARIABLE.fullmatch(text):
            raise ValueError("deve essere object.nome, level.nome o game.nome, in minuscolo")
    elif prop.kind == "value":
        if re.match(r"(object|level|game|player)\.", text) and not is_variable(text):
            raise ValueError(f"variabile non valida '{text}'")
    elif prop.kind == "signal":
        check_id(text)
    elif prop.kind == "label" and len(text) > LABEL_MAX:
        raise ValueError(f"al massimo {LABEL_MAX} caratteri")


def check_param_value(kind, text):
    """Solleva ValueError se il testo non va bene come valore di un parametro."""
    if any(c in text for c in ",\r\n{}"):
        raise ValueError("non può contenere virgole o parentesi graffe")
    if kind == "number" and text and to_number(text) is None:
        raise ValueError(f"'{text}' non è un numero")
    if kind == "signal" and text:
        check_id(text)


def check_id(name):
    """Solleva ValueError se non va bene come nome di un nodo, di un parametro o di un segnale."""
    if not _NAME.fullmatch(name) or len(name) > NAME_MAX:
        raise ValueError("il nome usa lettere minuscole senza accenti, numeri e _, e inizia con una lettera")


def check_name(name):
    """Solleva ValueError se non va bene come nome di una logica."""
    if not name:
        raise ValueError("La logica deve avere un nome")
    if len(name) > NAME_MAX:
        raise ValueError(f"Il nome può avere al massimo {NAME_MAX} caratteri")
    if any(c in name for c in ",\r\n"):
        raise ValueError("Il nome non può contenere virgole")


# ---------------------------------------------------------------------------
# Grafo
# ---------------------------------------------------------------------------

def find_node(logic, node_id):
    return next((node for node in logic["nodes"] if node["id"] == node_id), None)


def _explore(logic):
    """(nomi degli avvii, nomi dei nodi raggiungibili da questi).

    Un tasto azione e' un avvio se nessun altro avvio ci arriva; in un giro di soli tasti azione,
    come Apri e Chiudi, lo e' il primo del file.
    """
    nodes = {node["id"]: node for node in logic["nodes"]}
    linked = {target for node in logic["nodes"] for target in node["links"].values()}
    starts, found = [], set()

    def follow(node_id):
        starts.append(node_id)
        found.add(node_id)
        queue = [node_id]
        for name in queue:
            for target in nodes[name]["links"].values():
                if target in nodes and target not in found:
                    found.add(target)
                    queue.append(target)

    for node_id, node in nodes.items():
        if is_start(node) and not (has_input(node) and node_id in linked):
            follow(node_id)
    for node_id, node in nodes.items():
        if is_start(node) and node_id not in found:
            follow(node_id)
    return starts, found


def start_ids(logic):
    """Nomi dei nodi da cui parte un percorso."""
    return _explore(logic)[0]


def reachable(logic):
    """Nomi dei nodi raggiungibili da un avvio."""
    return _explore(logic)[1]


def endless_loop(logic):
    """Nome di un nodo che fa parte di un giro senza nodi che durano, o None.

    Il percorso di un repeat torna al suo nodo un numero finito di volte: non conta come giro.
    """
    def targets_of(node_id):
        return iter([target for output, target in nodes[node_id]["links"].items() if output != "body"])

    nodes = {node["id"]: node for node in logic["nodes"] if not lasts(node)}
    state = {}  # 1: in corso, 2: finito
    for first in nodes:
        stack = [(first, targets_of(first))] if first not in state else []
        state.setdefault(first, 1)
        while stack:
            node_id, targets = stack[-1]
            target = next((t for t in targets if t in nodes and state.get(t) != 2), None)
            if target is None:
                state[node_id] = 2
                stack.pop()
            elif state.get(target) == 1:
                return target
            else:
                state[target] = 1
                stack.append((target, targets_of(target)))
    return None


def check(logic):
    """Solleva ValueError, indicando il nodo, se la logica non e' valida."""
    check_name(logic["name"])
    names = [param["name"] for param in logic["params"]]
    for param in logic["params"]:
        try:
            check_id(param["name"])
            if names.count(param["name"]) > 1:
                raise ValueError("nome ripetuto")
            if param["type"] not in PARAM_TYPES:
                raise ValueError(f"type non valido '{param['type']}'")
            check_param_value(param["type"], param["default"])
        except ValueError as e:
            raise ValueError(f"parametro {param['name']}: {e}") from None
    ids = [node["id"] for node in logic["nodes"]]
    for node in logic["nodes"]:
        try:
            check_id(node["id"])
            if ids.count(node["id"]) > 1:
                raise ValueError("nome ripetuto")
            for prop in NODE_TYPES[node["type"]].props:
                text = node["props"].get(prop.key, "")
                if text:
                    try:
                        check_value(prop, text, names)
                    except ValueError as e:
                        raise ValueError(f"{prop.key}: {e}") from None
                elif prop.default is None:
                    raise ValueError(f"manca {prop.key}")
            for output, target in node["links"].items():
                found = find_node(logic, target)
                if found is None:
                    raise ValueError(f"{output}: il nodo '{target}' non esiste")
                if not has_input(found):
                    raise ValueError(f"{output}: '{target}' è un avvio e non ha ingressi")
        except ValueError as e:
            raise ValueError(f"nodo {node['id']}: {e}") from None
    loop = endless_loop(logic)
    if loop:
        raise ValueError(f"nodo {loop}: il giro non contiene nodi che durano, come Attendi")


def clean_props(node):
    """Toglie le proprieta' vuote o uguali al valore predefinito: non si scrivono."""
    for prop in NODE_TYPES[node["type"]].props:
        if node["props"].get(prop.key) in ("", prop.default):
            node["props"].pop(prop.key, None)


# ---------------------------------------------------------------------------
# File
# ---------------------------------------------------------------------------

def parse(text):
    """Legge il file di una logica. Solleva ValueError se non e' valido."""
    logic = {"name": "", "description": "", "params": [], "nodes": []}
    section, title = None, ""
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        header = re.fullmatch(r"(#+)\s*(\w+)\s*(.*)", line)
        if header:
            kind, title = header[2].lower(), header[3].strip()
            if header[1] == "##" and kind == "logic" and section is None:
                section = logic
            elif header[1] == "###" and section is not None and kind == "param":
                section = {"name": title, "type": "", "default": ""}
                logic["params"].append(section)
            elif header[1] == "###" and section is not None and kind == "node":
                section = {"id": title, "type": "", "x": None, "y": None, "props": {}, "links": {}}
                logic["nodes"].append(section)
            else:
                raise ValueError(f"riga non valida '{line}'")
            continue
        key, separator, value = line.partition(":")
        key, value = key.strip().lower(), value.strip()
        if not separator or section is None:
            raise ValueError(f"riga non valida '{line}'")
        if section is logic:
            if key not in ("name", "description"):
                raise ValueError(f"proprietà sconosciuta '{key}'")
            logic[key] = value
        elif "id" not in section:
            if key not in ("type", "default"):
                raise ValueError(f"parametro {title}: proprietà sconosciuta '{key}'")
            section[key] = value
        elif key == "type":
            if value not in NODE_TYPES:
                raise ValueError(f"nodo {title}: type sconosciuto '{value}'")
            section["type"] = value
        elif key == "pos":
            numbers = [to_number(part) for part in value.split(",")]
            if len(numbers) != 2 or None in numbers:
                raise ValueError(f"nodo {title}: pos non valida '{value}'")
            section["x"], section["y"] = (round(number) for number in numbers)
        elif value:
            section["props"][key] = value
    if section is None:
        raise ValueError("deve contenere una sezione '## logic'")
    for i, node in enumerate(logic["nodes"]):
        if not node["type"]:
            raise ValueError(f"nodo {node['id']}: manca type")
        if node["x"] is None:
            node["x"], node["y"] = 100 + i * 250, 200
        kind = NODE_TYPES[node["type"]]
        for key in list(node["props"]):
            if key in kind.outputs:
                node["links"][key] = node["props"].pop(key)
            elif find_prop(node["type"], key) is None:
                raise ValueError(f"nodo {node['id']}: proprietà sconosciuta '{key}'")
        clean_props(node)
    check(logic)
    return logic


def to_file(logic):
    """Contenuto del file di una logica."""
    lines = ["## logic", f"name: {logic['name']}"]
    if logic["description"]:
        lines.append(f"description: {logic['description']}")
    for param in logic["params"]:
        lines += ["", f"### param {param['name']}", f"type: {param['type']}"]
        if param["default"]:
            lines.append(f"default: {param['default']}")
    for node in logic["nodes"]:
        kind = NODE_TYPES[node["type"]]
        lines += ["", f"### node {node['id']}", f"type: {node['type']}", f"pos: {node['x']}, {node['y']}"]
        lines += [f"{prop.key}: {node['props'][prop.key]}" for prop in kind.props if node["props"].get(prop.key)]
        lines += [f"{output}: {node['links'][output]}" for output in kind.outputs if node["links"].get(output)]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Uso negli oggetti
# ---------------------------------------------------------------------------

def find(name, logics):
    """Logica con il nome indicato, maiuscole a parte, o None."""
    return next((logic for logic in logics if name and logic["name"].casefold() == name.casefold()), None)


def find_param(logic, name):
    return next((param for param in logic["params"] if param["name"] == name), None)


def param_values(logic, given):
    """Valore di ogni parametro per un oggetto; None se manca."""
    return {param["name"]: given.get(param["name"]) or param["default"] or None for param in logic["params"]}


def used_params(logic):
    """Parametri usati da un nodo raggiungibile."""
    live = reachable(logic)
    names = {name for node in logic["nodes"] if node["id"] in live
             for text in node["props"].values() for name in references(text)}
    return [param for param in logic["params"] if param["name"] in names]


def goto_param(node):
    """Nome del parametro che decide il livello di un goto, o None se e' un nome fisso o da collegare."""
    match = _REFERENCE.fullmatch(node["props"].get("level", ""))
    return match[1] if match and not is_variable(match[1]) else None


def goto_nodes(logic):
    """Goto raggiungibili la cui destinazione si conosce prima di giocare."""
    live = reachable(logic)
    return [node for node in logic["nodes"] if node["type"] == "goto" and node["id"] in live
            and not any(is_variable(name) for name in references(node["props"].get("level", "")))]


def goto_target(logic, node, given):
    """Livello a cui porta un goto per un oggetto con quei parametri, o None se e' da collegare."""
    try:
        return fill(node["props"].get("level", ""), param_values(logic, given), lambda name: "") or None
    except Incomplete:
        return None


def unsupported(logic, element):
    """Nomi dei tipi di nodo raggiungibili che non hanno effetto su un elemento, uno di ELEMENTS."""
    live = reachable(logic)
    return list(dict.fromkeys(NODE_TYPES[node["type"]].label for node in logic["nodes"]
                              if node["id"] in live and not supports(element, node["type"])))


def has_win(logic):
    live = reachable(logic)
    return any(node["type"] == "win" and node["id"] in live for node in logic["nodes"])


def warnings(logic):
    """Problemi che non impediscono di usare la logica: (nome del nodo o None, testo)."""
    found = []
    live = reachable(logic)
    if not any(is_start(node) for node in logic["nodes"]):
        found.append((None, "Manca un nodo di avvio: la logica non parte mai"))
    for node in logic["nodes"]:
        if node["id"] not in live:
            found.append((node["id"], "Nodo non raggiungibile da un avvio"))
        elif node["type"] == "goto" and not node["props"].get("level"):
            found.append((node["id"], "Goto da collegare"))
        elif node["type"] in ("image", "sound") and not node["props"]:
            found.append((node["id"], "Immagine da scegliere" if node["type"] == "image" else "Suono da scegliere"))
        elif is_start(node) and not node["links"]:
            found.append((node["id"], "Avvio senza un nodo successivo"))
        elif node["type"] == "repeat" and "body" not in node["links"]:
            found.append((node["id"], "Manca il percorso da ripetere"))
    return found


def describe(node):
    """Al massimo due righe con le proprieta' principali di un nodo."""
    kind, props = node["type"], node["props"]
    lines = []
    if kind in ("hitcapitano", "hitnpc") and props.get("when"):
        lines.append({"stay": "finché dura", "exit": "alla fine"}[props["when"]])
    elif kind == "action":
        lines.append(f"\"{props.get('label', 'Usa')}\"")
    elif kind == "timer":
        lines.append(f"dopo {props['after']} s" + (f", ogni {props['every']} s" if props.get("every") else ""))
    elif kind == "sprite":
        cycles = prop_text(node, "cycles")
        lines.append((f"{cycles} ciclo" if cycles == "1" else f"{cycles} cicli")
                     + (" al contrario" if props.get("reverse") else ""))
        if props.get("end"):
            lines.append({"first": "poi torna al primo", "loop": "poi continua"}[props["end"]])
    elif kind == "explosion":
        radius = prop_text(node, "radius")
        lines.append("solo l'oggetto" if radius == "0" else f"raggio {radius}")
    elif kind == "goto":
        lines.append(props.get("level") or "da collegare")
    elif kind == "message":
        lines.append(props["text"])
        lines.append(f"{prop_text(node, 'seconds')} s" + (", aspetta" if props.get("wait") else ""))
    elif kind == "if":
        lines.append(props["if"])
    elif kind == "wait":
        lines.append(f"{props['seconds']} s")
    elif kind == "stop" and props.get("all"):
        lines.append("tutti i percorsi")
    elif kind == "set":
        lines.append(f"{props['var']} {prop_text(node, 'op')} {props['value']}")
    elif kind == "near":
        lines.append(f"entro {props['radius']}")
    elif kind in ("signal", "send"):
        lines.append(props["signal"])
    elif kind == "arrive" and props.get("end"):
        lines.append({"start": "alla partenza", "end": "all'arrivo"}[props["end"]])
    elif kind in ("image", "sound"):
        name = props.get("image" if kind == "image" else "file", "")
        lines.append(name.replace("\\", "/").rpartition("/")[2] or "da scegliere")
    elif kind == "move":
        lines.append(f"{prop_text(node, 'dx')}, {prop_text(node, 'dy')}")
        lines.append(f"in {props['seconds']} s" if props.get("seconds") else "subito")
    elif kind == "behavior":
        lines.append(prop_text(node, "mode").capitalize())
    elif kind == "lift":
        lines.append({"stop": "fermo", "auto": "riprende la spola"}.get(prop_text(node, "do")) or
                     {"other": "va al capolinea opposto", "start": "va alla partenza", "end": "va all'arrivo"}[prop_text(node, "to")])
    elif kind in ("score", "lives"):
        amount = props["points" if kind == "score" else "amount"]
        lines.append(amount if amount[0] in "-+{" else f"+{amount}")
    elif kind == "teleport":
        lines.append(f"a {props['x']}, {props['y']}")
    elif kind == "spawn":
        lines.append(prop_text(node, "name").capitalize())
        if props.get("dx") or props.get("dy"):
            lines.append(f"a {prop_text(node, 'dx')}, {prop_text(node, 'dy')}")
    elif kind == "repeat":
        lines.append(f"{props['times']} volte" if props["times"] != "1" else "1 volta")
    elif kind == "random":
        lines.append(f"{prop_text(node, 'chance')}% sì")
    if is_start(node):
        extra = (["una volta"] if props.get("once") else []) + ([f"se {props['if']}"] if props.get("if") else [])
        if extra:
            lines.append(", ".join(extra))
    return lines[:2]


# ---------------------------------------------------------------------------
# Creazione e modifica
# ---------------------------------------------------------------------------

def free_name(base, logics):
    """`base`, o `base 2`, `base 3`... se il nome e' gia' preso."""
    name, number = base[:NAME_MAX].strip(), 1
    while find(name, logics):
        number += 1
        suffix = f" {number}"
        name = base[:NAME_MAX - len(suffix)].strip() + suffix
    return name


def free_id(base, taken):
    name, number = base, 1
    while name in taken:
        number += 1
        name = f"{base}_{number}"
    return name


def new_node(logic, kind, x, y):
    """Aggiunge un nodo con i valori iniziali del suo tipo."""
    base = {"if": "controllo", "goto": "vai", "set": "imposta", "wait": "attesa", "message": "messaggio",
            "sprite": "anima", "explosion": "esplode", "hide": "nascondi", "show": "mostra", "win": "vittoria",
            "stop": "ferma", "hitcapitano": "tocco", "hitnpc": "tocco_npc", "hitbullet": "colpo",
            "action": "tasto", "timer": "tempo", "levelstart": "inizio", "near": "vicino", "signal": "segnale",
            "destroyed": "distrutto", "sight": "avvistato", "arrive": "arrivo", "image": "immagine", "move": "sposta",
            "behavior": "comportamento", "lift": "ascensore", "score": "punti", "lives": "vite", "kill": "uccide",
            "teleport": "teletrasporto", "spawn": "nemico", "sound": "suono", "repeat": "ripeti", "random": "caso",
            "send": "invia"}[kind]
    node = {"id": free_id(base, {node["id"] for node in logic["nodes"]}), "type": kind, "x": round(x), "y": round(y),
            "props": {prop.key: prop.new for prop in NODE_TYPES[kind].props if prop.new}, "links": {}}
    logic["nodes"].append(node)
    return node


def remove_nodes(logic, ids):
    logic["nodes"] = [node for node in logic["nodes"] if node["id"] not in ids]
    for node in logic["nodes"]:
        node["links"] = {output: target for output, target in node["links"].items() if target not in ids}


def copy_nodes(logic, ids):
    """Duplica i nodi con i collegamenti tra loro e restituisce i nomi delle copie."""
    taken = {node["id"] for node in logic["nodes"]}
    names, copies = {}, []
    for node in [node for node in logic["nodes"] if node["id"] in ids]:
        names[node["id"]] = free_id(re.sub(r"_\d+$", "", node["id"]), taken)
        taken.add(names[node["id"]])
        copies.append(copy.deepcopy(node))
    for node in copies:
        node.update(id=names[node["id"]], x=node["x"] + 40, y=node["y"] + 40,
                    links={output: names[target] for output, target in node["links"].items() if target in names})
    logic["nodes"] += copies
    return set(names.values())


def rename_node(logic, old, new):
    for node in logic["nodes"]:
        if node["id"] == old:
            node["id"] = new
        node["links"] = {output: new if target == old else target for output, target in node["links"].items()}


def connect(logic, source, output, target):
    """Collega un'uscita a un nodo, o la scollega con None. Solleva ValueError se non si puo'."""
    links = find_node(logic, source)["links"]
    before = links.get(output)
    links.pop(output, None)
    if target is None:
        return
    if not has_input(find_node(logic, target)):
        raise ValueError("Un avvio non ha ingressi, tranne Tasto azione")
    links[output] = target
    if endless_loop(logic):
        del links[output]
        if before:
            links[output] = before
        raise ValueError("Il giro deve contenere un nodo che dura, come Attendi o Avvia sprite")
    if is_start(find_node(logic, target)):
        find_node(logic, target)["props"].pop("once", None)  # a meta' percorso il tasto si aspetta ogni volta


def rename_param(logic, old, new):
    """Cambia nome a un parametro, anche dove i nodi lo usano."""
    find_param(logic, old)["name"] = new
    for node in logic["nodes"]:
        for key, text in node["props"].items():
            node["props"][key] = text.replace(f"{{{old}}}", f"{{{new}}}")


def param_in_use(logic, name):
    return any(name in references(text) for node in logic["nodes"] for text in node["props"].values())


def same_graph(first, second):
    """True se due logiche fanno la stessa cosa: contano nodi e parametri, non nome e disposizione."""
    def essence(logic):
        return ([(p["name"], p["type"], p["default"]) for p in logic["params"]],
                {node["id"]: (node["type"], node["props"], node["links"]) for node in logic["nodes"]})

    return essence(first) == essence(second)


# ---------------------------------------------------------------------------
# Modelli
# ---------------------------------------------------------------------------

_TEMPLATES = (
    """## logic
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
""",
    """## logic
name: Portale con chiave
description: Si apre solo con la chiave, poi porta a un altro livello

### param destinazione
type: level

### param cicli
type: number
default: 3

### node tocco
type: hitcapitano
pos: 100, 300
next: controllo

### node controllo
type: if
pos: 350, 300
if: game.chiave = 1
yes: anima
no: avviso

### node anima
type: sprite
pos: 600, 200
cycles: {cicli}
next: vai

### node vai
type: goto
pos: 850, 200
level: {destinazione}

### node avviso
type: message
pos: 600, 400
text: Serve la chiave, cercala nel livello
""",
    """## logic
name: Porta
description: Si apre con il tasto azione; da aperta porta a un altro livello

### param destinazione
type: level

### node tasto
type: action
pos: 100, 200
label: Apri
once: yes
next: anima

### node anima
type: sprite
pos: 350, 200
next: aperta

### node aperta
type: set
pos: 600, 200
var: object.aperta
value: 1

### node passa
type: hitcapitano
pos: 100, 400
when: stay
if: object.aperta = 1
next: vai

### node vai
type: goto
pos: 350, 400
level: {destinazione}
""",
    """## logic
name: Chiave
description: Si raccoglie una volta sola e resta per tutta la partita

### node inizio
type: levelstart
pos: 100, 200
if: game.chiave = 1
next: nascondi

### node tocco
type: hitcapitano
pos: 100, 400
once: yes
next: prendi

### node prendi
type: set
pos: 350, 400
var: game.chiave
value: 1
next: avviso

### node avviso
type: message
pos: 600, 400
text: Hai trovato la chiave!
next: nascondi

### node nascondi
type: hide
pos: 850, 300
""",
    """## logic
name: Barile
description: Esplode dopo tre colpi

### param raggio
type: number
default: 150

### node colpo
type: hitbullet
pos: 100, 300
next: conta

### node conta
type: set
pos: 350, 300
var: object.colpi
op: +
value: 1
next: controllo

### node controllo
type: if
pos: 600, 300
if: object.colpi >= 3
yes: esplode

### node esplode
type: explosion
pos: 850, 300
radius: {raggio}
""",
    """## logic
name: Porta Apri ed Entra
description: Il tasto azione prima apre la porta, poi fa entrare in un altro livello

### param destinazione
type: level

### node apri
type: action
pos: 100, 200
label: Apri
next: anima

### node anima
type: sprite
pos: 350, 200
next: entra

### node entra
type: action
pos: 600, 200
label: Entra
next: vai

### node vai
type: goto
pos: 850, 200
level: {destinazione}
""",
    """## logic
name: Leva
description: Con il tasto azione invia un segnale a porte, ascensori e altri elementi del livello

### param segnale
type: signal

### node tasto
type: action
pos: 100, 200
label: Tira
next: anima

### node anima
type: sprite
pos: 350, 200
next: invia

### node invia
type: send
pos: 600, 200
signal: {segnale}
""",
    """## logic
name: Porta a distanza
description: Si apre quando riceve un segnale; da aperta porta a un altro livello

### param segnale
type: signal

### param destinazione
type: level

### node segnale
type: signal
pos: 100, 200
signal: {segnale}
once: yes
next: anima

### node anima
type: sprite
pos: 350, 200
next: entra

### node entra
type: action
pos: 600, 200
label: Entra
next: vai

### node vai
type: goto
pos: 850, 200
level: {destinazione}
""",
    """## logic
name: Ascensore a chiamata
description: Per un ascensore fermo: un segnale lo manda all'arrivo, poi torna alla partenza

### param segnale
type: signal

### node chiamata
type: signal
pos: 100, 200
signal: {segnale}
next: sale

### node sale
type: lift
pos: 350, 200
to: end
next: sosta

### node sosta
type: wait
pos: 600, 200
seconds: 2
next: torna

### node torna
type: lift
pos: 850, 200
to: start
""",
    """## logic
name: Ponte che crolla
description: Per una piattaforma: si rompe poco dopo che il Capitano ci è salito

### param attesa
type: number
default: 1

### node passo
type: hitcapitano
pos: 100, 200
next: attesa

### node attesa
type: wait
pos: 350, 200
seconds: {attesa}
next: crolla

### node crolla
type: explosion
pos: 600, 200
""",
    """## logic
name: Segnale alla morte
description: Per un nemico: quando viene ucciso invia un segnale, per esempio a una porta

### param segnale
type: signal

### node ucciso
type: destroyed
pos: 100, 200
next: invia

### node invia
type: send
pos: 350, 200
signal: {segnale}
""",
)
TEMPLATES = {logic["name"]: logic for logic in map(parse, _TEMPLATES)}


def from_template(name, logics):
    """Copia di un modello, o una logica vuota con None, con un nome libero."""
    logic = copy.deepcopy(TEMPLATES[name]) if name else {"description": "", "params": [], "nodes": []}
    logic["name"] = free_name(name or "Nuova logica", logics)
    return logic


# ---------------------------------------------------------------------------
# Conversione degli eventi semplici
# ---------------------------------------------------------------------------

# Testo del tasto azione quando l'oggetto non ne ha uno suo
_LABELS = {"open": "Apri", "goto": "Entra", "explosion": "Fai esplodere", "win": "Usa"}
_STARTS = {"hitcapitano": "tocco", "hitnpc": "tocco_npc", "hitbullet": "colpo", "action": "tasto"}


def _logic_from_events(events, animated):
    """(logica, parametri dell'oggetto) che equivalgono a {evento: (azione, valore)}.

    Con `animated` il primo evento, qualunque sia, fa partire l'animazione e l'azione la aspetta.
    Se gli eventi che possono farlo sono piu' di uno, object.animata vale 0 prima, 1 durante e 2 dopo.
    """
    kinds = {event: kind for event, (kind, _) in events.items()}
    values = {}

    def param_name(base, event):
        return base if list(kinds.values()).count(kinds[event]) == 1 else f"{base}_{event}"

    for event, (kind, value) in events.items():
        if kind == "goto" and value:
            values[param_name("destinazione", event)] = value
        elif kind == "explosion" and value:
            values[param_name("raggio", event)] = to_text(float(value))

    if kinds == {"hitcapitano": "goto"} and not animated:
        return copy.deepcopy(TEMPLATES["Portale"]), values
    if kinds == {"action": "open", "hitcapitano": "goto"}:
        return copy.deepcopy(TEMPLATES["Porta"]), values

    logic = {"name": "", "description": "Creata dagli eventi semplici dell'oggetto", "params": [], "nodes": []}
    has_open = "open" in kinds.values()

    def is_gated(event):
        """Finche' l'oggetto e' chiuso il contatto non ha effetto."""
        return has_open and event == "hitcapitano" and kinds[event] != "open"

    shared = animated and sum(not is_gated(event) for event in kinds) > 1
    y = 200

    def add(node_id, kind, x, props=None, **links):
        logic["nodes"].append({"id": node_id, "type": kind, "x": x, "y": y, "props": props or {}, "links": links})

    for event, kind in kinds.items():
        gated = is_gated(event)
        props, conditions = {}, []
        if event == "action":
            props["label"] = _LABELS[kind]
        if shared:
            conditions.append("object.animata != 1")
        elif animated and not gated:
            props["once"] = "yes"
        if event in ("hitcapitano", "hitnpc") and (shared or gated):
            props["when"] = "stay"  # vale anche per chi e' ancora li' quando l'animazione finisce
        if gated:
            conditions.append("object.aperta = 1")
        elif kind == "open" and shared:
            conditions.append("object.aperta = 0")
        if conditions:
            props["if"] = " and ".join(conditions)

        act = f"{kind}_{event}"
        if kind == "goto":
            name = param_name("destinazione", event)
            logic["params"].append({"name": name, "type": "level", "default": ""})
            action = ("goto", {"level": f"{{{name}}}"})
        elif kind == "explosion":
            name = param_name("raggio", event)
            logic["params"].append({"name": name, "type": "number", "default": "0"})
            action = ("explosion", {"radius": f"{{{name}}}"})
        elif kind == "open":
            action = ("set", {"var": "object.aperta", "value": "1"})
        else:
            action = ("win", {})
        if animated and not shared and not gated:
            add(_STARTS[event], event, 100, props, next=f"anima_{event}")
            add(f"anima_{event}", "sprite", 350, next=act)
            add(act, action[0], 600, action[1])
        elif shared and not gated:
            first, playing, sprite, done = (f"{name}_{event}" for name in ("prima", "inizia", "anima", "finita"))
            add(_STARTS[event], event, 100, props, next=first)
            add(first, "if", 350, {"if": "object.animata = 0"}, yes=playing, no=act)
            add(playing, "set", 600, {"var": "object.animata", "value": "1"}, next=sprite)
            add(sprite, "sprite", 850, next=done)
            add(done, "set", 1100, {"var": "object.animata", "value": "2"}, next=act)
            add(act, action[0], 1350, action[1])
        else:
            add(_STARTS[event], event, 100, props, next=act)
            add(act, action[0], 350, action[1])
        y += 150
    logic["name"] = " ".join(f"{event} {kind}" for event, kind in kinds.items()).capitalize()
    if animated:
        logic["name"] = logic["name"][:NAME_MAX - 8].strip() + " animato"
    return logic, values


def convert(events, animated, logics):
    """Trova o aggiunge a `logics` la logica equivalente agli eventi: (nome, parametri dell'oggetto)."""
    logic, values = _logic_from_events(events, animated)
    found = next((other for other in logics if same_graph(other, logic)), None)
    if found is None:
        logic["name"] = free_name(logic["name"], logics)
        logics.append(logic)
        found = logic
    return found["name"], values
