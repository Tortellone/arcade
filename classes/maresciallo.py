"""NPC Maresciallo: pattuglia e spara al Capitano con cadenza rapida."""

from . import config
from .nemico_terrestre import NemicoTerrestre


class Maresciallo(NemicoTerrestre):
    """Nemico pesante. Non ha le animazioni per accovacciarsi."""

    config_key = "maresciallo"

    ACTIONS = ("idle", "idle_shot", "walk", "death")

    def _load_textures(self):
        return config.load_grounded_sheets(self.config_key, self.ACTIONS)
