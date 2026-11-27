# Partie 3 — Objets, course et interface

## Fichiers de la partie 3

| Fichier | Rôle |
|---|---|
| `model/game_model.py` | Automate du jeu, liste des circuits (`CIRCUITS`) et des voitures (`CAR_MODELS`) |
| `model/race.py` | Une course : compte à rebours, murs, vide, tours, points de passage, blocs « ? » |
| `model/player.py` | Un joueur : sa voiture, ses tours, son objet, ses effets, son point de réapparition |
| `model/items.py` | Classe abstraite `Item` + Champignon, Banane, Bombe, Étoile, Carapace bleue, tirage par rareté |
| `model/hazards.py` | Classe abstraite `Hazard` + `BananaPeel`, `PlacedBomb` (objets posés sur la piste) |
| `view/game_view.py` | Tous les écrans et l'ATH |
| `controller/game_controller.py` | Boucle de jeu et touches selon l'état |
| `controller/input_handler.py` | Touches maintenues des 2 joueurs (J1 : ZQSD, J2 : flèches) — à valider par le membre 1 |
| `constants.py` | Seule modification : nouveaux états dans `GameState` |

## Ce que la partie 3 utilise du code existant (rien n'a été modifié dans ces fichiers)

- `Car(start_col, start_row, color=...)`, `accelerate()`, `brake()`, `turn_left()`, `turn_right()`,
  `update(dt, tile)`, `boost(duration)`, `reset_to(x, y, angle)`, attributs `x, y, vx, vy, angle, sprite`.
- `Circuit.from_layout(layout, laps)`, `DEFAULT_LAYOUT`, `SNOW_LAYOUT`, `start_positions`,
  `checkpoint_count`, `get_tile_at_pixel(x, y)`, `is_passable_at_pixel(x, y)`.
- Les classes `CheckpointTile` (et son `checkpoint_id`), `FinishTile`, `ItemBoxTile`, `VoidTile`.

## Points à connaître pour les autres membres

- **Tours, points de passage, objets et vide sont gérés par `Race`.** Les appels
  `hasattr(car, "reach_checkpoint")`, `"try_complete_lap"`, `"give_random_item"` et
  `"respawn_at_checkpoint"` dans `tile.py` ne servent donc plus : ne pas ajouter ces méthodes
  à `Car`, sinon les tours seraient comptés deux fois.
- **Nouvelles voitures (personnalisation)** : ajouter une ligne dans `CAR_MODELS`
  (`model/game_model.py`), par exemple `("Fusée", FastCar)`. Le constructeur doit accepter
  `color=...` (chaque joueur a sa couleur).
- **Nouveau circuit** : ajouter une ligne dans `CIRCUITS`, par exemple `("Désert", DESERT_LAYOUT, 3)`.
- **Conception des circuits** : le `C` en (8, 1) du circuit Classique est sur une route de
  2 cases de large ; on peut passer à côté et le tour ne compte alors jamais. Les cases `V`
  sont entourées de murs, donc inaccessibles.

## Automate du jeu

```mermaid
stateDiagram-v2
    [*] --> MENU
    MENU --> CIRCUIT_SELECT : Entrée sur « Jouer »
    MENU --> [*] : Entrée sur « Quitter » / Échap
    CIRCUIT_SELECT --> MENU : Échap
    CIRCUIT_SELECT --> CAR_SELECT : Entrée
    CAR_SELECT --> CIRCUIT_SELECT : Échap
    CAR_SELECT --> RACING : les deux joueurs ont validé
    RACING --> PAUSED : Échap
    PAUSED --> RACING : Échap / « Reprendre » / « Recommencer »
    PAUSED --> MENU : « Menu principal »
    RACING --> FINISHED : un joueur a fini ses tours
    FINISHED --> RACING : « Rejouer »
    FINISHED --> MENU : « Menu principal »
```
