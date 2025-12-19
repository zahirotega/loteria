from django.core.management.base import BaseCommand
from django.utils.text import slugify

from game.models import DeckCard

# Lotería Mexicana (54) usando EXACTAMENTE los nombres de archivo como aparecen:
# "<numero><espacio>nombre-min.jpg" (excepto la 6 que viene con guion: "6-la sirena-min.jpg")
DEFAULT_DECK = [
    (1,  "El gallo",        "1 el gallo-min.jpg"),
    (2,  "El diablito",     "2 el diablito-min.jpg"),
    (3,  "La dama",         "3 la dama-min.jpg"),
    (4,  "El catrín",       "4 el catrin-min.jpg"),
    (5,  "El paraguas",     "5 el paraguas-min.jpg"),
    (6,  "La sirena",       "6-la sirena-min.jpg"),
    (7,  "La escalera",     "7 la escalera-min.jpg"),
    (8,  "La botella",      "8 la botella-min.jpg"),
    (9,  "El barril",       "9 barril-min.jpg"),
    (10, "El árbol",        "10 arbol-min.jpg"),
    (11, "El melón",        "11 melon-min.jpg"),
    (12, "El valiente",     "12 el valiente-min.jpg"),
    (13, "El gorrito",      "13 el gorrito-min.jpg"),
    (14, "La muerte",       "14 la muerte-min.jpg"),
    (15, "La pera",         "15 la pera-min.jpg"),
    (16, "La bandera",      "16 la bandera-min.jpg"),
    (17, "El bandolón",     "17 el bandolon-min.jpg"),
    (18, "El violonchelo",  "18 el violoncello-min.jpg"),
    (19, "La garza",        "19 la garza-min.jpg"),
    (20, "El pájaro",       "20 el pajaro-min.jpg"),
    (21, "La mano",         "21 la mano-min.jpg"),
    (22, "La bota",         "22 la bota-min.jpg"),
    (23, "La luna",         "23 la luna-min.jpg"),
    (24, "El cotorro",      "24 el cotorro-min.jpg"),
    (25, "El borracho",     "25 el borracho-min.jpg"),
    (26, "El negrito",      "26 el negrito-min.jpg"),
    (27, "El corazón",      "27 el corazon-min.jpg"),
    (28, "La sandía",       "28 la sandia-min.jpg"),
    (29, "El tambor",       "29 el tambor-min.jpg"),
    (30, "El camarón",      "30 el camaron-min.jpg"),
    (31, "Las jaras",       "31 las jaras-min.jpg"),
    (32, "El músico",       "32 el musico-min.jpg"),
    (33, "La araña",        "33 la arana-min.jpg"),
    (34, "El soldado",      "34 el soldado-min.jpg"),
    (35, "La estrella",     "35 la estrella-min.jpg"),
    (36, "El cazo",         "36 el cazo-min.jpg"),
    (37, "El mundo",        "37 el mundo-min.jpg"),
    (38, "El apache",       "38 el apache-min.jpg"),
    (39, "El nopal",        "39 el nopal-min.jpg"),
    (40, "El alacrán",      "40 el alacran-min.jpg"),
    (41, "La rosa",         "41 la rosa-min.jpg"),
    (42, "La calavera",     "42 la calavera-min.jpg"),
    (43, "La campana",      "43 la campana-min.jpg"),
    (44, "El cantarito",    "44 el cantarito-min.jpg"),
    (45, "El venado",       "45 el venado-min.jpg"),
    (46, "El sol",          "46 el sol-min.jpg"),
    (47, "La corona",       "47 la corona-min.jpg"),
    (48, "La chalupa",      "48 la chalupa-min.jpg"),
    (49, "El pino",         "49 el pino-min.jpg"),
    (50, "El pescado",      "50 el pescado-min.jpg"),
    (51, "La palma",        "51 la palma-min.jpg"),
    (52, "La maceta",       "52 la maceta-min.jpg"),
    (53, "El arpa",         "53 el arpa-min.jpg"),
    (54, "La rana",         "54 la rana-min.jpg"),
]

BASE_PATH = "game/deck/"


class Command(BaseCommand):
    help = "Crea/actualiza el mazo default de lotería"

    def handle(self, *args, **options):
        for order, name, filename in DEFAULT_DECK:
            slug = slugify(name)
            DeckCard.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "default_image_path": f"{BASE_PATH}{filename}",
                    "order": order,
                },
            )
        self.stdout.write(self.style.SUCCESS("Deck seeded/updated."))
