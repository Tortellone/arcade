"""Parti comuni agli elementi che una logica puo' comandare: oggetti, nemici e piattaforme."""


class _Movimento:
    """Spostamento avviato da un nodo move."""

    def __init__(self, dx, dy, seconds):
        self.dx, self.dy, self.seconds = dx, dy, seconds
        self.time = 0.0
        self.done = False

    def step(self, delta_time):
        """Pixel da percorrere in questo fotogramma."""
        before = self.time / self.seconds if self.seconds else 0.0
        self.time += delta_time
        # Un miliardesimo in meno non deve costare un fotogramma in piu'
        self.done = self.time >= self.seconds - 1e-9
        part = (1.0 if self.done else self.time / self.seconds) - before
        return self.dx * part, self.dy * part


class Elemento:
    """Da aggiungere a uno sprite. `logic` e' l'Esecutore della sua logica, o None."""

    element = "object"  # uno di logiche.ELEMENTS
    logic = None
    action_label = None  # testo del tasto azione scelto per questo elemento
    hidden = False
    destroyed = False
    _movement = None

    @property
    def reacts(self):
        """False se e' nascosto o distrutto: contatti e colpi non hanno effetto."""
        return not self.hidden and not self.destroyed

    def set_hidden(self, hidden):
        self.hidden = hidden
        self.visible = not hidden

    # --- Movimento: vale l'ultimo avviato ---

    def start_movement(self, dx, dy, seconds):
        self._movement = _Movimento(dx, dy, seconds)
        return self._movement

    def movement_running(self, movement):
        return not self.destroyed and movement is self._movement

    def movement_step(self, delta_time):
        """Avanza il movimento in corso e restituisce lo spostamento di questo fotogramma."""
        movement = self._movement
        if movement is None:
            return 0.0, 0.0
        step = movement.step(delta_time)
        if movement.done:
            self._movement = None
        return step
