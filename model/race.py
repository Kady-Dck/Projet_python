from constants import TILE_SIZE
from model.car import Car
from model.circuit import Circuit
from model.tile import Tile, CheckpointTile, FinishTile, ItemBoxTile, VoidTile
from model.player import Player, PLAYER_COLORS, STUN_EFFECT
from model.hazards import Hazard
from model.items import draw_random_item


class Race:
    """Une course en cours sur un circuit.

    La course fait avancer les voitures, applique l'effet des cases, compte
    les points de passage et les tours, distribue les objets et gère les
    objets posés sur la piste. Le premier joueur qui termine tous ses tours
    gagne.
    """

    COUNTDOWN_DURATION = 3.0
    ITEM_BOX_COOLDOWN = 3.0  # délai avant qu'un bloc « ? » redonne un objet

    def __init__(self, circuit: Circuit, car_models: list[type[Car]]):
        """Prépare une course sur `circuit`, une voiture par modèle donné.

        Le joueur i démarre sur la case de départ numéro i du circuit.
        """
        self.circuit = circuit
        self.laps_to_win: int = circuit.laps
        self.checkpoint_count: int = circuit.checkpoint_count

        self.players: list[Player] = []
        for number, car_model in enumerate(car_models, start=1):
            col, row = circuit.start_positions[number]
            car = car_model(col, row, color=PLAYER_COLORS[number - 1])
            player = Player(number, car)
            player.current_cell = (col, row)
            self.players.append(player)

        self.hazards: list[Hazard] = []
        self.box_cooldowns: dict[tuple[int, int], float] = {}
        self.countdown: float = self.COUNTDOWN_DURATION
        self.elapsed: float = 0.0
        self.winner: Player | None = None

    def is_running(self) -> bool:
        """Vrai quand le compte à rebours est fini et que personne n'a gagné."""
        return self.countdown <= 0 and self.winner is None

    def current_lap(self, player: Player) -> int:
        """Numéro du tour en cours (pour l'affichage), sans dépasser le total."""
        return min(player.laps + 1, self.laps_to_win)

    def opponent_of(self, player: Player) -> Player:
        """L'autre joueur de la course."""
        return next(other for other in self.players if other is not player)

    def update(self, dt: float) -> None:
        """Avance la course de `dt` secondes."""
        if self.countdown > 0:
            self.countdown = max(0.0, self.countdown - dt)
            return
        if self.winner is not None:
            return

        self.elapsed += dt
        for player in self.players:
            self._update_player(player, dt)

        for hazard in self.hazards:
            hazard.update(dt, self.players)
        self.hazards = [hazard for hazard in self.hazards if not hazard.finished]

        for cell in list(self.box_cooldowns):
            self.box_cooldowns[cell] -= dt
            if self.box_cooldowns[cell] <= 0:
                del self.box_cooldowns[cell]

    def _update_player(self, player: Player, dt: float) -> None:
        """Déplace la voiture du joueur et traite la case où elle arrive."""
        car = player.car
        player.update_effects(dt)
        if player.has_effect(STUN_EFFECT):
            player.stop_car()

        tile = self.circuit.get_tile_at_pixel(car.x, car.y)
        tile.apply_effect(car)
        old_x, old_y = car.x, car.y
        car.update(dt, tile)

        # Un mur bloque la voiture : elle reste à sa position précédente.
        if not self.circuit.is_passable_at_pixel(car.x, car.y):
            car.x, car.y = old_x, old_y
            player.stop_car()

        tile = self.circuit.get_tile_at_pixel(car.x, car.y)
        if isinstance(tile, VoidTile):
            player.respawn()
            tile = self.circuit.get_tile_at_pixel(car.x, car.y)

        cell = (tile.col, tile.row)
        if cell != player.current_cell:
            player.current_cell = cell
            self._on_enter_tile(player, tile)

    def _on_enter_tile(self, player: Player, tile: Tile) -> None:
        """Règles de course déclenchées quand une voiture entre sur une case."""
        if isinstance(tile, CheckpointTile):
            player.checkpoints_passed.add(tile.checkpoint_id)
            center_x = (tile.col + 0.5) * TILE_SIZE
            center_y = (tile.row + 0.5) * TILE_SIZE
            player.respawn_point = (center_x, center_y, player.car.angle)

        elif isinstance(tile, FinishTile):
            if len(player.checkpoints_passed) == self.checkpoint_count:
                player.laps += 1
                player.checkpoints_passed.clear()
                if player.laps >= self.laps_to_win:
                    self.winner = player

        elif isinstance(tile, ItemBoxTile):
            cell = (tile.col, tile.row)
            if player.item is None and cell not in self.box_cooldowns:
                player.item = draw_random_item()
                self.box_cooldowns[cell] = self.ITEM_BOX_COOLDOWN

    def use_item(self, player_index: int) -> None:
        """Le joueur `player_index` (0 ou 1) utilise l'objet qu'il tient."""
        if not self.is_running():
            return
        player = self.players[player_index]
        if player.item is None:
            return
        new_hazards = player.item.use(player, self.opponent_of(player))
        self.hazards.extend(new_hazards)
        player.item = None
