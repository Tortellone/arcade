"""Costanti di gioco condivise tra tutti i moduli."""

import functools
import math
import os
import re

import arcade
from PIL import Image

WINDOW_WIDTH = 1920
WINDOW_HEIGHT = 1080
WINDOW_TITLE = "Capitano Game"

# Calcola la cartella base del progetto (un livello sopra classes/)
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_FOLDER = os.path.join(_BASE_DIR, "sprites")
IMAGE_FOLDER = os.path.join(_BASE_DIR, "images")
TEXTURE_FOLDER = os.path.join(_BASE_DIR, "texture")

WALK_SPEED = 1.5
RUN_SPEED = 3.0

GRAVITY = 0.6
JUMP_SPEED = 14.0
GROUND_Y = 250

IDLE_FPS = 6.0
WALK_FPS = 10.0
RUN_FPS = 15.0
JUMP_FPS = 10.0
CROUCH_FPS = 6.0
SHOOT_FPS = 12.0

JOY_DEADZONE = 0.15
JOY_RUN_THRESHOLD = 0.7
JOY_TRIGGER_THRESHOLD = 0.5
JOY_CROUCH_THRESHOLD = 0.5

# Accovacciato il Capitano si muove a velocita' dimezzata
CROUCH_SPEED_FACTOR = 0.5

# Lancio della granata: durata dell'animazione e istante del rilascio
THROW_DURATION = 0.5
THROW_RELEASE = 0.25

DEATH_FPS = 10.0

SHOOT_DURATION = 0.35
BULLET_SPEED = 10.0
BULLET_FPS = 15.0

EXPLOSION_FPS = 15.0

UFO_SPEED = 2.0
UFO_VERTICAL_SPEED = 3.0
UFO_SHOOT_INTERVAL = 2.0
UFO_BULLET_SPEED = 5.0

SERGENTE_SPEED = 2.0
SERGENTE_PATROL_RANGE = 300.0
SERGENTE_SHOOT_INTERVAL = 1.5
SERGENTE_BULLET_SPEED = 7.0
SERGENTE_VIEW_RANGE_X = 600.0
SERGENTE_VIEW_RANGE_Y = 80.0

# XInput button masks
XINPUT_GAMEPAD_A = 0x1000
XINPUT_GAMEPAD_B = 0x2000
XINPUT_GAMEPAD_RIGHT_SHOULDER = 0x0200

# Sprite posizionabili nei livelli e dimensioni usate se settings.md non le indica
SPRITE_DEFAULT_SIZES = {
    "capitano": (100.0, 100.0),
    "sergente": (100.0, 100.0),
    "carroarmato": (160.0, 120.0),
    "sniper": (125.0, 100.0),
    "maresciallo": (170.0, 110.0),
    "ufo": (96.0, 96.0),
    "meteorite": (60.0, 60.0),
    "anello": (50.0, 50.0),
    "trapfire": (100.0, 100.0),
    "portal": (100.0, 100.0),
}
# Sprite la cui y indica i piedi (o la base) invece del centro
FEET_ANCHORED_SPRITES = ("CAPITANO", "SERGENTE", "CARROARMATO", "SNIPER", "MARESCIALLO", "TRAPFIRE")


def _resolve_sprite_path(folder, base_name):
    """Trova il file sprite per base_name con suffisso _RxC, o fallback a base_name.png."""
    pattern = re.compile(re.escape(base_name) + r"_\d+x\d+\.png$", re.IGNORECASE)
    try:
        files = os.listdir(folder)
    except FileNotFoundError:
        raise FileNotFoundError(f"Cartella sprite non trovata: {folder}")
    candidates = [f for f in files if pattern.match(f)]
    if len(candidates) == 1:
        return os.path.join(folder, candidates[0])
    if len(candidates) > 1:
        raise ValueError(f"Troppi file sprite per {base_name}: {candidates}")
    fallback = os.path.join(folder, base_name + ".png")
    if os.path.isfile(fallback):
        return fallback
    raise FileNotFoundError(f"Sprite non trovato: {base_name} in {folder}")


