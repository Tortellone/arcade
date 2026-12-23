import ctypes
import arcade
from classes import WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE
from classes.editor_view import EditorView

def main():
    # Evita che Windows applichi lo scaling DPI alla finestra,
    # cosi' le dimensioni logiche corrispondono ai pixel reali dello schermo.
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

    import pyglet
    display = pyglet.display.get_display()
    screen = display.get_default_screen()

    # Adatta la finestra dell'editor allo schermo effettivo, con margine di sicurezza
    margin = 80
    editor_w = min(WINDOW_WIDTH, screen.width - margin)
    editor_h = min(WINDOW_HEIGHT, screen.height - margin)
    editor_w = max(1024, editor_w)
    editor_h = max(600, editor_h)

    window = arcade.Window(editor_w, editor_h, "Capitano Level Editor", resizable=True)
    x = (screen.width - editor_w) // 2
    y = (screen.height - editor_h) // 2
    window.set_location(x, y)
    editor = EditorView()
    window.show_view(editor)
    arcade.run()

if __name__ == "__main__":
    main()
