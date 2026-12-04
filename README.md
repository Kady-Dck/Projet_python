# Jeu de course 2D

Jeu de course de voitures en 2D pour deux joueurs sur un même clavier, inspiré
de Mario Kart et de Trackmania. Projet de programmation orientée objet en
Python (pygame), organisé selon le patron Modèle-Vue-Contrôleur.

## Installation

Python 3.10 ou plus récent est nécessaire.

```bash
git clone https://github.com/Kady-Dck/Projet_python.git
cd Projet_python
python -m pip install -r requirements.txt
```

## Lancer le jeu

```bash
python main.py
```

Sous Windows, si `python` n'est pas reconnu : `py -m pip install -r requirements.txt` puis `py main.py`.

## Lancer les tests

```bash
python -m unittest discover tests
```

## Commandes

| Action | Joueur 1 | Joueur 2 |
|---|---|---|
| Accélérer | Z (ou W) | Flèche haut |
| Freiner / reculer | S | Flèche bas |
| Tourner à gauche | Q (ou A) | Flèche gauche |
| Tourner à droite | D | Flèche droite |
| Utiliser un objet | Espace | Entrée |

Menus : flèches haut/bas (ou Z/S) pour choisir, Entrée pour valider, Échap pour
revenir. Pendant la course, Échap met le jeu en pause. Au choix des voitures,
chaque joueur valide avec sa touche d'objet.

## Circuits

Un circuit est une grille de cases décrite par des caractères (`model/circuit.py`).

| Caractère | Case | Effet |
|---|---|---|
| `.` | Route | bonne adhérence et bonne traction |
| `G` | Herbe | dérapage facile, traction moyenne |
| `D` | Terre | dérapage très facile, traction moyenne |
| `I` | Glace | dérape presque toujours, très peu de frottement |
| `V` | Vide | retour au dernier point de passage, à l'arrêt |
| `#` | Mur | infranchissable |
| `1`, `2` | Départ | position de départ de chaque joueur |
| `C` | Point de passage | à franchir avant la ligne d'arrivée |
| `F` | Arrivée | compte un tour si tous les points de passage sont franchis |
| `B` | Boost | accélération temporaire |
| `?` | Objet | donne un objet aléatoire |
| `S`, `X`, `M` | Pièges | direction bloquée, freins bloqués, moteur coupé |
| `R` | Réinitialisation | annule les pièges (un point de passage aussi) |
| `~` | Flaque d'huile | fait glisser et ralentit |

## Organisation du code

```
main.py                     point d'entrée
constants.py                constantes et états du jeu
model/                      données et règles (aucun affichage, aucune touche)
    car.py                  physique de la voiture
    tile.py                 terrains et blocs
    circuit.py              grille du circuit et plans des circuits
    race.py                 déroulement d'une course (tours, vide, objets)
    player.py               un joueur : voiture, tours, objet, effets
    items.py, hazards.py    objets et objets posés sur la piste
    game_model.py           automate des écrans du jeu
view/game_view.py           affichage avec pygame
controller/                 boucle de jeu et lecture du clavier
tests/                      tests de la physique, sans fenêtre
docs/                       interfaces et automate du jeu
```

### Physique de la voiture (`model/car.py`)

La voiture garde un vecteur vitesse indépendant de son orientation. À chaque
frame, la vitesse est décomposée dans le repère de la voiture :

- composante longitudinale : moteur, frein, marche arrière (multipliés par la
  traction du terrain) et résistance au roulement ;
- composante latérale : si les pneus peuvent l'annuler (accélération nécessaire
  inférieure au `grip` du terrain), la voiture adhère ; sinon elle dérape et
  seul le frottement de glissement (`slide_friction`) la réduit.

La rotation suit un modèle bicyclette (`omega = v * tan(braquage) / empattement`),
ce qui inverse naturellement la direction en marche arrière. Un frottement de
l'air quadratique limite la vitesse maximale.

## Répartition du travail

- Membre 1 — Ilona Thomadjé : physique de la voiture (`model/car.py`, `tests/`)
- Membre 2 — Kady Dicko : circuit, terrains et blocs (`model/tile.py`, `model/circuit.py`)
- Membre 3 — Loyal Precieux Moutsita Moutch : menus, boucle de contrôle à 2 joueurs, affichage, course et
  objets (`controller/`, `view/`, `model/game_model.py`, `model/race.py`,
  `model/player.py`, `model/items.py`, `model/hazards.py`)

## Déclaration d'utilisation de l'IA

<!-- Chaque membre complète sa ligne : cocher ce qui s'applique. -->

| Usage | Membre 1 | Membre 2 | Membre 3 |
|---|---|---|---|
| Traduire ou expliquer le sujet | oui | oui | oui |
| Aide à la conception | oui | oui | oui |
| Écriture du code | oui | oui | oui |
| Débogage | oui | oui | oui |
| Commentaires et docstrings | oui | oui | oui |
| Diagramme de classes UML | non | non | non |

Membre 1 : un assistant IA (Claude) a été utilisé pour expliquer le sujet,
proposer le modèle physique de la voiture, écrire une première version de
`model/car.py` et de ses tests, déboguer, et aider à mettre en place le dépôt.
Le code a ensuite été relu et testé.

Membre 2 : un assistant IA (Gemini) a été utilisé pour expliquer le sujet,
concevoir les classes de cases et de circuit (`Tile` et ses sous-classes,
`Circuit`), écrire une première version de `model/tile.py` et
`model/circuit.py`, déboguer, et rédiger les commentaires et docstrings.
Le code a ensuite été relu et testé.

Membre 3 : un assistant IA (Claude) a été utilisé pour expliquer le sujet,
concevoir la partie 3 (automate des menus, classes `Race`, `Player`, `Item`
et `Hazard`), écrire une première version de `model/game_model.py`,
`model/race.py`, `model/player.py`, `model/items.py`, `model/hazards.py`,
`view/game_view.py`, `controller/game_controller.py` et
`controller/input_handler.py`, intégrer ce code à celui de l'équipe, le
tester, et aider à l'utilisation de GitHub. Le code a ensuite été relu et testé.
