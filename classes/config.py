"""Costanti di gioco condivise tra tutti i moduli."""

import functools
import math
import os
import re
import shutil
import unicodedata

import arcade
from PIL import Image

WINDOW_WIDTH = 1920
WINDOW_HEIGHT = 1080
WINDOW_TITLE = "Capitano Game"

# Cartella del motore (un livello sopra classes/) e dei progetti: ogni sottocartella e' un videogame
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS_FOLDER = os.path.join(BASE_DIR, "progetti")

# Progetto aperto: open_project() imposta nome e cartelle e carica i dati.
# Cambiano con il progetto: vanno letti da config, non importati per nome.
PROJECT_NAME = ""
PROJECT_FOLDER = ""
SPRITE_FOLDER = ""
IMAGE_FOLDER = ""
TEXTURE_FOLDER = ""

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
XINPUT_GAMEPAD_X = 0x4000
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
    "oggetto": (100.0, 100.0),  # solo per le zone senza immagine: gli altri hanno le dimensioni del disegno
}
# Sprite la cui y indica i piedi (o la base) invece del centro
FEET_ANCHORED_SPRITES = ("CAPITANO", "SERGENTE", "CARROARMATO", "SNIPER", "MARESCIALLO", "TRAPFIRE")


def _resolve_sprite_path(base_name):
    """Trova in sprites/ il file per base_name con suffisso _RxC, o fallback a base_name.png."""
    folder = SPRITE_FOLDER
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
        path = _resolve_sprite_path(f"sprite_{name}_{action}")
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
    candidates = [os.path.join(PROJECT_FOLDER, path)]
    candidates += [os.path.join(folder, name) for folder in (TEXTURE_FOLDER, IMAGE_FOLDER, SPRITE_FOLDER)]
    return next((c for c in candidates if os.path.isfile(c)), None)


def list_object_images():
    """Immagini utilizzabili per un oggetto: prima gli sprite, poi texture e sfondi."""
    return [path for folder in (SPRITE_FOLDER, TEXTURE_FOLDER, IMAGE_FOLDER) for path in _list_folder(folder)]


def load_object_frames(image):
    """Fotogrammi dell'immagine di un oggetto (uno solo se il nome non finisce con _RxC), o None se manca."""
    path = find_image(image)
    try:
        return load_sprite_sheet(path) if path else None
    except Exception:
        return None


# Oggetti: cosa puo' succedere (evento -> descrizione) e cosa ne segue (azione)
EVENTS = {
    "hitcapitano": "Toccato dal Capitano",
    "hitnpc": "Toccato da un NPC",
    "hitbullet": "Colpito dal Capitano",
    "action": "Tasto azione (E)",
}
# Azioni e testo mostrato sulla testa del Capitano quando si eseguono con il tasto azione
ACTIONS = {"open": "Apri", "goto": "Entra", "explosion": "Fai esplodere", "win": "Usa"}
ACTION_LABEL_MAX = 24


def action_label(sprite_def):
    """Testo dell'azione disponibile con il tasto: `actionlabel`, o quello predefinito dell'azione."""
    kind = object_events(sprite_def).get("action", ("",))[0]
    return sprite_def.get("actionlabel") or ACTIONS.get(kind, "")


def check_action_label(text):
    """Solleva ValueError se il testo non si puo' scrivere nel file del livello."""
    if len(text) > ACTION_LABEL_MAX or any(c in text for c in ",\r\n"):
        raise ValueError(f"testo dell'azione (al massimo {ACTION_LABEL_MAX} caratteri, senza virgole)")


def has_open(sprite_def):
    """True se un evento apre l'oggetto: l'animazione parte allora solo con gli eventi."""
    return any(kind == "open" for kind, _ in object_events(sprite_def).values())


