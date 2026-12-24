"""Personaggio giocatore Capitano con animazioni e fsm."""

import arcade
from arcade.hitbox import RotatableHitBox

from .config import (
    flip_frames, get_setting, get_sprite_size, _resolve_sprite_path, load_sprite_sheet,
    GRAVITY, JUMP_SPEED,
    IDLE_FPS, WALK_FPS, RUN_FPS, JUMP_FPS, CROUCH_FPS, SHOOT_FPS,
    SHOOT_DURATION, DEATH_FPS, THROW_DURATION, THROW_RELEASE,
)
from .bullet_plasma import BulletPlasma
from .granata import Granata


class Capitano(arcade.Sprite):
    """Personaggio giocatore Capitano con animazioni e fsm."""

    def __init__(self, center_x: float, center_y: float):
        textures = self._load_textures()
        super().__init__(
            path_or_texture=textures["idle"][0],
            scale=1.0,
            center_x=center_x,
            center_y=center_y,
        )
        self.all_textures = self._upright_textures = textures
        self.current_action = "idle"
        self.texture = textures["idle"][0]
        self.textures = textures["idle"]
        self.time_counter = 0.0
        self.facing_right = True

        # Dimensioni da settings.md (calcolate tramite scale per evitare
        # problemi di flip con scale_x negativo)
        width, height = get_sprite_size("capitano")
        self.scale_x = width / self.texture.width
        self.scale_y = height / self.texture.height

        # Fisica
        self.change_x = 0.0
        self.change_y = 0.0
        self.on_ground = False

        # Accovacciamento: riduce l'area colpibile
        self.is_crouching = False
        self._standing_points = self.texture.hit_box_points

        # Tirosi
        self.is_shooting = False
        self.shoot_timer = 0.0

        # Lancio granata
        self.is_throwing = False
        self.throw_timer = 0.0
        self.throw_cooldown = 0.0
        self._throw_released = False

        # Morte
        self.is_dead = False
        self.death_timer = 0.0
        self.death_done = False

    def _load_textures(self):
        actions = [
            "idle", "idle_shot",
            "walk", "walk_shot",
            "run", "run_shot",
            "jump", "jump_shot",
            "crouch", "crouch_shot",
            "throw", "crouch_throw",
            "death",
        ]
        result = {}
        for action in actions:
            base = f"sprite_capitano_{action}"
            path = _resolve_sprite_path(base)
            result[action] = load_sprite_sheet(path)
        return result

    def set_action(self, action: str):
        """Cambia l''azione visiva se necessario."""
        if self.is_dead and action != "death":
            return
        if self.current_action != action:
            self.current_action = action
            self.textures = self.all_textures[action]
            self.time_counter = 0.0
            self.texture = self.textures[0]

    def set_facing(self, facing_right: bool):
        """Cambia la direzione dello sprite preservando il modulo dello scale."""
        if self.is_dead:
            return
        if self.facing_right != facing_right:
            self.facing_right = facing_right
            self.scale_x = abs(self.scale_x) if facing_right else -abs(self.scale_x)

    def set_upside_down(self, upside_down: bool):
        """Capovolge o raddrizza il disegno; fisica e comandi non cambiano."""
        self.all_textures = {
            action: flip_frames(frames, flipy=upside_down) for action, frames in self._upright_textures.items()
        }
        self.textures = self.all_textures[self.current_action]
        self.texture = self.textures[0]
        self._standing_points = self.all_textures["idle"][0].hit_box_points
        self.hit_box = RotatableHitBox(self._standing_points, position=self.position, scale=self.scale)

    def _size_ratio(self):
        """Rapporto (larghezza, altezza) tra le dimensioni nel livello e quelle predefinite."""
        width, height = get_sprite_size("capitano")
        return abs(self.width) / width, self.height / height

    @property
    def crouch_height(self):
        """Altezza da accovacciato, in proporzione alle dimensioni del Capitano nel livello."""
        return get_setting("capitano", "crouch_height", 45.0) * self._size_ratio()[1]

    def _hand_x(self):
        reach = 35 * self._size_ratio()[0]
        return self.center_x + (reach if self.facing_right else -reach)

    @property
    def body_height(self):
        """Altezza occupata dai piedi in su, ridotta da accovacciato."""
        if self.is_crouching:
            return self.crouch_height
        return self.height

    def set_crouching(self, crouching: bool):
        """Abbassa o ripristina l'area colpibile (`crouch_height` in settings.md)."""
        if self.is_crouching == crouching:
            return
        self.is_crouching = crouching
        points = self._standing_points
        if crouching:
            xs = [p[0] for p in points]
            left, right = min(xs), max(xs)
            bottom = -self.texture.height / 2
            top = bottom + self.crouch_height / self.scale_y
            points = ((left, bottom), (right, bottom), (right, top), (left, top))
        self.hit_box = RotatableHitBox(points, position=self.position, scale=self.scale)

    def reset(self):
        """Riporta il personaggio allo stato iniziale a inizio livello."""
        self.change_x = 0.0
        self.change_y = 0.0
        self.on_ground = False
        self.is_shooting = False
        self.is_throwing = False
        self.throw_cooldown = 0.0
        self.is_dead = False
        self.death_done = False
        self.set_crouching(False)
        self.set_action("idle")

    def start_throw(self):
        """Inizia il lancio di una granata, se non e' in ricarica."""
        if self.is_dead or self.is_throwing or self.throw_cooldown > 0:
            return
        self.is_throwing = True
        self.throw_timer = 0.0
        self._throw_released = False
        self.throw_cooldown = get_setting("granata", "interval", 1.0)

    def release_grenade(self):
        """Restituisce la granata nell'istante del rilascio, altrimenti None."""
        if not self.is_throwing or self._throw_released or self.throw_timer < THROW_RELEASE:
            return None
        self._throw_released = True
        granata = Granata(self._hand_x(), self._hand_y(), self.facing_right)
        granata.prev_pos = self.position
        return granata

    def _hand_y(self):
        """Quota dell'arma: piu' bassa da accovacciato."""
        return self.center_y - (self.height * 0.15 if self.is_crouching else 0.0)

    def start_shoot(self):
        """Inizia l''animazione di sparo."""
        if self.is_dead:
            return
        self.is_shooting = True
        self.shoot_timer = 0.0

    def update_animation(self, delta_time: float = 1 / 60):
        self.time_counter += delta_time
        fps_map = {
            "idle": IDLE_FPS, "idle_shot": SHOOT_FPS,
            "walk": WALK_FPS, "walk_shot": SHOOT_FPS,
            "run": RUN_FPS, "run_shot": SHOOT_FPS,
            "jump": JUMP_FPS, "jump_shot": SHOOT_FPS,
            "crouch": CROUCH_FPS, "crouch_shot": SHOOT_FPS,
            "throw": len(self.textures) / THROW_DURATION,
            "crouch_throw": len(self.textures) / THROW_DURATION,
        }
        fps = fps_map.get(self.current_action, IDLE_FPS)
        frame = int(self.time_counter * fps) % len(self.textures)
        self.texture = self.textures[frame]

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        if self.is_dead:
            self.death_timer += delta_time
            total_frames = len(self.textures)
            duration = total_frames / DEATH_FPS if total_frames > 0 else 0.0
            if self.death_timer >= duration:
                self.death_done = True
                self.texture = self.textures[-1]
            else:
                frame = int(self.death_timer * DEATH_FPS)
                self.texture = self.textures[min(frame, total_frames - 1)]
            return

        self.update_animation(delta_time)

        # Aggiorna timer di sparo
        if self.is_shooting:
            self.shoot_timer += delta_time
            if self.shoot_timer >= SHOOT_DURATION:
                self.is_shooting = False
                self.shoot_timer = 0.0

        # Aggiorna timer del lancio
        self.throw_cooldown = max(0.0, self.throw_cooldown - delta_time)
        if self.is_throwing:
            self.throw_timer += delta_time
            if self.throw_timer >= THROW_DURATION:
                self.is_throwing = False

        # Fisica
        self.change_y -= GRAVITY
        self.center_x += self.change_x
        self.center_y += self.change_y

    def jump(self):
        """Fa saltare il personaggio."""
        if self.is_dead:
            return
        if self.on_ground:
            self.change_y = JUMP_SPEED
            self.on_ground = False

    def die(self):
        """Inizia l'animazione di morte."""
        if self.is_dead:
            return
        self.is_dead = True
        self.death_done = False
        self.death_timer = 0.0
        self.change_x = 0.0
        self.change_y = 0.0
        self.is_shooting = False
        self.is_throwing = False
        self.set_action("death")

    def create_bullet(self) -> BulletPlasma:
        """Crea un proiettile diretto nella direzione in cui guarda il personaggio."""
        if self.is_dead:
            return None
        bx = self._hand_x()
        by = self._hand_y()
        bullet = BulletPlasma(bx, by, self.facing_right)
        # Il controllo con le piattaforme parte dal corpo, non dalla canna
        bullet.prev_pos = (self.center_x, by)
        return bullet
