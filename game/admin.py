from django.contrib import admin
from .models import DeckCard, Game, CustomCard, Player, BoardCell

@admin.register(DeckCard)
class DeckCardAdmin(admin.ModelAdmin):
    list_display = ("order", "name", "slug", "default_image_path")
    search_fields = ("name", "slug")
    ordering = ("order",)

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "creator", "status", "use_custom_images", "created_at")
    search_fields = ("code", "title", "creator__username")

admin.site.register(CustomCard)
admin.site.register(Player)
admin.site.register(BoardCell)
