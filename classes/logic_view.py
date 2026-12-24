"""Schermate delle logiche: l'elenco di quelle del progetto e il grafo a nodi di una."""

import copy
import math
import re
import time

import arcade

from . import config, logiche
from . import editor_ui as ui
from .config import LEVELS, LOGICS
from .editor_page import STATUS_H, TOP_H, EditorPage
from .logiche import NODE_TYPES

PALETTE_W, SIDE_W = 190, 300
NODE_W, HEAD_H, LINE_H = 190, 28, 17
PORT_R = 6
MIN_ZOOM, MAX_ZOOM = 0.2, 2.0
CATEGORY_COLORS = {
    "start": (74, 203, 128, 255), "object": (196, 132, 252, 255), "game": (112, 160, 245, 255),
    "flow": (250, 204, 21, 255), "memory": (45, 212, 191, 255),
}
LINK = (147, 155, 171, 255)
PARAM_TYPES = tuple(logiche.PARAM_TYPES.items())
# Nome proposto per il parametro che decide un valore elemento per elemento
PARAM_NAMES = {"level": "destinazione", "signal": "segnale"}
PICKED = ("level", "signal", "image", "sound")  # proprieta' che si scelgono da un elenco


def users_text(logic):
    count = len(config.logic_users(logic["name"]))
    return "Non usata" if not count else "Usata da un elemento" if count == 1 else f"Usata da {count} elementi"


def find_problems(logic):
    """Avvisi della logica, compresi i goto verso livelli che non esistono: (nodo o None, testo)."""
    found = logiche.warnings(logic)
    for node in logiche.goto_nodes(logic):
        name = node["props"].get("level", "")
        if name and not logiche.references(name) and config.level_index(name) is None:
            found.append((node["id"], f"Il livello {name} non esiste"))
    for node in logic["nodes"]:
        image, sound = (node["props"].get(key, "") if node["type"] == kind else ""
                        for kind, key in (("image", "image"), ("sound", "file")))
        if image and not logiche.references(image) and config.find_image(image) is None:
            found.append((node["id"], f"Immagine non trovata: {image}"))
        if sound and not logiche.references(sound) and config.find_sound(sound) is None:
            found.append((node["id"], f"Suono non trovato: {sound}"))
    return found


def shorten(text, limit):
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."


class _LogicPage(EditorPage):
    """Azioni comuni alle due schermate."""

    def _keys(self, key, modifiers):
        """Scorciatoie comuni. Restituisce True se il tasto e' una di queste."""
        editor = self.editor
        if key == arcade.key.F5:
            editor.playtest()
        elif modifiers & arcade.key.MOD_CTRL and key == arcade.key.S:
            editor.save_level()
        elif modifiers & arcade.key.MOD_CTRL and key == arcade.key.Z:
            (self.redo if modifiers & arcade.key.MOD_SHIFT else self.undo)()
        elif modifiers & arcade.key.MOD_CTRL and key == arcade.key.Y:
            self.redo()
        else:
            return False
        return True

    def undo(self):
        self.editor.undo()
        self._refresh()

    def redo(self):
        self.editor.redo()
        self._refresh()

    def _refresh(self):
        """Dopo Annulla o Ripeti: le logiche possono essere cambiate, o non esserci piu'."""

    def _rename(self, logic, focus="name"):
        def apply(values):
            if values["name"] != logic["name"]:
                config.rename_logic(logic, values["name"])
            logic["description"] = values["description"]

        self.editor.open_dialog("Nome della logica", [
            ("name", "Nome", logic["name"], "text"), ("description", "Descrizione", logic["description"], "text"),
        ], apply, "Cambiando il nome si aggiornano gli elementi di tutti i livelli", focus)

    def _delete(self, logic, done):
        """Elimina una logica; se e' in uso chiede conferma."""
        def delete():
            config.delete_logic(logic)
            self.editor._commit()
            self.editor._notify(f"{logic['name']} eliminata. Ctrl+Z per ripristinarla", seconds=4)
            done()

        count = len(config.logic_users(logic["name"]))
        if not count:
            delete()
            return
        self.editor.confirm(f"Eliminare {logic['name']}?", [
            "La usa un elemento, che resterà senza logica." if count == 1 else
            f"La usano {count} elementi, che resteranno senza logica.",
        ], "Elimina", delete, ui.BUTTON_DANGER)

    def _duplicate(self, logic):
        new = copy.deepcopy(logic)
        new["name"] = logiche.free_name(logic["name"], LOGICS)
        config.add_logic(new)
        self.editor._commit()
        return new


# ----------------------------------------------------------------------
# Elenco
# ----------------------------------------------------------------------

