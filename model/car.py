"""Physique de la voiture : accélération, freinage, braquage, dérapage.
 
Conventions :
- Unités : pixels pour les distances, secondes pour le temps,
  donc px/s pour les vitesses et px/s² pour les accélérations.
- Repère écran : x vers la droite, y vers le BAS (convention pygame).
- Angles en radians, sens trigonométrique (anti-horaire à l'écran).
  angle = 0 : la voiture regarde vers la droite.
  Comme y est inversé, le vecteur "avant" vaut (cos a, -sin a).
"""
 
import math
from dataclasses import dataclass
 
import pygame
 
from constants import CAR_WIDTH, CAR_HEIGHT, TILE_SIZE
 
 
@dataclass
class SurfaceProperties:
    """Propriétés physiques d'un terrain utilisées par la voiture.
 
    Attributs :
        grip : accélération latérale maximale (px/s²) que les pneus peuvent
            fournir sans glisser. Plus il est faible, plus on dérape
            facilement.
        slide_friction : décélération latérale (px/s²) appliquée pendant un
            dérapage (frottement de glissement).
        traction : coefficient (0 à 1) qui multiplie l'accélération du moteur
            et le freinage.
    """
    grip: float
    slide_friction: float
    traction: float
 
 
# Terrain utilisé quand la voiture ne reçoit aucune information de terrain
# (par exemple tant que les classes de terrain ne sont pas branchées).
DEFAULT_SURFACE = SurfaceProperties(grip=1100.0, slide_friction=900.0,
                                    traction=1.0)
 
 
@dataclass
class CarStats:
    """Caractéristiques propres à un modèle de voiture.
 
    Attributs :
        engine_accel : accélération du moteur en marche avant (px/s²).
        reverse_accel : accélération en marche arrière (px/s²).
        brake_decel : décélération de freinage (px/s²).
        max_reverse_speed : vitesse maximale en marche arrière (px/s).
        max_steer : angle de braquage maximal des roues (rad).
        steer_speed : vitesse de rotation du volant (rad/s).
        wheelbase : empattement, distance entre les essieux (px).
        air_drag : coefficient de traînée aérodynamique (1/px).
        rolling_resistance : coefficient de résistance au roulement (1/s).
    """
    engine_accel: float = 320.0
    reverse_accel: float = 200.0
    brake_decel: float = 700.0
    max_reverse_speed: float = 130.0
    max_steer: float = math.radians(30)
    steer_speed: float = math.radians(200)
    wheelbase: float = 40.0
    air_drag: float = 0.0016
    rolling_resistance: float = 0.35
 
 