def parse_action(text):
    """Azione di un evento come (tipo, valore): livello per goto, raggio per explosion.

    Il livello e' indicato con il suo nome, o None se e' ancora da collegare.
    Solleva ValueError se l'azione non e' valida.
    """
    kind, _, argument = text.strip().partition(" ")
    kind, argument = kind.lower(), argument.strip()
    if kind == "goto":
        return kind, argument or None
    elif kind == "explosion":
        radius = float(argument or 0)
        if 0 <= radius < math.inf:
            return kind, radius
    elif kind in ("win", "open") and not argument:
        return kind, None
    raise ValueError(f"azione non valida '{text}'")


def action_text(kind, value=None):
    """Azione come va scritta nel file del livello."""
    if value is None or (kind == "explosion" and value == 0):
        return kind
    return f"{kind} {value}" if kind == "goto" else f"{kind} {value:g}"


def object_events(sprite_def):
    """Eventi di un oggetto: {evento: (azione, valore)}."""
    return {event: parse_action(sprite_def[event]) for event in EVENTS if sprite_def.get(event)}


def level_links(level):
    """Uscite di un livello: (posizione dell'oggetto, evento, nome della destinazione o None) per ogni goto."""
    return [
        (i, event, value)
        for i, sprite in enumerate(level.get("sprites", []))
        for event, (kind, value) in object_events(sprite).items() if kind == "goto"
    ]


def start_level_index(levels=None):
    """Posizione del livello da cui parte il gioco: quello scelto o il primo."""
    levels = LEVELS if levels is None else levels
    return next((i for i, level in enumerate(levels) if level.get("start")), 0)


def level_index(name, levels=None):
    """Posizione del livello con il nome indicato, maiuscole a parte, o None se non esiste."""
    levels = LEVELS if levels is None else levels
    return next((i for i, level in enumerate(levels) if name and level["name"].casefold() == name.casefold()), None)


def new_level_name(levels):
    """Primo nome libero per un livello nuovo."""
    number = len(levels) + 1
    while level_index(f"Livello {number}", levels) is not None:
        number += 1
    return f"Livello {number}"


def check_level_name(name):
    """Solleva ValueError se il nome non si puo' usare per un livello."""
    if not name:
        raise ValueError("Il livello deve avere un nome")
    if len(name) > 40:
        raise ValueError("Il nome può avere al massimo 40 caratteri")
    if "," in name:
        raise ValueError("Il nome non può contenere virgole")  # separano le proprieta' degli oggetti


def replace_goto(levels, old, new):
    """Porta a `new` tutti i goto verso il livello `old`; con None restano da collegare."""
    for level in levels:
        for i, event, target in level_links(level):
            if target == old:
                level["sprites"][i][event] = action_text("goto", new)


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


def _read_text(path):
    with open(path, "r", encoding="utf-8-sig") as f:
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


def portal_image(folder):
    """Percorso, nel progetto in `folder`, dell'immagine del portale."""
    return _ready_image(folder, "sprite_portal", "sprite_portal_1x9.png")


def door_image(folder):
    """Percorso, nel progetto in `folder`, dell'immagine della porta."""
    return _ready_image(folder, "sprite_porta_scifi", "sprite_porta_scifi_1x10.png")


def _ready_image(folder, base, default):
    try:
        names = os.listdir(os.path.join(folder, "sprites"))
    except OSError:
        names = []
    pattern = re.compile(base + r"(_\d+x\d+)?\.png", re.IGNORECASE)
    return "sprites/" + next((name for name in names if pattern.fullmatch(name)), default)


# Piani di disegno, dal fondo
LAYERS = ("back", "middle", "front")
# Ordine di disegno all'interno di un piano: prima le piattaforme, poi questi e infine i nemici terrestri
_DRAW_RANKS = {"OGGETTO": 1, "TRAPFIRE": 2, "CAPITANO": 3, "UFO": 4, "ANELLO": 6, "METEORITE": 7}


def default_layer(item):
    """Piano di un elemento che non lo indica: piattaforme e oggetti stanno dietro, il resto al centro."""
    return "back" if item.get("name", "OGGETTO").upper() == "OGGETTO" else "middle"


