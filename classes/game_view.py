"""Vista principale del gioco."""

import math
import arcade
from pyglet.math import Mat4, Vec3
from arcade.camera.default import ViewportProjector
from arcade.hitbox import RotatableHitBox

from . import config, logiche
from .config import (
    LEVELS,
    WINDOW_WIDTH, WINDOW_HEIGHT, GROUND_Y,
    JOY_DEADZONE, JOY_RUN_THRESHOLD, JOY_CROUCH_THRESHOLD, JOY_TRIGGER_THRESHOLD,
)
from .xinput_reader import XInputReader
from .background_parallax import Background_Parallax
from .capitano import Capitano
from .ufo import UFO
from .nemico_terrestre import NemicoTerrestre
from .elemento import Elemento
from .sergente import Sergente
from .carroarmato import CarroArmato
from .sniper import Sniper
from .maresciallo import Maresciallo
from .meteorite import Meteorite
from .anello import Anello
from .trap_fire import TrapFire
from .game_over_view import GameOverView
from .geometria import first_platform_hit, first_platform_touched, segment_rect_hit
from .explosion import Explosion
from .esecutore import Esecutore
from .oggetto import Oggetto
from .piattaforma import Piattaforma
from .ascensore import Ascensore


GROUND_ENEMIES = {"SERGENTE": Sergente, "CARROARMATO": CarroArmato, "SNIPER": Sniper, "MARESCIALLO": Maresciallo}


