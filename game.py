import sys
import ctypes
import arcade
from classes import WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE, GameView, config, progetti


def _option(name):
    """Valore che segue un'opzione della riga di comando, o None."""
    position = sys.argv.index(name) + 1 if name in sys.argv else len(sys.argv)
    return sys.argv[position] if position < len(sys.argv) else None


def main():
    # --project NOME sceglie il videogame; senza, vale l'ultimo aperto nell'editor
    project = _option("--project") or progetti.last_project()
    if project is None:
        sys.exit(f"Nessun progetto in {config.PROJECTS_FOLDER}")
    try:
        config.open_project(project)
    except (OSError, ValueError) as e:
        sys.exit(f"Progetto '{project}' non avviabile: {e}")

    # Evita che Windows applichi lo scaling DPI alla finestra fullscreen,
    # cosi' le dimensioni logiche della finestra corrispondono ai pixel reali.
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

    window = arcade.Window(WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE, fullscreen=True)
    # Centra la finestra quando non e'' in fullscreen
    import pyglet
    display = pyglet.display.get_display()
    screen = display.get_default_screen()
    x = (screen.width - WINDOW_WIDTH) // 2
    y = (screen.height - WINDOW_HEIGHT) // 2
    window.set_location(x, y)

    # Se passato --level N dalla riga di comando, avvia da quel livello
    # --level N parte dal livello in quella posizione; senza, vale quello iniziale del progetto
    try:
        level_idx = int(_option("--level") or "")
    except ValueError:
        level_idx = None

    window.show_view(GameView(window, start_level=level_idx))
    arcade.run()


if __name__ == "__main__":
    main()