def layer_of(item):
    """Piano (uno di LAYERS) di una piattaforma o di uno sprite."""
    return item.get("layer") or default_layer(item)


def set_layer(item, layer):
    """Assegna il piano; quello predefinito non si scrive."""
    if layer == default_layer(item):
        item.pop("layer", None)
    else:
        item["layer"] = layer


def has_layer(item):
    """True se il piano ha effetto: non per le zone senza immagine, che non si vedono."""
    return item.get("name", "").upper() != "OGGETTO" or bool(item.get("image"))


def draw_order(level):
    """Contenuto del livello dal fondo al primo piano: ("platform" o "sprite", posizione, elemento)."""
    def rank(entry):
        kind, _, item = entry
        return LAYERS.index(layer_of(item)), 0 if kind == "platform" else _DRAW_RANKS.get(item["name"].upper(), 5)

    entries = [("platform", i, item) for i, item in enumerate(level.get("platforms", []))]
    entries += [("sprite", i, item) for i, item in enumerate(level.get("sprites", []))]
    return sorted(entries, key=rank)


def _read_layer(owner, data):
    """Legge layer; un valore sconosciuto vale come quello predefinito."""
    layer = data.get("layer", "").lower()
    if layer in LAYERS:
        set_layer(owner, layer)


def _read_object(sprite, data, folder):
    """Legge immagine ed eventi di un oggetto. I vecchi PORTAL diventano oggetti con un goto."""
    if sprite["name"].upper() == "PORTAL":
        target = re.match(r"(?:LEVEL\s+)?(\d+)", data.get("goto", data.get("extra", "")), re.IGNORECASE)
        sprite.update(name="OGGETTO", image=portal_image(folder),
                      hitcapitano=action_text("goto", target and target[1]))
    elif sprite["name"].upper() == "OGGETTO":
        if data.get("image"):
            sprite["image"] = data["image"]
        if data.get("animation", "").lower() == "event":
            sprite["animation"] = "event"
        if data.get("actionlabel"):
            check_action_label(data["actionlabel"])
            sprite["actionlabel"] = data["actionlabel"]
        for event in EVENTS:
            if data.get(event):
                try:
                    sprite[event] = action_text(*parse_action(data[event]))
                except ValueError:
                    raise ValueError(f"{event}: azione non valida '{data[event]}'") from None


def _load_levels(text, folder=""):
    """Estrae i livelli dalle sezioni ## level di un file del progetto in `folder`."""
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
                        _read_layer(platform, data)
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
                        _read_object(sprite, data, folder)
                        _read_layer(sprite, data)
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
                elif key == "name":
                    level["name"] = val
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
        if "name" in level:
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


_LEVELS_HEADER = re.compile(r"^#[ \t]*Levels[ \t]+settings[ \t]*$", re.MULTILINE | re.IGNORECASE)


def _level_files(text):
    """File dei livelli elencati in settings.md sotto '# Levels settings', nell'ordine di gioco."""
    header = _LEVELS_HEADER.search(text)
    files = []
    for line in text[header.end():].splitlines() if header else ():
        line = line.strip().replace("\\", "/")
        if re.match(r"##\s*level$", line, re.IGNORECASE):
            break
        if line.lower().endswith(".md") and not line.startswith("#"):
            if os.path.isabs(line) or ":" in line or ".." in line.split("/"):
                raise ValueError(f"{line}: il file di un livello deve stare nella cartella del progetto")
            files.append(line)
    return files


def _file_name(name):
    """Nome di file, senza estensione, che corrisponde al nome di un livello."""
    plain = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain).strip("_") or "livello"