class LogicListView(_LogicPage):
    """Elenco delle logiche del progetto."""

    ROW_H, GAP = 58, 8

    def __init__(self, editor, selected=None):
        super().__init__(editor)
        self.scroll = 0
        self._last_click = (None, 0.0)
        self.selected = selected  # file della logica scelta
        self._refresh()

    def _refresh(self):
        self.logics = sorted(LOGICS, key=lambda logic: logic["name"].casefold())
        self.info = {logic["file"]: (users_text(logic), find_problems(logic)) for logic in self.logics}
        files = [logic["file"] for logic in self.logics]
        if self.selected not in files:
            self.selected = files[0] if files else None

    def _current(self):
        return next((logic for logic in self.logics if logic["file"] == self.selected), None)

    def close(self):
        self.window.show_view(self.editor)

    def open(self, logic):
        self.editor._commit()
        self.window.show_view(LogicView(self.editor, logic))

    def new(self):
        self.editor.new_logic(self.open)

    def _copy(self, logic):
        self.selected = self._duplicate(logic)["file"]
        self._refresh()

    # --- Disegno ---

    def _shown(self):
        return max(1, int((self.window.height - TOP_H - STATUS_H - 40) // (self.ROW_H + self.GAP)))

    def on_draw(self):
        self.clear(color=ui.CANVAS)
        if not self.editor.dialog_open:
            self._refresh()  # una finestra puo' aver cambiato nome o descrizione
        self.rects = []
        editor = self.editor
        w, h = self.window.width, self.window.height
        shown = self._shown()
        self.scroll = max(0, min(self.scroll, len(self.logics) - shown))
        width = min(1100, w - 48)
        x, y = (w - width) // 2, h - TOP_H - 20
        if not self.logics:
            ui.draw_label("Il progetto non ha ancora logiche", w / 2, h / 2 + 20, size=14, bold=True, anchor_x="center")
            ui.draw_label("Una logica dice cosa fa un elemento: si disegna una volta e si assegna a quanti elementi si vuole",
                          w / 2, h / 2 - 8, ui.MUTED, 11, anchor_x="center")
        hovered = None
        for logic in self.logics[self.scroll:self.scroll + shown]:
            y -= self.ROW_H
            if self._draw_row(logic, x, y, width):
                hovered = logic
            y -= self.GAP
        right = self._draw_header("Logiche", (
            ("Torna all'editor", 116, self.close, True, ui.RAISED),
            ("Salva", 58, editor.save_level, True, ui.ACCENT if editor.is_dirty else ui.RAISED),
            ("Ripeti", 58, self.redo, bool(editor._redo), ui.RAISED),
            ("Annulla", 64, self.undo, editor.can_undo, ui.RAISED),
            ("Nuova logica", 100, self.new, True, ui.RAISED),
        ))
        count = len(self.logics)
        ui.draw_label(f"{count} nel progetto", right + 16, h - TOP_H / 2 - 1, ui.MUTED, 10)
        problems = self.info[(hovered or self._current())["file"]][1] if self.logics else []
        self._draw_footer(problems[0][1] if problems else "", "Doppio clic: apri     Ctrl+N: nuova     Canc: elimina     Esc: torna",
                          ui.WARNING)
        self._draw_toast()
        editor.draw_dialog()

    def _draw_row(self, logic, x, y, width):
        users, problems = self.info[logic["file"]]
        chosen = logic["file"] == self.selected
        hover = self._hovering(x, y, x + width, y + self.ROW_H)
        ui.draw_box(x, y, width, self.ROW_H, ui.ACCENT_DARK if chosen else ui.HOVER if hover else ui.RAISED,
                    ui.ACCENT if chosen else ui.BORDER, radius=6)
        self.rects.append((x, y, x + width, y + self.ROW_H, lambda: self._click(logic)))
        ui.draw_label(logic["name"], x + 18, y + 38, size=13, bold=True)
        ui.draw_label(shorten(logic["description"] or "Senza descrizione", int((width - 560) / 6)), x + 18, y + 17, ui.MUTED, 10)
        bx = x + width - 12
        for label, bw, action in (
            ("Elimina", 66, lambda: self._delete(logic, self._refresh)), ("Rinomina", 72, lambda: self._rename(logic)),
            ("Duplica", 66, lambda: self._copy(logic)), ("Apri", 54, lambda: self.open(logic)),
        ):
            bx -= bw
            self._draw_button(bx, y + 14, bw, 30, label, action)
            bx -= 7
        ui.draw_label(users, bx - 12, y + (38 if problems else 30), ui.TEXT, 10, anchor_x="right")
        if problems:
            ui.draw_label("Un problema" if len(problems) == 1 else f"{len(problems)} problemi", bx - 12, y + 18,
                          ui.WARNING, 9, bold=True, anchor_x="right")
        return hover

    # --- Input ---

    def _click(self, logic):
        now = time.time()
        previous, clicked = self._last_click
        self._last_click = (logic["file"], now)
        self.selected = logic["file"]
        if previous == logic["file"] and now - clicked < 0.35:
            self.open(logic)

    def on_mouse_press(self, x, y, button, modifiers):
        self.on_mouse_motion(x, y, 0, 0)
        if self.editor.dialog_open:
            self.editor.dialog_press(x, y, button)
        elif button == arcade.MOUSE_BUTTON_LEFT:
            self._click_button(x, y)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.editor.dialog_open:
            self.editor.dialog_scroll(scroll_y)
        elif scroll_y:
            self.scroll -= 1 if scroll_y > 0 else -1

    def on_key_press(self, key, modifiers):
        current = self._current()
        if self.editor.dialog_open:
            self.editor.dialog_key(key, modifiers)
        elif self._keys(key, modifiers):
            pass
        elif modifiers & arcade.key.MOD_CTRL:
            if key == arcade.key.N:
                self.new()
            elif key == arcade.key.L:
                self.close()
            elif key == arcade.key.D and current:
                self._copy(current)
        elif key == arcade.key.ESCAPE:
            self.close()
        elif current and key in (arcade.key.ENTER, arcade.key.NUM_ENTER):
            self.open(current)
        elif current and key == arcade.key.DELETE:
            self._delete(current, self._refresh)
        elif current and key in (arcade.key.UP, arcade.key.DOWN):
            index = self.logics.index(current) + (1 if key == arcade.key.DOWN else -1)
            index = max(0, min(index, len(self.logics) - 1))
            self.selected = self.logics[index]["file"]
            self.scroll = max(index - self._shown() + 1, min(self.scroll, index))


# ----------------------------------------------------------------------
# Grafo
# ----------------------------------------------------------------------

def node_height(node):
    return HEAD_H + 12 + LINE_H * max(1, len(logiche.describe(node)))


def port_place(node, output):
    """Punto di un'uscita sul lato destro del nodo, in coordinate della vista (y verso l'alto)."""
    outputs = NODE_TYPES[node["type"]].outputs
    n = outputs.index(output)
    return node["x"] + NODE_W, -node["y"] + ((len(outputs) - 1) / 2 - n) * 24


class LogicView(_LogicPage):
    """Grafo di una logica. `back` e' la schermata a cui tornare; senza, l'elenco."""

    def __init__(self, editor, logic, back=None):
        super().__init__(editor)
        self.file = logic["file"]
        self.back = back
        self.selected = set()   # nomi dei nodi
        self.camera = arcade.Camera2D()
        self.zoom = 1.0
        self.view_center = (0.0, 0.0)
        self.palette_scroll = 0
        self._drag = None       # cio' che si sta trascinando: dizionario con "kind"
        self._last_click = (None, 0.0)
        self._hint = ""
        self._cache = (None, [])
        self.fit()

    @property
    def logic(self):
        """La logica aperta: dopo Annulla e' un altro dizionario con lo stesso file. None se non c'e' piu'."""
        return next((logic for logic in LOGICS if logic["file"] == self.file), None)

    def problems(self):
        """Avvisi, ricalcolati solo quando la logica o i nomi dei livelli cambiano."""
        state = self.logic, [level["name"] for level in LEVELS]
        if self._cache[0] != state:
            self._cache = copy.deepcopy(state), find_problems(self.logic)
        return self._cache[1]

    def close(self):
        self.editor._commit()
        self.window.show_view(self.back or LogicListView(self.editor, self.file))

    def _refresh(self):
        if self.logic is None:
            self.close()
            return
        self.selected &= {node["id"] for node in self.logic["nodes"]}

    def _node(self, node_id):
        return logiche.find_node(self.logic, node_id)

    def _waits_key(self, node):
        """True per un tasto azione a meta' percorso, che non e' un avvio."""
        return node["type"] == "action" and node["id"] not in logiche.start_ids(self.logic)

    def _props(self, node):
        """Proprieta' da mostrare: a meta' percorso il tasto azione si aspetta ogni volta, senza once."""
        waits = self._waits_key(node)
        return [prop for prop in NODE_TYPES[node["type"]].props if not (waits and prop.key == "once")]

    def _single(self):
        """Il nodo selezionato, se e' uno solo."""
        return self._node(next(iter(self.selected))) if len(self.selected) == 1 else None

    def _change(self, action):
        """Esegue una modifica; se la logica non sarebbe piu' valida la annulla e solleva ValueError."""
        logic = self.logic
        before = copy.deepcopy(logic)
        try:
            action()
            logiche.check(logic)
        except ValueError:
            logic.clear()
            logic.update(before)
            raise

    def _try(self, action):
        """Come _change, ma mostra l'errore come messaggio. Restituisce True se la modifica e' riuscita."""
        try:
            self._change(action)
        except ValueError as e:
            text = str(e)
            self.editor._notify(text[:1].upper() + text[1:], error=True, seconds=5)
            return False
        self.editor._commit()
        return True

    # --- Vista e coordinate ---

    def _area(self):
        return PALETTE_W, STATUS_H, self.window.width - SIDE_W, self.window.height - TOP_H

    def _in_area(self, x, y):
        left, bottom, right, top = self._area()
        return left <= x < right and bottom <= y < top

    def _to_world(self, x, y):
        left, bottom, right, top = self._area()
        return (self.view_center[0] + (x - (left + right) / 2) / self.zoom,
                self.view_center[1] + (y - (bottom + top) / 2) / self.zoom)

    def fit(self):
        """Inquadra tutti i nodi."""
        nodes = self.logic["nodes"]
        left, bottom, right, top = self._area()
        if not nodes:
            self.zoom, self.view_center = 1.0, (300.0, -200.0)
            return
        x1, x2 = min(n["x"] for n in nodes), max(n["x"] for n in nodes) + NODE_W
        y1, y2 = min(-n["y"] for n in nodes) - 60, max(-n["y"] for n in nodes) + 60
        self.zoom = max(MIN_ZOOM, min((right - left - 80) / (x2 - x1), (top - bottom - 80) / (y2 - y1), 1.0))
        self.view_center = (x1 + x2) / 2, (y1 + y2) / 2

    def _node_at(self, x, y):
        if not self._in_area(x, y):
            return None
        wx, wy = self._to_world(x, y)
        for node in reversed(self.logic["nodes"]):
            if node["x"] <= wx <= node["x"] + NODE_W and abs(wy + node["y"]) <= node_height(node) / 2:
                return node
        return None

    def _port_at(self, x, y):
        """Uscita sotto il mouse, come (nome del nodo, uscita), o None."""
        if not self._in_area(x, y):
            return None
        point = self._to_world(x, y)
        reach = max(PORT_R + 5, 9 / self.zoom)
        found = [(math.dist(point, port_place(node, output)), node["id"], output)
                 for node in self.logic["nodes"] for output in NODE_TYPES[node["type"]].outputs]
        distance, node_id, output = min(found, default=(reach + 1, "", ""))
        return (node_id, output) if distance <= reach else None

    # --- Azioni ---

    def add_node(self, kind, x=None, y=None, source=None):
        """Aggiunge un nodo con il centro in (x, y) della vista, o al centro; `source` e' l'uscita da collegare."""
        if x is None:
            x, y = self.view_center
            while any(abs(n["x"] + NODE_W / 2 - x) < 20 and abs(-n["y"] - y) < 20 for n in self.logic["nodes"]):
                x, y = x + 30, y - 30
        added = []

        def add():
            node = logiche.new_node(self.logic, kind, x - NODE_W / 2, -y)
            added.append(node["id"])
            if source:
                logiche.connect(self.logic, *source, node["id"])

        if self._try(add):
            self.selected = set(added)

    def _pick_node(self, x, y, source):
        """Elenco dei nodi da collegare all'uscita trascinata nel vuoto."""
        rows = [(kind, node.label, node.hint, False, CATEGORY_COLORS[node.category])
                for kind, node in NODE_TYPES.items() if logiche.has_input({"type": kind})]
        self.editor.show_rows("Aggiungi un nodo", "Viene collegato all'uscita che hai trascinato", rows,
                              lambda kind: self.add_node(kind, x + NODE_W / 2, y, source))

    def delete_selected(self):
        if self.selected:
            count = len(self.selected)
            logiche.remove_nodes(self.logic, self.selected)
            self.selected = set()
            self.editor._commit()
            self.editor._notify(f"{'Nodo eliminato' if count == 1 else f'{count} nodi eliminati'}. Ctrl+Z per ripristinare")

    def duplicate_selected(self):
        if self.selected:
            self.selected = logiche.copy_nodes(self.logic, self.selected)
            self.editor._commit()

    def _select_all(self):
        self.selected = {node["id"] for node in self.logic["nodes"]}

    # --- Modifica di un nodo ---

    def _values_note(self):
        """Parametri e variabili che si possono scrivere nei campi."""
        params = [f"{{{param['name']}}}" for param in self.logic["params"]]
        texts = [text for logic in LOGICS for node in logic["nodes"] for text in node["props"].values()]
        names = sorted({name for text in texts for name in re.findall(r"\b(?:object|level|game)\.[a-z][a-z0-9_]*", text)})
        parts = [f"Parametri: {', '.join(params)}"] if params else []
        parts += [f"Variabili: {', '.join(names)}"] if names else []
        return shorten("     ".join(parts), 92)

    def edit_node(self, node, focus=None):
        """Finestra con il nome e tutte le proprieta' di un nodo."""
        kind = NODE_TYPES[node["type"]]
        node_id = node["id"]
        props = self._props(node)

        def field_kind(prop):
            if prop.kind == "choice" and len(prop.options) <= 3:
                return prop.options
            if prop.kind in ("choice", "level", "image", "sound"):
                return lambda field: self._pick_field(prop, field)
            return "text"

        fields = [(prop.key, prop.label, logiche.prop_text(node, prop.key), field_kind(prop)) for prop in props]
        fields.append(("id", "Nome del nodo", node_id, "text"))

        def apply(values):
            def change():
                name = values["id"]
                if name != node_id:
                    if self._node(name):
                        raise ValueError("c'è già un nodo con questo nome")
                    logiche.check_id(name)
                    logiche.rename_node(self.logic, node_id, name)
                target = self._node(name)
                for prop in props:
                    self._set_value(target, prop, values[prop.key])
                    if not values[prop.key] and prop.default is None:
                        raise ValueError(f"manca un valore: {prop.label.lower()}")
                logiche.clean_props(target)

            try:
                self._change(change)
            except ValueError as e:
                # Nella finestra si legge il nome del campo, non quello della proprieta'
                text = str(e).removeprefix(f"nodo {values['id']}: ")
                for prop in kind.props:
                    if text.startswith(f"{prop.key}: "):
                        text = f"{prop.label}: {text[len(prop.key) + 2:]}"
                raise ValueError(text) from None
            self.selected = {values["id"]}

        text_props = [prop for prop in props if field_kind(prop) == "text"]
        hint = next((prop.hint for prop in kind.props if prop.key == focus), "")
        note = self._values_note() if any(p.kind in ("condition", "text", "value", "number") for p in text_props) else ""
        self.editor.open_dialog(kind.label, fields, apply, note or hint, focus or (text_props or [None])[0] and
                                (focus or text_props[0].key), width=600)

    def _set_prop(self, node_id, key, value):
        def change():
            node = self._node(node_id)
            node["props"][key] = value
            logiche.clean_props(node)

        self._try(change)

    # --- Valori scelti da un elenco ---

    def _param_rows(self, kind, current):
        """Parametri del tipo indicato, o la proposta di crearne uno."""
        rows = [(f"{{{param['name']}}}", f"Parametro {param['name']}", "Si sceglie in ogni elemento",
                 current == f"{{{param['name']}}}", CATEGORY_COLORS["memory"])
                for param in self.logic["params"] if param["type"] == kind]
        if not rows and kind in PARAM_NAMES:
            new = self._new_param(kind)
            rows.append((new, f"Nuovo parametro {new[1:-1]}", "Si sceglie in ogni elemento", False, CATEGORY_COLORS["memory"]))
        return rows

    def _new_param(self, kind):
        """Nome tra graffe del parametro proposto per un livello o un segnale; lo crea _set_value."""
        name = logiche.free_id(PARAM_NAMES[kind], {param["name"] for param in self.logic["params"]})
        return f"{{{name}}}"

    def _set_value(self, node, prop, value):
        """Scrive una proprieta', creando il parametro appena proposto se e' stato scelto."""
        if prop.kind in PARAM_NAMES and value == self._new_param(prop.kind):
            self.logic["params"].append({"name": value[1:-1], "type": prop.kind, "default": ""})
        node["props"][prop.key] = value

    def _pick_value(self, prop, current, apply, on_new=None):
        """Mostra le scelte per una proprieta'; `on_new` fa scrivere un segnale nuovo."""
        editor = self.editor
        if prop.kind == "level":
            rows = self._param_rows("level", current)
            rows += [(level["name"], level["name"], "Lo stesso livello per tutti gli elementi", current == level["name"], None)
                     for level in LEVELS]
            editor.show_rows("Scegli il livello", "Con un parametro ogni elemento porta dove vuoi", rows, apply)
        elif prop.kind == "signal":
            editor.pick_signal(current, apply, on_new, self._param_rows("signal", current))
        elif prop.kind == "image":
            params, browse = self._param_rows("image", current), object()

            def choose(value):
                if value is browse:
                    editor._open_picker("object", current, apply)
                else:
                    apply(value)

            if params:
                editor.show_rows("Scegli l'immagine", "Con un parametro ogni oggetto ha la sua",
                                 [*params, (browse, "Un file...", "La stessa immagine per tutti", False, ui.ACCENT)], choose)
            else:
                choose(browse)
        elif prop.kind == "sound":
            sounds = config.list_sounds()
            if not sounds:
                editor._notify("Copia i file .wav o .mp3 nella cartella suoni del progetto", error=True, seconds=5)
            else:
                editor.show_rows("Scegli il suono", "Per aggiungerne altri, copiali nella cartella suoni",
                                 [(file, file.partition("/")[2], "", file == current, None) for file in sounds], apply)
        else:
            editor.show_rows(prop.label, prop.hint, [(value, label, "", value == current, None)
                                                     for value, label in prop.options], apply)

    def _pick_field(self, prop, field):
        """Sceglie un valore nella finestra di un nodo."""
        self.editor.ui_manager.disable()
        self._pick_value(prop, field.text, field.set)
        if not self.editor.picker:
            self.editor.ui_manager.enable()

    def _pick_prop(self, node, prop):
        """Sceglie un valore dal pannello, senza aprire la finestra del nodo."""
        node_id = node["id"]
        self._pick_value(prop, logiche.prop_text(node, prop.key),
                         lambda value: self._try(lambda: (self._set_value(self._node(node_id), prop, value),
                                                          logiche.clean_props(self._node(node_id)))),
                         lambda: self.edit_node(self._node(node_id), prop.key))

    # --- Parametri ---

    def edit_param(self, param=None):
        """Finestra di un parametro, o di uno nuovo."""
        old = param["name"] if param else None
        users = [sprite for _, sprite in config.logic_users(self.logic["name"])]

        def apply(values):
            name, kind, default = values["name"], values["type"], values["default"]

            def change():
                logic = self.logic
                logiche.check_id(name)
                if name != old and logiche.find_param(logic, name):
                    raise ValueError("c'è già un parametro con questo nome")
                if kind == "level" and default and config.level_index(default) is None:
                    raise ValueError(f"il livello {default} non esiste")
                if old is None:
                    logic["params"].append({"name": name, "type": kind, "default": default})
                    return
                logiche.rename_param(logic, old, name)
                logiche.find_param(logic, name).update(type=kind, default=default)

            self._change(change)
            for sprite in users if old else ():
                value = sprite.get("params", {}).get(old)
                config.set_param(sprite, old, None)
                try:
                    logiche.check_param_value(kind, value or "")
                    config.set_param(sprite, name, value)
                except ValueError:
                    pass  # il valore non va bene per il nuovo tipo: resta da completare

        self.editor.open_dialog("Parametro" if param else "Nuovo parametro", [
            ("name", "Nome", old or logiche.free_id("valore", {p["name"] for p in self.logic["params"]}), "text"),
            ("type", "Tipo", param["type"] if param else "level", PARAM_TYPES),
            ("default", "Predefinito", param["default"] if param else "", "text"),
        ], apply, "Il valore predefinito vale per gli elementi che non ne hanno uno. Può restare vuoto", "name", width=650)

    def delete_param(self, param):
        name = param["name"]
        if logiche.param_in_use(self.logic, name):
            self.editor._notify(f"Un nodo usa ancora {{{name}}}: cambialo prima di eliminare il parametro", error=True, seconds=5)
            return
        self.logic["params"].remove(param)
        for _, sprite in config.logic_users(self.logic["name"]):
            config.set_param(sprite, name, None)
        self.editor._commit()

    # --- Disegno ---

    def on_draw(self):
        self.clear(color=ui.CANVAS)
        if self.logic is None:
            return
        self.rects = []
        self._hint = ""
        left, bottom, right, top = self._area()
        problems = {}
        for node_id, text in self.problems():
            problems.setdefault(node_id, []).append(text)
        self.camera.match_window()
        self.camera.zoom = self.zoom
        # Il centro dell'area utile non e' quello della finestra
        self.camera.position = (self.view_center[0] + (self.window.width / 2 - (left + right) / 2) / self.zoom,
                                self.view_center[1] + (self.window.height / 2 - (bottom + top) / 2) / self.zoom)
        free = self._drag is None and not self.editor.dialog_open
        port = self._drag["port"] if self._drag and self._drag["kind"] == "link" else self._port_at(*self.mouse) if free else None
        hovered = self._node_at(*self.mouse) if free or self._drag and self._drag["kind"] == "link" else None
        with self.camera.activate():
            self._draw_grid()
            self._draw_graph(problems, port, hovered)
        self._draw_palette()
        self._draw_side(problems)
        self._draw_top()
        if self._drag and self._drag["kind"] == "new" and self._drag["moved"]:
            kind = NODE_TYPES[self._drag["type"]]
            x, y = self.mouse
            ui.draw_box(x - 70, y - 15, 140, 30, ui.HOVER, CATEGORY_COLORS[kind.category])
            ui.draw_label(kind.label, x, y + 1, size=10, anchor_x="center")
        self._draw_hints(problems, port, hovered)
        self._draw_toast()
        self.editor.draw_dialog()

    def _draw_grid(self):
        left, bottom, right, top = self._area()
        (x1, y1), (x2, y2) = self._to_world(left, bottom), self._to_world(right, top)
        step = 50 if self.zoom >= 0.5 else 200
        points = []
        for x in range(math.floor(x1 / step) * step, math.ceil(x2) + 1, step):
            points += [(x, y1), (x, y2)]
        for y in range(math.floor(y1 / step) * step, math.ceil(y2) + 1, step):
            points += [(x1, y), (x2, y)]
        arcade.draw_lines(points, (255, 255, 255, 10), 1)

    def _draw_graph(self, problems, port, hovered):
        logic = self.logic
        nodes = {node["id"]: node for node in logic["nodes"]}
        linking = self._drag if self._drag and self._drag["kind"] == "link" else None
        for node in logic["nodes"]:
            for output, target in node["links"].items():
                if not (linking and linking["moved"] and (node["id"], output) == port):
                    active = node["id"] in self.selected or target in self.selected or (node["id"], output) == port
                    self._draw_link(port_place(node, output), nodes[target], active)
        for node in logic["nodes"]:
            landing = linking and node is hovered and linking["moved"] and logiche.has_input(node)
            self._draw_node(node, node["id"] in problems, landing, port)
        if linking and linking["moved"]:
            start, end = port_place(nodes[port[0]], port[1]), self._to_world(*self.mouse)
            arcade.draw_line(*start, *end, ui.ACCENT, 3)
            arcade.draw_circle_filled(*end, PORT_R - 1, ui.ACCENT)
        if self._drag and self._drag["kind"] == "box":
            (x1, y1), (x2, y2) = self._drag["start"], self._to_world(*self.mouse)
            box = min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2)
            arcade.draw_lrbt_rectangle_filled(*box, (*ui.ACCENT[:3], 40))
            arcade.draw_lrbt_rectangle_outline(*box, ui.ACCENT, 1)

    def _draw_link(self, start, target, active):
        (x1, y1), (x2, y2) = start, (target["x"], -target["y"])
        reach = max(50, abs(x2 - x1) / 2)
        if x2 < x1 + 20:
            # Torna indietro: passa sotto ai due nodi
            low = min(y1, y2) - node_height(target) / 2 - 60
            p = (x1, y1), (x1 + 120, low - 30), (x2 - 120, low - 30), (x2, y2)
        else:
            p = (x1, y1), (x1 + reach, y1), (x2 - reach, y2), (x2, y2)
        points = []
        for n in range(25):
            t = n / 24
            weights = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
            points.append(tuple(sum(k * point[axis] for k, point in zip(weights, p)) for axis in (0, 1)))
        color = ui.ACCENT if active else LINK
        (px, py), length = points[-3], math.dist(points[-3], (x2, y2)) or 1
        ux, uy = (x2 - px) / length, (y2 - py) / length
        arcade.draw_line_strip([*points[:-1], (x2 - ux * 9, y2 - uy * 9)], color, 3 if active else 2)
        arcade.draw_triangle_filled(x2, y2, x2 - ux * 12 - uy * 6, y2 - uy * 12 + ux * 6,
                                    x2 - ux * 12 + uy * 6, y2 - uy * 12 - ux * 6, color)

    def _draw_node(self, node, problem, landing, active_port):
        kind = NODE_TYPES[node["type"]]
        color = CATEGORY_COLORS[kind.category]
        height = node_height(node)
        x, bottom = node["x"], -node["y"] - height / 2
        top = bottom + height
        selected = node["id"] in self.selected
        if selected or landing:
            ui.draw_box(x - 3, bottom - 3, NODE_W + 6, height + 6, CATEGORY_COLORS["start"] if landing else ui.ACCENT, radius=10)
        ui.draw_box(x, bottom, NODE_W, height, ui.RAISED, ui.WARNING if problem else ui.BORDER, radius=7)
        ui.draw_box(x + 8, top - HEAD_H + 7, 4, HEAD_H - 12, color, radius=2)
        ui.draw_label(kind.label, x + 20, top - HEAD_H / 2, color, 11, bold=True)
        # Accanto alle uscite con un nome il testo si accorcia per non finirci sopra
        limit = 27 if len(kind.outputs) < 2 else 22
        for i, line in enumerate(logiche.describe(node)):
            ui.draw_label(shorten(line, limit), x + 12, top - HEAD_H - 8 - i * LINE_H, ui.TEXT, 9.5)
        for output in kind.outputs:
            px, py = port_place(node, output)
            active = (node["id"], output) == active_port
            linked = output in node["links"]
            radius = PORT_R + 3 if active else PORT_R
            arcade.draw_circle_filled(px, py, radius, ui.WHITE if active else ui.TEXT if linked else ui.MUTED)
            arcade.draw_circle_filled(px, py, radius - 2, color if linked else ui.CANVAS)
            label = logiche.output_label(node["type"], output)
            if label:
                ui.draw_label(label, px - 12, py, ui.MUTED, 9, anchor_x="right")

    def _draw_palette(self):
        """Nodi da aggiungere, divisi per categoria."""
        h = self.window.height
        arcade.draw_lrbt_rectangle_filled(0, PALETTE_W, STATUS_H, h - TOP_H, ui.SURFACE)
        arcade.draw_line(PALETTE_W, STATUS_H, PALETTE_W, h - TOP_H, ui.BORDER, 1)
        room = h - TOP_H - STATUS_H
        content = 12 + len(NODE_TYPES) * 28 + len(logiche.CATEGORIES) * 30
        self.palette_scroll = max(0, min(self.palette_scroll, content - room))
        y = h - TOP_H - 6 + self.palette_scroll
        for category, title in logiche.CATEGORIES.items():
            y -= 22
            if STATUS_H + 6 < y < h - TOP_H - 6:
                ui.draw_label(title, 14, y + 6, CATEGORY_COLORS[category], 9, bold=True)
            y -= 8
            for name, kind in NODE_TYPES.items():
                if kind.category != category:
                    continue
                y -= 28
                if y < STATUS_H or y + 24 > h - TOP_H:
                    continue  # fuori dallo spazio visibile
                hover = self._hovering(10, y, PALETTE_W - 10, y + 24) and self._drag is None
                ui.draw_box(10, y + 4, PALETTE_W - 20, 24, ui.HOVER if hover else ui.RAISED, ui.BORDER, radius=4)
                ui.draw_box(15, y + 9, 3, 14, CATEGORY_COLORS[category], radius=1)
                ui.draw_label(kind.label, 25, y + 17, size=10)
                self.rects.append((10, y + 4, PALETTE_W - 10, y + 28, lambda name=name: self._start_new(name)))
                if hover:
                    self._hint = f"{kind.hint}. Trascinalo nel grafo, o clic per aggiungerlo al centro"

    def _draw_top(self):
        logic, editor = self.logic, self.editor
        h = self.window.height
        right = self._draw_header(shorten(logic["name"], 40), (
            ("Indietro", 72, self.close, True, ui.RAISED),
            ("Salva", 58, editor.save_level, True, ui.ACCENT if editor.is_dirty else ui.RAISED),
            ("Ripeti", 58, self.redo, bool(editor._redo), ui.RAISED),
            ("Annulla", 64, self.undo, editor.can_undo, ui.RAISED),
            ("Adatta", 60, self.fit, True, ui.RAISED),
        ))
        ui.draw_label(users_text(logic), right + 16, h - TOP_H / 2 - 1, ui.MUTED, 10)

    def _draw_row(self, x, y, w, label, value, action, hint, color=ui.TEXT):
        """Valore cliccabile del pannello di destra. Restituisce la y sotto di esso."""
        hover = self._hovering(x, y - 24, x + w, y)
        ui.draw_box(x, y - 24, w, 24, ui.HOVER if hover else ui.RAISED, ui.BORDER, radius=4)
        ui.draw_label(label, x + 8, y - 11, ui.MUTED, 9)
        ui.draw_label(shorten(str(value), max(6, int((w - 24 - len(label) * 6.2) / 6.4))), x + w - 8, y - 11, color, 10,
                      anchor_x="right")
        self.rects.append((x, y - 24, x + w, y, action))
        if hover:
            self._hint = hint
        return y - 30

    def _draw_side(self, problems):
        """Pannello di destra: il nodo selezionato oppure la logica."""
        w, h = self.window.width, self.window.height
        left = w - SIDE_W
        arcade.draw_lrbt_rectangle_filled(left, w, STATUS_H, h - TOP_H, ui.SURFACE)
        arcade.draw_line(left, STATUS_H, left, h - TOP_H, ui.BORDER, 1)
        x, y, width = left + 14, h - TOP_H - 24, SIDE_W - 28
        node = self._single()
        if node:
            y = self._draw_node_panel(x, y, width, node)
            texts = problems.get(node["id"], [])
        elif self.selected:
            ui.draw_label(f"{len(self.selected)} nodi selezionati", x, y, size=13, bold=True)
            y -= 34
            texts = []
        else:
            y = self._draw_logic_panel(x, y, width)
            texts = [text if node_id is None else f"{node_id}: {text}" for node_id, found in problems.items() for text in found]
        if self.selected:
            half = (width - 7) / 2
            self._draw_button(x, y - 28, half, 28, "Duplica", self.duplicate_selected)
            self._draw_button(x + half + 7, y - 28, half, 28, "Elimina", self.delete_selected, fill=ui.DANGER_DARK)
            y -= 48
        for text in texts[:8]:
            ui.draw_label(shorten(text, 46), x, y - 6, ui.WARNING, 9, bold=True)
            y -= 18

    def _draw_node_panel(self, x, y, w, node):
        kind = NODE_TYPES[node["type"]]
        ui.draw_label(kind.label, x, y, CATEGORY_COLORS[kind.category], 13, bold=True)
        hint = kind.hint
        if node["type"] == "action":
            hint = "Qui il percorso aspetta il tasto" if self._waits_key(node) else "Avvio: si tocca e si preme il tasto"
        ui.draw_label(shorten(hint, 50), x, y - 22, ui.MUTED, 9)
        y -= 42
        for prop in self._props(node):
            value = logiche.prop_text(node, prop.key)
            if prop.kind == "choice" and len(prop.options) <= 3:
                ui.draw_label(prop.label, x, y - 8, ui.MUTED, 9)
                y -= 20
                width = (w - 6 * (len(prop.options) - 1)) / len(prop.options)
                for i, (option, label) in enumerate(prop.options):
                    if self._draw_button(x + i * (width + 6), y - 26, width, 26, label,
                                         lambda option=option, key=prop.key: self._set_prop(node["id"], key, option),
                                         fill=ui.ACCENT_DARK if option == value else ui.RAISED):
                        self._hint = prop.hint
                y -= 34
            elif prop.kind in PICKED or prop.kind == "choice":
                shown = dict(prop.options).get(value, value) or ("da collegare" if prop.kind == "level" else "da scegliere")
                y = self._draw_row(x, y, w, prop.label, shown, lambda prop=prop: self._pick_prop(node, prop),
                                   prop.hint, ui.TEXT if value else ui.WARNING)
            else:
                y = self._draw_row(x, y, w, prop.label, value or "-", lambda key=prop.key: self.edit_node(node, key),
                                   prop.hint or "Clic per cambiare il valore")
        return self._draw_row(x, y, w, "Nome del nodo", node["id"], lambda: self.edit_node(node, "id"),
                              "Compare negli avvisi della console durante il gioco") - 8

    def _draw_logic_panel(self, x, y, w):
        logic = self.logic
        ui.draw_label("Logica", x, y, size=13, bold=True)
        y -= 20
        y = self._draw_row(x, y, w, "Nome", logic["name"], lambda: self._rename(logic),
                           "Cambiando il nome si aggiornano gli elementi di tutti i livelli")
        y = self._draw_row(x, y, w, "Descrizione", logic["description"] or "-",
                           lambda: self._rename(logic, "description"), "Compare nell'elenco delle logiche")
        ui.draw_label("PARAMETRI", x, y - 12, ui.MUTED, 9, bold=True)
        y -= 26
        for param in logic["params"]:
            detail = logiche.PARAM_TYPES[param["type"]] + (f", {param['default']}" if param["default"] else "")
            self._draw_row(x, y, w - 30, param["name"], detail, lambda param=param: self.edit_param(param),
                           f"Ogni elemento ha il suo valore. Nei nodi si scrive {{{param['name']}}}")
            if self._draw_button(x + w - 24, y - 24, 24, 24, "x", lambda param=param: self.delete_param(param)):
                self._hint = f"Elimina il parametro {param['name']}"
            y -= 30
        if self._draw_button(x, y - 28, w, 28, "Aggiungi parametro", self.edit_param):
            self._hint = "Un valore che ogni elemento decide per conto suo, come il livello di destinazione"
        return y - 48

    def _draw_hints(self, problems, port, hovered):
        text, color = self._hint, ui.TEXT
        if not text and port:
            text = "Trascina su un nodo per collegarlo, nel vuoto per aggiungerne uno"
            if port[1] in self._node(port[0])["links"]:
                text += ", clic destro per scollegare"
        elif not text:
            node_id = hovered["id"] if hovered else next(iter(self.selected)) if len(self.selected) == 1 else None
            found = problems.get(node_id) if node_id else next(iter(problems.values()), None)
            if found:
                text, color = found[0], ui.WARNING
            elif node_id:
                text = NODE_TYPES[self._node(node_id)["type"]].hint
        self._draw_footer(text, "Maiusc: seleziona più nodi     Doppio clic: proprietà     Ctrl+D: duplica     Canc: elimina     F: adatta",
                          color)

    # --- Input ---

    def _start_new(self, kind):
        self._drag = {"kind": "new", "type": kind, "x": self.mouse[0], "y": self.mouse[1], "moved": False}

    def on_mouse_press(self, x, y, button, modifiers):
        self.on_mouse_motion(x, y, 0, 0)
        if self.editor.dialog_open:
            self.editor.dialog_press(x, y, button)
            return
        if self._drag:
            return
        left_button = button == arcade.MOUSE_BUTTON_LEFT
        if left_button and self._click_button(x, y) or not self._in_area(x, y):
            return
        port = self._port_at(x, y)
        if port:
            if left_button:
                self._drag = {"kind": "link", "port": port, "x": x, "y": y, "moved": False}
            elif port[1] in self._node(port[0])["links"]:
                self._try(lambda: logiche.connect(self.logic, *port, None))
            return
        node = self._node_at(x, y)
        shift = modifiers & arcade.key.MOD_SHIFT
        if not left_button or node is None:
            if left_button and shift:
                self._drag = {"kind": "box", "start": self._to_world(x, y), "x": x, "y": y, "moved": False}
            else:
                self._drag = {"kind": "pan", "x": x, "y": y, "moved": False, "deselect": left_button}
            return
        now = time.time()
        previous, clicked = self._last_click
        self._last_click = (node["id"], now)
        if shift:
            self.selected ^= {node["id"]}
            return
        if previous == node["id"] and now - clicked < 0.35:
            self.edit_node(node)
            return
        if node["id"] not in self.selected:
            self.selected = {node["id"]}
        self._drag = {"kind": "move", "x": x, "y": y, "moved": False,
                      "from": {n["id"]: (n["x"], n["y"]) for n in self.logic["nodes"] if n["id"] in self.selected}}

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.on_mouse_motion(x, y, dx, dy)
        drag = self._drag
        if drag is None:
            return
        drag["moved"] = drag["moved"] or math.hypot(x - drag["x"], y - drag["y"]) >= 4
        if not drag["moved"]:
            return
        if drag["kind"] == "pan":
            self.view_center = self.view_center[0] - dx / self.zoom, self.view_center[1] - dy / self.zoom
        elif drag["kind"] == "move":
            step = 1 if modifiers & arcade.key.MOD_ALT else 10
            for node_id, (old_x, old_y) in drag["from"].items():
                node = self._node(node_id)
                node["x"] = round((old_x + (x - drag["x"]) / self.zoom) / step) * step
                node["y"] = round((old_y - (y - drag["y"]) / self.zoom) / step) * step

    def on_mouse_release(self, x, y, button, modifiers):
        drag, self._drag = self._drag, None
        if drag is None:
            return
        kind = drag["kind"]
        if kind == "move":
            self.editor._commit()
        elif kind == "pan" and drag["deselect"] and not drag["moved"]:
            self.selected = set()
        elif kind == "box":
            (x1, y1), (x2, y2) = drag["start"], self._to_world(x, y)
            self.selected |= {
                node["id"] for node in self.logic["nodes"]
                if min(x1, x2) < node["x"] + NODE_W and node["x"] < max(x1, x2) and min(y1, y2) < -node["y"] < max(y1, y2)
            }
        elif kind == "new":
            if not drag["moved"]:
                self.add_node(drag["type"])
            elif self._in_area(x, y):
                self.add_node(drag["type"], *self._to_world(x, y))
        elif kind == "link" and drag["moved"] and self._in_area(x, y):
            target = self._node_at(x, y)
            if target:
                self._try(lambda: logiche.connect(self.logic, *drag["port"], target["id"]))
            else:
                self._pick_node(*self._to_world(x, y), drag["port"])

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.editor.dialog_open:
            self.editor.dialog_scroll(scroll_y)
        elif scroll_y and x < PALETTE_W:
            self.palette_scroll -= scroll_y * 40
        elif scroll_y and self._in_area(x, y):
            # Resta fermo il punto sotto il mouse
            before = self._to_world(x, y)
            self.zoom = max(MIN_ZOOM, min(self.zoom * (1.15 if scroll_y > 0 else 1 / 1.15), MAX_ZOOM))
            after = self._to_world(x, y)
            self.view_center = self.view_center[0] + before[0] - after[0], self.view_center[1] + before[1] - after[1]

    def on_key_press(self, key, modifiers):
        if self.editor.dialog_open:
            self.editor.dialog_key(key, modifiers)
        elif self._drag:
            if key == arcade.key.ESCAPE:
                drag, self._drag = self._drag, None
                for node_id, position in drag.get("from", {}).items():
                    self._node(node_id).update(x=position[0], y=position[1])
        elif self._keys(key, modifiers):
            pass
        elif modifiers & arcade.key.MOD_CTRL:
            if key == arcade.key.D:
                self.duplicate_selected()
            elif key == arcade.key.A:
                self._select_all()
        elif key == arcade.key.ESCAPE:
            if self.selected:
                self.selected = set()
            else:
                self.close()
        elif key == arcade.key.DELETE:
            self.delete_selected()
        elif key == arcade.key.F:
            self.fit()
        elif key in (arcade.key.ENTER, arcade.key.NUM_ENTER, arcade.key.E) and self._single():
            self.edit_node(self._single())
