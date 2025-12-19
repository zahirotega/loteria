from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("join/", views.join_by_code, name="join_by_code"),

    path("create/", views.create_game, name="create_game"),  # <-- ESTA LÍNEA

    path("g/<str:code>/", views.lobby, name="lobby"),
    path("g/<str:code>/join/", views.join_game, name="join_game"),
    path("g/<str:code>/board/", views.player_board, name="player_board"),

    path("g/<str:code>/start/", views.start_game, name="start_game"),
    path("g/<str:code>/organizer/", views.organizer, name="organizer"),

    path("g/<str:code>/cards/", views.custom_cards_list, name="custom_cards_list"),
    path("g/<str:code>/cards/<slug:slug>/", views.edit_custom_card, name="edit_custom_card"),
]
