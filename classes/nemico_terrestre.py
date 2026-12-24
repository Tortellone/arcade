"""Comportamento comune dei nemici terrestri: fisica, pattugliamento, visuale e sparo."""

import math
import random

import arcade
from arcade.hitbox import RotatableHitBox

from . import config
from .bullet_energy import BulletEnergy
from .elemento import Elemento
from .geometria import has_line_of_sight

ANIMATION_FPS = {
    "idle": config.IDLE_FPS,
    "walk": config.WALK_FPS,
    "run": config.RUN_FPS,
    "jump": config.JUMP_FPS,
    "crouch": config.CROUCH_FPS,
}


class NemicoTerrestre(Elemento, arcade.Sprite):
    """Nemico che pattuglia una piattaforma e spara al Capitano quando lo vede.

    Con `behavior` "guard" sta fermo e si gira ogni `guard_interval` secondi; appena
    vede il Capitano passa a "patrol" e ci resta.

    Le sottoclassi definiscono `config_key` (sezione di settings.md) e
    `_load_textures()`, che deve fornire almeno le azioni idle, idle_shot e walk.
    Se ha anche crouch e crouch_shot si accovaccia per colpire il Capitano
    accovacciato. Se manca l'azione death il nemico sparisce subito, lasciando l'esplosione.
    """

    config_key = ""
    element = "ground"
    explosion_scale = 1.0
    aims_at_target = False  # True: spara verso il Capitano, anche in obliquo
    MIN_PATROL_ROOM = 20.0  # spazio minimo dietro di se' per invertire la marcia
    LIFT_CHANCE = 0.5       # probabilita' di prendere l'ascensore arrivando al bordo
    LIFT_MAX_GAP = 40.0     # distanza massima tra piattaforma e ascensore
    LIFT_TIMEOUT = 600      # frame dopo i quali rinuncia a salire o scendere

    def __init__(self, center_x: float, center_y: float):
        textures = self._load_textures()
        super().__init__(textures["idle"][0], center_x=center_x, center_y=center_y)
        self.all_textures = textures
        self.upside_down = False
        self.current_action = "idle"
        self.textures = textures["idle"]
        self.time_counter = 0.0
        self.facing_right = True
        self.width, self.height = config.get_sprite_size(self.config_key)

        # Fisica
        self.on_ground = False

        # Comportamento
        self.patrol_speed = self._setting("speed", 2.0)
        self.patrol_range = self._setting("patrol_range", 300.0)
        self.shoot_interval = self._setting("shoot_interval", 1.5)
        self.bullet_speed = self._setting("bullet_speed", 7.0)
        self.view_range_x = self._setting("view_range_x", 600.0)
        self.view_range_y = self._setting("view_range_y", 80.0)
        self.view_angle = max(1.0, min(self._setting("view_angle", 40.0), 179.0))
        self.shoot_height = self._setting("shoot_height", self.height * 0.65)
        self.crouch_shoot_height = self._setting("crouch_shoot_height", self.height * 0.3)
        self.is_crouching = False
        self.behavior = "patrol"
        self.guard_interval = config.GUARD_DEFAULT_INTERVAL
        self.guard_timer = 0.0
        self.patrol_left = center_x - self.patrol_range / 2
        self.patrol_right = center_x + self.patrol_range / 2

        # Ascensore
        self.last_platform = None  # ultima piattaforma ferma su cui e' stato
        self.boarded_trip = None   # corsa dell'ascensore in cui e' salito
        self.waiting_lift = None   # ascensore atteso sul bordo
        self.boarded_lift = None   # ascensore su cui aspetta la partenza
        self.sees_player = False   # vedeva il Capitano nell'ultimo aggiornamento
        self.lift_goal = None      # (piattaforma da raggiungere, ascensore da trattenere)
        self.lift_frames = 0

        # Sparo
        self.shoot_cooldown = 0.0
        self.is_shooting = False
        self.shoot_anim_timer = 0.0

        # Morte
        self.is_dead = False
        self.death_timer = 0.0
        self.death_done = False

    def _load_textures(self):
        raise NotImplementedError

    def _setting(self, key, default):
        return config.get_setting(self.config_key, key, default)

    @property
    def muzzle_y(self):
        """Quota da cui il nemico spara: piu' bassa da accovacciato."""
        if self.is_crouching:
            return self._body_y(self.crouch_shoot_height, "crouch")
        return self._body_y(self.shoot_height)

    def _body_y(self, height, pose="idle"):
        """Quota di un punto del corpo ad altezza `height` dai piedi; da capovolto e' speculare."""
        if self.upside_down:
            ys = [y for _, y in self.all_textures[pose][0].hit_box_points]
            height = self.height + (min(ys) + max(ys)) * self.scale_y - height
        return self.center_y - self.height / 2 + height

    def fit_to_size(self):
        """Adatta altezza dello sparo ed esplosione alle dimensioni date nel livello.

        In settings.md l'altezza dello sparo si riferisce alle dimensioni predefinite.
        """
        ratio = self.height / config.get_sprite_size(self.config_key)[1]
        self.shoot_height = self._setting("shoot_height", self.height / ratio * 0.65) * ratio
        self.crouch_shoot_height = self._setting("crouch_shoot_height", self.height / ratio * 0.3) * ratio
        self.explosion_scale = type(self).explosion_scale * ratio

    def turn_upside_down(self):
        """Capovolge il disegno: il nemico cammina comunque sulle piattaforme."""
        self.upside_down = True
        self.all_textures = {action: config.flip_frames(f, flipy=True) for action, f in self.all_textures.items()}
        self.textures = self.all_textures[self.current_action]
        self.texture = self.textures[0]
        self.hit_box = RotatableHitBox(self.texture.hit_box_points, position=self.position, scale=self.scale)

    def can_be_hit(self):
        return not self.is_dead and not self.hidden

    def set_action(self, action: str):
        if self.is_dead and action != "death":
            return
        if self.current_action != action:
            self.current_action = action
            self.textures = self.all_textures[action]
            self.time_counter = 0.0
            self.texture = self.textures[0]

    def set_crouching(self, crouching: bool):
        """Si accovaccia o si rialza, se ha le animazioni per farlo."""
        if "crouch" not in self.all_textures or self.is_crouching == crouching:
            return
        self.is_crouching = crouching
        # L'area colpibile segue la sagoma visibile
        texture = self.all_textures["crouch" if crouching else "idle"][0]
        self.hit_box = RotatableHitBox(texture.hit_box_points, position=self.position, scale=self.scale)

    def set_facing(self, facing_right: bool):
        if self.is_dead:
            return
        if self.facing_right != facing_right:
            self.facing_right = facing_right
            self.scale_x = abs(self.scale_x) if facing_right else -abs(self.scale_x)

    def update_animation(self, delta_time: float = 1 / 60):
        self.time_counter += delta_time
        fps = ANIMATION_FPS.get(self.current_action, config.SHOOT_FPS)
        self.texture = self.textures[int(self.time_counter * fps) % len(self.textures)]

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        if self.is_dead:
            self.death_timer += delta_time
            frame = int(self.death_timer * config.DEATH_FPS)
            self.death_done = self.death_done or frame >= len(self.textures)
            self.texture = self.textures[min(frame, len(self.textures) - 1)]
            return

        self.update_animation(delta_time)
        self.guard_timer += delta_time

        if self.is_shooting:
            self.shoot_anim_timer += delta_time
            if self.shoot_anim_timer >= config.SHOOT_DURATION:
                self.is_shooting = False
                self.shoot_anim_timer = 0.0
        if self.shoot_cooldown < self.shoot_interval:
            self.shoot_cooldown += delta_time

        # Fisica
        self.change_y -= config.GRAVITY
        self.center_x += self.change_x
        self.center_y += self.change_y

    def handle_platforms(self, platform_list, prev_y: float):
        """Atterra sulla piattaforma piu' alta attraversata dall'alto verso il basso."""
        if self.is_dead:
            return
        half_width = abs(self.width) / 2
        half_height = self.height / 2
        bottom = self.center_y - half_height
        prev_bottom = prev_y - half_height
        threshold = 2.0

        landing_top = None
        for platform in platform_list:
            pf_left, _, pf_right, pf_top = platform.bounds
            if self.center_x + half_width <= pf_left or self.center_x - half_width >= pf_right:
                continue
            if prev_bottom >= pf_top - threshold and bottom <= pf_top + threshold:
                if landing_top is None or pf_top > landing_top:
                    landing_top = pf_top

        self.on_ground = landing_top is not None
        if self.on_ground:
            self.center_y = landing_top + half_height
            self.change_y = 0.0

    def forget_platform(self, platform):
        """Una piattaforma e' sparita o un ascensore e' comandato: rinuncia ai viaggi che la riguardano."""
        if platform.is_lift or platform is self.last_platform or (self.lift_goal and platform in self.lift_goal):
            self.leave_lift()
        if platform is self.last_platform:
            self.last_platform = None

    def leave_lift(self):
        """Rinuncia al viaggio in ascensore."""
        self.lift_goal = self.waiting_lift = self.boarded_lift = None

    def _find_ground_platform(self, platform_list):
        """Trova la piattaforma sotto il nemico, che delimita il pattugliamento."""
        half_width = abs(self.width) / 2
        bottom = self.center_y - self.height / 2
        best = None
        for platform in platform_list:
            pf_left, _, pf_right, pf_top = platform.bounds
            if self.center_x + half_width > pf_left and self.center_x - half_width < pf_right:
                # L'ascensore sostiene solo chi ha gia' i piedi sul piano
                if pf_top <= bottom + (1.0 if platform.is_lift else 5.0) and (best is None or pf_top > best.bounds[3] or (
                    # A pari quota conta il pavimento, non l'ascensore fermo al suo livello
                    pf_top == best.bounds[3] and best.is_lift
                )):
                    best = platform
        return best

    @property
    def eye_position(self):
        """Punto da cui parte la visuale.

        Non si abbassa da accovacciato: altrimenti un ostacolo basso farebbe
        perdere e ritrovare il Capitano a ogni frame.
        """
        return self.center_x, self._body_y(self.shoot_height)

    def in_view_range(self, player):
        """True se il centro del Capitano e' nel cono visivo davanti al nemico.

        Il cono parte dagli occhi, e' ampio `view_angle` gradi e lungo
        `view_range_x`; `view_range_y` ne limita l'altezza, utile per i nemici
        che sparano solo in orizzontale.
        """
        eye_x, eye_y = self.eye_position
        ahead = (player.center_x - eye_x) * (1 if self.facing_right else -1)
        height = abs(player.center_y - eye_y)
        return (
            0 <= ahead <= self.view_range_x
            and height <= min(self.view_range_y, ahead * self._view_slope)
        )

    @property
    def _view_slope(self):
        """Apertura verticale del cono per ogni pixel di distanza."""
        return math.tan(math.radians(self.view_angle / 2))

    def sees(self, player, platform_list):
        """True se il Capitano e' nel campo visivo e nessuna piattaforma lo copre."""
        return (
            not player.is_dead
            and self.in_view_range(player)
            and has_line_of_sight(*self.eye_position, player.center_x, player.center_y, platform_list)
        )

    def draw_view_area(self, color):
        """Disegna il cono visivo (debug), con gli stessi limiti di in_view_range."""
        eye_x, eye_y = self.eye_position
        direction = 1 if self.facing_right else -1
        half_height = min(self.view_range_y, self.view_range_x * self._view_slope)
        # Distanza a cui il cono raggiunge l'altezza massima
        bend_x = eye_x + direction * half_height / self._view_slope
        end_x = eye_x + direction * self.view_range_x
        arcade.draw_polygon_outline(
            [
                (eye_x, eye_y),
                (bend_x, eye_y + half_height), (end_x, eye_y + half_height),
                (end_x, eye_y - half_height), (bend_x, eye_y - half_height),
            ],
            color, 2,
        )

    def ai(self, player, platform_list, level_width: float):
        """Pattuglia o spara. Restituisce il proiettile creato oppure None."""
        if self.is_dead:
            return None

        ground = self._find_ground_platform(platform_list)
        if ground is not None:
            self.patrol_left, _, self.patrol_right, _ = ground.bounds
            if not ground.is_lift:
                self.last_platform = ground
                self.boarded_trip = None
            elif self.boarded_trip is None:
                self.boarded_trip = ground.trips

        half_width = abs(self.width) / 2
        bullet = None

        self.sees_player = self.sees(player, platform_list)
        if self.sees_player:
            # Si ferma e si gira verso il bersaglio; chi era di guardia poi pattuglia
            self.behavior = "patrol"
            self.set_facing(player.center_x > self.center_x)
            self.change_x = 0.0
            self.leave_lift()
            self.set_crouching(player.is_crouching)
            if self.shoot_cooldown >= self.shoot_interval:
                self.shoot_cooldown = 0.0
                self.is_shooting = True
                self.shoot_anim_timer = 0.0
                bullet = self._create_bullet(player)
            pose = "crouch" if self.is_crouching else "idle"
            self.set_action(f"{pose}_shot" if self.is_shooting else pose)
        else:
            self.set_crouching(False)
            if self.behavior == "guard":
                self._guard()
            elif not self._use_lift(ground, platform_list):
                self._patrol(half_width + 2.0, platform_list)

        self.center_x = max(half_width, min(self.center_x, level_width - half_width))
        return bullet

    def set_guard(self, interval: float):
        """Mette l'NPC di guardia: fermo, si gira ogni `interval` secondi."""
        self.behavior = "guard"
        self.guard_interval = max(0.1, interval)
        self.guard_timer = 0.0

    def set_behavior(self, behavior):
        """Cambia comportamento durante il gioco: uno di config.BEHAVIORS."""
        self.leave_lift()
        if behavior == "guard":
            self.set_guard(self.guard_interval)
        else:
            self.behavior = behavior

    def _guard(self):
        self._stand_still()
        if self.guard_timer >= self.guard_interval:
            self.guard_timer = 0.0
            self.set_facing(not self.facing_right)

    # --- Ascensore ---

    def _connected(self, lift_bounds, platform):
        """True se dall'ascensore, in quella posizione, si passa a piedi sulla piattaforma."""
        left, _, right, top = lift_bounds
        gap = max(platform.bounds[0] - right, left - platform.bounds[2])
        return abs(platform.bounds[3] - top) <= 2.0 and gap <= self.LIFT_MAX_GAP

    def _wait_for_lift(self, direction, platform_list):
        """Decide se prendere l'ascensore che ferma qui o, arrivato al bordo, li' accanto."""
        platform = self.last_platform
        if platform is None:
            return False
        reach = platform.width / 2 - abs(self.width) / 2 - 2.0
        for lift in platform_list:
            if not lift.is_lift or not lift.shuttles or lift.width < abs(self.width):
                continue
            for stop in lift.stops:
                middle = (stop[0] + stop[2]) / 2
                if (middle - platform.center_x) * direction >= reach:
                    here = (self.center_x - platform.center_x) * direction >= reach
                else:
                    here = 0 <= (middle - self.center_x) * direction < self.patrol_speed
                if here and self._connected(stop, platform) and random.random() < self.LIFT_CHANCE:
                    self.waiting_lift = lift
                    self._stand_still()
                    return True
        return False

    def _stand_still(self):
        self.change_x = 0.0
        self.set_action("idle")

    def _use_lift(self, ground, platform_list):
        """Sale, viaggia e scende dall'ascensore. False se deve pattugliare."""
        if self.boarded_lift is not None:
            # Fermata sul pavimento: resta sul posto finche' l'ascensore non lo solleva
            if ground is not self.boarded_lift and self.boarded_lift.is_waiting:
                self._stand_still()
                return True
            self.boarded_lift = None
        if self.lift_goal is None and self.waiting_lift is not None:
            lift = self.waiting_lift
            if lift.is_waiting and self._connected(lift.bounds, self.last_platform):
                self.lift_goal, self.waiting_lift, self.lift_frames = (lift, lift), None, 0
            else:
                self._stand_still()
                return True
        elif self.lift_goal is None:
            if ground is None or not ground.is_lift or not ground.shuttles:
                return False
            exits = [
                p for p in platform_list
                if not p.is_lift and self._connected(ground.bounds, p)
                # Non scende da dove e' appena salito
                and not (p is self.last_platform and ground.trips == self.boarded_trip)
            ] if ground.is_waiting else []
            if not exits:
                self._stand_still()
                return True
            # Meglio una piattaforma diversa da quella di partenza
            exits.sort(key=lambda p: p is self.last_platform)
            self.lift_goal, self.lift_frames = (exits[0], ground), 0
        self._walk_to_goal(platform_list)
        return True

    def _walk_to_goal(self, platform_list):
        goal, lift = self.lift_goal
        lift.hold()
        self.lift_frames += 1
        left, _, right, _ = goal.bounds
        margin = abs(self.width) / 2 + 2.0
        if goal.is_lift or right - left <= margin * 2:
            target = (left + right) / 2
        else:
            target = max(left + margin, min(self.center_x, right - margin))
        distance = target - self.center_x
        direction = 1 if distance > 0 else -1
        if abs(distance) <= self.patrol_speed:
            self.center_x = target
            self.lift_goal = None
            self.boarded_lift = goal if goal.is_lift else None
            self._stand_still()
            return
        if (not lift.is_waiting or self.lift_frames > self.LIFT_TIMEOUT
                or self._is_blocked(direction, self.patrol_speed, platform_list)):
            self.lift_goal = None
            self._stand_still()
            return
        self.set_facing(direction > 0)
        self.change_x = direction * self.patrol_speed
        self.set_action("walk")

    def _is_blocked(self, direction, distance, platform_list):
        """True se spostandosi di `distance` pixel il nemico urterebbe una piattaforma.

        Le piattaforme che gia' lo toccano vengono ignorate, cosi' un nemico
        posizionato dentro un muro riesce a uscirne.
        """
        half_width = abs(self.width) / 2
        half_height = self.height / 2
        next_x = self.center_x + direction * distance
        for platform in platform_list:
            left, bottom, right, top = platform.bounds
            # Sotto i piedi (o poco sopra) e' un appoggio, sopra la testa non intralcia
            if top <= self.center_y - half_height + 5.0 or bottom >= self.center_y + half_height:
                continue
            already_inside = left < self.center_x + half_width and right > self.center_x - half_width
            if not already_inside and left < next_x + half_width and right > next_x - half_width:
                return True
        return False

    def _patrol(self, margin, platform_list):
        if self.patrol_right - self.patrol_left <= margin * 2:
            # Piattaforma troppo stretta per muoversi
            self.change_x = 0.0
            self.set_action("idle")
            return
        if self._wait_for_lift(1 if self.facing_right else -1, platform_list):
            return
        if self.facing_right and self.center_x + margin >= self.patrol_right:
            self.set_facing(False)
            self.center_x = self.patrol_right - margin
        elif not self.facing_right and self.center_x - margin <= self.patrol_left:
            self.set_facing(True)
            self.center_x = self.patrol_left + margin
        ahead = 1 if self.facing_right else -1
        if self._is_blocked(ahead, self.patrol_speed, platform_list):
            if self._is_blocked(-ahead, self.MIN_PATROL_ROOM, platform_list):
                # Chiuso tra due muri: resta fermo invece di girarsi di continuo
                self.change_x = 0.0
                self.set_action("idle")
                return
            self.set_facing(not self.facing_right)
        self.change_x = self.patrol_speed if self.facing_right else -self.patrol_speed
        self.set_action("walk")

    def _create_bullet(self, player):
        """Crea un proiettile nemico, orizzontale o diretto al Capitano."""
        direction = 1 if self.facing_right else -1
        muzzle_x = self.center_x + direction * abs(self.width) * 0.35
        dir_x, dir_y = direction, 0.0
        if self.aims_at_target:
            # Mira al centro del corpo, piu' basso se il Capitano e' accovacciato
            dx = player.center_x - muzzle_x
            dy = player.center_y - player.height / 2 + player.body_height / 2 - self.muzzle_y
            # Con il Capitano a ridosso della canna il colpo resta orizzontale
            if dx * direction > 0:
                distance = math.hypot(dx, dy)
                dir_x, dir_y = dx / distance, dy / distance
        bullet = BulletEnergy(
            muzzle_x, self.muzzle_y,
            facing_right=self.facing_right,
            vx=dir_x * self.bullet_speed,
            vy=dir_y * self.bullet_speed,
        )
        # Il controllo con le piattaforme parte dal corpo, non dalla canna
        bullet.prev_pos = (self.center_x, self.muzzle_y)
        return bullet

    def die(self):
        if self.is_dead:
            return
        self.is_dead = True
        self.death_timer = 0.0
        self.change_x = 0.0
        self.change_y = 0.0
        if "death" in self.all_textures:
            self.set_action("death")
        else:
            self.death_done = True
