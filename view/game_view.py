import math

import pygame

from constants import (
    WINDOW_WIDTH, WINDOW_HEIGHT, TILE_SIZE,
    COLOR_BG, COLOR_TEXT, COLOR_ACCENT, COLOR_PANEL, COLOR_PANEL_BORDER,
    GameState
)
from model.game_model import GameModel
from model.race import Race
from model.player import Player, PLAYER_COLORS
from model.items import Item, Mushroom, Banana, Bomb, Star, BlueShell
from model.hazards import BananaPeel, PlacedBomb


COLOR_DIM = (140, 140, 160)
COLOR_READY = (90, 220, 110)
PREVIEW_TILE_SIZE = 20  # taille d'une case dans l'aperçu du circuit
HUD_WIDTH = 300
HUD_HEIGHT = 84


class GameView:
    """Dessine l'état du modèle avec pygame. La vue ne modifie jamais le modèle."""

    def __init__(self, screen: pygame.Surface):
        """Prépare les polices et les dessins d'icônes d'objets."""
        self.screen = screen
        self.font_huge = pygame.font.SysFont("Arial", 110, bold=True)
        self.font_title = pygame.font.SysFont("Arial", 46, bold=True)
        self.font = pygame.font.SysFont("Arial", 26)
        self.font_small = pygame.font.SysFont("Arial", 18)
        self.circuit_previews: dict[int, pygame.Surface] = {}
        self.icon_drawers = {
            Mushroom: self._draw_mushroom,
            Banana: self._draw_banana,
            Bomb: self._draw_bomb,
            Star: self._draw_star,
            BlueShell: self._draw_blue_shell,
        }

    def draw(self, model: GameModel) -> None:
        """Dessine l'écran correspondant à l'état courant du jeu."""
        self.screen.fill(COLOR_BG)
        state = model.state
        if state == GameState.MENU:
            self._draw_main_menu(model)
        elif state == GameState.CIRCUIT_SELECT:
            self._draw_circuit_select(model)
        elif state == GameState.CAR_SELECT:
            self._draw_car_select(model)
        elif state == GameState.RACING:
            self._draw_race(model.race)
        elif state == GameState.PAUSED:
            self._draw_race(model.race)
            self._draw_overlay_menu(model, "Pause", [])
        elif state == GameState.FINISHED:
            self._draw_race(model.race)
            race = model.race
            lines = [f"Temps : {format_time(race.elapsed)}"]
            title = f"Joueur {race.winner.number} gagne !"
            self._draw_overlay_menu(model, title, lines)
        pygame.display.flip()

    # --- Outils de dessin ---

    def _text(self, text: str, font: pygame.font.Font, color, center) -> None:
        """Écrit `text` centré sur le point `center`."""
        surf = font.render(text, True, color)
        self.screen.blit(surf, surf.get_rect(center=center))

    def _panel(self, rect: pygame.Rect, alpha: int = 255, border=COLOR_PANEL_BORDER,
               target: pygame.Surface | None = None) -> None:
        """Dessine un cadre arrondi, éventuellement semi-transparent.

        Le cadre est dessiné sur `target`, ou sur l'écran si `target` est None.
        """
        if target is None:
            target = self.screen
        surf = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(surf, (*COLOR_PANEL, alpha), surf.get_rect(), border_radius=10)
        pygame.draw.rect(surf, border, surf.get_rect(), 2, border_radius=10)
        target.blit(surf, rect.topleft)

    def _hint(self, text: str) -> None:
        """Rappel des touches en bas de l'écran."""
        self._text(text, self.font_small, COLOR_DIM, (WINDOW_WIDTH // 2, WINDOW_HEIGHT - 30))

    def _draw_options(self, options, selected: int, top: int) -> None:
        """Liste verticale de boutons ; le bouton sélectionné est mis en évidence."""
        cx = WINDOW_WIDTH // 2
        for i, label in enumerate(options):
            rect = pygame.Rect(0, 0, 300, 52)
            rect.center = (cx, top + i * 70)
            is_selected = i == selected
            self._panel(rect, border=COLOR_ACCENT if is_selected else COLOR_PANEL_BORDER)
            color = COLOR_ACCENT if is_selected else COLOR_TEXT
            self._text(label, self.font, color, rect.center)

    # --- Menus ---

    def _draw_main_menu(self, model: GameModel) -> None:
        """Écran titre avec les options Jouer / Quitter."""
        cx = WINDOW_WIDTH // 2
        self._text("Jeu de course 2D", self.font_title, COLOR_ACCENT, (cx, 170))
        self._text("2 joueurs · 1 clavier", self.font, COLOR_DIM, (cx, 225))
        self._draw_options(model.menu_options(), model.menu_index, 340)
        self._hint("Haut / Bas : choisir    Entrée : valider    Échap : quitter")

    def _draw_circuit_select(self, model: GameModel) -> None:
        """Liste des circuits à gauche, aperçu du circuit sélectionné à droite."""
        self._text("Choix du circuit", self.font_title, COLOR_ACCENT, (WINDOW_WIDTH // 2, 70))

        for i, (name, circuit) in enumerate(zip(model.circuit_names, model.circuits)):
            rect = pygame.Rect(60, 150 + i * 70, 360, 54)
            is_selected = i == model.circuit_index
            self._panel(rect, border=COLOR_ACCENT if is_selected else COLOR_PANEL_BORDER)
            color = COLOR_ACCENT if is_selected else COLOR_TEXT
            label = f"{name}  ({circuit.laps} tours)"
            self._text(label, self.font, color, rect.center)

        preview = self._circuit_preview(model, model.circuit_index)
        frame = preview.get_rect(center=(720, 400))
        self.screen.blit(preview, frame)
        pygame.draw.rect(self.screen, COLOR_ACCENT, frame.inflate(6, 6), 3)

        self._hint("Haut / Bas : choisir    Entrée : valider    Échap : retour")

    def _circuit_preview(self, model: GameModel, index: int) -> pygame.Surface:
        """Miniature du circuit, calculée une seule fois puis gardée en cache."""
        if index not in self.circuit_previews:
            grid = model.circuits[index].grid
            size = PREVIEW_TILE_SIZE
            surf = pygame.Surface((len(grid[0]) * size, len(grid) * size))
            for row_idx, row in enumerate(grid):
                for col_idx, tile in enumerate(row):
                    sprite = pygame.transform.smoothscale(tile.get_sprite(TILE_SIZE), (size, size))
                    surf.blit(sprite, (col_idx * size, row_idx * size))
            self.circuit_previews[index] = surf
        return self.circuit_previews[index]

    def _draw_car_select(self, model: GameModel) -> None:
        """Un panneau par joueur : voiture choisie et état « prêt »."""
        self._text("Choix des voitures", self.font_title, COLOR_ACCENT, (WINDOW_WIDTH // 2, 70))
        hints = ["Q / D : changer    Espace : valider", "← / → : changer    Entrée : valider"]

        for i in range(2):
            rect = pygame.Rect(0, 0, 420, 360)
            rect.center = (WINDOW_WIDTH // 2 + (i * 2 - 1) * 230, 380)
            ready = model.players_ready[i]
            self._panel(rect, border=COLOR_READY if ready else PLAYER_COLORS[i])

            self._text(f"Joueur {i + 1}", self.font, PLAYER_COLORS[i],
                       (rect.centerx, rect.top + 35))

            choice = model.car_choices[i]
            self._text(f"<   {model.car_names[choice]}   >", self.font, COLOR_TEXT,
                       (rect.centerx, rect.top + 85))

            sprite = model.car_previews[i][choice].sprite
            big = pygame.transform.scale(sprite, (sprite.get_width() * 3, sprite.get_height() * 3))
            self.screen.blit(big, big.get_rect(center=(rect.centerx, rect.top + 190)))

            if ready:
                self._text("PRÊT !", self.font, COLOR_READY, (rect.centerx, rect.bottom - 40))
            else:
                self._text(hints[i], self.font_small, COLOR_DIM, (rect.centerx, rect.bottom - 40))

        self._hint("La course démarre quand les deux joueurs ont validé    Échap : retour")

    def _draw_overlay_menu(self, model: GameModel, title: str, lines: list[str]) -> None:
        """Assombrit la course et affiche un menu par-dessus (pause, fin)."""
        shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        self.screen.blit(shade, (0, 0))

        cx = WINDOW_WIDTH // 2
        self._text(title, self.font_title, COLOR_ACCENT, (cx, 220))
        for i, line in enumerate(lines):
            self._text(line, self.font, COLOR_TEXT, (cx, 280 + i * 36))
        self._draw_options(model.menu_options(), model.menu_index, 380)

    # --- Course ---

    def _draw_race(self, race: Race) -> None:
        """Circuit, objets posés, voitures, puis ATH et compte à rebours."""
        grid = race.circuit.grid
        offset = ((WINDOW_WIDTH - len(grid[0]) * TILE_SIZE) // 2,
                  (WINDOW_HEIGHT - len(grid) * TILE_SIZE) // 2)

        for row_idx, row in enumerate(grid):
            for col_idx, tile in enumerate(row):
                pos = (offset[0] + col_idx * TILE_SIZE, offset[1] + row_idx * TILE_SIZE)
                self.screen.blit(tile.get_sprite(TILE_SIZE), pos)

        # Les blocs « ? » vides sont grisés jusqu'à ce qu'ils se rechargent.
        empty_box = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        empty_box.fill((0, 0, 0, 140))
        for col, row in race.box_cooldowns:
            self.screen.blit(empty_box, (offset[0] + col * TILE_SIZE, offset[1] + row * TILE_SIZE))

        for hazard in race.hazards:
            center = (int(hazard.x) + offset[0], int(hazard.y) + offset[1])
            if isinstance(hazard, BananaPeel):
                self._draw_banana(self.screen, center, 18)
            elif isinstance(hazard, PlacedBomb):
                self._draw_placed_bomb(hazard, center)

        for player in race.players:
            self._draw_car(player, offset)

        for player in race.players:
            self._draw_hud(race, player, offset)

        self._draw_countdown(race)

    def _draw_car(self, player: Player, offset: tuple[int, int]) -> None:
        """Voiture du joueur, avec un halo s'il est invulnérable et son numéro."""
        surf, rect = player.car.get_rotated_sprite()
        rect = rect.move(offset)
        if player.is_invulnerable():
            hue = (pygame.time.get_ticks() // 4) % 360
            color = pygame.Color(0)
            color.hsva = (hue, 80, 100, 100)
            radius = max(rect.width, rect.height) // 2 + 6
            pygame.draw.circle(self.screen, color, rect.center, radius, 4)
        self.screen.blit(surf, rect)

        label = self.font_small.render(f"J{player.number}", True, COLOR_TEXT)
        label_rect = label.get_rect(midbottom=(rect.centerx, rect.top - 4))
        pygame.draw.rect(self.screen, PLAYER_COLORS[player.number - 1],
                         label_rect.inflate(8, 2), border_radius=4)
        self.screen.blit(label, label_rect)

    def _draw_hud(self, race: Race, player: Player, offset: tuple[int, int]) -> None:
        """Panneau d'un joueur : tour, points de passage, objet et effets."""
        if player.number == 1:
            rect = pygame.Rect(8, 8, HUD_WIDTH, HUD_HEIGHT)
        else:
            rect = pygame.Rect(WINDOW_WIDTH - HUD_WIDTH - 8, 8, HUD_WIDTH, HUD_HEIGHT)

        # Le panneau est dessiné sur sa propre surface pour pouvoir régler
        # sa transparence d'un coup à la fin.
        hud = pygame.Surface(rect.size, pygame.SRCALPHA)
        local = hud.get_rect()
        self._panel(local, alpha=225, border=PLAYER_COLORS[player.number - 1], target=hud)

        x, y = 12, 8
        lines = [
            (f"Joueur {player.number}", self.font, PLAYER_COLORS[player.number - 1]),
            (f"Tour {race.current_lap(player)}/{race.laps_to_win}    "
             f"Passages {len(player.checkpoints_passed)}/{race.checkpoint_count}",
             self.font_small, COLOR_TEXT),
        ]
        for text, font, color in lines:
            surf = font.render(text, True, color)
            hud.blit(surf, (x, y))
            y += surf.get_height() + 2

        effects = "  ".join(f"{name} {math.ceil(left)}s" for name, left in player.effects.items())
        if effects:
            hud.blit(self.font_small.render(effects, True, COLOR_ACCENT), (x, y + 2))

        # Case de l'objet tenu, à droite du panneau.
        box = pygame.Rect(local.right - 66, 9, 56, 56)
        pygame.draw.rect(hud, COLOR_BG, box, border_radius=8)
        pygame.draw.rect(hud, COLOR_PANEL_BORDER, box, 2, border_radius=8)
        if player.item is not None:
            self._draw_item_icon(hud, player.item, box.center, 20)

        # Presque transparent quand une voiture passe dessous.
        car_rects = [p.car.get_rotated_sprite()[1].move(offset) for p in race.players]
        if rect.collidelist(car_rects) != -1:
            hud.set_alpha(70)
        self.screen.blit(hud, rect.topleft)

    def _draw_countdown(self, race: Race) -> None:
        """Affiche 3, 2, 1 puis « GO ! » au début de la course."""
        center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
        if race.countdown > 0:
            self._text(str(math.ceil(race.countdown)), self.font_huge, COLOR_ACCENT, center)
        elif race.elapsed < 0.8 and race.winner is None:
            self._text("GO !", self.font_huge, COLOR_READY, center)

    def _draw_placed_bomb(self, bomb: PlacedBomb, center: tuple[int, int]) -> None:
        """Bombe posée qui clignote, puis onde d'explosion."""
        if not bomb.exploded:
            self._draw_bomb(self.screen, center, 16)
            if int(bomb.age * 6) % 2 == 0:
                pygame.draw.circle(self.screen, (255, 60, 40), center, 20, 2)
            return
        progress = bomb.explosion_progress()
        radius = max(1, int(bomb.BLAST_RADIUS * progress))
        alpha = int(200 * (1 - progress))
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (255, 150, 30, alpha), (radius, radius), radius)
        pygame.draw.circle(surf, (255, 240, 120, alpha), (radius, radius), radius // 2)
        self.screen.blit(surf, (center[0] - radius, center[1] - radius))

    # --- Icônes des objets ---

    def _draw_item_icon(self, surface: pygame.Surface, item: Item,
                        center: tuple[int, int], size: int) -> None:
        """Dessine sur `surface` l'icône correspondant au type de l'objet.

        Les fonctions _draw_mushroom, _draw_banana, etc. dessinent une icône
        de demi-largeur `size` centrée sur `center`.
        """
        self.icon_drawers[type(item)](surface, center, size)

    def _draw_mushroom(self, surface, center, size) -> None:
        """Champignon : chapeau rouge à pois blancs sur un pied clair."""
        cx, cy = center
        stem = pygame.Rect(0, 0, size * 0.8, size * 0.9)
        stem.midtop = (cx, cy - size * 0.1)
        pygame.draw.rect(surface, (245, 225, 190), stem, border_radius=4)
        cap = pygame.Rect(cx - size, cy - size, size * 2, size * 1.2)
        pygame.draw.ellipse(surface, (220, 40, 40), cap)
        for dx, dy, r in ((-0.5, -0.5, 0.22), (0.45, -0.55, 0.18), (0, -0.85, 0.15)):
            pygame.draw.circle(surface, (255, 255, 255),
                               (cx + dx * size, cy + dy * size), r * size)

    def _draw_banana(self, surface, center, size) -> None:
        """Banane : arc jaune avec une petite tige."""
        cx, cy = center
        rect = pygame.Rect(cx - size, cy - size * 1.4, size * 2, size * 2)
        pygame.draw.arc(surface, (250, 220, 40), rect, math.pi * 1.05, math.pi * 1.95,
                        max(3, size // 3))
        pygame.draw.circle(surface, (110, 80, 30), (cx + size * 0.9, cy - size * 0.45),
                           max(2, size // 8))

    def _draw_bomb(self, surface, center, size) -> None:
        """Bombe : boule noire avec une mèche allumée."""
        cx, cy = center
        pygame.draw.circle(surface, (25, 25, 30), (cx, cy + size * 0.15), size * 0.8)
        pygame.draw.circle(surface, (90, 90, 100), (cx - size * 0.3, cy - size * 0.15),
                           size * 0.18)
        pygame.draw.line(surface, (160, 120, 70), (cx + size * 0.4, cy - size * 0.5),
                         (cx + size * 0.7, cy - size * 0.95), 3)
        pygame.draw.circle(surface, (255, 170, 30), (cx + size * 0.75, cy - size), size * 0.18)

    def _draw_star(self, surface, center, size) -> None:
        """Étoile jaune à cinq branches."""
        cx, cy = center
        points = []
        for k in range(10):
            radius = size if k % 2 == 0 else size * 0.45
            angle = -math.pi / 2 + k * math.pi / 5
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
        pygame.draw.polygon(surface, (255, 215, 0), points)
        pygame.draw.polygon(surface, (200, 150, 0), points, 2)

    def _draw_blue_shell(self, surface, center, size) -> None:
        """Carapace bleue entourée de pointes blanches."""
        cx, cy = center
        for k in range(6):
            angle = k * math.pi / 3
            spike = (cx + size * 0.85 * math.cos(angle), cy + size * 0.85 * math.sin(angle))
            pygame.draw.circle(surface, (240, 240, 255), spike, size * 0.2)
        pygame.draw.circle(surface, (40, 90, 230), center, size * 0.8)
        pygame.draw.circle(surface, (240, 240, 255), center, size * 0.45, 3)


def format_time(seconds: float) -> str:
    """Formate une durée en « m:ss.cc »."""
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}:{rest:05.2f}"
