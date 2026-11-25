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
        grip: float = 1100.0,
        slide_friction: float = 900.0,
        traction: float = 1.0,
        passable: bool = True,
    ):
        self.col = col
        self.row = row
        self.color = color
        # Attributs physiques attendus directement par Car.update(dt, surface)
        self.grip = grip
        self.slide_friction = slide_friction
        self.traction = traction
        self.passable = passable
        self.sprite: pygame.Surface | None = None

    @abstractmethod
    def apply_effect(self, car) -> None:
        """Applique les effets de la case sur la voiture."""
        pass

    def get_sprite(self, tile_size: int = TILE_SIZE) -> pygame.Surface:
        """Dessine la case avec sa couleur et sa bordure (mise en cache)."""
        if self.sprite and self.sprite.get_width() == tile_size:
            return self.sprite
        surface = pygame.Surface((tile_size, tile_size))
        surface.fill(self.color)
        border_color = tuple(max(0, c - 20) for c in self.color)
        pygame.draw.rect(surface, border_color, surface.get_rect(), 2)
        self.sprite = surface
        return self.sprite


class RoadTile(Tile):
    """Route : adhérence élevée, difficile de déraper."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(80, 80, 90), grip=1100.0, slide_friction=900.0, traction=1.0)

    def apply_effect(self, car) -> None:
        pass


class GrassTile(Tile):
    """Herbe : adhérence et traction réduites, dérapage facile."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(45, 150, 60), grip=550.0, slide_friction=450.0, traction=0.70)

    def apply_effect(self, car) -> None:
        pass


class DirtTile(Tile):
    """Terre : adhérence moyenne, dérapage très facile mais contrôlable."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(140, 90, 45), grip=400.0, slide_friction=350.0, traction=0.75)

    def apply_effect(self, car) -> None:
        pass


class IceTile(Tile):
    """Glace : quasi aucune adhérence ni frottement, glisse permanente."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(170, 225, 250), grip=120.0, slide_friction=60.0, traction=0.45)

    def apply_effect(self, car) -> None:
        pass


class VoidTile(Tile):
    """Vide : téléporte la voiture au dernier checkpoint à vitesse nulle."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(20, 20, 30), grip=0.0, slide_friction=0.0, traction=0.0)

    def apply_effect(self, car) -> None:
        if hasattr(car, "respawn_at_checkpoint"):
            car.respawn_at_checkpoint()
        elif hasattr(car, "reset_to") and hasattr(car, "last_checkpoint_pos"):
            cx, cy, cangle = car.last_checkpoint_pos
            car.reset_to(cx, cy, cangle)
        else:
            car.vx = 0.0
            car.vy = 0.0


class WallTile(Tile):
    """Mur infranchissable."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, color=(40, 40, 45), grip=0.0, slide_friction=0.0, traction=0.0, passable=False)

    def apply_effect(self, car) -> None:
        car.vx = 0.0
        car.vy = 0.0


class BlockTile(RoadTile):
    """Classe parente pour les blocs spéciaux posés sur la route avec une lettre."""

    def __init__(
        self,
        col: int,
        row: int,
        label: str,
        label_color: tuple[int, int, int] = (255, 255, 255),
        bg_color: tuple[int, int, int] = (80, 80, 90),
    ):
        super().__init__(col, row)
        self.label = label
        self.label_color = label_color
        self.color = bg_color

    def get_sprite(self, tile_size: int = TILE_SIZE) -> pygame.Surface:
        if self.sprite and self.sprite.get_width() == tile_size:
            return self.sprite
        surface = super().get_sprite(tile_size).copy()
        if self.label:
            font = pygame.font.SysFont("Arial", tile_size // 2, bold=True)
            text_surf = font.render(self.label, True, self.label_color)
            surface.blit(text_surf, text_surf.get_rect(center=(tile_size // 2, tile_size // 2)))
        self.sprite = surface
        return self.sprite


class StartTile(BlockTile):
    """Bloc de départ (1 ou 2)."""

    def __init__(self, col: int, row: int, player_num: int):
        super().__init__(col, row, label=str(player_num), label_color=(255, 220, 50))
        self.player_num = player_num


class CheckpointTile(BlockTile):
    """Point de passage (C) : valide le passage et enlève les malus."""

    def __init__(self, col: int, row: int, checkpoint_id: int = 0):
        super().__init__(col, row, label="C", label_color=(100, 220, 255))
        self.checkpoint_id = checkpoint_id

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        if hasattr(car, "reach_checkpoint"):
            car.reach_checkpoint(self.checkpoint_id, self.col, self.row)
        if hasattr(car, "clear_status_effects"):
            car.clear_status_effects()


class FinishTile(BlockTile):
    """Ligne d'arrivée (F) : valide un tour si tous les checkpoints ont été passés."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, label="F", label_color=(255, 255, 255), bg_color=(50, 50, 60))

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        if hasattr(car, "try_complete_lap"):
            car.try_complete_lap()


class BoostTile(BlockTile):
    """Bloc de boost (B) : active le boost de la voiture."""

    def __init__(self, col: int, row: int, duration: float = 1.0):
        super().__init__(col, row, label="B", label_color=(255, 180, 0))
        self.duration = duration

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        if hasattr(car, "boost"):
            car.boost(self.duration)


class ItemBoxTile(BlockTile):
    """Bloc d'objet (?) : donne un objet aléatoire."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, label="?", label_color=(255, 100, 255))

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        if hasattr(car, "give_random_item"):
            car.give_random_item()


class LockSteeringTile(BlockTile):
    """Bloc piège : direction bloquée jusqu'au prochain checkpoint."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, label="S!", label_color=(255, 80, 80))

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        car.steering_locked = True


class LockBrakesTile(BlockTile):
    """Bloc piège : freins bloqués jusqu'au prochain checkpoint."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, label="X!", label_color=(255, 80, 80))

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        car.brakes_locked = True


class CutEngineTile(BlockTile):
    """Bloc piège : moteur coupé jusqu'au prochain checkpoint."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, label="M!", label_color=(255, 80, 80))

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        car.engine_cut = True


class ResetEffectsTile(BlockTile):
    """Bloc de réinitialisation (R) : enlève tous les pièges."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, label="R", label_color=(80, 255, 120))

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        if hasattr(car, "clear_status_effects"):
            car.clear_status_effects()
        else:
            car.steering_locked = False
            car.brakes_locked = False
            car.engine_cut = False


class OilSlickTile(BlockTile):
    """Bloc bonus (+1 pt) : flaque d'huile qui fait glisser et ralentit la voiture."""

    def __init__(self, col: int, row: int):
        super().__init__(col, row, label="~", label_color=(180, 130, 255), bg_color=(45, 35, 55))
        self.grip = 80.0
        self.slide_friction = 40.0

    def apply_effect(self, car) -> None:
        super().apply_effect(car)
        car.vx *= 0.92
        car.vy *= 0.92