def _use_names(levels, start):
    """Toglie i vecchi id: goto e livello iniziale (`start`) indicano i livelli per nome.

    Restituisce il livello iniziale, o None. Solleva ValueError per un nome non valido o ripetuto.
    """
    owners = {}
    for level in levels:
        file = level.get("file", "settings.md")
        try:
            check_level_name(level["name"])
        except ValueError as e:
            raise ValueError(f"{file}: {e}") from None
        owner = owners.setdefault(level["name"].casefold(), level)
        if owner is not level:
            raise ValueError(f"nome '{level['name']}' ripetuto in {owner.get('file', 'settings.md')} e {file}")
    old_ids = {str(level.pop("id")): level for level in levels if "id" in level}

    def find(target):
        return old_ids.get(target) or owners.get(target.casefold())

    for level in levels:
        for i, event, target in level_links(level):
            found = target and find(target)
            if found:
                level["sprites"][i][event] = action_text("goto", found["name"])
    return find(start)


def assign_files(levels, folder):
    """Sceglie il file dei livelli che non ne hanno uno, senza riusare quelli esistenti.

    `file` identifica il livello finche' il progetto e' aperto, anche se cambia nome:
    e' save_levels a dare ai file il nome del livello.
    """
    used = {level["file"].lower() for level in levels if "file" in level}
    for level in levels:
        if "file" in level:
            continue
        base = name = f"livelli/{_file_name(level['name'])}"
        number = 1
        while f"{name}.md".lower() in used or os.path.exists(os.path.join(folder, f"{name}.md")):
            number += 1
            name = f"{base}_{number}"
        level["file"] = f"{name}.md"
        used.add(level["file"].lower())


def _load_project(folder):
    """Legge settings.md e i file dei livelli: (livelli, sezioni di settings.md).

    Solleva ValueError, indicando il file, se qualcosa manca o non e' valido.
    """
    settings_path = os.path.join(folder, "settings.md")
    if not os.path.isfile(settings_path):
        raise ValueError("settings.md non trovato")
    text = _read_text(settings_path)
    levels = []
    for file in _level_files(text):
        try:
            found = _load_levels(_read_text(os.path.join(folder, file)), folder)
        except FileNotFoundError:
            raise ValueError(f"{file}: file non trovato") from None
        except ValueError as e:
            raise ValueError(f"{file}: {e}") from None
        if len(found) != 1:
            raise ValueError(f"{file}: deve contenere una sezione '## level' con il suo nome")
        found[0]["file"] = file
        levels += found
    # I livelli scritti direttamente in settings.md, come in passato, passano a un file al salvataggio
    levels += _load_levels(text, folder)
    if not levels:
        raise ValueError("settings.md: nessun livello sotto '# Levels settings'")
    sprites = _load_sprites(text)
    start = _use_names(levels, sprites.get("game", {}).get("start_level", ""))
    assign_files(levels, folder)
    _validate_sprites(sprites)
    # Il livello iniziale e' in settings.md; qui sta sul livello, cosi' segue le modifiche dell'editor
    if start:
        start["start"] = True
    return levels, sprites


# Dati del progetto aperto, aggiornati in-place: i moduli possono importarli per nome
LEVELS = []
SPRITES = {}

SHOW_LEGEND = True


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


# Costanti che settings.md puo' cambiare: (sezione, proprieta') -> costante
_SETTINGS_CONSTANTS = {
    ("capitano", "walk_speed"): "WALK_SPEED",
    ("capitano", "run_speed"): "RUN_SPEED",
    ("ufo", "speed"): "UFO_SPEED",
    ("ufo", "vertical_speed"): "UFO_VERTICAL_SPEED",
    ("ufo", "shoot_interval"): "UFO_SHOOT_INTERVAL",
    ("ufo", "bullet_speed"): "UFO_BULLET_SPEED",
    ("bullet_plasma", "speed"): "BULLET_SPEED",
    ("sergente", "speed"): "SERGENTE_SPEED",
    ("sergente", "patrol_range"): "SERGENTE_PATROL_RANGE",
    ("sergente", "shoot_interval"): "SERGENTE_SHOOT_INTERVAL",
    ("sergente", "bullet_speed"): "SERGENTE_BULLET_SPEED",
    ("sergente", "view_range_x"): "SERGENTE_VIEW_RANGE_X",
    ("sergente", "view_range_y"): "SERGENTE_VIEW_RANGE_Y",
}
_CONSTANT_DEFAULTS = {name: globals()[name] for name in _SETTINGS_CONSTANTS.values()}


