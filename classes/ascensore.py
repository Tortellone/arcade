"""Ascensore: piattaforma che fa la spola tra partenza e arrivo trasportando chi ci sta sopra."""

import math

import arcade

from .piattaforma import Piattaforma


class Ascensore(Piattaforma):
    """Piattaforma mobile. Le coordinate indicano, come per le altre, il centro del bordo superiore.

    Va in linea retta da (x, y) a (end_x, end_y) e ritorno, fermandosi `WAIT`
    secondi a ogni capolinea. La velocita' e' in pixel per frame a 60 FPS.
    """

    is_lift = True
    WAIT = 2.0
    HOLD = 0.3  # attesa minima garantita a chi sta salendo o scendendo

    def __init__(self, x, y, end_x, end_y, speed, **options):
        super().__init__(x=x, y=y, **options)
        self.ends = ((x, y), (end_x, end_y))
        self.speed = max(0.0, speed)
        self.distance = math.hypot(end_x - x, end_y - y)
        self.travelled = 0.0
        self.direction = 1
        self.wait_timer = self.WAIT
        self.trips = 0  # corse completate

    @property
    def moves(self):
        return self.distance > 0 and self.speed > 0

    @property
    def is_waiting(self):
        return self.wait_timer > 0

    def hold(self):
        """Rimanda la partenza mentre qualcuno sale o scende."""
        if self.is_waiting:
            self.wait_timer = max(self.wait_timer, self.HOLD)

    def _bounds_at(self, x, y):
        return x - self.width / 2, y - self.height, x + self.width / 2, y

    @property
    def stops(self):
        """Rettangoli occupati ai due capolinea."""
        return [self._bounds_at(*end) for end in self.ends]

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        if not self.moves:
            return
        if self.is_waiting:
            self.wait_timer -= delta_time
            return
        self.travelled += self.direction * self.speed * delta_time * 60
        if not 0 < self.travelled < self.distance:
            self.travelled = max(0.0, min(self.travelled, self.distance))
            self.direction = -self.direction
            self.wait_timer = self.WAIT
            self.trips += 1
        ratio = self.travelled / self.distance
        (x1, y1), (x2, y2) = self.ends
        x, y = x1 + (x2 - x1) * ratio, y1 + (y2 - y1) * ratio
        self.bounds = self._bounds_at(x, y)
        self.position = (x, y - self.height / 2)

    def draw_rail(self):
        """Guida tra i due capolinea: mostra dove porta l'ascensore."""
        if self.is_invisible:
            return
        middle = self.height / 2
        (x1, y1), (x2, y2) = self.ends
        arcade.draw_line(x1, y1 - middle, x2, y2 - middle, (20, 22, 28, 170), 8)
        arcade.draw_line(x1, y1 - middle, x2, y2 - middle, (170, 178, 190, 200), 2)
        for x, y in self.ends:
            arcade.draw_circle_filled(x, y - middle, 7, (170, 178, 190, 220))