class GameView(arcade.View):
    """Vista principale del gioco."""

    def __init__(self, window=None, start_level=None):
        super().__init__()
        self.background_color = arcade.color.AMAZON
        self._window_ref = window

        # Sprite lists
        self.player_list = arcade.SpriteList()
        self.bullet_list = arcade.SpriteList()
        self.ufo_list = arcade.SpriteList()
        self.ground_enemy_list = arcade.SpriteList()  # Sergenti, Sniper, Marescialli e carri armati
        self.meteor_list = arcade.SpriteList()
        self.ring_list = arcade.SpriteList()
        self.trap_list = arcade.SpriteList()
        self.grenade_list = arcade.SpriteList()
        self.object_list = arcade.SpriteList()  # oggetti, portali compresi
        self.logic_objects = []  # elementi con una logica, anche se distrutti: puo' essere ancora in corso
        # Tutti gli sprite del livello divisi per piano, solo per disegnarli
        self.layer_lists = {layer: arcade.SpriteList() for layer in config.LAYERS}
        self.scenery_list = []  # piattaforme, ascensori e decorazioni nell'ordine del livello
        self.platform_list = []  # solo quelle solide e non nascoste, anche gli ascensori
        self.lift_list = []

        # Esplosioni
        self.explosion_list = arcade.SpriteList()

        # Personaggio
        self.player = Capitano(center_x=WINDOW_WIDTH / 2, center_y=GROUND_Y)
        self.player_list.append(self.player)

        # Livello corrente e camera
        self.current_level_index = 0
        self.identity_matrix = Mat4()
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.target_camera_x = 0.0
        self.target_camera_y = 0.0

        # Sfondo (parallax o immagine fissa)
        self.background = None
        self.background_image_texture = None
        self.pattern_texture = None

        # Partita: vite, punteggio e livello iniziale
        # Senza start_level vale il livello iniziale del progetto
        self.start_level = None if start_level is None else max(0, start_level)
        self._hud_texts = {}
        self.action_label = None       # testo dell'azione disponibile ora, sulla testa del Capitano
        self._message = None           # testo mostrato da una logica: (testo, secondi rimasti)
        self._blasts = []              # esplosioni a catena ancora da applicare
        self.game_vars = {}            # variabili delle logiche, per la partita e per il livello
        self.level_vars = {}
        self._signals = []             # inviati in questo frame: arrivano nel prossimo
        self._teleported = False
        self._sounds = {}              # suoni gia' caricati
        self.using_joypad = False      # ultimo comando usato: decide il tasto mostrato
        self._joy_action_held = False
        self.debug = False  # attivata/disattivata con il tasto 0
        self._reset_input()
        self.new_game()

        # FPS tracking
        self._fps = 0.0
        self._fps_accum = 0.0
        self._fps_frames = 0

        self.xinput = XInputReader()

        # Hot-reload di settings.md e dei livelli
        self._reload_timer = 0.0
        self._project_stamp = config.project_stamp()

    def _reset_input(self):
        self.key_left = False
        self.key_right = False
        self.key_run = False
        self.key_jump = False
        self.key_crouch = False
        self.key_shoot = False
        self.key_throw = False
        self.key_action = False

    def new_game(self):
        """Azzera vite e punteggio e riparte dal livello iniziale."""
        self.lives = config.get_initial_lives()
        self.score = 0
        self.stats = {}  # nome sprite -> (quantita', punti)
        self.game_vars = {}
        self._reset_input()
        start = config.start_level_index() if self.start_level is None else self.start_level
        self.setup_level(min(start, len(LEVELS) - 1))

    def _add_score(self, name):
        points = config.get_score(name)
        count, total = self.stats.get(name, (0, 0))
        self.stats[name] = (count + 1, total + points)
        self.score += points

    def _lose_life(self):
        """Toglie una vita: riavvia il livello o mostra il game over."""
        self.lives -= 1
        if self.lives > 0:
            self.setup_level(self.current_level_index)
        else:
            self.window.show_view(GameOverView(self))

    def _load_background_for_level(self, index):
        """Carica lo sfondo appropriato per il livello indicato."""
        level = LEVELS[index]
        bg_type = level.get("backgroundtype", "parallax")

        if bg_type == "parallax":
            images = level.get("parallaximages", [])
            self.background = Background_Parallax(image_paths=images)
            self.background_image_texture = None
            self.pattern_texture = None
        elif bg_type == "image":
            self.background = None
            path = level.get("backgroundimage", "")
            if path:
                self.background_image_texture = arcade.load_texture(config.find_image(path) or path)
            else:
                self.background_image_texture = None
            self.pattern_texture = None
        elif bg_type == "texture":
            self.background = None
            self.background_image_texture = None
            path = level.get("backgroundtexture", "")
            if path:
                self.pattern_texture = arcade.load_texture(config.find_image(path) or path)
            else:
                self.pattern_texture = None
        else:
            # Fallback a vuoto
            self.background = Background_Parallax(image_paths=[])
            self.background_image_texture = None
            self.pattern_texture = None

    def _handle_player_walls(self, prev_x: float, prev_y: float):
        """Ferma il capitano contro le piattaforme che incontra di lato.

        Le piattaforme orizzontali si attraversano ancora saltando dal basso;
        i muri (piu' alti che larghi) fermano anche la testa. Le piattaforme
        che gia' toccano il capitano vengono ignorate, cosi' non resta incastrato.
        """
        player = self.player
        half_width = abs(player.width) * 0.4  # corpo visibile, senza i bordi vuoti
        half_height = player.height / 2
        body_height = player.body_height
        prev_feet = prev_y - half_height
        prev_head = prev_feet + body_height

        # Movimento orizzontale, alla quota del frame precedente
        new_x = player.center_x
        for platform in self.platform_list:
            left, bottom, right, top = platform.bounds
            if top <= prev_feet + 5.0 or bottom >= prev_head:
                continue  # sotto i piedi o sopra la testa
            if prev_x + half_width <= left:
                new_x = min(new_x, left - half_width)
            elif prev_x - half_width >= right:
                new_x = max(new_x, right + half_width)
        player.center_x = new_x

        # Movimento verso l'alto: la testa si ferma sotto i muri
        head = player.center_y - half_height + body_height
        for platform in self.platform_list:
            left, bottom, right, top = platform.bounds
            is_wall = top - bottom > right - left
            overlaps = new_x + half_width > left and new_x - half_width < right
            if is_wall and overlaps and prev_head <= bottom < head:
                head = bottom
                player.center_y = bottom - body_height + half_height
                player.change_y = 0.0

    def _handle_player_platforms(self, player_prev_y: float):
        """Gestisce atterraggio e caduta del capitano sulle piattaforme.

        Il capitano atterra su una piattaforma solo se ne attraversa la
        superficie superiore dall'alto verso il basso. Non è richiesta una
        sovrapposizione completa: basta che il piede del capitano passi dalla
        superficie nel frame corrente.
        """
        player = self.player
        player_half_width = abs(player.width) / 2
        player_left = player.center_x - player_half_width
        player_right = player.center_x + player_half_width
        player_bottom = player.center_y - player.height / 2
        prev_player_bottom = player_prev_y - player.height / 2
        threshold = 2.0

        landing_platform = None
        landing_top = None

        for platform in self.platform_list:
            platform_half_width = platform.width / 2
            platform_left = platform.center_x - platform_half_width
            platform_right = platform.center_x + platform_half_width
            platform_top = platform.center_y + platform.height / 2

            # Sovrapposizione orizzontale
            if player_right <= platform_left or player_left >= platform_right:
                continue

            # Atterraggio: il piede del capitano ha attraversato il top della
            # piattaforma dall'alto verso il basso (o è appoggiato sopra).
            if prev_player_bottom >= platform_top - threshold and player_bottom <= platform_top + threshold:
                if landing_top is None or platform_top > landing_top:
                    landing_platform = platform
                    landing_top = platform_top

        if landing_platform is not None:
            player.center_y = landing_top + player.height / 2
            player.change_y = 0.0
            player.on_ground = True
        else:
            player.on_ground = False

    def on_show(self):
        arcade.set_background_color(arcade.color.AMAZON)

    def on_key_press(self, key, modifiers):
        self.using_joypad = False
        if key == arcade.key.ESCAPE:
            self.window.close()
            return
        if key == arcade.key.KEY_0 or key == arcade.key.NUM_0:
            self.debug = not self.debug
        elif key == arcade.key.LEFT or key == arcade.key.A:
            self.key_left = True
        elif key == arcade.key.RIGHT or key == arcade.key.D:
            self.key_right = True
        elif key == arcade.key.UP or key == arcade.key.W or key == arcade.key.SPACE:
            self.key_jump = True
        elif key == arcade.key.DOWN or key == arcade.key.S:
            self.key_crouch = True
        elif key == arcade.key.LSHIFT or key == arcade.key.RSHIFT:
            self.key_run = True
        elif key == arcade.key.Z or key == arcade.key.X or key == arcade.key.LCTRL or key == arcade.key.RCTRL:
            self.key_shoot = True
        elif key == arcade.key.G or key == arcade.key.C:
            self.key_throw = True
        elif key == arcade.key.E:
            self.key_action = True  # vale per una pressione: lo azzera on_update

    def on_key_release(self, key, modifiers):
        if key == arcade.key.LEFT or key == arcade.key.A:
            self.key_left = False
        elif key == arcade.key.RIGHT or key == arcade.key.D:
            self.key_right = False
        elif key == arcade.key.UP or key == arcade.key.W or key == arcade.key.SPACE:
            self.key_jump = False
        elif key == arcade.key.DOWN or key == arcade.key.S:
            self.key_crouch = False
        elif key == arcade.key.LSHIFT or key == arcade.key.RSHIFT:
            self.key_run = False
        elif key == arcade.key.Z or key == arcade.key.X or key == arcade.key.LCTRL or key == arcade.key.RCTRL:
            self.key_shoot = False
        elif key == arcade.key.G or key == arcade.key.C:
            self.key_throw = False

    def on_draw(self):
        self.clear()

        # Usa le dimensioni effettive della finestra (importante in fullscreen
        # dove lo scaling/DPI possono cambiare il viewport rispetto a
        # WINDOW_WIDTH x WINDOW_HEIGHT).
        current_level = LEVELS[self.current_level_index]
        level_width = current_level.get("width", WINDOW_WIDTH)
        level_height = current_level.get("height", WINDOW_HEIGHT)
        win_w = self.window.width
        win_h = self.window.height
        draw_cam_x = int(round(self.camera_x))
        draw_cam_y = int(round(self.camera_y))

        # Disegna sfondo (fisso sullo schermo, non scrolla con la camera verticale)
        if self.background_image_texture:
            # Sfondo immagine fissa con tiling orizzontale
            tex = self.background_image_texture
            w = tex.width
            start_x = -(draw_cam_x % w)
            x = start_x
            while x < win_w:
                arcade.draw_texture_rect(
                    tex,
                    arcade.LBWH(x, 0, w, win_h),
                )
                x += w
        elif self.background:
            self.background.draw(draw_cam_x, win_w, win_h)

        # Disegna pattern tiling se il livello usa backgroundtype: texture
        if self.pattern_texture:
            tex, tw, th = config.tile_block(
                self.pattern_texture, *config.texture_size(current_level, self.pattern_texture),
            )
            start_x = -(draw_cam_x % tw)
            start_y = -(draw_cam_y % th)
            y = start_y
            while y < win_h:
                x = start_x
                while x < win_w:
                    arcade.draw_texture_rect(
                        tex,
                        arcade.LBWH(x, y, tw, th),
                    )
                    x += tw
                y += th

        # Applica view matrix per il mondo di gioco (scroll orizzontale e verticale)
        self.window.ctx.view_matrix = Mat4.from_translation(Vec3(-draw_cam_x, -draw_cam_y, 0))

        # Disegna piattaforme (ora ognuna gestisce autonomamente texture/color)
        for lift in self.lift_list:
            if lift.solid and not lift.hidden:
                lift.draw_rail()
        for layer in config.LAYERS:
            for platform in self.scenery_list:
                if platform.layer == layer and not platform.hidden:
                    platform.draw()
            self.layer_lists[layer].draw()
            for trap in self.trap_list:
                if trap.active and trap.layer == layer:
                    arcade.draw_sprite(trap)  # la fiamma avvolge chi c'e' sopra
            if layer == "middle":
                self.bullet_list.draw()
                self.grenade_list.draw()
        self.explosion_list.draw()
        if self.debug:
            self._draw_debug_world()

        # HUD in coordinate schermo tramite ViewportProjector.
        # Usiamo l'altezza effettiva della finestra perche' in fullscreen
        # potrebbe essere diversa da WINDOW_HEIGHT.
        screen_h = self.window.height
        screen_w = self.window.width
        with ViewportProjector(context=self.window.ctx).activate():
            if self.debug:
                # FPS counter e info livello in basso a sinistra con sfondo nero.
                # Includiamo anche le dimensioni reali della finestra per diagnosticare
                # eventuali problemi di DPI scaling in fullscreen.
                info_text = (
                    f"FPS: {self._fps:.0f}  |  LIV: {current_level['name']}  "
                    f"|  WIN: {screen_w}x{screen_h}  |  LV: {level_width}x{level_height}  "
                    f"|  POS: {int(self.player.center_x)},{int(self.player.center_y)}"
                )
                arcade.draw_lbwh_rectangle_filled(
                    5, 5, min(760, screen_w - 10), 24,
                    arcade.color.BLACK,
                )
                arcade.draw_text(
                    info_text,
                    x=10,
                    y=10,
                    color=arcade.color.YELLOW,
                    font_size=14,
                    bold=True,
                )

            self._draw_action_prompt(draw_cam_x, draw_cam_y, screen_w, screen_h)
            self._draw_message(screen_w)
            self._draw_status(screen_w, screen_h)

            # Legenda controlli in alto a sinistra (disegnata per ultima, sopra tutto)
            if config.SHOW_LEGEND:
                legend_box_w = 300
                legend_box_h = 254
                legend_box_x = 10
                legend_box_y = screen_h - legend_box_h - 15
                # Sfondo nero opaco con bordo grigio per contrasto massimo
                arcade.draw_lbwh_rectangle_filled(
                    legend_box_x, legend_box_y, legend_box_w, legend_box_h,
                    (20, 20, 20, 230),
                )
                arcade.draw_lbwh_rectangle_outline(
                    legend_box_x, legend_box_y, legend_box_w, legend_box_h,
                    arcade.color.GRAY,
                    border_width=2,
                )
                legend_lines = [
                    ("CONTROLLI", arcade.color.YELLOW, 17),
                    ("", arcade.color.WHITE, 15),
                    ("LEFT / RIGHT : muovi", arcade.color.WHITE, 15),
                    ("SPACE : salto", arcade.color.WHITE, 15),
                    ("SHIFT : corsa", arcade.color.WHITE, 15),
                    ("DOWN : accovacciati", arcade.color.WHITE, 15),
                    ("CTRL : sparo", arcade.color.WHITE, 15),
                    ("G : granata", arcade.color.WHITE, 15),
                    ("E : azione", arcade.color.WHITE, 15),
                    ("0 : debug", arcade.color.WHITE, 15),
                    ("ESC : esci", arcade.color.WHITE, 15),
                ]
                text_x = legend_box_x + 12
                line_height = 22
                start_y = legend_box_y + legend_box_h - 18
                for i, (line, color, size) in enumerate(legend_lines):
                    if not line:
                        continue
                    arcade.draw_text(
                        line,
                        x=text_x,
                        y=start_y - i * line_height,
                        color=color,
                        font_size=size,
                        bold=True,
                    )

    def _draw_debug_world(self):
        """Disegna in giallo il campo visivo dei nemici e in rosso le hitbox."""
        for enemies in (self.ground_enemy_list, self.ufo_list):
            for enemy in enemies:
                if not enemy.can_be_hit():
                    continue
                enemy.draw_view_area(arcade.color.YELLOW)
                # Vettore verso il Capitano: si ferma sulla piattaforma che lo copre
                if not self.player.is_dead and enemy.in_view_range(self.player):
                    x, y = enemy.eye_position
                    target = self.player.position
                    end = first_platform_hit(x, y, *target, self.platform_list) or target
                    arcade.draw_line(x, y, *end, arcade.color.YELLOW, 2)

        for platform in self.platform_list:
            left, bottom, right, top = platform.bounds
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, arcade.color.RED, 2)
        for trap in self.trap_list:
            if trap.flame_bounds:
                left, bottom, right, top = trap.flame_bounds
                arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, arcade.color.RED, 2)
        for sprites in (self.player_list, self.object_list, self.ring_list, self.bullet_list, self.grenade_list):
            for sprite in sprites:
                sprite.draw_hit_box(arcade.color.RED, 2)
        for enemies in (self.ground_enemy_list, self.ufo_list, self.meteor_list):
            for enemy in enemies:
                if enemy.can_be_hit():
                    enemy.draw_hit_box(arcade.color.RED, 2)

    def _hud_text(self, key, content, color, size):
        text = self._hud_texts.get(key)
        if text is None:
            text = self._hud_texts[key] = arcade.Text(
                "", 0, 0, color, size, bold=True, anchor_x="center", anchor_y="center")
        if text.text != content:
            text.text = content
        return text

    def _draw_action_prompt(self, cam_x, cam_y, screen_w, screen_h):
        """Tasto e azione disponibile sopra la testa del Capitano, senza uscire dallo schermo."""
        if self.action_label is None or self.player.is_dead:
            return
        label = self._hud_text("action_label", self.action_label, arcade.color.WHITE, 13)
        key = self._hud_text("action_key", "X" if self.using_joypad else "E", (20, 20, 20, 255), 14)
        width, height = label.content_width + 54, 36
        x = max(width / 2 + 5, min(self.player.center_x - cam_x, screen_w - width / 2 - 5))
        y = self.player.center_y + self.player.height / 2 + 12 + height / 2 - cam_y
        y = max(height / 2 + 5, min(y, screen_h - height / 2 - 5))
        arcade.draw_rect_filled(arcade.XYWH(x, y, width, height), (20, 20, 20, 230))
        arcade.draw_rect_outline(arcade.XYWH(x, y, width, height), arcade.color.YELLOW, 2)
        key_x = x - width / 2 + 22
        if self.using_joypad:
            arcade.draw_circle_filled(key_x, y, 13, (90, 170, 255, 255))
        else:
            arcade.draw_rect_filled(arcade.XYWH(key_x, y, 25, 25), arcade.color.WHITE)
        key.position = (key_x, y)
        key.draw()
        label.position = (x + 18, y)
        label.draw()

    def _draw_message(self, screen_w):
        """Messaggio di una logica, in basso al centro; se e' lungo va a capo."""
        if self._message is None:
            return
        text = self._hud_texts.get("message")
        if text is None:
            text = self._hud_texts["message"] = arcade.Text(
                "", 0, 0, arcade.color.WHITE, 18, anchor_x="center", anchor_y="center", align="center",
                multiline=True, width=100)
        room = int(min(900, screen_w - 80))
        if (text.text, text.width) != (self._message[0], room):
            text.width = room
            text.text = self._message[0]
        width, height = text.content_width + 48, text.content_height + 28
        x, y = screen_w / 2, 60 + height / 2
        arcade.draw_rect_filled(arcade.XYWH(x, y, width, height), (20, 20, 20, 230))
        arcade.draw_rect_outline(arcade.XYWH(x, y, width, height), arcade.color.YELLOW, 2)
        text.position = (x, y)
        text.draw()

    def _draw_status(self, screen_w, screen_h):
        """Vite e punteggio in alto a destra."""
        arcade.draw_lbwh_rectangle_filled(screen_w - 260, screen_h - 80, 250, 65, (20, 20, 20, 230))
        for key, value, dy in (("VITE", self.lives, 40), ("PUNTI", self.score, 70)):
            text = self._hud_texts.get(key)
            if text is None:
                text = arcade.Text("", 0, 0, arcade.color.YELLOW, 18, bold=True)
                self._hud_texts[key] = text
            text.text = f"{key}: {value}"
            text.position = (screen_w - 245, screen_h - dy)
            text.draw()

    def _check_settings_reload(self, delta_time: float):
        """Controlla una volta al secondo se settings.md, un livello o una logica e' cambiato e li ricarica.

        Un file non valido viene segnalato in console senza fermare il gioco.
        """
        self._reload_timer += delta_time
        if self._reload_timer < 1.0:
            return
        self._reload_timer = 0.0
        stamp = config.project_stamp()
        if stamp == self._project_stamp:
            return
        self._project_stamp = stamp
        try:
            config.reload_game_config()
            self._rebuild_current_level()
        except (OSError, ValueError) as e:
            print(f"Hot-reload non riuscito: {e}")

    def _rebuild_current_level(self):
        """Ricrea il livello corrente dopo un hot-reload senza spostare il giocatore."""
        if self.current_level_index >= len(LEVELS):
            self.setup_level(len(LEVELS) - 1)
            return
        player = self.player
        keep = ("center_x", "center_y", "change_x", "change_y", "on_ground", "is_dead", "death_done")
        saved = {name: getattr(player, name) for name in keep}
        facing_right = player.facing_right
        camera = (self.camera_x, self.camera_y)
        try:
            self.setup_level(self.current_level_index, start_logics=False)
        finally:
            player.set_facing(facing_right)  # prima di is_dead: da morto non si gira
            for name, value in saved.items():
                setattr(player, name, value)
            if player.is_dead:
                player.set_action("death")
            self.camera_x, self.camera_y = camera
        self._start_logics()

    def on_update(self, delta_time: float):
        # Calcola FPS manualmente
        self._fps_accum += delta_time
        self._fps_frames += 1
        if self._fps_accum >= 0.5:
            self._fps = self._fps_frames / self._fps_accum
            self._fps_accum = 0.0
            self._fps_frames = 0

        self._check_settings_reload(delta_time)

        # Dimensioni del livello corrente (usate subito per AI e limiti)
        current_level = LEVELS[self.current_level_index]
        level_width = current_level.get("width", WINDOW_WIDTH)
        level_height = current_level.get("height", WINDOW_HEIGHT)

        # --- Leggi input dal controller ---
        joy_x = 0.0
        joy_crouch = False
        joy_jump = False
        joy_shoot = False
        joy_run = False
        joy_throw = False
        joy_action = False

        if self.xinput.is_connected():
            jx = self.xinput.get_left_x()
            jy = self.xinput.get_left_y()
            if abs(jx) > JOY_DEADZONE:
                joy_x = jx
            if jy < -JOY_CROUCH_THRESHOLD:
                joy_crouch = True
            if self.xinput.is_button_pressed(button_mask=config.XINPUT_GAMEPAD_A):
                joy_jump = True
            # Sparo con il grilletto RT oppure con il dorsale RB
            if (self.xinput.get_right_trigger() > JOY_TRIGGER_THRESHOLD
                    or self.xinput.is_button_pressed(button_mask=config.XINPUT_GAMEPAD_RIGHT_SHOULDER)):
                joy_shoot = True
            if self.xinput.is_button_pressed(button_mask=config.XINPUT_GAMEPAD_B):
                joy_throw = True
            joy_action = self.xinput.is_button_pressed(button_mask=config.XINPUT_GAMEPAD_X)
            if abs(jx) > JOY_RUN_THRESHOLD:
                joy_run = True
            if joy_x or joy_crouch or joy_jump or joy_shoot or joy_throw or joy_action:
                self.using_joypad = True
        else:
            self.using_joypad = False
        # Il tasto azione agisce una volta per pressione, anche se resta premuto
        action_pressed = self.key_action or (joy_action and not self._joy_action_held)
        self.key_action = False
        self._joy_action_held = joy_action

        if not self.player.is_dead:
            # --- Calcola movimento ---
            move_left = self.key_left or joy_x < -JOY_DEADZONE
            move_right = self.key_right or joy_x > JOY_DEADZONE
            run = self.key_run or joy_run
            # Ci si accovaccia solo a terra
            crouch = (self.key_crouch or joy_crouch) and self.player.on_ground
            self.player.set_crouching(crouch)

            speed = config.RUN_SPEED if run else config.WALK_SPEED
            if crouch:
                speed = config.WALK_SPEED * config.CROUCH_SPEED_FACTOR
            dx = 0.0

            if move_left:
                dx = -speed
                self.player.set_facing(False)
            elif move_right:
                dx = speed
                self.player.set_facing(True)

            self.player.change_x = dx

            # --- Salto ---
            if self.key_jump or joy_jump:
                if self.player.on_ground:
                    self.player.jump()
                    self.key_jump = False

            # --- Sparo ---
            if (self.key_shoot or joy_shoot) and not self.player.is_shooting and not self.player.is_throwing:
                self.player.start_shoot()
                bullet = self.player.create_bullet()
                # Il bullet resta alla quota del capitano: per colpire l'UFO
                # il giocatore deve saltare fino all'altezza giusta.
                self.bullet_list.append(bullet)
                self.key_shoot = False

            # --- Granata ---
            if (self.key_throw or joy_throw) and not self.player.is_shooting:
                self.player.start_throw()
                self.key_throw = False
            grenade = self.player.release_grenade()
            if grenade:
                self.grenade_list.append(grenade)

            # --- Aggiorna l'azione animata del capitano (idle/walk/run/jump/crouch + shot) ---
            suffix = "_shot" if self.player.is_shooting else ""
            if self.player.is_throwing:
                self.player.set_action("crouch_throw" if crouch else "throw")
            elif crouch:
                self.player.set_action(f"crouch{suffix}")
            elif not self.player.on_ground:
                self.player.set_action(f"jump{suffix}")
            elif move_left or move_right:
                self.player.set_action(f"{'run' if run else 'walk'}{suffix}")
            else:
                self.player.set_action(f"idle{suffix}")

        # Aggiorna fisica e animazioni
        self.object_list.update(delta_time)
        self.ring_list.update(delta_time)
        self.explosion_list.update(delta_time)

        # Salva la posizione precedente del capitano per la collisione con le piattaforme
        player_prev_x = self.player.center_x
        self._update_lifts(delta_time)
        player_prev_y = self.player.center_y  # dopo l'ascensore, che puo' averlo spostato
        self.player_list.update(delta_time)
        if not self.player.is_dead:
            self._handle_player_walls(player_prev_x, player_prev_y)
            self._handle_player_platforms(player_prev_y)
            # Caduto nel vuoto: e' uscito del tutto dal fondo del livello
            if self.player.center_y + self.player.height / 2 < 0:
                self.player.die()

        if self.player.death_done:
            self._lose_life()
            return

        self._advance_logics(delta_time)
        self._update_enemies(delta_time, level_width)
        self._update_projectiles(delta_time, level_width, level_height)
        if self._teleported:
            self._teleported = False
            player_prev_x = self.player.center_x  # non ha attraversato le trappole che stanno in mezzo
        self._update_traps(delta_time, player_prev_x)
        self._check_player_contacts()

        self._check_object_contacts(action_pressed)

        # Cambio di livello o fine partita decisi da una logica: solo ora che le liste non sono piu' in uso
        step, self._next_step = self._next_step, None
        if step and (step[0] == "over" or not self.player.is_dead):
            kind, target = step
            if kind in ("win", "over"):
                self.window.show_view(GameOverView(self, won=kind == "win"))
            else:
                self.setup_level(config.level_index(target))
            return

        # Blocca il capitano ai bordi del livello corrente
        half_width = abs(self.player.width) / 2
        left_bound = half_width
        right_bound = level_width - half_width
        self.player.center_x = max(left_bound, min(self.player.center_x, right_bound))

        # Limite verticale: non uscire dal livello verso l'alto
        half_height = abs(self.player.height) / 2
        top_bound = level_height - half_height
        self.player.center_y = min(self.player.center_y, top_bound)

        # --- Aggiornamento camera con smoothing ---
        # Usa le dimensioni effettive della finestra perche' in fullscreen lo
        # scaling DPI o la risoluzione fisica possono essere diverse da
        # WINDOW_WIDTH x WINDOW_HEIGHT.
        win_w = self.window.width
        win_h = self.window.height
        max_camera_x = max(0, level_width - win_w)
        self.target_camera_x = max(0, min(self.player.center_x - win_w / 2, max_camera_x))
        max_camera_y = max(0, level_height - win_h)
        self.target_camera_y = max(0, min(self.player.center_y - win_h / 2, max_camera_y))

        # Lerp adattivo al framerate per ammorbidire lo scrolling verticale durante i salti
        lerp_speed = 10.0
        lerp_factor = 1 - math.exp(-delta_time * lerp_speed)
        self.camera_x += (self.target_camera_x - self.camera_x) * lerp_factor
        self.camera_y += (self.target_camera_y - self.camera_y) * lerp_factor

    def _update_lifts(self, delta_time):
        """Muove gli ascensori, e le piattaforme spostate da una logica, con chi ci sta sopra."""
        for lift in self.lift_list + [platform for platform in self.scenery_list if platform.is_moving]:
            before = lift.bounds
            if lift.is_lift:
                lift.update(delta_time)
            else:
                lift.update_position(delta_time)
                for ufo in self.ufo_list:
                    ufo.forget_obstacles()
            dx, dy = lift.bounds[0] - before[0], lift.bounds[3] - before[3]
            if not lift.solid or lift.hidden or (dx == 0 and dy == 0):
                continue
            for rider in (self.player, *self.ground_enemy_list):
                # Chi salta si stacca solo se sale piu' in fretta dell'ascensore
                if rider.change_y <= max(0.0, dy / (delta_time * 60)) and self._rides(rider, lift, before, dy):
                    # I piedi vanno sul piano: l'ascensore che sale non attraversa chi raggiunge
                    rider.change_y = min(rider.change_y, 0.0)
                    rider.center_x += dx
                    rider.center_y = lift.bounds[3] + rider.height / 2

    def _rides(self, sprite, lift, bounds, dy):
        """True se lo sprite va trasportato dall'ascensore, o dalla piattaforma, che occupava `bounds`."""
        left, _, right, top = bounds
        half_width = abs(sprite.width) / 2
        feet = sprite.center_y - sprite.height / 2
        # Salendo raccoglie chi incontra, ma non se una logica la sposta di colpo
        rise = max(0.0, dy) if lift.is_lift or dy <= 40 else 0.0
        if not -2.0 <= feet - top <= rise + 2.0:
            return False
        if sprite.center_x + half_width <= left or sprite.center_x - half_width >= right:
            return False
        # A cavallo di una piattaforma ferma si parte solo se il corpo e' sull'ascensore,
        # e non si scende attraverso il pavimento
        on_ground = any(
            abs(p.bounds[3] - feet) <= 2.0
            and sprite.center_x + half_width > p.bounds[0] and sprite.center_x - half_width < p.bounds[2]
            for p in self.platform_list if not p.is_lift and p is not lift
        )
        return not on_ground or (dy >= 0 and left <= sprite.center_x <= right)

    def _update_enemies(self, delta_time, level_width):
        for enemy in list(self.ground_enemy_list):
            if enemy.hidden:
                if enemy.logic:
                    enemy.logic.sighting(False)
                continue
            prev_y = enemy.center_y
            enemy.update(delta_time)
            enemy.handle_platforms(self.platform_list, prev_y)
            bullet = enemy.ai(self.player, self.platform_list, level_width)
            if bullet:
                self.bullet_list.append(bullet)
            # Rimuove chi ha finito l'animazione di morte o e' caduto nel vuoto
            if enemy.death_done or enemy.center_y + enemy.height / 2 < 0:
                enemy.remove_from_sprite_lists()
                if not enemy.destroyed:
                    enemy.destroyed = True  # caduto: la sua logica finisce senza l'avvio destroyed
                    if enemy.logic:
                        enemy.logic.runs.clear()
            if enemy.logic and not enemy.destroyed:
                enemy.logic.sighting(enemy.sees_player)

        for ufo in list(self.ufo_list):
            if ufo.hidden:
                ufo.chasing = False
            else:
                bullet = ufo.ai(self.player, self.platform_list, delta_time)
                if bullet:
                    self.bullet_list.append(bullet)
            if ufo.logic:
                ufo.logic.sighting(ufo.sees_player)
        self.ufo_list.update(delta_time)

        self.meteor_list.update(delta_time)
        for meteor in self.meteor_list:
            if not meteor.falling:
                continue
            if meteor.hits_platform(self.platform_list):
                self._explode(meteor.center_x, meteor.center_y, meteor.explosion_scale)
                meteor.reset()
            elif meteor.center_y + meteor.height / 2 < 0:
                meteor.reset()

    def _update_traps(self, delta_time, player_prev_x):
        """Accende le trappole raggiunte dal Capitano e uccide chi e' tra le fiamme."""
        for trap in self.trap_list:
            trap.update(delta_time)
            trap.try_activate(self.player, player_prev_x)
            if not self.player.is_dead and trap.burns(self.player):
                self.player.die()
            for enemies in (self.ground_enemy_list, self.ufo_list):
                for enemy in list(enemies):
                    if enemy.can_be_hit() and trap.burns(enemy):
                        self._destroy_enemy(enemy, scored=False)  # non lo ha colpito il Capitano

    def _explode(self, x, y, scale=1.0):
        self.explosion_list.append(Explosion(x, y, scale=scale))

    # --- Logiche: effetti dei nodi, chiamati da Esecutore ---

    def player_value(self, name):
        return {"lives": self.lives, "score": self.score,
                "x": self.player.center_x, "y": self.player.center_y}[name]

    @staticmethod
    def level_exists(name):
        return config.level_index(name) is not None

    def request_step(self, kind, target):
        """Cambio di livello o vittoria, da eseguire a fine frame: vale il primo."""
        if self._next_step is None:
            self._next_step = (kind, target)

    def show_message(self, text, seconds):
        self._message = (text, seconds)

    def send_signal(self, name, scored):
        self._signals.append((name, scored))

    def add_points(self, points):
        """Punti dati o tolti da una logica: nel riepilogo finale stanno insieme, come bonus."""
        points = max(points, -self.score)
        self.score += points
        count, total = self.stats.get("bonus", (0, 0))
        self.stats["bonus"] = (count + 1, total + points)

    def add_lives(self, amount):
        self.lives = max(0, self.lives + amount)
        if self.lives == 0:
            self._next_step = ("over", None)

    def kill_player(self):
        self.player.die()

    def teleport_player(self, x, y):
        """Sposta il Capitano: `y` e' quella dei piedi, come nel file del livello."""
        if self.player.is_dead:
            return
        self.player.position = (x, y + self.player.height / 2)
        self.player.change_x = self.player.change_y = 0.0
        self.player.on_ground = False
        self._teleported = True

    def play_sound(self, file):
        """Riproduce un suono del progetto. Restituisce il problema, o None."""
        path = config.find_sound(file)
        if path is None:
            return f"suono non trovato ({file})"
        try:
            if path not in self._sounds:
                self._sounds[path] = arcade.load_sound(path)
            arcade.play_sound(self._sounds[path])
        except Exception as e:  # il tipo dipende dal formato e dal driver audio
            return f"suono non riproducibile ({file}): {e}"

    def spawn_enemy(self, name, owner, dx, dy):
        """Crea un nemico vicino a un elemento, rivolto verso il Capitano.

        Un nemico terrestre parte dalla base dell'elemento o, per una piattaforma, dal suo piano.
        """
        x, y = owner.center_x + dx, owner.center_y + dy
        enemy = self._create_enemy(name, x, y)
        if isinstance(enemy, NemicoTerrestre):
            half = owner.height / 2
            feet = y + (half if isinstance(owner, Piattaforma) else -half)
            # Dentro il pavimento cadrebbe nel vuoto: sale sul piano piu' alto tra quelli che lo contengono
            inside = [p.bounds[3] for p in self.platform_list
                      if p.bounds[0] <= x <= p.bounds[2] and p.bounds[1] <= feet <= p.bounds[3]]
            enemy.center_y = max(inside, default=feet) + enemy.height / 2
            enemy.set_facing(self.player.center_x >= x)
        enemy.layer = "middle"
        self.layer_lists["middle"].append(enemy)

    def hide_element(self, obj, hidden):
        if obj.hidden != hidden:
            obj.set_hidden(hidden)
            if isinstance(obj, Piattaforma):
                self._platforms_changed(obj)

    def command_lift(self, lift, do, to):
        """Comanda un ascensore; con "go" restituisce la corsa da aspettare."""
        trip = lift.command(do, to)
        for enemy in self.ground_enemy_list:
            enemy.forget_platform(lift)
        return trip

    def explode_object(self, obj, radius, scored):
        """`scored` e' False se l'esplosione non dipende dal Capitano: chi muore non da' punti."""
        if isinstance(obj, Oggetto):
            obj.destroy()
            self._explode(*obj.position, radius * 2 / 64 if radius else max(0.8, max(obj.size) * 1.3 / 64))
            obj.logic.owner_destroyed(scored)
        else:
            if isinstance(obj, Piattaforma):
                self._break_platform(obj, scored)
            else:
                self._destroy_enemy(obj, scored)
            if radius:
                self._explode(*obj.position, radius * 2 / 64)
        if not radius:
            return
        # Un'esplosione puo' causarne altre: si applicano una alla volta, non una dentro l'altra
        self._blasts.append((*obj.position, radius, scored))
        if len(self._blasts) > 1:
            return
        for x, y, reach, points in self._blasts:
            self._blast(x, y, reach, points)
            if not self.player.is_dead and self._in_radius(self.player, x, y, reach):
                self.player.die()
        self._blasts = []

    # --- Logiche: avvii ---

    def _create_logic(self, obj, sprite_def, level_name):
        """Assegna all'elemento la sua logica, segnalando in console cio' che non va."""
        name = sprite_def.get("logic")
        if not name:
            return
        where = f"{level_name}, {logiche.ELEMENTS[obj.element].split()[-1]} a X {sprite_def['x']:.0f}"
        if obj.element == "ground":
            where = f"{level_name}, {sprite_def['name']} a X {sprite_def['x']:.0f}"
        logic = config.object_logic(sprite_def)
        if logic is None:
            print(f"{where}: la logica '{name}' non esiste")
            return
        given = sprite_def.get("params", {})
        for param in given:
            if logiche.find_param(logic, param) is None:
                print(f"{where}: la logica {logic['name']} non ha il parametro '{param}'")
        values = logiche.param_values(logic, given)
        for param in logiche.used_params(logic):
            if values[param["name"]] is None:
                print(f"{where}: il parametro '{param['name']}' di {logic['name']} è da completare")
        for node in logiche.goto_nodes(logic):
            target = logiche.goto_target(logic, node, given)
            if target and not self.level_exists(target):
                print(f"{where}: goto verso un livello inesistente ({target})")
        ignored = logiche.unsupported(logic, obj.element)
        if ignored:
            print(f"{where}: la logica {logic['name']} ha nodi senza effetto qui ({', '.join(ignored)})")
        obj.logic = Esecutore(logic, given, obj, self)
        obj.action_label = sprite_def.get("actionlabel")
        self.logic_objects.append(obj)

    def _start_logics(self):
        """Avvii di inizio livello."""
        for obj in list(self.logic_objects):
            obj.logic.fire("levelstart")

    def _advance_logics(self, delta_time):
        """Prosegue i percorsi in corso, poi fa scattare segnali, arrivi degli ascensori e avvii a tempo."""
        signals, self._signals = self._signals, []
        if self._message:
            text, seconds = self._message
            self._message = (text, seconds - delta_time) if seconds > delta_time else None
        for obj in list(self.logic_objects):
            obj.logic.advance(delta_time)
        for name, scored in signals:
            for obj in list(self.logic_objects):
                obj.logic.fire_signal(name, scored)
        for lift in list(self.lift_list):
            if lift.logic and lift.arrived:
                lift.logic.arrived(lift.arrived)
        for obj in list(self.logic_objects):
            obj.logic.fire_timers()

    @staticmethod
    def _stands_on(sprite, platform):
        """True se un personaggio ha i piedi sulla piattaforma."""
        left, _, right, top = platform.bounds
        half_width = abs(sprite.width) / 2
        return (sprite.on_ground and abs(sprite.center_y - sprite.height / 2 - top) <= 2.0
                and sprite.center_x + half_width > left and sprite.center_x - half_width < right)

    def _touches_platform(self, sprite, platform):
        """Contatto per le logiche: sopra una piattaforma solida, o davanti a una decorazione."""
        if platform.solid:
            return self._stands_on(sprite, platform)
        left, bottom, right, top = platform.bounds
        return sprite.right > left and sprite.left < right and sprite.top > bottom and sprite.bottom < top

    def _check_object_contacts(self, action_pressed=False):
        """Avvii di oggetti e piattaforme toccati dal Capitano o da un NPC, e del Capitano vicino."""
        self.action_label = None
        # I nemici che toccano il Capitano sono in _check_player_contacts
        objects = [obj for obj in self.logic_objects if isinstance(obj, (Oggetto, Piattaforma)) and not obj.destroyed]
        if not self.player.is_dead:
            touched = {obj for obj in arcade.check_for_collision_with_list(self.player, self.object_list) if obj.reacts}
            touched |= {obj for obj in objects if isinstance(obj, Piattaforma) and obj.reacts
                        and self._touches_platform(self.player, obj)}
            for obj in objects:
                obj.logic.contact("hitcapitano", obj in touched and obj.reacts, scored=True)
                if self.player.is_dead:
                    break
            for obj in list(self.logic_objects):
                if "near" in obj.logic.starts and not self.player.is_dead:
                    obj.logic.fire_near(arcade.get_distance_between_sprites(self.player, obj))
            # Tra piu' oggetti il tasto azione riguarda il piu' vicino
            available = [obj for obj in objects if obj in touched and obj.reacts and obj.logic.action_label()]
            if available and not self.player.is_dead:
                nearest = min(available, key=lambda obj: arcade.get_distance_between_sprites(self.player, obj))
                if action_pressed:
                    nearest.logic.press_action()
                else:
                    self.action_label = nearest.logic.action_label()
        for obj in objects:
            if "hitnpc" in obj.logic.starts and not obj.destroyed:
                obj.logic.contact("hitnpc", obj.reacts and self._touched_by_enemy(obj))

    def _touched_by_enemy(self, obj):
        if isinstance(obj, Piattaforma):
            return any(enemy.can_be_hit() and self._touches_platform(enemy, obj) for enemy in self.ground_enemy_list)
        return any(
            enemy.can_be_hit()
            for enemies in (self.ground_enemy_list, self.ufo_list)
            for enemy in arcade.check_for_collision_with_list(obj, enemies)
        )

    def _objects_hit_by(self, sprite):
        """Oggetti toccati dallo sprite che reagiscono ai colpi del Capitano."""
        return [obj for obj in arcade.check_for_collision_with_list(sprite, self.object_list)
                if obj.logic and obj.reacts and obj.logic.stops_bullets()]

    def _hit_platform(self, platform, scored=True):
        """Colpo del Capitano su una piattaforma o una decorazione: se e' distruttibile puo' romperla."""
        if platform.logic and platform.reacts:
            platform.logic.fire("hitbullet", scored)
        if platform.reacts and platform.take_hit():
            self._break_platform(platform, scored)

    def _platforms_changed(self, platform):
        """Una piattaforma e' comparsa, scomparsa o e' stata distrutta."""
        self.platform_list = [p for p in self.scenery_list if p.solid and not p.hidden]
        for enemy in self.ground_enemy_list:
            enemy.forget_platform(platform)
        for ufo in self.ufo_list:
            ufo.forget_obstacles()

    def _break_platform(self, platform, scored):
        platform.destroyed = True
        self.scenery_list.remove(platform)
        if platform in self.lift_list:
            self.lift_list.remove(platform)
        self._platforms_changed(platform)
        # Esplosioni distribuite su tutta la superficie, al massimo 8 per lato
        left, bottom, right, top = platform.bounds
        columns = max(1, min(8, round((right - left) / 80)))
        rows = max(1, min(8, round((top - bottom) / 80)))
        step_x, step_y = (right - left) / columns, (top - bottom) / rows
        scale = max(0.8, min(3.0, max(min(step_x, 160), min(step_y, 160)) * 1.3 / 64))
        for i in range(columns):
            for j in range(rows):
                self._explode(left + step_x * (i + 0.5), bottom + step_y * (j + 0.5), scale)
        if platform.logic:
            platform.logic.owner_destroyed(scored)

    def _hit_decorations(self, bullet, start, end):
        """Il proiettile del Capitano attraversa le decorazioni, colpendo una volta quelle che reagiscono."""
        for item in list(self.scenery_list):
            if item.solid or not item.reacts or item in bullet.decorations_hit:
                continue
            if not item.destructible and not (item.logic and "hitbullet" in item.logic.starts):
                continue
            t = segment_rect_hit(*start, *end, item.bounds)
            if t is not None:
                bullet.decorations_hit.append(item)
                if item.destructible:
                    self._explode(start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t, scale=0.5)
                self._hit_platform(item)

    def _enemies_hit_by(self, sprite):
        """Nemici ancora colpibili a contatto con lo sprite."""
        return [
            enemy
            for enemies in (self.ufo_list, self.ground_enemy_list, self.meteor_list)
            for enemy in arcade.check_for_collision_with_list(sprite, enemies)
            if enemy.can_be_hit()
        ]

    def _destroy_enemy(self, enemy, scored=True):
        """Distrugge un nemico e, se `scored`, cioe' se e' merito del Capitano, assegna i punti."""
        if scored:
            self._add_score(enemy.config_key)
        self._explode(enemy.center_x, enemy.center_y, enemy.explosion_scale)
        enemy.die()
        if isinstance(enemy, Elemento):
            enemy.destroyed = True
            if enemy.logic:
                enemy.logic.owner_destroyed(scored)

    def _update_projectiles(self, delta_time, level_width, level_height):
        def out_of_level(sprite):
            return not (0 <= sprite.center_x <= level_width and 0 <= sprite.center_y <= level_height)

        self.bullet_list.update(delta_time)
        for bullet in list(self.bullet_list):
            platform, hit = first_platform_touched(*bullet.prev_pos, *bullet.position, self.platform_list)
            if not bullet.is_enemy:
                self._hit_decorations(bullet, bullet.prev_pos, hit or bullet.position)
            bullet.prev_pos = bullet.position
            if hit:
                self._explode(*hit, scale=0.5)
                bullet.remove_from_sprite_lists()
                if not bullet.is_enemy:
                    self._hit_platform(platform)
            elif out_of_level(bullet):
                bullet.remove_from_sprite_lists()
            elif bullet.is_enemy:
                if not self.player.is_dead and arcade.check_for_collision(self.player, bullet):
                    bullet.remove_from_sprite_lists()
                    self.player.die()
            else:
                enemies = self._enemies_hit_by(bullet)
                if enemies:
                    self._destroy_enemy(enemies[0])
                    bullet.remove_from_sprite_lists()
                    continue
                objects = self._objects_hit_by(bullet)
                if objects:
                    self._explode(*bullet.position, scale=0.5)
                    bullet.remove_from_sprite_lists()
                    objects[0].logic.fire("hitbullet", scored=True)

        self.grenade_list.update(delta_time)
        for grenade in list(self.grenade_list):
            hit = first_platform_hit(*grenade.prev_pos, *grenade.position, self.platform_list)
            grenade.prev_pos = grenade.position
            if hit:
                grenade.position = hit
            if hit or self._enemies_hit_by(grenade) or self._objects_hit_by(grenade):
                self._explode_grenade(grenade)
            elif out_of_level(grenade) and grenade.center_y <= level_height:
                # Sopra il bordo superiore puo' ancora ricadere nel livello
                grenade.remove_from_sprite_lists()

    def _explode_grenade(self, grenade):
        self._explode(*grenade.position, scale=grenade.radius * 2 / 64)
        grenade.remove_from_sprite_lists()
        self._blast(*grenade.position, grenade.radius)

    @staticmethod
    def _in_radius(sprite, x, y, radius):
        """True se il bordo dello sprite, non il suo centro, e' entro il raggio."""
        dx = max(0.0, abs(sprite.center_x - x) - abs(sprite.width) / 2)
        dy = max(0.0, abs(sprite.center_y - y) - sprite.height / 2)
        return math.hypot(dx, dy) <= radius

    def _blast(self, x, y, radius, scored=True):
        """Colpisce i nemici, le piattaforme e le decorazioni distruttibili e gli oggetti entro il raggio."""
        for enemies in (self.ufo_list, self.ground_enemy_list, self.meteor_list):
            for enemy in list(enemies):
                if enemy.can_be_hit() and self._in_radius(enemy, x, y, radius):
                    self._destroy_enemy(enemy, scored)
        for platform in list(self.scenery_list):
            left, bottom, right, top = platform.bounds
            dx, dy = max(left - x, 0.0, x - right), max(bottom - y, 0.0, y - top)
            if math.hypot(dx, dy) <= radius:
                self._hit_platform(platform, scored)
        for obj in list(self.object_list):
            if obj.logic and obj.reacts and self._in_radius(obj, x, y, radius):
                obj.logic.fire("hitbullet", scored)

    def _check_player_contacts(self):
        """Contatto del capitano con nemici, meteoriti e anelli."""
        if self.player.is_dead:
            return
        for ring in arcade.check_for_collision_with_list(self.player, self.ring_list):
            self._add_score(ring.config_key)
            ring.remove_from_sprite_lists()
        enemies = self._enemies_hit_by(self.player)
        for enemy in enemies:
            if isinstance(enemy, Meteorite):
                self._explode(enemy.center_x, enemy.center_y, enemy.explosion_scale)
                enemy.reset()
            elif enemy.logic:
                enemy.logic.contact("hitcapitano", True, scored=True)
        if enemies:
            self.player.die()

    @staticmethod
    def _apply_custom_size(sprite, sprite_def):
        """Applica width/height del livello mantenendo il verso dello sprite."""
        if "width" in sprite_def:
            direction = -1 if sprite.scale_x < 0 else 1
            sprite.scale_x = direction * sprite_def["width"] / sprite.texture.width
        if "height" in sprite_def:
            sprite.scale_y = sprite_def["height"] / sprite.texture.height
        if isinstance(sprite, NemicoTerrestre):
            sprite.fit_to_size()

    def _apply_flip(self, sprite, sprite_def):
        """Applica flipx/flipy del livello. Chi cammina parte nel verso in cui guarda."""
        flipx, flipy = sprite_def.get("flipx", False), sprite_def.get("flipy", False)
        if isinstance(sprite, Oggetto):
            sprite.flips = (flipx, flipy)
        if sprite is self.player:
            sprite.set_upside_down(flipy)
            sprite.set_facing(not flipx)
        elif isinstance(sprite, NemicoTerrestre):
            if flipy:
                sprite.turn_upside_down()
            sprite.set_facing(not flipx)
        elif (flipx or flipy) and not getattr(sprite, "is_zone", False):
            name = "all_textures" if hasattr(sprite, "all_textures") else "textures"
            frames = config.flip_frames(getattr(sprite, name), flipx, flipy)
            setattr(sprite, name, frames)
            sprite.texture = frames[0]
            sprite.hit_box = RotatableHitBox(frames[0].hit_box_points, position=sprite.position, scale=sprite.scale)
            if flipx and isinstance(sprite, UFO):
                sprite.start_direction = -1
            if flipy and isinstance(sprite, TrapFire):
                sprite.upside_down = True

    def _create_enemy(self, name, x, y):
        """Crea uno dei nemici di logiche.ENEMIES e lo aggiunge alla sua lista."""
        if name == "UFO":
            level = LEVELS[self.current_level_index]
            enemy = UFO(start_x=x, start_y=y, bounds_width=level.get("width", WINDOW_WIDTH),
                        bounds_height=level.get("height", WINDOW_HEIGHT))
            self.ufo_list.append(enemy)
        elif name == "METEORITE":
            enemy = Meteorite(center_x=x, center_y=y)
            self.meteor_list.append(enemy)
        else:
            enemy = GROUND_ENEMIES[name](center_x=x, center_y=y)
            self.ground_enemy_list.append(enemy)
        return enemy

    def setup_level(self, index, start_x=None, start_y=None, start_logics=True):
        """Configura lo scenario per il livello indicato (o ricarica quello corrente)."""
        self.current_level_index = index
        level = LEVELS[index]
        level_width = level.get("width", WINDOW_WIDTH)

        # Svuota le liste nemiche e piattaforme prima di ricrearle dal settings.md
        self.ufo_list.clear()
        self.ground_enemy_list.clear()
        self.meteor_list.clear()
        self.ring_list.clear()
        self.trap_list.clear()
        self.grenade_list.clear()
        self.object_list.clear()
        self.logic_objects = []
        self.level_vars = {}
        for sprites in self.layer_lists.values():
            sprites.clear()
        self.action_label = None
        self._message = None
        self._blasts = []
        self._signals = []
        self._teleported = False
        self._next_step = None  # goto, win o over da eseguire a fine frame
        self.scenery_list.clear()
        self.platform_list.clear()
        self.lift_list.clear()

        # Crea le piattaforme definite in settings.md
        for platform_def in level.get("platforms", []):
            position = {"x": platform_def["x"], "y": platform_def["y"]}
            lift = config.is_lift(platform_def)
            if lift:
                position.update(
                    end_x=platform_def["endx"], end_y=platform_def["endy"], speed=platform_def["speed"],
                    auto=platform_def.get("auto", True),
                )
            platform = (Ascensore if lift else Piattaforma)(
                **position,
                width=platform_def["width"],
                height=platform_def["height"],
                color=platform_def["color"],
                texture_path=platform_def.get("texture"),
                texture_width=platform_def.get("texturewidth"),
                texture_height=platform_def.get("textureheight"),
                flip_x=platform_def.get("flipx", False),
                flip_y=platform_def.get("flipy", False),
                solid=config.is_solid(platform_def),
                destructible=platform_def.get("destructible", False),
                hits=platform_def.get("hits", 1),
            )
            platform.layer = config.layer_of(platform_def)
            self.scenery_list.append(platform)
            if platform.solid:
                self.platform_list.append(platform)
            if lift:
                self.lift_list.append(platform)
            self._create_logic(platform, platform_def, level["name"])

        # Posiziona gli sprite definiti in settings.md per questo livello
        sprites = level.get("sprites", [])
        player_set = False
        self.player.reset()
        # Le dimensioni date al Capitano in un livello non valgono per gli altri
        self._apply_custom_size(self.player, dict(zip(("width", "height"), config.get_sprite_size("capitano"))))
        placed = {}  # posizione nell'elenco del livello -> sprite
        for i, sprite_def in enumerate(sprites):
            name = sprite_def["name"].upper()
            x = sprite_def["x"]
            y = sprite_def["y"]
            if name == "CAPITANO":
                sprite = self.player
                player_set = True
            elif name in logiche.ENEMIES:
                sprite = self._create_enemy(name, x, y)
                if isinstance(sprite, Elemento):
                    self._create_logic(sprite, sprite_def, level["name"])
            elif name == "OGGETTO":
                sprite = Oggetto(x, y, sprite_def.get("image"), still=sprite_def.get("animation") == "event")
                if sprite.is_zone and sprite_def.get("image"):
                    print(f"{level['name']}: immagine di un oggetto non trovata ({sprite_def['image']})")
                self._create_logic(sprite, sprite_def, level["name"])
                self.object_list.append(sprite)
            elif name == "ANELLO":
                sprite = Anello(center_x=x, center_y=y)
                self.ring_list.append(sprite)
            elif name == "TRAPFIRE":
                sprite = TrapFire(center_x=x, center_y=y)
                self.trap_list.append(sprite)
            else:
                continue
            self._apply_flip(sprite, sprite_def)
            if isinstance(sprite, NemicoTerrestre):
                sprite.guard_interval = max(0.1, config.guard_interval(sprite_def))
                if sprite_def.get("behavior") == "guard":
                    sprite.set_guard(sprite.guard_interval)
            self._apply_custom_size(sprite, sprite_def)
            # Per i personaggi a terra e le trappole la y indica i piedi o la base
            feet = name in config.FEET_ANCHORED_SPRITES
            sprite.position = (x, y + sprite.height / 2 if feet else y)
            sprite.layer = config.layer_of(sprite_def)
            placed[i] = sprite
        for kind, i, _ in config.draw_order(level):
            if kind == "sprite" and i in placed and placed[i] not in self.layer_lists[placed[i].layer]:
                self.layer_lists[placed[i].layer].append(placed[i])

        # Fallback se mancano definizioni
        if not player_set:
            if start_x is None:
                start_x = WINDOW_WIDTH / 2
            if start_y is None:
                start_y = GROUND_Y
            self.player.center_x = start_x
            self.player.center_y = start_y
            self.layer_lists["middle"].append(self.player)

        self._load_background_for_level(index)

        # Inizializza la camera sulla nuova posizione del player senza smoothing
        level_height = LEVELS[index].get("height", WINDOW_HEIGHT)
        max_camera_x = max(0, level_width - WINDOW_WIDTH)
        self.target_camera_x = max(0, min(self.player.center_x - WINDOW_WIDTH / 2, max_camera_x))
        self.camera_x = self.target_camera_x
        max_camera_y = max(0, level_height - WINDOW_HEIGHT)
        self.target_camera_y = max(0, min(self.player.center_y - WINDOW_HEIGHT / 2, max_camera_y))
        self.camera_y = self.target_camera_y

        # Pulisce proiettili ed esplosioni residui
        self.bullet_list.clear()
        self.explosion_list.clear()
        if start_logics:
            self._start_logics()