def _apply_project_data(levels, sprites):
    """Aggiorna LEVELS, SPRITES e le costanti; quelle non indicate tornano ai valori predefiniti."""
    global SHOW_LEGEND
    _DISK_FILES.clear()
    LEVELS[:] = levels
    SPRITES.clear()
    SPRITES.update(sprites)
    for (section, key), name in _SETTINGS_CONSTANTS.items():
        globals()[name] = get_setting(section, key, _CONSTANT_DEFAULTS[name])
    SHOW_LEGEND = _read_flag(SPRITES.get("game", {}), "show_legend", True)


def open_project(name):
    """Apre un progetto: imposta le cartelle e carica livelli e impostazioni.

    Se non e' valido solleva ValueError o OSError e resta aperto quello precedente.
    """
    global PROJECT_NAME, PROJECT_FOLDER, SPRITE_FOLDER, IMAGE_FOLDER, TEXTURE_FOLDER
    folder = os.path.join(PROJECTS_FOLDER, name)
    data = _load_project(folder)
    PROJECT_NAME, PROJECT_FOLDER = name, folder
    SPRITE_FOLDER = os.path.join(folder, "sprites")
    IMAGE_FOLDER = os.path.join(folder, "images")
    TEXTURE_FOLDER = os.path.join(folder, "texture")
    # Le immagini del progetto precedente non servono piu'
    for cached in (_load_sprite_sheet_cached, _load_grounded_sheets_cached, _flip_frames_cached, flip_texture, tile_block):
        cached.cache_clear()
    _apply_project_data(*data)


def reload_game_config():
    """Rilegge i file del progetto aperto.

    Vengono validati per intero prima di toccare lo stato: se contengono errori
    solleva ValueError e la configurazione precedente resta valida.
    """
    _apply_project_data(*_load_project(PROJECT_FOLDER))


def project_stamp():
    """Date di modifica di settings.md e dei file dei livelli: cambiano quando vanno riletti."""
    stamp = []
    for file in ("settings.md", *(level["file"] for level in LEVELS if "file" in level)):
        try:
            stamp.append((file, os.path.getmtime(os.path.join(PROJECT_FOLDER, file))))
        except OSError:
            stamp.append((file, None))
    return stamp


# ---------------------------------------------------------------------------
# Salvataggio dei livelli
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


def _write_text(path, text):
    """Scrive un file solo se cambia, sostituendolo in un colpo solo: non resta mai a meta'."""
    if os.path.isfile(path) and _read_text(path) == text:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(temporary, path)


def _level_text(level):
    """Contenuto del file di un livello."""
    lines = ["## level\n"]
    lines.append(f"name: {level['name']}\n")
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
        parts += [f"{key}:{sprite[key]}" for key in ("image", "animation", "layer", *EVENTS, "actionlabel") if sprite.get(key)]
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
        parts += _flip_parts(pf) + _solidity_parts(pf) + ([f"layer:{pf['layer']}"] if pf.get("layer") else [])
        if is_lift(pf):
            parts[2:2] = [f"{key}:{pf[key]}" for key in ("endx", "endy", "speed")]
        lines.append(("ASCENSORE " if is_lift(pf) else "PIATTAFORMA ") + ", ".join(parts) + "\n")
    return "".join(lines)


def _retire_file(path):
    """Copia il file di un livello eliminato in eliminati/, senza sovrascrivere quelli gia' presenti."""
    if not os.path.isfile(path):
        return
    folder = os.path.join(PROJECT_FOLDER, "eliminati")
    os.makedirs(folder, exist_ok=True)
    name, extension = os.path.splitext(os.path.basename(path))
    target, number = os.path.join(folder, name + extension), 1
    while os.path.exists(target):
        number += 1
        target = os.path.join(folder, f"{name}_{number}{extension}")
    shutil.copy2(path, target)


