from constants import TILE_SIZE
from model.tile import (
    Tile,
    RoadTile,
    GrassTile,
    DirtTile,
    IceTile,
    VoidTile,
    WallTile,
    StartTile,
    CheckpointTile,
    FinishTile,
    BoostTile,
    ItemBoxTile,
    LockSteeringTile,
    LockBrakesTile,
    CutEngineTile,
    ResetEffectsTile,
    OilSlickTile,
)
 
 
# Légende des caractères pour construire facilement des circuits :
# '.' = Route | 'G' = Herbe | 'D' = Terre | 'I' = Glace | 'V' = Vide | '#' = Mur
# '1' = Départ J1 | '2' = Départ J2 | 'C' = Checkpoint | 'F' = Arrivée
# 'B' = Boost | '?' = Objet | 'S' = Dir. bloquée | 'X' = Freins bloqués
# 'M' = Moteur coupé | 'R' = Réinitialisation | '~' = Flaque d'huile
 
DEFAULT_LAYOUT = [
    "################",
    "#1..B...C...I..#",
    "#2......I...I..#",
    "#..VVV..I...I..#",
    "#..VVV..G...B..#",
    "#..VVV..G..?...#",
    "#.......D...S..#",
    "#..C....D...R..#",
    "#..D....D...~..#",
    "#..D..VVV......#",
    "#..B..VVV..F..C#",
    "################",
]
 
SNOW_LAYOUT = [
    "################",
    "#1..I...I...C..#",
    "#2..I...I...I..#",
    "#..VVV..B...I..#",
    "#..VVV......?..#",
    "#..VVV..X...I..#",
    "#.......I...R..#",
    "#..C....I...I..#",
    "#..I....M...I..#",
    "#..I..VVV...B..#",
    "#..B..VVV..F..C#",
    "################",
]
 
 
class Circuit:
    """Représente la grille 2D d'un circuit, ses points de départ et ses collisions."""
 
    def __init__(self, grid: list[list[Tile]], laps: int = 3):
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0]) if grid else 0
        self.laps = laps
        self.start_positions: dict[int, tuple[int, int]] = {}
        self.checkpoint_count: int = 0
        self._scan_special_tiles()
 
    def _scan_special_tiles(self) -> None:
        """Repère les positions de départ (1, 2) et numérote les checkpoints."""
        cp_id = 0
        for row_idx, row in enumerate(self.grid):
            for col_idx, tile in enumerate(row):
                if isinstance(tile, StartTile):
                    self.start_positions[tile.player_num] = (col_idx, row_idx)
                elif isinstance(tile, CheckpointTile):
                    tile.checkpoint_id = cp_id
                    cp_id += 1
        self.checkpoint_count = cp_id
 
    @classmethod
    def from_layout(cls, layout: list[str] = DEFAULT_LAYOUT, laps: int = 3) -> "Circuit":
        """Construit un objet Circuit complet à partir d'une liste de chaînes de caractères."""
        tile_map = {
            ".": RoadTile,
            "G": GrassTile,
            "D": DirtTile,
            "I": IceTile,
            "V": VoidTile,
            "#": WallTile,
            "C": CheckpointTile,
            "F": FinishTile,
            "B": BoostTile,
            "?": ItemBoxTile,
            "S": LockSteeringTile,
            "X": LockBrakesTile,
            "M": CutEngineTile,
            "R": ResetEffectsTile,
            "~": OilSlickTile,
        }
 
        grid: list[list[Tile]] = []
        for row_idx, line in enumerate(layout):
            row_tiles: list[Tile] = []
            for col_idx, char in enumerate(line):
                if char in ("1", "2"):
                    row_tiles.append(StartTile(col_idx, row_idx, int(char)))
                else:
                    tile_cls = tile_map.get(char, RoadTile)
                    row_tiles.append(tile_cls(col_idx, row_idx))
            grid.append(row_tiles)
 
        return cls(grid=grid, laps=laps)
 
    def get_tile(self, col: int, row: int) -> Tile:
        """Retourne la case aux coordonnées (col, row). Hors-carte = Vide."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col]
        return VoidTile(col, row)
 
    def get_tile_at_pixel(self, px: float, py: float) -> Tile:
        """Retourne la case correspondant aux coordonnées en pixels (px, py)."""
        col = int(px // TILE_SIZE)
        row = int(py // TILE_SIZE)
        return self.get_tile(col, row)
 
    def is_passable_at_pixel(self, px: float, py: float) -> bool:
        """Vérifie si une voiture peut se déplacer aux coordonnées (px, py) (collision mur)."""
        tile = self.get_tile_at_pixel(px, py)
        return tile.passable
 
    def update_car_on_tile(self, car) -> None:
        """Applique l'effet de la case actuelle sur la voiture."""
        tile = self.get_tile_at_pixel(car.x, car.y)
        tile.apply_effect(car)
 
    def pixel_width(self) -> int:
        return self.cols * TILE_SIZE
 
    def pixel_height(self) -> int:
        return self.rows * TILE_SIZE
