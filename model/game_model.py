from model.car import Car
from model.circuit import Circuit


class GameModel:
    def __init__(self):
        self.state = "menu"
        self.circuit: Circuit = Circuit.from_layout()
        start_col, start_row = self.circuit.start_positions.get(1, (1, 1))
        self.car: Car = Car(start_col=start_col, start_row=start_row)

    def start_game(self) -> None:
        self.load_circuit()
        start_col, start_row = self.circuit.start_positions.get(1, (1, 1))
        self.car = Car(start_col=start_col, start_row=start_row)
        self.state = "playing"

    def load_circuit(self) -> None:
        self.circuit = Circuit.from_layout()

    def update(self) -> None:
        if self.state != "playing" or self.car is None or self.circuit is None:
            return
        current_tile = self.circuit.get_tile_at_pixel(self.car.x, self.car.y)
        current_tile.apply_effect(self.car)
        self.car.update(1 / 60, current_tile)