def load_sprite_sheet(path, rows=None, cols=None):
    """Carica uno sprite sheet deducendo righe e colonne dal nome file (_RxC).

    `rows` e `cols` servono per i file il cui nome non indica la griglia.
    Le texture restano in memoria: ogni file viene letto una sola volta.

    Se il nome non contiene il pattern _RxC, l'immagine viene trattata come
    sprite sheet con un singolo frame (fallback per retrocompatibilita').
    """
    return list(_load_sprite_sheet_cached(path, rows, cols))


@functools.lru_cache(maxsize=None)
def _load_sprite_sheet_cached(path, rows, cols):
    basename = os.path.basename(path)
    name, _ = os.path.splitext(basename)
    m = re.search(r"_(\d+)x(\d+)$", name)
    if not m and rows is None:
        # Fallback: immagine singola
        with Image.open(path) as img:
            total_w, total_h = img.size
        sheet = arcade.load_spritesheet(path)
        return sheet.get_texture_grid(size=(total_w, total_h), columns=1, count=1)
    if rows is None:
        rows = int(m.group(1))
        cols = int(m.group(2))
    with Image.open(path) as img:
        total_w, total_h = img.size
    frame_w = total_w // cols
    frame_h = total_h // rows
    count = rows * cols
    sheet = arcade.load_spritesheet(path)
    return sheet.get_texture_grid(size=(frame_w, frame_h), columns=cols, count=count)


@functools.lru_cache(maxsize=None)
def _load_grounded_sheets_cached(name, actions):
    sheets = {}
    for action in actions:
        path = _resolve_sprite_path(SPRITE_FOLDER, f"sprite_{name}_{action}")
        cols = int(re.search(r"_1x(\d+)\.png$", path, re.IGNORECASE).group(1))
        with Image.open(path) as img:
            sheets[action] = (img.convert("RGBA"), cols)

    boxes = {action: img.getchannel("A").getbbox() for action, (img, _) in sheets.items()}
    frame_h = max(bottom - top for _, top, _, bottom in boxes.values())
    textures = {}
    for action, (img, cols) in sheets.items():
        frame_w = img.width // cols
        bottom = boxes[action][3]
        textures[action] = tuple(
            arcade.Texture(img.crop((i * frame_w, bottom - frame_h, (i + 1) * frame_w, bottom)))
            for i in range(cols)
        )
    return textures


def load_grounded_sheets(name, actions):
    """Carica le azioni di un personaggio con i piedi sul bordo inferiore del frame.

    Alcuni sprite sheet (1xN) hanno dello spazio vuoto sotto i piedi, diverso da
    un'azione all'altra: senza allineamento il personaggio sembrerebbe sospeso.
    Tutti i frame hanno la stessa altezza, cosi' la scala non cambia tra le azioni.
    """
    return {action: list(frames) for action, frames in _load_grounded_sheets_cached(name, tuple(actions)).items()}


def flip_frames(frames, flipx=False, flipy=False):
    """Fotogrammi di un'animazione riflessi in orizzontale (`flipx`) e/o in verticale (`flipy`)."""
    return list(_flip_frames_cached(tuple(frames), bool(flipx), bool(flipy)))


