import random
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import CreateGameForm, JoinGameForm, ChooseNameForm, CustomCardForm
from .models import Game, DeckCard, Player, BoardCell, CustomCard


def home(request):
    join_form = JoinGameForm()
    return render(request, "game/home.html", {"join_form": join_form})


@login_required
def create_game(request):
    if request.method == "POST":
        form = CreateGameForm(request.POST)
        if form.is_valid():
            game = form.save(commit=False)
            game.creator = request.user
            game.code = Game.new_code()
            game.save()
            messages.success(request, f"Partida creada: {game.code}")
            return redirect("lobby", code=game.code)
    else:
        form = CreateGameForm()
    return render(request, "game/create_game.html", {"form": form})


def join_by_code(request):
    if request.method != "POST":
        return redirect("home")

    form = JoinGameForm(request.POST)
    if not form.is_valid():
        return redirect("home")

    code = form.cleaned_data["code"].upper().strip()
    game = Game.objects.filter(code=code).first()
    if not game:
        messages.error(request, "No encontré esa partida.")
        return redirect("home")

    return redirect("join_game", code=game.code)


def get_game_or_404(code: str) -> Game:
    game = Game.objects.filter(code=code.upper()).first()
    if not game:
        raise Http404("Partida no encontrada")
    return game


def lobby(request, code):
    game = get_game_or_404(code)
    is_creator = request.user.is_authenticated and request.user == game.creator
    share_link = request.build_absolute_uri(reverse("join_game", kwargs={"code": game.code}))
    return render(request, "game/lobby.html", {
        "game": game,
        "is_creator": is_creator,
        "share_link": share_link,
    })


@login_required
def start_game(request, code):
    game = get_game_or_404(code)
    if request.user != game.creator:
        raise Http404()

    if request.method == "POST":
        game.status = "running"
        game.save(update_fields=["status"])
        messages.success(request, "¡A jugar! Ya puedes cantar cartas.")
        return redirect("organizer", code=game.code)

    return redirect("lobby", code=game.code)


def ensure_session(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


@transaction.atomic
def join_game(request, code):
    game = get_game_or_404(code)
    if game.status == "ended":
        messages.error(request, "Esta partida ya terminó.")
        return redirect("home")

    ensure_session(request)

    if request.method == "POST":
        form = ChooseNameForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data["display_name"].strip()
            player = Player.objects.create(
                game=game,
                display_name=name,
                session_key=request.session.session_key,
            )
            build_board_for_player(player)
            request.session["player_id"] = player.id
            return redirect("player_board", code=game.code)
    else:
        form = ChooseNameForm()

    return render(request, "game/join_game.html", {"game": game, "form": form})


def current_player(request, game: Game) -> Player:
    pid = request.session.get("player_id")
    if not pid:
        return None
    return Player.objects.filter(id=pid, game=game).first()


def build_board_for_player(player: Player):
    deck = list(DeckCard.objects.order_by("order"))
    if len(deck) < 16:
        raise RuntimeError("Necesitas al menos 16 cartas en el mazo.")
    picks = random.sample(deck, 16)
    BoardCell.objects.bulk_create([
        BoardCell(player=player, pos=i, deck_card=picks[i]) for i in range(16)
    ])


def player_board(request, code):
    game = get_game_or_404(code)
    player = current_player(request, game)
    if not player:
        return redirect("join_game", code=game.code)

    cells = list(player.cells.select_related("deck_card").all())

    custom_map = {}
    if game.use_custom_images:
        for cc in CustomCard.objects.filter(
            game=game, deck_card__in=[c.deck_card for c in cells]
        ).select_related("deck_card"):
            custom_map[cc.deck_card_id] = cc

    return render(request, "game/player_board.html", {
        "game": game,
        "player": player,
        "cells": cells,
        "custom_map": custom_map,
    })


@login_required
def organizer(request, code):
    game = get_game_or_404(code)
    if request.user != game.creator:
        raise Http404()
    return render(request, "game/organizer.html", {"game": game})


@login_required
def custom_cards_list(request, code):
    game = get_game_or_404(code)
    if request.user != game.creator:
        raise Http404()

    deck = DeckCard.objects.order_by("order")
    existing = {cc.deck_card_id: cc for cc in CustomCard.objects.filter(game=game)}
    rows = [(card, existing.get(card.id)) for card in deck]
    return render(request, "game/custom_cards_list.html", {"game": game, "rows": rows})


@login_required
def edit_custom_card(request, code, slug):
    game = get_game_or_404(code)
    if request.user != game.creator:
        raise Http404()

    deck_card = get_object_or_404(DeckCard, slug=slug)
    cc, _ = CustomCard.objects.get_or_create(game=game, deck_card=deck_card)

    if request.method == "POST":
        form = CustomCardForm(request.POST, request.FILES, instance=cc)
        if form.is_valid():
            form.save()
            messages.success(request, "Carta personalizada guardada.")
            return redirect("custom_cards_list", code=game.code)
    else:
        form = CustomCardForm(instance=cc)

    return render(request, "game/edit_custom_card.html", {"game": game, "deck_card": deck_card, "form": form})
