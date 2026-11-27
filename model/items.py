import random
from abc import ABC, abstractmethod

from model.player import Player, STAR_EFFECT, BOOST_EFFECT
from model.hazards import Hazard, BananaPeel, PlacedBomb


COMMON = "Commun"
RARE = "Rare"
EPIC = "Épique"
LEGENDARY = "Légendaire"

# Poids du tirage de la rareté (sur 100).
RARITY_WEIGHTS = {COMMON: 60, RARE: 25, EPIC: 12, LEGENDARY: 3}


class Item(ABC):
    """Objet ramassé dans un bloc « ? » et utilisable une seule fois.

    Chaque sous-classe fixe son nom, sa rareté et son effet dans `use`.
    """

    name: str = ""
    rarity: str = COMMON

    @abstractmethod
    def use(self, user: Player, opponent: Player) -> list[Hazard]:
        """Déclenche l'effet de l'objet.

        Renvoie la liste des objets à poser sur la piste (vide si l'objet
        agit directement sur un joueur).
        """


class Mushroom(Item):
    """Champignon : donne un coup d'accélération."""

    name = "Champignon"
    rarity = COMMON
    BOOST_DURATION = 1.5

    def use(self, user: Player, opponent: Player) -> list[Hazard]:
        user.car.boost(self.BOOST_DURATION)
        user.add_effect(BOOST_EFFECT, self.BOOST_DURATION)
        return []


class Banana(Item):
    """Banane : pose une peau de banane à l'endroit où se trouve la voiture."""

    name = "Banane"
    rarity = COMMON

    def use(self, user: Player, opponent: Player) -> list[Hazard]:
        return [BananaPeel(user.car.x, user.car.y, user)]


class Bomb(Item):
    """Bombe : pose une bombe qui explose après un court délai."""

    name = "Bombe"
    rarity = RARE
    FUSE = 2.0

    def use(self, user: Player, opponent: Player) -> list[Hazard]:
        return [PlacedBomb(user.car.x, user.car.y, user, self.FUSE)]


class Star(Item):
    """Étoile : rend le joueur invulnérable pendant 10 secondes."""

    name = "Étoile"
    rarity = EPIC
    DURATION = 10.0

    def use(self, user: Player, opponent: Player) -> list[Hazard]:
        user.add_effect(STAR_EFFECT, self.DURATION)
        return []


class BlueShell(Item):
    """Carapace bleue : fait exploser une bombe directement sur l'adversaire."""

    name = "Carapace bleue"
    rarity = LEGENDARY

    def use(self, user: Player, opponent: Player) -> list[Hazard]:
        return [PlacedBomb(opponent.car.x, opponent.car.y, user, fuse=0.0)]


ITEM_TYPES: list[type[Item]] = [Mushroom, Banana, Bomb, Star, BlueShell]


def draw_random_item() -> Item:
    """Tire un objet au hasard : d'abord la rareté, puis un objet de cette rareté."""
    rarities = list(RARITY_WEIGHTS)
    rarity = random.choices(rarities, weights=list(RARITY_WEIGHTS.values()))[0]
    candidates = [item_type for item_type in ITEM_TYPES if item_type.rarity == rarity]
    return random.choice(candidates)()