@functools.lru_cache(maxsize=None)
def _flip_frames_cached(frames, flipx, flipy):
    if flipy:
        # Il disegno si capovolge restando alla sua quota: con lo spazio vuoto sopra
        # la testa finito sotto i piedi, i personaggi sembrerebbero sospesi
        images = [frame.image.convert("RGBA") for frame in frames]
        boxes = [box for box in (image.getchannel("A").getbbox() for image in images) if box]
        if boxes:
            top, bottom = min(box[1] for box in boxes), max(box[3] for box in boxes)
            flipped = []
            for image in images:
                rows = image.crop((0, top, image.width, bottom)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                result = Image.new("RGBA", image.size)
                result.paste(rows, (0, top))
                flipped.append(arcade.Texture(result))
            frames = tuple(flipped)
    if flipx:
        frames = tuple(frame.flip_left_right() for frame in frames)
    return frames


def find_image(path):
    """Percorso completo di un'immagine indicata in settings.md, o None se non esiste.

    I percorsi relativi partono dalla cartella del progetto. Se il file non c'e' si
    cerca il solo nome nelle cartelle delle immagini, cosi' valgono anche i nomi
    semplici e i vecchi riferimenti a images/ per le texture spostate in texture/.
    """
    if not path:
        return None
    name = os.path.basename(path.replace("\\", "/"))
    candidates = [os.path.join(_BASE_DIR, path)]
    candidates += [os.path.join(folder, name) for folder in (TEXTURE_FOLDER, IMAGE_FOLDER, SPRITE_FOLDER)]
    return next((c for c in candidates if os.path.isfile(c)), None)


LIFT_DEFAULT_SPEED = 2.0


def is_lift(platform_def):
    """True se la piattaforma di un livello e' un ascensore."""
    return "endx" in platform_def


def texture_size(owner, texture):
    """Dimensioni con cui ripetere la texture di una piattaforma o di un livello.

    Senza `texturewidth`/`textureheight`, o se non sono positive, valgono quelle dell'immagine.
    """
    width, height = owner.get("texturewidth") or 0, owner.get("textureheight") or 0
    return (width if width > 0 else texture.width), (height if height > 0 else texture.height)


@functools.lru_cache(maxsize=None)
def flip_texture(texture, flipx=False, flipy=False):
    """Texture di una piattaforma con ogni ripetizione riflessa."""
    if flipx:
        texture = texture.flip_left_right()
    if flipy:
        texture = texture.flip_top_bottom()
    return texture


@functools.lru_cache(maxsize=8)
def tile_block(texture, width, height):
    """Riunisce piu' copie di una texture in un blocco: (texture, larghezza, altezza).

    Ripetere il blocco equivale a ripetere la texture, ma con molti meno disegni.
    """
    columns, rows = math.ceil(512 / max(width, 1)), math.ceil(512 / max(height, 1))
    if columns == rows == 1:
        return texture, width, height
    size = max(1, round(width)), max(1, round(height))
    tile = texture.image.convert("RGBA")
    if tile.size != size:
        tile = tile.resize(size, Image.Resampling.LANCZOS)
    block = Image.new("RGBA", (size[0] * columns, size[1] * rows))
    for column in range(columns):
        for row in range(rows):
            block.paste(tile, (column * size[0], row * size[1]))
    return arcade.Texture(block), width * columns, height * rows


def _list_folder(folder):
    """Immagini di una cartella del progetto, come percorsi da scrivere in settings.md."""
    if not os.path.isdir(folder):
        return []
    # Virgole, due punti e uguali separano le proprieta' in settings.md
    return [
        f"{os.path.basename(folder)}/{name}"
        for name in sorted(os.listdir(folder), key=str.lower)
        if name.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".webp")) and not set(name) & set(",:=")
    ]


def list_textures():
    return _list_folder(TEXTURE_FOLDER)


def list_images():
    return _list_folder(IMAGE_FOLDER)


def list_parallax_series():
    """Serie di immagini di images/, ognuna dallo strato piu' lontano al piu' vicino.

    Una serie riunisce i file con lo stesso nome seguito da un numero (city_1.png,
    city_2.png, ...). Un'immagine senza numero forma una serie da sola.
    """
    series = {}
    for path in list_images():
        name = os.path.splitext(os.path.basename(path))[0].lower()
        match = re.fullmatch(r"(.*?)(\d+)", name)
        prefix, number = (match[1], int(match[2])) if match else (name, -1)
        series.setdefault((prefix, match is not None), []).append((number, path))
    return [[path for _, path in sorted(layers)] for layers in series.values()]


