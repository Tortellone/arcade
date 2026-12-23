"""Granata lanciata dal Capitano: segue una parabola ed esplode ad area."""

import arcade

from . import config

GRANATA_DIAMETER = 16


class Granata(arcade.Sprite):
    """Esplode al primo contatto con una piattaforma o un nemico."""

    def __init__(self, center_x: float, center_y: float, facing_right: bool):
        super().__init__(
            arcade.make_circle_texture(GRANATA_DIAMETER, arcade.color.GOLD),
            center_x=center_x, center_y=center_y,
        )
        speed = config.get_setting("granata", "speed", 9.0)
        self.change_x = speed if facing_right else -speed
        self.change_y = config.get_setting("granata", "lift", 9.0)
        self.radius = config.get_setting("granata", "radius", 120.0)
        self.prev_pos = (center_x, center_y)

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        self.change_y -= config.GRAVITY * delta_time * 60
        super().update(delta_time, *args, **kwargs)
