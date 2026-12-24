"""Nemico UFO: pattuglia il livello evitando le piattaforme e insegue il Capitano se lo vede."""

import math
import random

import arcade

from . import config
from .bullet_energy import BulletEnergy
from .config import WINDOW_WIDTH, WINDOW_HEIGHT, _resolve_sprite_path, load_sprite_sheet
from .elemento import Elemento
from .geometria import has_line_of_sight, segment_rect_hit


class UFO(Elemento, arcade.Sprite):
    """UFO con raggio visivo circolare (`view_radius` in settings.md).

    - Pattugliamento: vola verso punti casuali raggiungibili in linea retta
      senza toccare le piattaforme.
    - Inseguimento: finche' vede il Capitano gli va dietro e gli spara.
    """

    config_key = "ufo"
    element = "ufo"
    explosion_scale = 1.0
    CLEARANCE = 4.0  # distanza minima dalle piattaforme

    def __init__(self, start_x: float, start_y: float, bounds_width: float = WINDOW_WIDTH, bounds_height: float = WINDOW_HEIGHT):
        textures = load_sprite_sheet(_resolve_sprite_path("sprite_ufo"))
        super().__init__(textures[0], center_x=start_x, center_y=start_y)
        self.all_textures = textures
        self.time_counter = 0.0
        self.width, self.height = config.get_sprite_size(self.config_key)
        self.shoot_timer = 0.0
        self._fps = 12.0
        self.bounds_width = bounds_width
        self.bounds_height = bounds_height
        self.view_radius = config.get_setting(self.config_key, "view_radius", 500.0)
        self.chasing = False
        self.waypoint = None
        self.start_direction = 1  # verso del primo volo: 1 destra, -1 sinistra, 0 qualsiasi
        self._obstacles = None

    def can_be_hit(self):
        return not self.hidden

    @property
    def sees_player(self):
        """True se vedeva il Capitano nell'ultimo aggiornamento."""
        return self.chasing

    def die(self):
        self.remove_from_sprite_lists()

    def update_animation(self, delta_time: float = 1 / 60):
        self.time_counter += delta_time
        self.texture = self.all_textures[int(self.time_counter * self._fps) % len(self.all_textures)]

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        # La posizione viene aggiornata da ai(), che controlla le piattaforme
        self.update_animation(delta_time)

    @property
    def eye_position(self):
        """Punto da cui parte la visuale."""
        return self.position

    def in_view_range(self, target):
        """True se il centro del target e' entro il raggio visivo."""
        return math.hypot(target.center_x - self.center_x, target.center_y - self.center_y) <= self.view_radius

    def draw_view_area(self, color):
        """Disegna il raggio visivo (debug)."""
        arcade.draw_circle_outline(self.center_x, self.center_y, self.view_radius, color, 2)

    def sees(self, target, platforms):
        """True se il target e' nel raggio visivo e nessuna piattaforma lo copre."""
        return (
            not target.is_dead
            and self.in_view_range(target)
            and has_line_of_sight(self.center_x, self.center_y, target.center_x, target.center_y, platforms)
        )

    def ai(self, target, platforms, delta_time: float = 1 / 60):
        """Muove l'UFO e restituisce il proiettile sparato oppure None."""
        if self._obstacles is None:
            self._build_obstacles(platforms)
        self.center_x, self.center_y = self._clamp(self.center_x, self.center_y)

        frames = delta_time * 60
        self.chasing = self.sees(target, platforms)
        if self.chasing:
            self.waypoint = None
            self._chase(target, frames)
            return self._maybe_shoot(target, delta_time)
        self._patrol(frames)
        return None

    # --- Movimento ---

    def forget_obstacles(self):
        """Le piattaforme sono cambiate: gli ostacoli vanno ricalcolati."""
        self._obstacles = None

    def _build_obstacles(self, platforms):
        """Piattaforme allargate di mezzo UFO: cosi' basta controllare il suo centro."""
        self._lifts = [p for p in platforms if p.is_lift]
        dx = self.width / 2 + self.CLEARANCE
        dy = self.height / 2 + self.CLEARANCE
        self._margin = (dx, dy)
        self._obstacles = [
            (left - dx, bottom - dy, right + dx, top + dy)
            for left, bottom, right, top in (p.bounds for p in platforms if not p.is_lift)
        ]

    def _clamp(self, x, y):
        """Riporta un punto entro i limiti del livello."""
        half_w, half_h = self.width / 2, self.height / 2
        return (
            max(half_w, min(x, self.bounds_width - half_w)),
            max(half_h, min(y, self.bounds_height - half_h)),
        )

    def _path_is_free(self, x, y):
        """True se l'UFO puo' andare in linea retta fino a (x, y).

        Gli ostacoli che gia' lo contengono vengono ignorati, cosi' un UFO
        posizionato su una piattaforma riesce a uscirne.
        """
        cx, cy = self.center_x, self.center_y
        margin_x, margin_y = self._margin
        lifts = [
            (left - margin_x, bottom - margin_y, right + margin_x, top + margin_y)
            for left, bottom, right, top in (lift.bounds for lift in self._lifts)  # si muovono
        ]
        for rect in self._obstacles + lifts:
            left, bottom, right, top = rect
            if left < cx < right and bottom < cy < top:
                continue
            if segment_rect_hit(cx, cy, x, y, rect) is not None:
                return False
        return True

    def _move(self, dx, dy):
        """Sposta l'UFO; se la strada e' bloccata scivola lungo l'ostacolo."""
        for step_x, step_y in ((dx, dy), (dx, 0.0), (0.0, dy)):
            if step_x == 0 and step_y == 0:
                continue
            x, y = self._clamp(self.center_x + step_x, self.center_y + step_y)
            if self._path_is_free(x, y):
                self.position = (x, y)
                return True
        return False

    def _chase(self, target, frames):
        """Si porta sopra la testa del Capitano."""
        max_x = config.UFO_SPEED * frames
        max_y = config.UFO_VERTICAL_SPEED * frames
        hover_y = target.center_y + target.height / 2 + self.height / 2
        dx = max(-max_x, min(max_x, target.center_x - self.center_x))
        dy = max(-max_y, min(max_y, hover_y - self.center_y))
        self._move(dx, dy)

    def _pick_waypoint(self):
        """Sceglie un punto casuale raggiungibile in linea retta.

        Il primo e' dal lato verso cui l'UFO guarda, se da quella parte c'e' spazio.
        """
        direction, self.start_direction = self.start_direction, 0
        for attempt in range(60 if direction else 30):
            if direction and attempt < 30:
                # Ventaglio sempre piu' stretto: tra due piattaforme si passa solo in orizzontale
                spread = math.pi / 3 * (1 - attempt / 30)
                angle = random.uniform(-spread, spread) + (math.pi if direction < 0 else 0)
            else:
                angle = random.uniform(0, math.tau)
            distance = random.uniform(150, 700)
            x, y = self._clamp(
                self.center_x + math.cos(angle) * distance,
                self.center_y + math.sin(angle) * distance,
            )
            if math.hypot(x - self.center_x, y - self.center_y) > 50 and self._path_is_free(x, y):
                return x, y
        return None

    def _patrol(self, frames):
        if self.waypoint is None:
            self.waypoint = self._pick_waypoint()
            if self.waypoint is None:
                return
        dx = self.waypoint[0] - self.center_x
        dy = self.waypoint[1] - self.center_y
        distance = math.hypot(dx, dy)
        step = config.UFO_SPEED * frames
        if distance <= step:
            self.waypoint = None
        elif not self._move(dx / distance * step, dy / distance * step):
            self.waypoint = None

    # --- Sparo ---

    def _maybe_shoot(self, target, delta_time):
        """Spara verso il target ogni UFO_SHOOT_INTERVAL secondi di avvistamento."""
        self.shoot_timer += delta_time
        if self.shoot_timer < config.UFO_SHOOT_INTERVAL:
            return None
        self.shoot_timer = 0.0
        dx = target.center_x - self.center_x
        dy = target.center_y - self.center_y
        dist = math.hypot(dx, dy)
        if dist == 0:
            return None
        return BulletEnergy(
            self.center_x, self.center_y, facing_right=dx > 0,
            vx=dx / dist * config.UFO_BULLET_SPEED,
            vy=dy / dist * config.UFO_BULLET_SPEED,
        )
