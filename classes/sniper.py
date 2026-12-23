"""NPC Sniper: pattuglia e spara al Capitano da lontano."""

from . import config
from .nemico_terrestre import NemicoTerrestre


class Sniper(NemicoTerrestre):
    """Tiratore: vede lontano e mira direttamente al Capitano, anche in obliquo."""

    config_key = "sniper"
    aims_at_target = True

    ACTIONS = ("idle", "idle_shot", "walk", "crouch", "crouch_shot", "death")

    def _load_textures(self):
        return config.load_grounded_sheets(self.config_key, self.ACTIONS)