# Vitesse en dessous de laquelle on considère que la voiture est arrêtée.
STOP_SPEED = 2.0
# Accélération supplémentaire donnée par un boost (px/s²).
BOOST_ACCEL = 600.0
 
 
class Car:
    """Voiture pilotée par un joueur.
 
    La voiture garde un vecteur vitesse (vx, vy) dans le repère de l'écran,
    indépendant de son orientation. Quand elle tourne, la vitesse ne suit pas
    automatiquement : il apparaît une composante latérale, que les pneus
    annulent s'ils ont assez d'adhérence. Sinon la voiture dérape.
 
    Utilisation à chaque frame :
        1. le contrôleur appelle accelerate(), brake(), turn_left(),
           turn_right() selon les touches enfoncées ;
        2. le modèle appelle update(dt, surface).
    """
 
    def __init__(self, start_col: int, start_row: int, angle: float = 0.0,
                 stats: CarStats | None = None,
                 color: tuple[int, int, int] = (220, 30, 30)):
        """Place la voiture au centre de la case (start_col, start_row).
 
        Args:
            start_col: colonne de la case de départ.
            start_row: ligne de la case de départ.
            angle: orientation initiale (rad, sens trigonométrique).
            stats: caractéristiques du modèle de voiture.
            color: couleur de la carrosserie.
        """
        self.x: float = start_col * TILE_SIZE + TILE_SIZE / 2
        self.y: float = start_row * TILE_SIZE + TILE_SIZE / 2
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.angle: float = angle
        self.steer: float = 0.0
        self.stats = stats if stats is not None else CarStats()
 
        self.drifting: bool = False
        self.boost_timer: float = 0.0
 
        # Pièges posés par les blocs spéciaux, levés au prochain checkpoint
        # ou par un bloc de réinitialisation.
        self.steering_locked: bool = False
        self.brakes_locked: bool = False
        self.engine_cut: bool = False
 
        # Commandes de la frame en cours : +1, 0 ou -1.
        self.throttle_input: int = 0
        self.steer_input: int = 0
 
        self.color = color
        self.sprite = self.build_sprite()
 
    # ------------------------------------------------------------------
    # Commandes (appelées par le contrôleur)
    # ------------------------------------------------------------------
 
    def accelerate(self) -> None:
        """Demande une accélération longitudinale positive."""
        self.throttle_input = 1
 
    def brake(self) -> None:
        """Demande une accélération longitudinale négative (frein/recul)."""
        self.throttle_input = -1
 
    def turn_left(self) -> None:
        """Demande d'augmenter l'angle de braquage."""
        self.steer_input = 1
 
    def turn_right(self) -> None:
        """Demande de diminuer l'angle de braquage."""
        self.steer_input = -1
 
    # ------------------------------------------------------------------
    # Effets externes (appelés par les blocs et les terrains)
    # ------------------------------------------------------------------
 
    def boost(self, duration: float = 1.0) -> None:
        """Active un boost pendant `duration` secondes."""
        self.boost_timer = max(self.boost_timer, duration)
 
    def clear_status_effects(self) -> None:
        """Lève tous les pièges (direction, freins, moteur)."""
        self.steering_locked = False
        self.brakes_locked = False
        self.engine_cut = False
 
    def reset_to(self, x: float, y: float, angle: float) -> None:
        """Téléporte la voiture à l'arrêt (utilisé pour le vide)."""
        self.x, self.y, self.angle = x, y, angle
        self.vx = self.vy = 0.0
        self.steer = 0.0
        self.drifting = False
        self.boost_timer = 0.0
        self.clear_status_effects()
 
    # ------------------------------------------------------------------
    # Grandeurs utiles
    # ------------------------------------------------------------------
 
    def forward_vector(self) -> tuple[float, float]:
        """Vecteur unitaire dans la direction du nez de la voiture."""
        return math.cos(self.angle), -math.sin(self.angle)
 
    def left_vector(self) -> tuple[float, float]:
        """Vecteur unitaire perpendiculaire, vers la gauche de la voiture."""
        return -math.sin(self.angle), -math.cos(self.angle)
 
    def speed(self) -> float:
        """Norme de la vitesse (px/s)."""
        return math.hypot(self.vx, self.vy)
 
    def local_velocity(self) -> tuple[float, float]:
        """Vitesse exprimée dans le repère de la voiture.
 
        Returns:
            (v_long, v_lat) : composante vers l'avant et vers la gauche.
        """
        fx, fy = self.forward_vector()
        lx, ly = self.left_vector()
        return (self.vx * fx + self.vy * fy, self.vx * lx + self.vy * ly)
 
    def set_local_velocity(self, v_long: float, v_lat: float) -> None:
        """Reconstruit (vx, vy) à partir des composantes avant et latérale."""
        fx, fy = self.forward_vector()
        lx, ly = self.left_vector()
        self.vx = v_long * fx + v_lat * lx
        self.vy = v_long * fy + v_lat * ly
 
    # ------------------------------------------------------------------
    # Mise à jour physique
    # ------------------------------------------------------------------
 
    def update(self, dt: float,
               surface: SurfaceProperties | None = None) -> None:
        """Fait avancer la simulation de `dt` secondes.
 
        Args:
            dt: pas de temps (s).
            surface: propriétés du terrain sous la voiture. Tout objet ayant
                les attributs grip, slide_friction et traction convient.
        """
        if surface is None:
            surface = DEFAULT_SURFACE
        self._apply_status_effects()
 
        self._update_steering(dt)
        self._update_heading(dt)
        v_long, v_lat = self.local_velocity()
        v_long = self._longitudinal(v_long, dt, surface)
        v_lat = self._lateral(v_lat, dt, surface)
        self.set_local_velocity(v_long, v_lat)
        self._apply_drag(dt)
 
        self.x += self.vx * dt
        self.y += self.vy * dt
 
        self.boost_timer = max(0.0, self.boost_timer - dt)
        self.throttle_input = 0
        self.steer_input = 0
 
    def _apply_status_effects(self) -> None:
        """Annule les commandes bloquées par un piège."""
        if self.steering_locked:
            self.steer_input = 0
        if self.brakes_locked and self.throttle_input == -1:
            self.throttle_input = 0
        if self.engine_cut and self.throttle_input == 1:
            self.throttle_input = 0
 
    def _update_steering(self, dt: float) -> None:
        """Tourne le volant vers la commande, ou le recentre sans commande."""
        step = self.stats.steer_speed * dt
        if self.steer_input != 0:
            target = self.steer_input * self.stats.max_steer
        else:
            target = 0.0
        if self.steer < target:
            self.steer = min(self.steer + step, target)
        else:
            self.steer = max(self.steer - step, target)
 
    def _update_heading(self, dt: float) -> None:
        """Fait pivoter la voiture (modèle bicyclette).
 
        Vitesse de rotation : omega = v_long * tan(steer) / empattement.
        v_long est négatif en marche arrière, donc la voiture tourne dans
        l'autre sens, comme une vraie voiture.
        """
        v_long, _ = self.local_velocity()
        omega = v_long * math.tan(self.steer) / self.stats.wheelbase
        self.angle += omega * dt
 
    def _longitudinal(self, v_long: float, dt: float,
                      surface: SurfaceProperties) -> float:
        """Applique moteur, frein et marche arrière sur la vitesse avant."""
        s = self.stats
        accel = 0.0
 
        if self.throttle_input == 1:
            if v_long < -STOP_SPEED:
                accel = s.brake_decel          # freine une marche arrière
            else:
                accel = s.engine_accel
        elif self.throttle_input == -1:
            if v_long > STOP_SPEED:
                accel = -s.brake_decel         # freine une marche avant
            else:
                accel = -s.reverse_accel       # recule
 
        accel *= surface.traction
        if self.boost_timer > 0:
            accel += BOOST_ACCEL
 
        # Résistance au roulement : n'agit que dans le sens de roulement
        # des roues, donc seulement sur la vitesse longitudinale.
        accel -= s.rolling_resistance * v_long
 
        new_v = v_long + accel * dt
 
        # Un freinage ne doit pas faire repartir dans l'autre sens
        # au cours de la même frame.
        if self.throttle_input != 0 and accel * v_long < 0 \
                and new_v * v_long < 0:
            new_v = 0.0
 
        return max(new_v, -s.max_reverse_speed)
 
    def _lateral(self, v_lat: float, dt: float,
                 surface: SurfaceProperties) -> float:
        """Décide entre adhérence et dérapage, et traite la vitesse latérale.
 
        Pour annuler v_lat en une frame, les pneus doivent fournir une
        accélération |v_lat| / dt. Si c'est possible (inférieur au grip),
        la voiture adhère : v_lat = 0. Sinon elle dérape, et seul le
        frottement de glissement, plus faible, réduit v_lat.
        """
        needed = abs(v_lat) / dt
        if needed <= surface.grip:
            self.drifting = False
            return 0.0
 
        self.drifting = True
        reduction = surface.slide_friction * dt
        if abs(v_lat) <= reduction:
            return 0.0
        return v_lat - math.copysign(reduction, v_lat)
 
    def _apply_drag(self, dt: float) -> None:
        """Frottement de l'air, quadratique, opposé à la vitesse."""
        v = self.speed()
        if v < STOP_SPEED and self.throttle_input == 0:
            self.vx = self.vy = 0.0
            return
        if v == 0:
            return
        decel = self.stats.air_drag * v * v
        factor = max(0.0, 1.0 - decel * dt / v)
        self.vx *= factor
        self.vy *= factor
 
    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------
 
    def build_sprite(self) -> pygame.Surface:
        """Dessine la voiture orientée vers la droite (angle = 0)."""
        surf = pygame.Surface((CAR_HEIGHT, CAR_WIDTH), pygame.SRCALPHA)
        pygame.draw.rect(surf, self.color, (0, 0, CAR_HEIGHT, CAR_WIDTH),
                         border_radius=6)
        # Pare-brise à l'avant pour voir dans quel sens la voiture regarde.
        pygame.draw.rect(surf, (200, 230, 255),
                         (CAR_HEIGHT - 16, 4, 8, CAR_WIDTH - 8),
                         border_radius=2)
        return surf
 
    def get_rotated_sprite(self) -> tuple[pygame.Surface, pygame.Rect]:
        """Renvoie le sprite tourné selon l'angle et son rectangle centré."""
        rotated = pygame.transform.rotate(self.sprite,
                                          math.degrees(self.angle))
        rect = rotated.get_rect(center=(int(self.x), int(self.y)))
        return rotated, rect
 
