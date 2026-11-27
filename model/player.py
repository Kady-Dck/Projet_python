from model.car import Car


# Couleur de chaque joueur (voiture, panneau d'informations, étiquette).
PLAYER_COLORS = [(220, 30, 30), (40, 110, 230)]

# Noms des effets temporaires (affichés tels quels dans l'ATH).
STAR_EFFECT = "Étoile"
BOOST_EFFECT = "Boost"
SLIP_EFFECT = "Glissade"
STUN_EFFECT = "Sonné"


class Player:
    """Un participant à la course.

    La voiture (Car) s'occupe uniquement de la physique. Le joueur regroupe
    tout ce qui concerne la course : tours effectués, points de passage
    franchis, point de réapparition, objet tenu et effets temporaires.
    """

    def __init__(self, number: int, car: Car):
        """Crée le joueur numéro `number` (1 ou 2) qui pilote `car`."""
        self.number = number
        self.car = car
        self.item = None  # instance d'Item, ou None si le joueur n'a rien
        self.laps: int = 0
        self.checkpoints_passed: set[int] = set()
        self.effects: dict[str, float] = {}  # nom de l'effet -> secondes restantes
        self.current_cell: tuple[int, int] | None = None
        # Position (x, y, angle) où la voiture revient si elle tombe dans le vide.
        self.respawn_point: tuple[float, float, float] = (car.x, car.y, car.angle)

    # --- Effets temporaires ---

    def add_effect(self, name: str, duration: float) -> None:
        """Active l'effet `name` pendant `duration` secondes.

        Si l'effet est déjà actif, on garde la durée la plus longue.
        """
        self.effects[name] = max(duration, self.effects.get(name, 0.0))

    def has_effect(self, name: str) -> bool:
        """Indique si l'effet `name` est actif."""
        return name in self.effects

    def is_invulnerable(self) -> bool:
        """Un joueur sous l'effet de l'étoile ignore bananes et bombes."""
        return self.has_effect(STAR_EFFECT)

    def update_effects(self, dt: float) -> None:
        """Décompte la durée des effets et retire ceux qui sont terminés."""
        for name in list(self.effects):
            self.effects[name] -= dt
            if self.effects[name] <= 0:
                del self.effects[name]

    # --- Actions sur la voiture ---

    def slow_down(self, factor: float) -> None:
        """Multiplie la vitesse de la voiture par `factor` (entre 0 et 1)."""
        self.car.vx *= factor
        self.car.vy *= factor

    def stop_car(self) -> None:
        """Arrête net la voiture."""
        self.car.vx = 0.0
        self.car.vy = 0.0

    def respawn(self) -> None:
        """Ramène la voiture, à l'arrêt, au dernier point de passage franchi."""
        self.car.reset_to(*self.respawn_point)
