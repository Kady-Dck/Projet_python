from abc import ABC, abstractmethod
import pygame
from constants import TILE_SIZE


class Tile(ABC):
    """Classe abstraite représentant une case de terrain sur le circuit."""

    def __init__(
        self,
        col: int,
        row: int,
        color: tuple[int, int, int],
        traction: float = 1.0,
        drift_threshold: float = 0.3,
        drift_friction: float = 0.05,
        passable: bool = True,
    ):
        self.col = col
        self.row = row
        self.color = color
        self.traction = traction
        self.drift_threshold = drift_threshold
        self.drift_friction = drift_friction
        self.passable = passable
        self.sprite: pygame.Surface | None = None

    @abstractmethod
    def apply_effect(self, car) -> None:
        """Applique les effets de la case sur la voiture."""
        pass

    def get_sprite(self, tile_size: int = TILE_SIZE) -> pygame.Surface:
        """Dessine la case avec sa couleur et sa bordure."""
        if self.sprite and self.sprite.get_width() == tile_size:
            return self.sprite
        surface = pygame.Surface((tile_size, tile_size))
        surface.fill(self.color)
        border_color = tuple(max(0, c - 20) for c in self.color)
        pygame.draw.rect(surface, border_color, surface.get_rect(), 2)
        self.sprite = surface
        return self.sprite


class RoadTile(Tile):
    """Route : bonne traction, difficile de déraper."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(80, 80, 90), traction=1.0, drift_threshold=0.55, drift_friction=0.12)

    def apply_effect(self, car) -> None:
        car.current_traction = self.traction
        car.current_drift_threshold = self.drift_threshold
        car.current_drift_friction = self.drift_friction


class GrassTile(Tile):
    """Herbe : traction moyenne, facile de déraper."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(45, 150, 60), traction=0.75, drift_threshold=0.25, drift_friction=0.08)

    def apply_effect(self, car) -> None:
        car.current_traction = self.traction
        car.current_drift_threshold = self.drift_threshold
        car.current_drift_friction = self.drift_friction


class DirtTile(Tile):
    """Terre : traction moyenne, très facile de déraper."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(140, 90, 45), traction=0.70, drift_threshold=0.15, drift_friction=0.05)

    def apply_effect(self, car) -> None:
        car.current_traction = self.traction
        car.current_drift_threshold = self.drift_threshold
        car.current_drift_friction = self.drift_friction


class IceTile(Tile):
    """Glace : faible traction, glisse permanente."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(170, 225, 250), traction=0.35, drift_threshold=0.05, drift_friction=0.01)

    def apply_effect(self, car) -> None:
        car.current_traction = self.traction
        car.current_drift_threshold = self.drift_threshold
        car.current_drift_friction = self.drift_friction


class VoidTile(Tile):
    """Vide : téléporte la voiture au dernier checkpoint à vitesse nulle."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(20, 20, 30), traction=0.0, drift_threshold=0.0, drift_friction=0.0)

    def apply_effect(self, car) -> None:
        if hasattr(car, "respawn_at_checkpoint"):
            car.respawn_at_checkpoint()
        else:
            car.speed = 0.0


class WallTile(Tile):
    """Mur infranchissable."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(40, 40, 45), traction=0.0, drift_threshold=0.0, drift_friction=0.0, passable=False)

    def apply_effect(self, car) -> None:
        car.speed = 0.0