def _read_settings_md():
    """Legge settings.md dalla root del progetto e restituisce il testo."""
    md_path = os.path.join(_BASE_DIR, "settings.md")
    with open(md_path, "r", encoding="utf-8-sig") as f:
        return f.read()


# Il secondo nome di ogni coppia e' quello usato in passato: viene ancora letto
_TEXTURE_SIZE_KEYS = {
    "texturewidth": "texturewidth", "texturex": "texturewidth",
    "textureheight": "textureheight", "texturey": "textureheight",
}


def _read_texture_size(owner, key, value):
    """Legge una dimensione della texture; ignora altre chiavi e valori non numerici."""
    if key in _TEXTURE_SIZE_KEYS:
        try:
            owner[_TEXTURE_SIZE_KEYS[key]] = float(value)
        except ValueError:
            pass


FLIP_KEYS = ("flipx", "flipy")

# Nemici terrestri, per cui si puo' scegliere il comportamento (behavior in settings.md)
GROUND_NPCS = ("SERGENTE", "SNIPER", "MARESCIALLO", "CARROARMATO")
BEHAVIORS = ("patrol", "guard")  # il primo e' quello predefinito
GUARD_DEFAULT_INTERVAL = 3.0


def guard_interval(sprite_def):
    """Secondi tra due giri di un NPC in GUARD: suoi, della sua sezione o predefiniti."""
    default = get_setting(sprite_def["name"].lower(), "guard_interval", GUARD_DEFAULT_INTERVAL)
    return sprite_def.get("guardinterval", default)


def _read_flag(data, key, default=False):
    """Valore si/no di una proprieta' in settings.md; se manca o non si capisce vale `default`."""
    text = data.get(key, "").lower()
    if text in ("true", "1", "yes", "on", "si", "sì"):
        return True
    if text in ("false", "0", "no", "off"):
        return False
    return default


def _read_flips(owner, data):
    """Legge flipx/flipy di uno sprite o di una piattaforma: restano solo quelli attivi."""
    for key in FLIP_KEYS:
        if _read_flag(data, key):
            owner[key] = True


def is_solid(platform_def):
    """False per una piattaforma con platform:false, che e' solo decorativa."""
    return platform_def.get("platform", True)


def _read_solidity(platform_def, data):
    """Legge platform, destructible e hits: restano solo i valori diversi da quelli predefiniti."""
    if not _read_flag(data, "platform", True):
        platform_def["platform"] = False
    if _read_flag(data, "destructible"):
        platform_def["destructible"] = True
    try:
        hits = int(float(data.get("hits", 1)))
    except (ValueError, OverflowError):
        hits = 1
    if hits > 1:
        platform_def["hits"] = hits


def _solidity_parts(platform_def):
    """Proprieta' platform, destructible e hits da scrivere in settings.md."""
    parts = [] if is_solid(platform_def) else ["platform:false"]
    if platform_def.get("destructible"):
        parts.append("destructible:true")
    if "hits" in platform_def:
        parts.append(f"hits:{platform_def['hits']}")
    return parts


def _flip_parts(owner):
    """Proprieta' flipx/flipy da scrivere in settings.md."""
    return [f"{key}:true" for key in FLIP_KEYS if owner.get(key)]


