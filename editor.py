import ctypes
import arcade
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

    # Le dimensioni dello schermo evitano un cambio di risoluzione. F11 passa alla finestra.
    window = arcade.Window(
        screen.width, screen.height, "Capitano Level Editor", fullscreen=True, resizable=True,
    )
    window.set_minimum_size(1024, 600)
    editor = EditorView()
    window.show_view(editor)
    arcade.run()

if __name__ == "__main__":
    main()
