from engine.opponent import record_hand


def hand(*moves):
    return {"actions": [{"bot_id": bot, "action": action} for bot, action in moves]}


def test_counts_each_bots_actions():
    stats = record_hand({}, hand(("a", "small_blind"), ("b", "big_blind"), ("a", "raise"), ("b", "fold")))
    assert stats["a"]["raise"] == 1
    assert stats["b"]["fold"] == 1
    assert stats["b"]["call"] == 0


def test_counts_add_up_across_hands():
    stats = record_hand({}, hand(("a", "call")))
    stats = record_hand(stats, hand(("a", "call"), ("a", "bet")))
    assert stats["a"]["call"] == 2
    assert stats["a"]["bet"] == 1