def _load_levels(text):
    """Estrae la lista LEVELS dalle sezioni ## level di settings.md."""
    levels = []
    parts = re.split(r"(?:\n|^)##\s*level\s*\n", text, flags=re.IGNORECASE)
    for i in range(1, len(parts)):
        section = parts[i]
        level = {}

        in_platform_section = False
        for raw_line in section.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            if re.match(r"^#+\s*Piattaforme\s*$", line, re.IGNORECASE):
                in_platform_section = True
                continue
            if in_platform_section and re.match(r"^#+", line):
                in_platform_section = False
                continue

            if in_platform_section or line.upper().startswith(("PIATTAFORMA", "ASCENSORE")):
                m = re.match(r"(PIATTAFORMA|ASCENSORE)\s+(.+)", line, re.IGNORECASE)
                if m:
                    # Accetta sia ':' che '=' come separatore chiave/valore
                    normalized = m.group(2).replace("=", ":")
                    parts_pf = [p.strip() for p in normalized.split(",")]
                    data = {}
                    for part in parts_pf:
                        if ":" in part:
                            key, val = part.split(":", 1)
                            data[key.strip().lower()] = val.strip()
                    if all(k in data for k in ("x", "y", "width", "height", "color")):
                        if "platforms" not in level:
                            level["platforms"] = []
                        color_name = data["color"].upper()
                        if color_name == "TRANSPARENT":
                            color = (0, 0, 0, 0)
                        else:
                            color = getattr(arcade.color, color_name, arcade.color.GRAY)
                        platform = {
                            "x": float(data["x"]),
                            "y": float(data["y"]),
                            "width": float(data["width"]),
                            "height": float(data["height"]),
                            "color": color,
                        }
                        if "texture" in data:
                            platform["texture"] = data["texture"]
                        for key, value in data.items():
                            _read_texture_size(platform, key, value)
                        _read_flips(platform, data)
                        _read_solidity(platform, data)
                        if m.group(1).upper() == "ASCENSORE":
                            # La presenza di endx/endy distingue gli ascensori dalle piattaforme
                            platform["endx"] = float(data.get("endx", data["x"]))
                            platform["endy"] = float(data.get("endy", data["y"]))
                            platform["speed"] = float(data.get("speed", LIFT_DEFAULT_SPEED))
                        level["platforms"].append(platform)
                continue

            if line.upper().startswith("SPRITE"):
                m = re.match(r"SPRITE\s+(.+)", line, re.IGNORECASE)
                if m:
                    parts_sp = [p.strip() for p in m.group(1).split(",")]
                    data = {}
                    for part in parts_sp:
                        if ":" in part:
                            key, val = part.split(":", 1)
                            data[key.strip().lower()] = val.strip()
                    if "name" in data and "x" in data and "y" in data:
                        if "sprites" not in level:
                            level["sprites"] = []
                        sprite = {
                            "name": data["name"],
                            "x": float(data["x"]),
                            "y": float(data["y"]),
                        }
                        if "extra" in data:
                            sprite["extra"] = data["extra"]
                        if "goto" in data:
                            sprite["extra"] = data["goto"]
                        if "width" in data:
                            sprite["width"] = float(data["width"])
                        if "height" in data:
                            sprite["height"] = float(data["height"])
                        _read_flips(sprite, data)
                        if data.get("behavior", "").lower() == "guard":
                            sprite["behavior"] = "guard"
                        if "guardinterval" in data:
                            sprite["guardinterval"] = float(data["guardinterval"])
                        level["sprites"].append(sprite)
                continue

            m = re.match(r"([A-Za-z][A-Za-z0-9_\s]*)\s*[:=]\s*(.+)", line)
            if m:
                key = m.group(1).strip().lower()
                val = m.group(2).strip()
                if key == "id":
                    level["id"] = int(val)
                elif key in ("larghezza", "width", "lenght", "length"):
                    level["width"] = int(val)
                elif key in ("altezza", "height"):
                    level["height"] = int(val)
                elif key == "backgroundtype":
                    level["backgroundtype"] = val
                elif key == "backgroundimage":
                    level["backgroundimage"] = val
                elif key == "backgroundtexture":
                    level["backgroundtexture"] = val
                elif key in _TEXTURE_SIZE_KEYS:
                    _read_texture_size(level, key, val)
                elif re.match(r"parallaximage\s*\d*", key):
                    if "parallaximages" not in level:
                        level["parallaximages"] = []
                    level["parallaximages"].append(val)

        if "id" in level:
            level.setdefault("name", f"Livello {level['id']}")
            levels.append(level)
    return levels

