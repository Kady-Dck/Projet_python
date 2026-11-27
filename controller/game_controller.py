import sys

import pygame

from constants import WINDOW_WIDTH, WINDOW_HEIGHT, FPS, GameState
from model.car import Car
from model.game_model import GameModel
from model.player import STUN_EFFECT
from view.game_view import GameView
from controller.input_handler import InputHandler


# Touches des menus. Z/W et Q/A sont acceptées pour les claviers AZERTY et QWERTY.
UP_KEYS = (pygame.K_UP, pygame.K_z, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

P1_LEFT_KEYS = (pygame.K_q, pygame.K_a)
P1_RIGHT_KEYS = (pygame.K_d,)
P1_ACTION_KEYS = (pygame.K_SPACE,)
P2_LEFT_KEYS = (pygame.K_LEFT,)
P2_RIGHT_KEYS = (pygame.K_RIGHT,)
P2_ACTION_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

# Pas de temps maximal : évite un saut énorme si la fenêtre a été figée.
MAX_DT = 0.05


class GameController:
    """Boucle principale du jeu : lit le clavier, met à jour le modèle, redessine."""

    def __init__(self):
        """Crée la fenêtre, le modèle, la vue et le lecteur de touches."""
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.model = GameModel()
        self.view = GameView(self.screen)
        self.input_handler = InputHandler()
        self.running = True

    def run(self) -> None:
        """Exécute une frame tant que le jeu n'est pas quitté."""
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, MAX_DT)
            self.handle_events()
            self.update(dt)
            self.render()

    def handle_events(self) -> None:
        """Traite la file d'événements pygame (fermeture, touches pressées)."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.KEYDOWN:
                self.handle_keydown(event.key)

    def handle_keydown(self, key: int) -> None:
        """Interprète une touche selon l'état courant du jeu."""
        state = self.model.state
        if state in (GameState.MENU, GameState.PAUSED, GameState.FINISHED):
            self.handle_option_menu_key(key)
        elif state == GameState.CIRCUIT_SELECT:
            self.handle_circuit_select_key(key)
        elif state == GameState.CAR_SELECT:
            self.handle_car_select_key(key)
        elif state == GameState.RACING:
            self.handle_racing_key(key)

        if self.model.quit_requested:
            self.quit()

    def handle_option_menu_key(self, key: int) -> None:
        """Menus à options : haut/bas pour choisir, Entrée pour valider."""
        if key in UP_KEYS:
            self.model.move_cursor(-1)
        elif key in DOWN_KEYS:
            self.model.move_cursor(1)
        elif key in CONFIRM_KEYS:
            self.model.choose_option()
        elif key == pygame.K_ESCAPE:
            if self.model.state == GameState.PAUSED:
                self.model.resume()
            elif self.model.state == GameState.MENU:
                self.quit()

    def handle_circuit_select_key(self, key: int) -> None:
        """Choix du circuit : haut/bas, Entrée pour valider, Échap pour revenir."""
        if key in UP_KEYS:
            self.model.change_circuit(-1)
        elif key in DOWN_KEYS:
            self.model.change_circuit(1)
        elif key in CONFIRM_KEYS:
            self.model.confirm_circuit()
        elif key == pygame.K_ESCAPE:
            self.model.go_back()

    def handle_car_select_key(self, key: int) -> None:
        """Choix des voitures : chaque joueur utilise ses propres touches."""
        if key in P1_LEFT_KEYS:
            self.model.change_car(0, -1)
        elif key in P1_RIGHT_KEYS:
            self.model.change_car(0, 1)
        elif key in P1_ACTION_KEYS:
            self.model.toggle_ready(0)
        elif key in P2_LEFT_KEYS:
            self.model.change_car(1, -1)
        elif key in P2_RIGHT_KEYS:
            self.model.change_car(1, 1)
        elif key in P2_ACTION_KEYS:
            self.model.toggle_ready(1)
        elif key == pygame.K_ESCAPE:
            self.model.go_back()

    def handle_racing_key(self, key: int) -> None:
        """Pendant la course : utiliser un objet ou mettre en pause."""
        if key in P1_ACTION_KEYS:
            self.model.race.use_item(0)
        elif key in P2_ACTION_KEYS:
            self.model.race.use_item(1)
        elif key == pygame.K_ESCAPE:
            self.model.pause()

    def update(self, dt: float) -> None:
        """Transmet les touches maintenues aux voitures puis met à jour le modèle."""
        race = self.model.race
        if self.model.state == GameState.RACING and race.is_running():
            inputs = self.input_handler.get_inputs()
            for player, actions in zip(race.players, inputs):
                if not player.has_effect(STUN_EFFECT):
                    self.apply_input(player.car, actions)
        self.model.update(dt)

    @staticmethod
    def apply_input(car: Car, actions: dict[str, bool]) -> None:
        """Transforme les touches maintenues d'un joueur en commandes de la voiture."""
        if actions["accelerate"]:
            car.accelerate()
        if actions["brake"]:
            car.brake()
        if actions["left"]:
            car.turn_left()
        if actions["right"]:
            car.turn_right()

    def render(self) -> None:
        """Demande à la vue de dessiner l'état actuel du modèle."""
        self.view.draw(self.model)

    def quit(self) -> None:
        """Ferme proprement pygame et le programme."""
        self.running = False
        pygame.quit()
        sys.exit()
