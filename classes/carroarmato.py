"""Nemico Carro armato: pattuglia in orizzontale e spara al Capitano quando lo vede."""

from . import config
from .nemico_terrestre import NemicoTerrestre


class CarroArmato(NemicoTerrestre):
    """Carro armato. Ha solo l'animazione di movimento: da fermo usa il primo frame."""

    config_key = "carroarmato"
    explosion_scale = 2.5

    def _load_textures(self):
        path = config._resolve_sprite_path(config.SPRITE_FOLDER, "sprite_carroarmato_move")
        frames = config.load_sprite_sheet(path)
        return {"idle": frames[:1], "idle_shot": frames[:1], "walk": frames}