def _load_sprites(text):
    """Estrae le specifiche degli sprite dalle sezioni ## NOME prima di '# Levels settings'."""
    sprites = {}
    # Considera solo il testo prima della sezione livelli
    levels_header = re.search(r"^#\s*Levels\s+settings\s*$", text, re.MULTILINE | re.IGNORECASE)
    if levels_header:
        section_text = text[:levels_header.start()]
    else:
        section_text = text
    # Splitta per sottosezioni ## NOME
    parts = re.split(r"\n##\s*([A-Za-z][\w ]*)\s*\n", "\n" + section_text)
    for i in range(1, len(parts) - 1, 2):
        name = parts[i].strip().lower()
        body = parts[i + 1]
        props = {}
        for line in body.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            mm = re.match(r"([A-Za-z][A-Za-z0-9_\.\s]*)\s*[:=]\s*(.+)", line)
            if mm:
                key = mm.group(1).strip().lower().replace(".", "_")
                props[key] = mm.group(2).strip()
        sprites[name] = props
    return sprites


_SETTINGS_MD = _read_settings_md()

LEVELS = _load_levels(_SETTINGS_MD)
SPRITES = _load_sprites(_SETTINGS_MD)

# Opzioni globali di gioco dalla sezione ## GAME di settings.md
GAME_OPTIONS = SPRITES.get("game", {})
SHOW_LEGEND = str(GAME_OPTIONS.get("show_legend", "true")).lower() in ("true", "1", "yes", "on")

SETTINGS_MD_PATH = os.path.join(_BASE_DIR, "settings.md")


# Proprieta' che devono essere numeriche nelle sezioni degli sprite
_NUMERIC_SPRITE_KEYS = {
    "width", "height", "speed", "walk_speed", "run_speed", "vertical_speed",
    "shoot_interval", "bullet_speed", "patrol_range", "view_range_x", "view_range_y",
    "view_radius", "view_angle", "shoot_height", "crouch_shoot_height", "crouch_height", "interval", "radius", "lift",
    "score", "lives", "cycles", "fps",
    "guard_interval",
}


def _validate_sprites(sprites):
    """Solleva ValueError se una proprieta' numerica non e' un numero."""
    for name, props in sprites.items():
        for key, val in props.items():
            if key in _NUMERIC_SPRITE_KEYS:
                try:
                    float(val)
                except ValueError:
                    raise ValueError(f"{name}.{key}: valore non numerico '{val}'") from None


def get_setting(section, key, default):
    """Valore numerico di una proprieta' della sezione `## SECTION` di settings.md."""
    return float(SPRITES.get(section, {}).get(key, default))


def get_sprite_size(name):
    """Dimensioni (width, height) di uno sprite da settings.md o di default."""
    default_w, default_h = SPRITE_DEFAULT_SIZES[name]
    return get_setting(name, "width", default_w), get_setting(name, "height", default_h)


def get_score(name):
    """Punti assegnati quando lo sprite viene distrutto o raccolto."""
    return int(get_setting(name, "score", 0))


def get_initial_lives():
    """Vite a inizio partita (almeno una)."""
    return max(1, int(get_setting("game", "lives", 3)))


