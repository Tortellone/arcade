"""Esecuzione di una logica per un singolo elemento. Le regole sono in spec/logiche_spec.md."""

import random

from . import logiche

MAX_STEPS = 1000  # nodi in un fotogramma, per un percorso
# Nodi che da soli non producono niente di visibile: un tasto azione che porta solo qui non serve
_QUIET = ("sprite", "goto", "if", "wait", "stop", "set", "repeat", "random")


class _Run:
    """Percorso in corso, partito da un avvio."""

    def __init__(self, node_id, scored):
        self.node_id = node_id  # nodo da eseguire o, durante un'attesa, quello che la causa
        self.scored = scored    # i nemici uccisi danno punti: l'ha causato il Capitano
        self.seconds = None     # tempo che manca alla fine dell'attesa
        self.busy = None        # funzione che dice se cio' che si aspetta e' ancora in corso
        self.key = False        # aspetta il tasto azione
        self.repeats = []       # repeat in corso, dal piu' esterno: [nome del nodo, volte rimaste]

    @property
    def paused(self):
        return self.seconds is not None or self.busy is not None or self.key


class Esecutore:
    """`owner` e' l'elemento (elemento.Elemento), con i metodi dei nodi che il suo tipo accetta.

    `game` esegue gli effetti sul gioco: GameView, nei metodi raccolti sotto "Logiche".
    """

    def __init__(self, logic, params, owner, game):
        self.logic = logic
        self.owner = owner
        self.game = game
        self.params = logiche.param_values(logic, params)
        self.nodes = {node["id"]: node for node in logic["nodes"]}
        self.starts = {}  # tipo -> nodi di avvio
        for node in map(self.nodes.get, logiche.start_ids(logic)):
            if logiche.supports(owner.element, node["type"]):
                self.starts.setdefault(node["type"], []).append(node)
        self.variables = {}
        self.runs = {}    # nome dell'avvio -> percorso
        self._fired = set()
        self._touching = {}
        self._inside = set()   # avvii near in cui il Capitano e' entro il raggio
        self._survivors = {}   # percorsi che continuano se l'elemento viene distrutto
        self._warned = set()
        self._time = 0.0
        self._timers = {}  # nome dell'avvio -> (prossimo scatto, intervallo o None)
        for node in self.starts.get("timer", ()):
            try:
                every = self._number(node, "every") if node["props"].get("every") else None
                self._timers[node["id"]] = self._number(node, "after"), every
            except logiche.Incomplete as e:
                self._warn(node, e)

    # --- Valori ---

    def _warn(self, node, problem):
        text = str(problem)
        if isinstance(problem, logiche.Incomplete):
            text = f"il parametro '{problem}' è da completare"
        if (node["id"], text) not in self._warned:
            self._warned.add((node["id"], text))
            print(f"Logica {self.logic['name']}, nodo {node['id']}: {text}")

    def _variable(self, name):
        scope, _, key = name.partition(".")
        if scope == "player":
            return self.game.player_value(key)
        return self._scope(scope).get(key, 0.0)

    def _scope(self, scope):
        return {"object": self.variables, "level": self.game.level_vars, "game": self.game.game_vars}[scope]

    def _text(self, node, key):
        return logiche.fill(logiche.prop_text(node, key), self.params, self._variable)

    def _number(self, node, key):
        """Valore numerico di una proprieta'; un parametro che non va bene conta come da completare."""
        prop = logiche.find_prop(node["type"], key)
        text = self._text(node, key)
        try:
            logiche.check_value(prop, text, ())
        except ValueError:
            names = logiche.references(logiche.prop_text(node, key))
            raise logiche.Incomplete(", ".join(names)) from None
        return float(text)

    def _operand(self, text):
        if logiche.is_variable(text):
            return self._variable(text)
        text = logiche.fill(text, self.params, self._variable)
        number = logiche.to_number(text)
        return text if number is None else number

    def _holds(self, condition):
        join, comparisons = logiche.parse_condition(condition)
        results = [logiche.compare(self._operand(left), operator, self._operand(right))
                   for left, operator, right in comparisons]
        return all(results) if join == "and" else any(results)

    # --- Avvii ---

    def _ready(self, node):
        """True se l'avvio puo' scattare: non e' in corso, non e' esaurito e la sua condizione e' vera."""
        if self.owner.destroyed and node["type"] != "destroyed" or node["id"] in self.runs:
            return False
        if node["id"] in self._fired and node["props"].get("once"):
            return False
        return self._allowed(node)

    def _allowed(self, node):
        """True se la condizione del nodo e' vera, o manca."""
        try:
            return not node["props"].get("if") or self._holds(node["props"]["if"])
        except logiche.Incomplete as e:
            self._warn(node, e)
            return False

    def _start(self, node, scored):
        if not self._ready(node):
            return
        self._fired.add(node["id"])
        run = self.runs[node["id"]] = _Run(node["links"].get("next"), scored)
        self._proceed(node["id"], run, 0.0)

    def fire(self, kind, scored=False, when=None):
        """Fa scattare gli avvii di un tipo."""
        for node in self.starts.get(kind, ()):
            if when is None or logiche.prop_text(node, "when") == when:
                self._start(node, scored)

    def contact(self, kind, touching, scored=False):
        """Contatto di questo fotogramma con il Capitano (hitcapitano) o con un NPC (hitnpc)."""
        before = self._touching.get(kind, False)
        self._touching[kind] = touching
        if touching:
            if not before:
                self.fire(kind, scored, "enter")
            self.fire(kind, scored, "stay")
        elif before and self.owner.reacts:
            self.fire(kind, scored, "exit")

    def fire_timers(self):
        for node in self.starts.get("timer", ()):
            due, every = self._timers.get(node["id"], (None, None))
            if due is None or self._time < due:
                continue
            if every:
                due += every * (int((self._time - due) / every) + 1)
            self._timers[node["id"]] = (due if every else None), every
            self._start(node, scored=False)

    def fire_near(self, distance):
        """`distance` e' quella tra il centro dell'elemento e il Capitano."""
        for node in self.starts.get("near", ()):
            try:
                inside = distance <= self._number(node, "radius")
            except logiche.Incomplete as e:
                self._warn(node, e)
                continue
            if not inside:
                self._inside.discard(node["id"])
            elif node["id"] not in self._inside:
                self._inside.add(node["id"])
                self._start(node, scored=True)

    def fire_signal(self, name, scored):
        for node in self.starts.get("signal", ()):
            try:
                if self._text(node, "signal") == name:
                    self._start(node, scored)
            except logiche.Incomplete as e:
                self._warn(node, e)

    def sighting(self, sees):
        """Il nemico vede il Capitano in questo fotogramma, oppure no: scatta quando lo avvista."""
        before, self._touching["sight"] = self._touching.get("sight", False), sees
        if sees and not before:
            self.fire("sight", scored=True)

    def arrived(self, end):
        """L'ascensore ha raggiunto il capolinea `end`: start o end."""
        for node in self.starts.get("arrive", ()):
            if logiche.prop_text(node, "end") in ("any", end):
                self._start(node, scored=False)

    def owner_destroyed(self, scored):
        """L'elemento e' stato distrutto: prosegue solo il percorso che lo ha fatto."""
        self.runs, self._survivors = self._survivors, {}
        self.fire("destroyed", scored)

    # --- Tasto azione ---

    def _waiting_key(self):
        """Percorso che aspetta il tasto azione e puo' riceverlo ora, come (avvio, percorso), o None."""
        for start_id, run in self.runs.items():
            if run.key:
                node = self.nodes[run.node_id]
                if self._allowed(node) and not self._leads_nowhere(node):
                    return start_id, run
        return None

    def action_label(self):
        """Testo del tasto azione, o None se ora non avrebbe effetto.

        Un percorso che aspetta il tasto viene prima degli avvii. Il testo scelto per l'elemento
        riguarda solo gli avvii.
        """
        waiting = self._waiting_key()
        if waiting:
            return self.nodes[waiting[1].node_id]["props"].get("label") or "Usa"
        for node in self.starts.get("action", ()):
            if self._ready(node) and not self._leads_nowhere(node):
                return self.owner.action_label or node["props"].get("label") or "Usa"
        return None

    def press_action(self):
        """Tasto azione premuto sull'elemento: fa una cosa sola, quella che action_label annuncia."""
        waiting = self._waiting_key()
        if waiting is None:
            self.fire("action", scored=True)
            return
        start_id, run = waiting
        run.scored = True
        self._resume(run)
        self._proceed(start_id, run, 0.0)

    def _leads_nowhere(self, start):
        """True se il percorso serve solo a raggiungere dei goto da collegare, o se e' vuoto."""
        queue = [start["links"].get("next")]
        for node_id in queue:
            node = self.nodes.get(node_id)
            if node is None:
                continue
            if node["type"] not in _QUIET or self._goto_works(node):
                return False
            queue += [target for target in node["links"].values() if target not in queue]
        return queue == [None] or any(self.nodes[name]["type"] == "goto" for name in queue if name in self.nodes)

    def _goto_works(self, node):
        text = node["props"].get("level", "")
        if node["type"] != "goto" or any(map(logiche.is_variable, logiche.references(text))):
            return node["type"] == "goto"  # con una variabile la destinazione puo' ancora cambiare
        try:
            return self.game.level_exists(self._text(node, "level"))
        except logiche.Incomplete:
            return False

    def stops_bullets(self):
        """True se un colpo del Capitano ha effetto o arriva mentre il precedente e' ancora in corso."""
        return any(node["id"] in self.runs or self._ready(node) for node in self.starts.get("hitbullet", ()))

    # --- Percorsi ---

    def advance(self, delta_time):
        """Fa avanzare i percorsi in corso."""
        self._time += delta_time
        for start_id, run in list(self.runs.items()):
            if self.runs.get(start_id) is run:
                self._proceed(start_id, run, delta_time)

    def _resume(self, run):
        """Finita l'attesa, il percorso riparte dal nodo successivo."""
        run.seconds = run.busy = None
        run.key = False
        run.node_id = self.nodes[run.node_id]["links"].get("next")

    def _proceed(self, start_id, run, delta_time):
        """Esegue i nodi fino al prossimo che dura, o alla fine del percorso."""
        if run.seconds is not None:
            run.seconds -= delta_time
            if run.seconds > 1e-9:
                return
        if run.key or run.busy is not None and run.busy():
            return
        if run.paused:
            self._resume(run)
        for _ in range(MAX_STEPS):
            node = self.nodes.get(run.node_id)
            if node is None:
                if not run.repeats:
                    break
                run.node_id = run.repeats[-1][0]  # finito il percorso da ripetere, torna al suo repeat
                continue
            try:
                output = self._execute(start_id, run, node)
            except logiche.Incomplete as e:
                self._warn(node, e)
                break
            if self.runs.get(start_id) is not run or output is None:
                break
            if run.paused:
                return
            run.node_id = node["links"].get(output)
        else:
            self._warn(node or self.nodes[start_id], f"percorso fermato dopo {MAX_STEPS} nodi nello stesso fotogramma")
        if self.runs.get(start_id) is run:
            del self.runs[start_id]

    def _execute(self, start_id, run, node):
        """Esegue un nodo. Restituisce l'uscita da seguire, o None se il percorso finisce qui."""
        kind, owner, game = node["type"], self.owner, self.game
        if kind == "action":
            # Chi non si puo' toccare non ricevera' mai il tasto
            if owner.destroyed or not logiche.supports(owner.element, kind):
                return None
            run.key = True
        elif not logiche.supports(owner.element, kind):
            pass  # segnalato all'inizio del livello
        elif kind == "sprite":
            cycles = int(self._number(node, "cycles"))
            fps = self._number(node, "fps") if node["props"].get("fps") else None
            if not owner.destroyed:
                animation = owner.play_animation(
                    cycles, fps, logiche.prop_text(node, "end"), reverse=bool(node["props"].get("reverse")),
                )
                if animation is not None:
                    run.busy = lambda: owner.animation_running(animation)
        elif kind == "explosion":
            radius = self._number(node, "radius")
            if not owner.destroyed:
                self._survivors = {start_id: run}
                game.explode_object(owner, radius, run.scored)
        elif kind in ("hide", "show"):
            if not owner.destroyed:
                game.hide_element(owner, kind == "hide")
        elif kind == "image":
            image = self._text(node, "image")
            if not owner.destroyed and not owner.set_image(image):
                self._warn(node, f"immagine non trovata ({image})" if image else "immagine da scegliere")
        elif kind == "move":
            change = self._number(node, "dx"), self._number(node, "dy"), self._number(node, "seconds")
            if not owner.destroyed:
                movement = owner.start_movement(*change)
                run.busy = lambda: owner.movement_running(movement)
        elif kind == "behavior":
            if not owner.destroyed:
                owner.set_behavior(logiche.prop_text(node, "mode"))
        elif kind == "lift":
            if not owner.destroyed:
                trip = game.command_lift(owner, logiche.prop_text(node, "do"), logiche.prop_text(node, "to"))
                if trip is not None:
                    run.busy = lambda: owner.trip_running(trip)
        elif kind == "goto":
            name = self._text(node, "level")
            if not game.level_exists(name):
                self._warn(node, f"il livello '{name}' non esiste" if name else "goto da collegare")
            else:
                game.request_step("goto", name)
            return None
        elif kind == "win":
            game.request_step("win", None)
            return None
        elif kind == "message":
            seconds = self._number(node, "seconds")
            game.show_message(self._text(node, "text"), seconds)
            if logiche.lasts(node):
                run.seconds = seconds
        elif kind == "score":
            game.add_points(int(self._number(node, "points")))
        elif kind == "lives":
            game.add_lives(int(self._number(node, "amount")))
        elif kind == "kill":
            game.kill_player()
        elif kind == "teleport":
            game.teleport_player(self._number(node, "x"), self._number(node, "y"))
        elif kind == "spawn":
            game.spawn_enemy(logiche.prop_text(node, "name"), owner, self._number(node, "dx"), self._number(node, "dy"))
        elif kind == "sound":
            file = self._text(node, "file")
            problem = game.play_sound(file) if file else "suono da scegliere"
            if problem:
                self._warn(node, problem)
        elif kind == "send":
            game.send_signal(self._text(node, "signal"), run.scored)
        elif kind == "repeat":
            return self._repeat(run, node)
        elif kind == "random":
            return "yes" if random.random() * 100 < self._number(node, "chance") else "no"
        elif kind == "if":
            return "yes" if self._holds(node["props"]["if"]) else "no"
        elif kind == "wait":
            run.seconds = self._number(node, "seconds")
        elif kind == "stop":
            if node["props"].get("all"):
                self.runs = {}
            return None
        elif kind == "set":
            scope, _, name = node["props"]["var"].partition(".")
            values, value = self._scope(scope), self._operand(node["props"]["value"])
            operator = logiche.prop_text(node, "op")
            if operator != "=":
                change = logiche.to_number(value) or 0.0
                value = (logiche.to_number(values.get(name)) or 0.0) + (change if operator == "+" else -change)
            values[name] = value
        return "next"

    def _repeat(self, run, node):
        """Inizia un repeat, o ci torna alla fine del percorso da ripetere."""
        index = next((i for i, (name, _) in enumerate(run.repeats) if name == node["id"]), None)
        if index is None:
            index = len(run.repeats)
            run.repeats.append([node["id"], int(self._number(node, "times"))])
        del run.repeats[index + 1:]  # quelli interni, se il percorso e' tornato qui con un collegamento
        run.repeats[index][1] -= 1
        if run.repeats[index][1] < 0 or "body" not in node["links"]:
            del run.repeats[index]
            return "next"
        return "body"
