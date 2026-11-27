import pygame


# Touches maintenues de chaque joueur. Z/W et Q/A pour AZERTY et QWERTY.
PLAYER_KEYS = [
    {
        "accelerate": (pygame.K_z, pygame.K_w),
        "brake": (pygame.K_s,),
        "left": (pygame.K_q, pygame.K_a),
        "right": (pygame.K_d,),
    },
    {
        "accelerate": (pygame.K_UP,),
        "brake": (pygame.K_DOWN,),
        "left": (pygame.K_LEFT,),
        "right": (pygame.K_RIGHT,),
    },
]


class InputHandler:
    """Lit l'état du clavier et le traduit en actions pour chaque joueur."""

    def get_inputs(self) -> list[dict[str, bool]]:
        """Renvoie, pour chaque joueur, un dictionnaire action -> touche enfoncée."""
        keys = pygame.key.get_pressed()
        return [
            {action: any(keys[key] for key in key_list)
             for action, key_list in mapping.items()}
            for mapping in PLAYER_KEYS
        ]
