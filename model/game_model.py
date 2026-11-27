from constants import GameState
from model.car import Car
from model.circuit import Circuit, DEFAULT_LAYOUT, SNOW_LAYOUT
from model.player import PLAYER_COLORS
from model.race import Race


# Circuits proposés dans le menu : (nom affiché, plan, nombre de tours).
CIRCUITS = [
    ("Classique", DEFAULT_LAYOUT, 3),
    ("Neige", SNOW_LAYOUT, 3),
]

# Voitures proposées dans le menu : (nom affiché, classe).
# Les sous-classes de Car (personnalisation) s'ajoutent ici.
CAR_MODELS: list[tuple[str, type[Car]]] = [
    ("Standard", Car),
]


# Libellés des options des menus.
PLAY = "Jouer"
QUIT = "Quitter"
RESUME = "Reprendre"
RESTART = "Recommencer"
REPLAY = "Rejouer"
MAIN_MENU = "Menu principal"

MENU_OPTIONS = {
    GameState.MENU: (PLAY, QUIT),
    GameState.PAUSED: (RESUME, RESTART, MAIN_MENU),
    GameState.FINISHED: (REPLAY, MAIN_MENU),
}


class GameModel:
    """État global du jeu : écran courant, choix des joueurs et course.

    `state` est l'état courant de l'automate du jeu. Les méthodes publiques
    correspondent aux transitions ; le contrôleur les appelle selon les
    touches pressées.
    """

    def __init__(self):
        """Démarre sur le menu principal et charge la liste des circuits."""
        self.state: str = GameState.MENU
        self.menu_index: int = 0
        self.quit_requested: bool = False

        self.circuit_names: list[str] = [name for name, _, _ in CIRCUITS]
        self.circuits: list[Circuit] = [Circuit.from_layout(layout, laps)
                                        for _, layout, laps in CIRCUITS]
        self.circuit_index: int = 0

        self.car_names: list[str] = [name for name, _ in CAR_MODELS]
        self.car_models: list[type[Car]] = [model for _, model in CAR_MODELS]
        # Aperçus pour le menu : car_previews[joueur][modèle], à la couleur du joueur.
        self.car_previews: list[list[Car]] = [
            [model(0, 0, color=color) for model in self.car_models]
            for color in PLAYER_COLORS
        ]
        self.car_choices: list[int] = [0, 0]
        self.players_ready: list[bool] = [False, False]

        self.race: Race | None = None

    def _set_state(self, state: str) -> None:
        """Change d'état et replace le curseur sur la première option."""
        self.state = state
        self.menu_index = 0

    # --- Menus à options (principal, pause, fin de course) ---

    def menu_options(self) -> tuple[str, ...]:
        """Options du menu de l'état courant (vide s'il n'y en a pas)."""
        return MENU_OPTIONS.get(self.state, ())

    def move_cursor(self, step: int) -> None:
        """Déplace le curseur du menu de `step` (+1 bas, -1 haut), en boucle."""
        options = self.menu_options()
        if options:
            self.menu_index = (self.menu_index + step) % len(options)

    def choose_option(self) -> None:
        """Exécute l'option sélectionnée dans le menu courant."""
        options = self.menu_options()
        if not options:
            return
        option = options[self.menu_index]
        if option == PLAY:
            self._set_state(GameState.CIRCUIT_SELECT)
        elif option == QUIT:
            self.quit_requested = True
        elif option == RESUME:
            self.resume()
        elif option in (RESTART, REPLAY):
            self.start_race()
        elif option == MAIN_MENU:
            self.race = None
            self._set_state(GameState.MENU)

    def go_back(self) -> None:
        """Revient à l'écran précédent (touche Échap dans les menus)."""
        if self.state == GameState.CIRCUIT_SELECT:
            self._set_state(GameState.MENU)
        elif self.state == GameState.CAR_SELECT:
            self._set_state(GameState.CIRCUIT_SELECT)

    # --- Sélection du circuit ---

    def selected_circuit(self) -> Circuit:
        """Circuit actuellement sélectionné."""
        return self.circuits[self.circuit_index]

    def change_circuit(self, step: int) -> None:
        """Sélectionne le circuit suivant (+1) ou précédent (-1)."""
        self.circuit_index = (self.circuit_index + step) % len(self.circuits)

    def confirm_circuit(self) -> None:
        """Valide le circuit et passe au choix des voitures."""
        self.players_ready = [False, False]
        self._set_state(GameState.CAR_SELECT)

    # --- Sélection des voitures ---

    def change_car(self, player_index: int, step: int) -> None:
        """Change la voiture du joueur, tant qu'il n'a pas validé."""
        if not self.players_ready[player_index]:
            count = len(self.car_models)
            self.car_choices[player_index] = (self.car_choices[player_index] + step) % count

    def toggle_ready(self, player_index: int) -> None:
        """Valide (ou annule) le choix du joueur ; la course part quand les deux sont prêts."""
        self.players_ready[player_index] = not self.players_ready[player_index]
        if all(self.players_ready):
            self.start_race()

    # --- Course ---

    def start_race(self) -> None:
        """Lance une nouvelle course avec le circuit et les voitures choisis."""
        models = [self.car_models[choice] for choice in self.car_choices]
        self.race = Race(self.selected_circuit(), models)
        self._set_state(GameState.RACING)

    def pause(self) -> None:
        """Met la course en pause."""
        self._set_state(GameState.PAUSED)

    def resume(self) -> None:
        """Reprend la course après une pause."""
        self._set_state(GameState.RACING)

    def update(self, dt: float) -> None:
        """Fait avancer le jeu de `dt` secondes (seulement pendant la course)."""
        if self.state != GameState.RACING:
            return
        self.race.update(dt)
        if self.race.winner is not None:
            self._set_state(GameState.FINISHED)