def _with_start_level(settings, name):
    """Testo delle impostazioni con start_level nella sezione ## GAME; con None lo toglie."""
    section = re.search(r"^##[ \t]*GAME[ \t]*\n(.*?)(?=^##[ \t]*[A-Za-z]|\Z)", settings,
                        re.MULTILINE | re.IGNORECASE | re.DOTALL)
    line = re.compile(r"^[ \t]*start[_.]level[ \t]*[:=].*\n?", re.MULTILINE | re.IGNORECASE)
    new = "" if name is None else f"start_level: {name}\n"
    if section is None:
        return settings.rstrip("\n") + f"\n\n## GAME\n{new}\n" if new else settings
    body = section[1]
    if line.search(body):
        body = line.sub("", body)
    return settings[:section.start(1)] + new + body + settings[section.end(1):]


# File in cui l'editor ha salvato i livelli rinominati: file con cui sono stati aperti -> file attuale
_DISK_FILES = {}


def save_levels(levels):
    """Scrive i livelli nei loro file e, se sono cambiati, l'elenco e il livello iniziale in settings.md.

    I file dei livelli non modificati e le altre sezioni di settings.md non vengono toccati.
    Ogni file prende il nome del suo livello. Quelli dei livelli tolti dall'elenco passano
    nella cartella eliminati/ del progetto.
    """
    assign_files(levels, PROJECT_FOLDER)
    settings_path = os.path.join(PROJECT_FOLDER, "settings.md")
    text = _read_text(settings_path)
    listed = _level_files(text)
    ours = {os.path.normcase(os.path.normpath(file)) for file in listed}
    files = []
    for level in levels:
        base = name = f"livelli/{_file_name(level['name'])}"
        number = 1
        # Non si sovrascrivono i file che non fanno parte del progetto
        while f"{name}.md" in files or (
            os.path.exists(os.path.join(PROJECT_FOLDER, f"{name}.md"))
            and os.path.normcase(os.path.normpath(f"{name}.md")) not in ours
        ):
            number += 1
            name = f"{base}_{number}"
        files.append(f"{name}.md")
    # Prima di scrivere: un livello nuovo puo' prendere il file, e il nome, di uno eliminato
    sources = {os.path.normcase(os.path.normpath(_DISK_FILES.get(level["file"], level["file"]))) for level in levels}
    for file in listed:
        if os.path.normcase(os.path.normpath(file)) not in sources:
            _retire_file(os.path.join(PROJECT_FOLDER, file))
    for level, file in zip(levels, files):
        _write_text(os.path.join(PROJECT_FOLDER, file), _level_text(level))
    header = _LEVELS_HEADER.search(text)
    settings, listing = (text[:header.start()], text[header.start():]) if header else (text, "")
    start = next((level["name"] for level in levels if level.get("start")), None)
    written = _load_sprites(text).get("game", {}).get("start_level")
    if start != written:
        settings = _with_start_level(settings, start)
    changed = listed != files or bool(_load_levels(text))
    if changed:
        settings = settings.rstrip("\n") + "\n\n"
        listing = "# Levels settings\n\n" + "\n".join(files) + "\n"
    _write_text(settings_path, settings + listing)
    if changed:
        kept = {os.path.normcase(os.path.normpath(file)) for file in files}
        for file in listed:
            # Livelli rinominati, gia' nel file nuovo, o eliminati, gia' in eliminati/
            path = os.path.join(PROJECT_FOLDER, file)
            if os.path.normcase(os.path.normpath(file)) not in kept and os.path.isfile(path):
                os.remove(path)
    _DISK_FILES.clear()
    _DISK_FILES.update({level["file"]: file for level, file in zip(levels, files)})
