"""Modulo principale del gioco."""

from .config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE,
    WALK_SPEED, RUN_SPEED,
    GRAVITY, JUMP_SPEED, GROUND_Y,
    IDLE_FPS, WALK_FPS, RUN_FPS, JUMP_FPS, CROUCH_FPS, SHOOT_FPS,
    JOY_DEADZONE, JOY_RUN_THRESHOLD,
    SHOOT_DURATION, BULLET_SPEED, BULLET_FPS,
    XINPUT_GAMEPAD_A,
)
from .xinput_reader import XInputReader
from .background_parallax import Background_Parallax
from .bullet_plasma import BulletPlasma
from .bullet_energy import BulletEnergy
from .capitano import Capitano
from .sergente import Sergente
from .carroarmato import CarroArmato
from .sniper import Sniper
from .maresciallo import Maresciallo
from .meteorite import Meteorite
from .anello import Anello
from .trap_fire import TrapFire
from .granata import Granata
from .game_view import GameView
from .editor_view import EditorView
from .project_view import ProjectView
from .ufo import UFO
