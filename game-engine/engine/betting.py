class BettingRound:
    def __init__(self, order, stacks, big_blind, bets=None):
        self.order = list(order)
        self.stacks = stacks
        self.bets = {player: 0 for player in self.order}
        self.bets.update(bets or {})
        self.current_bet = max(self.bets.values())
        self.min_raise = big_blind
        self.folded = set()
        self.to_act = [player for player in self.order if stacks[player] > 0]

    def remaining(self):
        return [player for player in self.order if player not in self.folded]

    def next_player(self):
        if len(self.remaining()) < 2 or not self.to_act:
            return None
        return self.to_act[0]

    def to_call(self, player):
        return min(self.current_bet - self.bets[player], self.stacks[player])

    def options(self, player):
        owed = self.to_call(player)
        all_in_to = self.bets[player] + self.stacks[player]
        others_can_act = any(
            p != player and p not in self.folded and self.stacks[p] > 0
            for p in self.order
        )
        can_raise = all_in_to > self.current_bet and others_can_act
        return {
            "to_call": owed,
            "can_check": owed == 0,
            "can_raise": can_raise,
            "min_raise_to": (
                min(self.current_bet + self.min_raise, all_in_to) if can_raise else 0
            ),
            "max_raise_to": all_in_to if can_raise else 0,
        }

    def act(self, player, action, raise_to=0):
        if player != self.next_player():
            raise ValueError(f"it is not {player}'s turn")
        owed = self.to_call(player)
        if action == "fold":
            self.folded.add(player)
            added = 0
        elif action == "check":
            if owed:
                raise ValueError("cannot check facing a bet")
            added = 0
        elif action == "call":
            if not owed:
                raise ValueError("nothing to call")
            added = self._pay(player, owed)
        elif action == "raise":
            return self._raise(player, raise_to)
        else:
            raise ValueError(f"unknown action: {action}")
        self.to_act.pop(0)
        return action, added

    def _raise(self, player, raise_to):
        all_in_to = self.bets[player] + self.stacks[player]
        raise_to = min(raise_to, all_in_to)
        if raise_to <= self.current_bet:
            raise ValueError("raise must be above the current bet")
        if raise_to < self.current_bet + self.min_raise and raise_to < all_in_to:
            raise ValueError(f"minimum raise is to {self.current_bet + self.min_raise}")
        name = "bet" if self.current_bet == 0 else "raise"
        self.min_raise = max(self.min_raise, raise_to - self.current_bet)
        self.current_bet = raise_to
        added = self._pay(player, raise_to - self.bets[player])
        seat = self.order.index(player)
        after = self.order[seat + 1 :] + self.order[:seat]
        self.to_act = [p for p in after if p not in self.folded and self.stacks[p] > 0]
        return name, added

    def _pay(self, player, amount):
        self.stacks[player] -= amount
        self.bets[player] += amount
        return amount
