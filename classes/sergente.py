"""NPC Sergente con pattugliamento su piattaforma e sparo al Capitano."""

from . import config
from .nemico_terrestre import NemicoTerrestre


class Sergente(NemicoTerrestre):
    """NPC nemico Sergente: pattuglia una piattaforma e spara al Capitano."""

    config_key = "sergente"

    ACTIONS = (
        "idle", "idle_shot",
        "walk", "walk_shot",
        "run", "run_shot",
        "jump", "jump_shot",
        "crouch", "crouch_shot",
        "death",
    )

    def _load_textures(self):
        return {
            action: config.load_sprite_sheet(
                config._resolve_sprite_path(config.SPRITE_FOLDER, f"sprite_sergente_{action}")
            )
            for action in self.ACTIONS
        }
