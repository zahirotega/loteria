import asyncio
import json
import random

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Game, DeckCard, CustomCard, Player, BoardCell, PlayerMark


class GameConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.code = self.scope["url_route"]["kwargs"]["code"].upper()
        self.group_name = f"game_{self.code}"

        self.game = await sync_to_async(Game.objects.filter(code=self.code).first)()
        if not self.game:
            await self.close()
            return

        user = self.scope.get("user")
        self.is_organizer = bool(user and user.is_authenticated and user.id == self.game.creator_id)

        self.player = None
        if not self.is_organizer:
            session = self.scope.get("session")
            pid = session.get("player_id") if session else None
            if pid:
                self.player = await sync_to_async(Player.objects.filter(id=pid, game=self.game).first)()

        await self.channel_layer.group_add(self.group_name, self.channel_name)

        # Grupo personal del jugador (para respuestas privadas)
        self.player_group = None
        if self.player:
            self.player_group = f"player_{self.player.id}"
            await self.channel_layer.group_add(self.player_group, self.channel_name)

        await self.accept()

        # Estado general
        state = await self.get_state()
        await self.send_json({"type": "state", **state})

        # Estado privado del jugador: marcas + eliminado
        if self.player:
            marks = await sync_to_async(list)(
                PlayerMark.objects.filter(player=self.player).values_list("deck_card_id", flat=True)
            )
            await self.send_json({
                "type": "player_state",
                "marks": marks,
                "eliminated": self.player.eliminated,
            })

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        if self.player_group:
            await self.channel_layer.group_discard(self.player_group, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        data = json.loads(text_data or "{}")
        action = data.get("action")

        if action == "next_card":
            if not self.is_organizer:
                return
            payload = await self.next_card()
            if payload:
                await self.channel_layer.group_send(self.group_name, {
                    "type": "broadcast",
                    "payload": {"type": "card_called", **payload}
                })

        elif action == "reset_game":
            if not self.is_organizer:
                return
            await self.reset_game()
            state = await self.get_state()
            await self.channel_layer.group_send(self.group_name, {
                "type": "broadcast",
                "payload": {"type": "state", **state}
            })

        elif action == "toggle_mark":
            if not self.player:
                return
            card_id = int(data.get("card_id", 0) or 0)
            res = await self.toggle_mark(card_id)
            if res is not None:
                await self.send_json({"type": "mark_toggled", **res})

        elif action == "claim_loteria":
            if not self.player:
                return
            await self.claim_loteria()

    async def broadcast(self, event):
        await self.send_json(event["payload"])

    async def send_json(self, obj):
        await self.send(text_data=json.dumps(obj))

    @sync_to_async
    def get_state(self):
        game = Game.objects.get(code=self.code)
        current = None
        if game.current_card_id:
            current = self.card_payload(game, game.current_card_id)
        return {
            "status": game.status,
            "called": game.called,
            "current": current,
            "use_custom_images": game.use_custom_images,
            "difficulty": game.difficulty,
            "winner_name": (game.winner_player.display_name if game.winner_player else None),
            "checking": game.checking,
        }

    def card_payload(self, game: Game, card_id: int):
        card = DeckCard.objects.get(id=card_id)
        payload = {
            "id": card.id,
            "name": card.name,
            "slug": card.slug,
            "default_image_path": card.default_image_path,
        }
        if game.use_custom_images:
            cc = CustomCard.objects.filter(game=game, deck_card=card).first()
            if cc and cc.image:
                payload["custom_image_url"] = cc.image.url
            if cc and cc.friend_name:
                payload["friend_name"] = cc.friend_name
        return payload

    @sync_to_async
    def next_card(self):
        game = Game.objects.select_for_update().get(code=self.code)
        if game.status != "running":
            game.status = "running"

        deck_ids = list(DeckCard.objects.values_list("id", flat=True))
        remaining = [i for i in deck_ids if i not in game.called]

        if not remaining:
            game.status = "ended"
            game.save(update_fields=["status"])
            return {"ended": True}

        nxt = random.choice(remaining)
        game.called.append(nxt)
        game.current_card_id = nxt
        game.save(update_fields=["called", "current_card_id", "status"])

        payload = self.card_payload(game, nxt)
        payload["called"] = game.called
        payload["status"] = game.status
        payload["difficulty"] = game.difficulty
        return payload

    @sync_to_async
    def reset_game(self):
        game = Game.objects.get(code=self.code)
        game.called = []
        game.current_card_id = None
        game.status = "lobby"
        game.checking = False
        game.winner_player = None
        game.save(update_fields=["called", "current_card_id", "status", "checking", "winner_player"])

        Player.objects.filter(game=game).update(eliminated=False)
        PlayerMark.objects.filter(player__game=game).delete()

    @sync_to_async
    def toggle_mark(self, card_id: int):
        game = Game.objects.get(code=self.code)
        player = Player.objects.get(id=self.player.id, game=game)

        if player.eliminated:
            return {"card_id": card_id, "marked": False, "eliminated": True}

        # Solo permitir marcar cartas que estén en su tablero
        board_ids = set(BoardCell.objects.filter(player=player).values_list("deck_card_id", flat=True))
        if card_id not in board_ids:
            return None

        existing = PlayerMark.objects.filter(player=player, deck_card_id=card_id).first()
        if existing:
            existing.delete()
            marked = False
        else:
            PlayerMark.objects.create(player=player, deck_card_id=card_id)
            marked = True

        return {"card_id": card_id, "marked": marked, "eliminated": False}

    async def claim_loteria(self):
        # si ya está eliminado
        player = self.player
        if player.eliminated:
            await self.send_json({"type": "loteria_self_result", "result": "eliminated"})
            return

        ok = await self.begin_checking()
        if not ok:
            await self.send_json({"type": "loteria_self_result", "result": "busy"})
            return

        # Avisar a todos que alguien gritó lotería
        await self.channel_layer.group_send(self.group_name, {
            "type": "broadcast",
            "payload": {"type": "loteria_claimed", "player_name": player.display_name}
        })

        # Espera linda 3 segundos
        await asyncio.sleep(3)

        result = await self.evaluate_claim()

        # Resultado a todos
        if result["result"] == "win":
            await self.channel_layer.group_send(self.group_name, {
                "type": "broadcast",
                "payload": {
                    "type": "loteria_result",
                    "result": "win",
                    "player_name": player.display_name
                }
            })
        else:
            await self.channel_layer.group_send(self.group_name, {
                "type": "broadcast",
                "payload": {
                    "type": "loteria_result",
                    "result": "false",
                    "player_name": player.display_name
                }
            })

        # Resultado privado al que gritó
        await self.channel_layer.group_send(self.player_group, {
            "type": "broadcast",
            "payload": {"type": "loteria_self_result", **result}
        })

    @sync_to_async
    def begin_checking(self):
        game = Game.objects.select_for_update().get(code=self.code)
        if game.checking or game.status == "ended":
            return False
        game.checking = True
        game.save(update_fields=["checking"])
        return True

    @sync_to_async
    def evaluate_claim(self):
        game = Game.objects.select_for_update().get(code=self.code)
        player = Player.objects.select_for_update().get(id=self.player.id, game=game)

        # Si ya terminó el juego, ya no aplica
        if game.status == "ended":
            game.checking = False
            game.save(update_fields=["checking"])
            return {"result": "ended", "eliminated": True}

        board_ids = list(BoardCell.objects.filter(player=player).values_list("deck_card_id", flat=True))
        marked_ids = list(PlayerMark.objects.filter(player=player).values_list("deck_card_id", flat=True))

        board_set = set(board_ids)
        marked_set = set(marked_ids)

        missing = board_set - marked_set
        if missing:
            # Le faltan cartas marcadas
            player.eliminated = True
            player.save(update_fields=["eliminated"])

            game.checking = False
            game.save(update_fields=["checking"])

            return {
                "result": "missing",
                "eliminated": True,
                "message": "Te faltan cartas por marcar. ❌",
            }

        not_called = board_set - set(game.called)
        if not_called:
            # Marcó todo pero gritó antes de que salieran todas => trampa
            player.eliminated = True
            player.save(update_fields=["eliminated"])

            game.checking = False
            game.save(update_fields=["checking"])

            return {
                "result": "cheat",
                "eliminated": True,
                "message": "Gritaste antes de tiempo. Eso cuenta como trampa. ❌",
            }

        # Ganó de verdad
        game.status = "ended"
        game.winner_player = player
        game.checking = False
        game.save(update_fields=["status", "winner_player", "checking"])

        return {
            "result": "win",
            "eliminated": False,
            "message": "¡LOTERÍA real! 🎉",
        }
