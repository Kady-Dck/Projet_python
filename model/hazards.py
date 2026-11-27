import math
from abc import ABC, abstractmethod

from model.player import Player, SLIP_EFFECT, STUN_EFFECT


class Hazard(ABC):
    """Objet posé sur la piste qui agit sur les joueurs qui s'en approchent.

    Les sous-classes définissent `act`, appelée à chaque frame. Quand l'objet
    a fini son rôle, il passe `finished` à True et la course le retire.
    """

    def __init__(self, x: float, y: float, owner: Player):
        """Pose l'objet à la position (x, y) en pixels. `owner` est le poseur."""
        self.x = x
        self.y = y
        self.owner = owner
        self.age: float = 0.0  # secondes écoulées depuis la pose
        self.finished: bool = False

    def distance_to(self, player: Player) -> float:
        """Distance en pixels entre l'objet et la voiture de `player`."""
        return math.hypot(player.car.x - self.x, player.car.y - self.y)

    def update(self, dt: float, players: list[Player]) -> None:
        """Fait vieillir l'objet de `dt` secondes puis applique son effet."""
        self.age += dt
        self.act(players)

    @abstractmethod
    def act(self, players: list[Player]) -> None:
        """Applique l'effet de l'objet aux joueurs concernés."""


class BananaPeel(Hazard):
    """Peau de banane : ralentit la première voiture qui roule dessus."""

    RADIUS = 22
    SLOW_FACTOR = 0.3
    # Le poseur est au-dessus de sa banane au moment où il la lâche :
    # on l'épargne pendant ce court délai.
    OWNER_SAFE_TIME = 1.0
    SLIP_DURATION = 1.0

    def act(self, players: list[Player]) -> None:
        """Ralentit le premier joueur touché, puis disparaît."""
        for player in players:
            if player is self.owner and self.age < self.OWNER_SAFE_TIME:
                continue
            if self.distance_to(player) <= self.RADIUS:
                if not player.is_invulnerable():
                    player.slow_down(self.SLOW_FACTOR)
                    player.add_effect(SLIP_EFFECT, self.SLIP_DURATION)
                self.finished = True
                return


class PlacedBomb(Hazard):
    """Bombe : explose après `fuse` secondes et arrête les voitures proches."""

    BLAST_RADIUS = 110
    STUN_DURATION = 1.5
    EXPLOSION_DURATION = 0.5  # durée de l'animation d'explosion

    def __init__(self, x: float, y: float, owner: Player, fuse: float):
        """Pose une bombe qui explosera dans `fuse` secondes."""
        super().__init__(x, y, owner)
        self.fuse = fuse
        self.exploded: bool = False

    def act(self, players: list[Player]) -> None:
        """Déclenche l'explosion au bon moment, puis termine l'animation."""
        if not self.exploded:
            if self.age >= self.fuse:
                self.explode(players)
        elif self.age >= self.fuse + self.EXPLOSION_DURATION:
            self.finished = True

    def explode(self, players: list[Player]) -> None:
        """Arrête et sonne tous les joueurs dans le rayon (poseur compris)."""
        self.exploded = True
        for player in players:
            if self.distance_to(player) <= self.BLAST_RADIUS \
                    and not player.is_invulnerable():
                player.stop_car()
                player.add_effect(STUN_EFFECT, self.STUN_DURATION)

    def explosion_progress(self) -> float:
        """Avancement de l'animation d'explosion, entre 0 et 1."""
        progress = (self.age - self.fuse) / self.EXPLOSION_DURATION
        return min(max(progress, 0.0), 1.0)