def reload_game_config():
    """Rilegge settings.md e aggiorna LEVELS, SPRITES e le costanti derivate.

    LEVELS e SPRITES vengono aggiornati in-place (mutazione della lista/diz)
    cosi' che tutti i moduli che li hanno importati vedano le modifiche.
    Il file viene validato per intero prima di toccare lo stato: se contiene
    errori solleva ValueError e la configurazione precedente resta valida.
    """
    global WALK_SPEED, RUN_SPEED, UFO_SPEED, UFO_VERTICAL_SPEED, BULLET_SPEED, UFO_SHOOT_INTERVAL, UFO_BULLET_SPEED, SHOW_LEGEND
    global SERGENTE_SPEED, SERGENTE_PATROL_RANGE, SERGENTE_SHOOT_INTERVAL, SERGENTE_BULLET_SPEED, SERGENTE_VIEW_RANGE_X, SERGENTE_VIEW_RANGE_Y
    text = _read_settings_md()
    new_levels = _load_levels(text)
    new_sprites = _load_sprites(text)
    _validate_sprites(new_sprites)
    if new_levels:
        LEVELS[:] = new_levels
    SPRITES.clear()
    SPRITES.update(new_sprites)
    cap = SPRITES.get("capitano", {})
    if "walk_speed" in cap:
        WALK_SPEED = float(cap["walk_speed"])
    if "run_speed" in cap:
        RUN_SPEED = float(cap["run_speed"])
    ufo = SPRITES.get("ufo", {})
    if "speed" in ufo:
        UFO_SPEED = float(ufo["speed"])
    if "vertical_speed" in ufo:
        UFO_VERTICAL_SPEED = float(ufo["vertical_speed"])
    if "shoot_interval" in ufo:
        UFO_SHOOT_INTERVAL = float(ufo["shoot_interval"])
    if "bullet_speed" in ufo:
        UFO_BULLET_SPEED = float(ufo["bullet_speed"])
    bullet_plasma = SPRITES.get("bullet_plasma", {})
    if "speed" in bullet_plasma:
        BULLET_SPEED = float(bullet_plasma["speed"])

    # Aggiorna opzioni globali di gioco
    game_opts = SPRITES.get("game", {})
    SHOW_LEGEND = str(game_opts.get("show_legend", "true")).lower() in ("true", "1", "yes", "on")

    # Aggiorna parametri del Sergente
    sergente = SPRITES.get("sergente", {})
    if "speed" in sergente:
        SERGENTE_SPEED = float(sergente["speed"])
    if "patrol_range" in sergente:
        SERGENTE_PATROL_RANGE = float(sergente["patrol_range"])
    if "shoot_interval" in sergente:
        SERGENTE_SHOOT_INTERVAL = float(sergente["shoot_interval"])
    if "bullet_speed" in sergente:
        SERGENTE_BULLET_SPEED = float(sergente["bullet_speed"])
    if "view_range_x" in sergente:
        SERGENTE_VIEW_RANGE_X = float(sergente["view_range_x"])
    if "view_range_y" in sergente:
        SERGENTE_VIEW_RANGE_Y = float(sergente["view_range_y"])


# Le specifiche degli sprite caricate da settings.md sovrascrivono i default
reload_game_config()



# ---------------------------------------------------------------------------
# Salvataggio settings.md
# ---------------------------------------------------------------------------

_COLOR_NAME_MAP = {
    arcade.color.TRANSPARENT_BLACK: "TRANSPARENT",
    arcade.color.RED: "RED",
    arcade.color.GREEN: "GREEN",
    arcade.color.BLUE: "BLUE",
    arcade.color.YELLOW: "YELLOW",
    arcade.color.GRAY: "GRAY",
    arcade.color.BLACK: "BLACK",
    arcade.color.WHITE: "WHITE",
    arcade.color.ORANGE: "ORANGE",
    arcade.color.PURPLE: "PURPLE",
    arcade.color.PINK: "PINK",
    arcade.color.BROWN: "BROWN",
    arcade.color.CYAN: "CYAN",
    arcade.color.MAGENTA: "MAGENTA",
}


