import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class DeckCard(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    default_image_path = models.CharField(max_length=255, blank=True)  # static path
    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Game(models.Model):
    STATUS_CHOICES = [
        ("lobby", "Lobby"),
        ("running", "Running"),
        ("ended", "Ended"),
    ]

    DIFFICULTY_CHOICES = [
        ("easy", "Fácil (con ayuda)"),
        ("hard", "Difícil (sin ayuda)"),
    ]

    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=120, default="Mi Lotería")
    code = models.CharField(max_length=10, unique=True, db_index=True)

    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default="easy")
    use_custom_images = models.BooleanField(default=False)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="lobby")
    created_at = models.DateTimeField(default=timezone.now)

    # IDs de DeckCard ya cantadas
    called = models.JSONField(default=list, blank=True)
    current_card_id = models.IntegerField(null=True, blank=True)

    # Para controlar revisión de lotería
    checking = models.BooleanField(default=False)

    # Ganador (si existe)
    winner_player = models.ForeignKey(
        "Player",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="wins",
    )

    def __str__(self):
        return f"{self.title} ({self.code})"

    @staticmethod
    def new_code():
        return uuid.uuid4().hex[:8].upper()


class CustomCard(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="custom_cards")
    deck_card = models.ForeignKey(DeckCard, on_delete=models.CASCADE)
    friend_name = models.CharField(max_length=80, blank=True)
    image = models.ImageField(upload_to="custom_cards/", blank=True, null=True)

    class Meta:
        unique_together = ("game", "deck_card")


class Player(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="players")
    display_name = models.CharField(max_length=40)
    joined_at = models.DateTimeField(default=timezone.now)

    # Para identificar sin login
    session_key = models.CharField(max_length=64, blank=True, db_index=True)

    eliminated = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.display_name} @ {self.game.code}"


class BoardCell(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="cells")
    pos = models.PositiveIntegerField()  # 0..15
    deck_card = models.ForeignKey(DeckCard, on_delete=models.PROTECT)

    class Meta:
        unique_together = ("player", "pos")
        ordering = ["pos"]


class PlayerMark(models.Model):
    """
    Marca (frijolito) del jugador. Guardamos la marca en servidor
    para poder validar "¡Lotería!" de verdad.
    """
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="marks")
    deck_card = models.ForeignKey(DeckCard, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("player", "deck_card")
