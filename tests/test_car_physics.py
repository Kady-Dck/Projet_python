"""Tests de la physique de la voiture, sans ouvrir de fenêtre.
 
Lancer depuis la racine du projet : python -m unittest discover tests
"""
 
import math
import os
import unittest
 
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
 
from model.car import Car, SurfaceProperties  # noqa: E402
 
DT = 1 / 60
ROAD = SurfaceProperties(grip=1100, slide_friction=900, traction=1.0)
GRASS = SurfaceProperties(grip=650, slide_friction=700, traction=0.7)
DIRT = SurfaceProperties(grip=450, slide_friction=400, traction=0.6)
ICE = SurfaceProperties(grip=120, slide_friction=40, traction=0.3)
 
 
def run(car, seconds, surface=ROAD, throttle=0, steer=0):
    """Simule `seconds` secondes en maintenant les commandes données."""
    for _ in range(round(seconds / DT)):
        if throttle == 1:
            car.accelerate()
        elif throttle == -1:
            car.brake()
        if steer == 1:
            car.turn_left()
        elif steer == -1:
            car.turn_right()
        car.update(DT, surface)
 
 
def drift_ratio(surface):
    """Proportion de frames en dérapage dans un virage à pleine vitesse."""
    car = Car(0, 0)
    run(car, 3, surface, throttle=1)
    frames = drifts = 0
    for _ in range(90):
        car.accelerate()
        car.turn_left()
        car.update(DT, surface)
        frames += 1
        drifts += car.drifting
    return drifts / frames
 
 
class TestCar(unittest.TestCase):
 
    def test_accelerates_forward_to_finite_top_speed(self):
        car = Car(0, 0)                      # regarde vers la droite
        run(car, 10, throttle=1)
        self.assertGreater(car.vx, 200)
        self.assertAlmostEqual(car.vy, 0, places=6)
        top = car.speed()
        run(car, 2, throttle=1)
        self.assertAlmostEqual(car.speed(), top, delta=1)
 
    def test_coasting_slows_down_and_stops(self):
        car = Car(0, 0)
        run(car, 2, throttle=1)
        run(car, 30)
        self.assertEqual(car.speed(), 0)
 
    def test_brake_stops_then_reverses(self):
        car = Car(0, 0)
        run(car, 2, throttle=1)
        run(car, 0.6, throttle=-1)
        self.assertLess(car.speed(), 50)
        run(car, 3, throttle=-1)
        v_long, _ = car.local_velocity()
        self.assertLess(v_long, 0)
        self.assertLessEqual(abs(v_long), car.stats.max_reverse_speed + 1e-6)
 
    def test_left_turn_is_counterclockwise(self):
        car = Car(0, 0)
        run(car, 1, throttle=1)
        run(car, 0.2, throttle=1, steer=1)
        self.assertGreater(car.angle, 0)
        self.assertLess(car.vy, 0)           # monte à l'écran
 
    def test_reverse_steering_is_inverted(self):
        car = Car(0, 0)
        run(car, 2, throttle=-1)
        run(car, 0.3, throttle=-1, steer=1)
        self.assertLess(car.angle, 0)
 
    def test_no_drift_on_road_at_low_speed(self):
        car = Car(0, 0)
        run(car, 0.3, throttle=1)
        run(car, 0.5, steer=1)
        self.assertFalse(car.drifting)
 
    def test_drift_propensity_by_terrain(self):
        road, grass, dirt, ice = (drift_ratio(s)
                                  for s in (ROAD, GRASS, DIRT, ICE))
        self.assertLess(road, grass)
        self.assertLessEqual(grass, dirt)
        self.assertGreater(ice, 0.9)
 
    def test_ice_keeps_sliding(self):
        car = Car(0, 0)
        car.vx, car.vy = 0.0, -200.0         # glisse de côté
        run(car, 0.5, ICE)
        self.assertGreater(car.speed(), 150)
        car2 = Car(0, 0)
        car2.vx, car2.vy = 0.0, -200.0
        run(car2, 0.5, ROAD)
        self.assertLess(car2.speed(), 20)
 
    def test_boost_increases_speed(self):
        a, b = Car(0, 0), Car(0, 0)
        b.boost(1.0)
        run(a, 1, throttle=1)
        run(b, 1, throttle=1)
        self.assertGreater(b.speed(), a.speed() + 50)
 
    def test_reset_to_stops_car(self):
        car = Car(0, 0)
        run(car, 1, throttle=1)
        car.reset_to(100, 200, math.pi)
        self.assertEqual((car.x, car.y, car.speed()), (100, 200, 0))
 
 
if __name__ == "__main__":
    unittest.main()
 
