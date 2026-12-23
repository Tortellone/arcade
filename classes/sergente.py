"""NPC Sergente con pattugliamento su piattaforma e sparo al Capitano."""

import math
import os

import arcade

from . import config
from .bullet_energy import BulletEnergy
from .config import (
    SPRITE_FOLDER, SPRITES, GRAVITY,
    IDLE_FPS, WALK_FPS, RUN_FPS, JUMP_FPS, CROUCH_FPS, SHOOT_FPS,
    SHOOT_DURATION, DEATH_FPS,
)

class Sergente(arcade.Sprite):
    """NPC nemico Sergente: pattuglia una piattaforma e spara al Capitano."""

    def __init__(self, center_x: float, center_y: float):
        textures = self._load_textures()
        super().__init__(
            path_or_texture=textures["idle"][0],
            scale=1.0,
            center_x=center_x,
            center_y=center_y,
        )
        self.all_textures = textures
        self.current_action = "idle"
        self.texture = textures["idle"][0]
        self.textures = textures["idle"]
        self.time_counter = 0.0
        self.facing_right = True

        # Dimensioni da settings.md
        sprite_cfg = SPRITES.get("sergente", {})
        tex_w = self.texture.width
        tex_h = self.texture.height
        if "width" in sprite_cfg:
            self.scale_x = float(sprite_cfg["width"]) / tex_w
        if "height" in sprite_cfg:
            self.scale_y = float(sprite_cfg["height"]) / tex_h

        # Fisica
        self.change_x = 0.0
        self.change_y = 0.0
        self.on_ground = False
        self.ground_y = config.GROUND_Y

        # Configurazione comportamento
        self.patrol_speed = float(sprite_cfg.get("speed", 2.0))
        self.patrol_range = float(sprite_cfg.get("patrol_range", 300.0))
        self.shoot_interval = float(sprite_cfg.get("shoot_interval", 1.5))
        self.bullet_speed = float(sprite_cfg.get("bullet_speed", 7.0))
        self.view_range_x = float(sprite_cfg.get("view_range_x", 600.0))
        self.view_range_y = float(sprite_cfg.get("view_range_y", 80.0))

        # Stato
        self.shoot_cooldown = 0.0
        self.is_shooting = False
        self.shoot_anim_timer = 0.0

        # Morte
        self.is_dead = False
        self.death_timer = 0.0
        self.death_done = False

        # Limiti di patrol calcolati dal suolo trovato
        self.patrol_left = center_x - self.patrol_range / 2
        self.patrol_right = center_x + self.patrol_range / 2

    def _load_textures(self):
        actions = [
            "idle", "idle_shot",
            "walk", "walk_shot",
            "run", "run_shot",
            "jump", "jump_shot",
            "crouch", "crouch_shot",
            "death",
        ]
        result = {}
        for action in actions:
            base = f"sprite_sergente_{action}"
            path = config._resolve_sprite_path(SPRITE_FOLDER, base)
            result[action] = config.load_sprite_sheet(path)
        return result


    def set_action(self, action: str):
        if self.is_dead and action != "death":
            return
        if self.current_action != action:
            self.current_action = action
            self.textures = self.all_textures[action]
            self.time_counter = 0.0
            self.texture = self.textures[0]

    def set_facing(self, facing_right: bool):
        if self.is_dead:
            return
        if self.facing_right != facing_right:
            self.facing_right = facing_right
            self.scale_x = abs(self.scale_x) if facing_right else -abs(self.scale_x)

    def update_animation(self, delta_time: float = 1 / 60):
        self.time_counter += delta_time
        fps_map = {
            "idle": IDLE_FPS, "idle_shot": SHOOT_FPS,
            "walk": WALK_FPS, "walk_shot": SHOOT_FPS,
            "run": RUN_FPS, "run_shot": SHOOT_FPS,
            "jump": JUMP_FPS, "jump_shot": SHOOT_FPS,
            "crouch": CROUCH_FPS, "crouch_shot": SHOOT_FPS,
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

        # Timer sparo/animazione
        if self.is_shooting:
            self.shoot_anim_timer += delta_time
            if self.shoot_anim_timer >= SHOOT_DURATION:
                self.is_shooting = False
                self.shoot_anim_timer = 0.0
        if self.shoot_cooldown < self.shoot_interval:
            self.shoot_cooldown += delta_time

        # Fisica
        self.change_y -= GRAVITY
        self.center_x += self.change_x
        self.center_y += self.change_y


    def handle_platforms(self, platform_list, prev_y: float):
        """Gestisce atterraggio su piattaforme e terreno."""
        if self.is_dead:
            return

        player_half_width = abs(self.width) / 2
        player_left = self.center_x - player_half_width
        player_right = self.center_x + player_half_width
        player_bottom = self.center_y - self.height / 2
        prev_player_bottom = prev_y - self.height / 2
        threshold = 2.0

        landing_platform = None
        landing_top = None

        for platform in platform_list:
            platform_half_width = platform.width / 2
            platform_left = platform.center_x - platform_half_width
            platform_right = platform.center_x + platform_half_width
            platform_top = platform.center_y + platform.height / 2

            if player_right <= platform_left or player_left >= platform_right:
                continue

            if prev_player_bottom >= platform_top - threshold and player_bottom <= platform_top + threshold:
                if landing_top is None or platform_top > landing_top:
                    landing_platform = platform
                    landing_top = platform_top

        if landing_platform is not None:
            self.center_y = landing_top + self.height / 2
            self.change_y = 0.0
            self.on_ground = True
        else:
            self.on_ground = False
            if not self.on_ground and self.change_y <= 0:
                player_bottom = self.center_y - self.height / 2
                has_platform_below = False
                for platform in platform_list:
                    pf_left = platform.center_x - platform.width / 2
                    pf_right = platform.center_x + platform.width / 2
                    pf_top = platform.center_y + platform.height / 2
                    if player_right > pf_left and player_left < pf_right and pf_top < player_bottom:
                        has_platform_below = True
                        break
                if not has_platform_below:
                    if player_bottom <= self.ground_y:
                        self.center_y = self.ground_y + self.height / 2
                        self.change_y = 0.0
                        self.on_ground = True

    def _find_ground_platform(self, platform_list):
        """Trova la piattaforma su cui il Sergente e' appoggiato per delimitare il patrol."""
        player_half_width = abs(self.width) / 2
        player_left = self.center_x - player_half_width
        player_right = self.center_x + player_half_width
        player_bottom = self.center_y - self.height / 2

        best_top = None
        best_platform = None
        for platform in platform_list:
            pf_left = platform.center_x - platform.width / 2
            pf_right = platform.center_x + platform.width / 2
            pf_top = platform.center_y + platform.height / 2
            if player_right > pf_left and player_left < pf_right:
                if pf_top <= player_bottom + 5.0:
                    if best_top is None or pf_top > best_top:
                        best_top = pf_top
                        best_platform = platform
        return best_platform


    def ai(self, player, platform_list, level_width: float):
        """Gestisce pattugliamento e sparo verso il Capitano."""
        if self.is_dead or player is None:
            return None

        # Aggiorna limiti di patrol in base alla piattaforma corrente
        ground_pf = self._find_ground_platform(platform_list)
        if ground_pf is not None:
            self.patrol_left = ground_pf.center_x - ground_pf.width / 2
            self.patrol_right = ground_pf.center_x + ground_pf.width / 2

        half_width = abs(self.width) / 2

        # --- Avvistamento ---
        dx = player.center_x - self.center_x
        dy = abs(player.center_y - self.center_y)
        sees_player = (
            abs(dx) <= self.view_range_x
            and dy <= self.view_range_y
        )

        bullet = None

        if sees_player:
            # Si ferma e si gira verso il bersaglio
            self.set_facing(dx > 0)
            self.change_x = 0.0
            self.set_action("idle_shot" if self.is_shooting else "idle")

            if self.shoot_cooldown >= self.shoot_interval:
                self.shoot_cooldown = 0.0
                self.is_shooting = True
                self.shoot_anim_timer = 0.0
                bullet = self.maybe_shoot()
        else:
            # --- Pattugliamento ---
            speed = self.patrol_speed
            margin = half_width + 2.0

            if self.facing_right:
                self.change_x = speed
                if self.center_x + margin >= self.patrol_right:
                    self.set_facing(False)
                    self.center_x = min(self.center_x, self.patrol_right - margin)
            else:
                self.change_x = -speed
                if self.center_x - margin <= self.patrol_left:
                    self.set_facing(True)
                    self.center_x = max(self.center_x, self.patrol_left + margin)

            self.set_action("walk")

        # Limiti del livello
        self.center_x = max(half_width, min(self.center_x, level_width - half_width))

        return bullet

    def maybe_shoot(self):
        """Crea un proiettile nemico diretto orizzontalmente."""
        bx = self.center_x + (35 if self.facing_right else -35)
        by = self.center_y
        return BulletEnergy(
            bx, by,
            facing_right=self.facing_right,
            vx=self.bullet_speed if self.facing_right else -self.bullet_speed,
            vy=0.0,
        )

    def die(self):
        if self.is_dead:
            return
        self.is_dead = True
        self.death_done = False
        self.death_timer = 0.0
        self.change_x = 0.0
        self.change_y = 0.0
        self.set_action("death")