def _color_to_string(color):
    """Converte un colore Arcade/tuple in stringa per settings.md."""
    if isinstance(color, tuple):
        if len(color) == 4 and color[3] == 0:
            return "TRANSPARENT"
        for key, name in _COLOR_NAME_MAP.items():
            if isinstance(key, tuple) and len(key) >= 3:
                if tuple(key[:3]) == tuple(color[:3]):
                    return name
        # fallback: cerca in arcade.color
        for attr in dir(arcade.color):
            val = getattr(arcade.color, attr)
            if isinstance(val, (tuple, list)) and len(val) >= 3:
                if tuple(val[:3]) == tuple(color[:3]):
                    return attr
        return f"RGB({color[0]},{color[1]},{color[2]})"

    # Oggetto Color (arcade 3.x)
    if hasattr(color, "r") and hasattr(color, "g") and hasattr(color, "b"):
        rgb = (color.r, color.g, color.b)
        for key, name in _COLOR_NAME_MAP.items():
            if isinstance(key, tuple) and len(key) >= 3:
                if tuple(key[:3]) == rgb:
                    return name
        for attr in dir(arcade.color):
            val = getattr(arcade.color, attr)
            if isinstance(val, (tuple, list)) and len(val) >= 3:
                if tuple(val[:3]) == rgb:
                    return attr
        return f"RGB({color.r},{color.g},{color.b})"

    return "GRAY"


def save_levels_to_md(path, levels):
    """Scrive settings.md preservando la sezione '# Sprites settings' e rigenerando i livelli."""
    header = ""
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8-sig") as f:
            content = f.read()
        match = re.search(r"(?:\n|^)# Levels settings\s*\n", content, re.IGNORECASE)
        if match:
            header = content[:match.start()]
            if not header.endswith("\n"):
                header += "\n"
        else:
            header = content
            if not header.endswith("\n"):
                header += "\n"

    lines = []
    lines.append("# Levels settings\n")

    for level in levels:
        lines.append("\n## level\n")
        lines.append(f"id={level.get('id', 1)}\n")
        lines.append(f"lenght: {level.get('width', 1920)}\n")
        lines.append(f"height: {level.get('height', 1080)}\n")
        lines.append(f"backgroundtype: {level.get('backgroundtype', 'parallax')}\n")
        if level.get("backgroundimage"):
            lines.append(f"backgroundimage: {level['backgroundimage']}\n")
        if level.get("backgroundtexture"):
            lines.append(f"backgroundtexture: {level['backgroundtexture']}\n")
            for key in ("texturewidth", "textureheight"):
                if level.get(key) is not None:
                    lines.append(f"{key}: {level[key]}\n")
        for i, img in enumerate(level.get("parallaximages", []), 1):
            lines.append(f"parallaximage {i}: {img}\n")

        lines.append("\n")
        for sprite in level.get("sprites", []):
            extra = sprite.get("extra", "")
            name = sprite.get("name", "UNKNOWN")
            x = sprite.get("x", 0)
            y = sprite.get("y", 0)
            width = sprite.get("width")
            height = sprite.get("height")
            parts = [f"name:{name}", f"x:{x}", f"y:{y}"]
            if width is not None:
                parts.append(f"width:{width}")
            if height is not None:
                parts.append(f"height:{height}")
            if extra:
                parts.append(f"goto:{extra}")
            parts += _flip_parts(sprite)
            parts += [f"{key}:{sprite[key]}" for key in ("behavior", "guardinterval") if key in sprite]
            lines.append(f"SPRITE {', '.join(parts)}\n")

        lines.append("\n")
        for pf in level.get("platforms", []):
            color_str = _color_to_string(pf.get("color", arcade.color.GRAY))
            parts = [
                f"x:{pf['x']}",
                f"y:{pf['y']}",
                f"width:{pf['width']}",
                f"height:{pf['height']}",
                f"color:{color_str}",
            ]
            if pf.get("texture"):
                parts.append(f"texture:{pf['texture']}")
            for key in ("texturewidth", "textureheight"):
                if pf.get(key) is not None:
                    parts.append(f"{key}:{pf[key]}")
            parts += _flip_parts(pf) + _solidity_parts(pf)
            if is_lift(pf):
                parts[2:2] = [f"{key}:{pf[key]}" for key in ("endx", "endy", "speed")]
            lines.append(("ASCENSORE " if is_lift(pf) else "PIATTAFORMA ") + ", ".join(parts) + "\n")

    with open(path, "w", encoding="utf-8") as f:
        f.write(header)
        f.writelines(lines)
