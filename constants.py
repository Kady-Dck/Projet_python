WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 768
FPS = 60

TILE_SIZE = 64
GRID_COLS = 16
GRID_ROWS = 12

CAR_ACCELERATION = 0.05
CAR_WIDTH = 30
CAR_HEIGHT = 50


class GameState:
    """États possibles du jeu (voir l'automate dans docs/interfaces_partie3.md)."""
    MENU = "menu"
    CIRCUIT_SELECT = "circuit_select"
    CAR_SELECT = "car_select"
    RACING = "racing"
    PAUSED = "paused"
    FINISHED = "finished"


# --- Couleurs UI ---
COLOR_BG = (15, 15, 25)
COLOR_TEXT = (240, 240, 240)
COLOR_ACCENT = (255, 200, 0)
COLOR_PANEL = (30, 30, 50)
COLOR_PANEL_BORDER = (60, 60, 100)
