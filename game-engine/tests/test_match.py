from engine import match
from engine.match import play_match
from engine.presets import PRESETS
from engine.validate import SLIDER_KEYS


def bots(count=2):
    return [
        {"id": preset["name"], "sliders": preset["sliders"]}
        for preset in PRESETS[:count]
    ]


def test_chips_balance_out():
    result = play_match(bots(3), 20, seed=1, trials=5)
    assert result["hands_played"] == 20
    assert [r["bot_id"] for r in result["results"]] == [
        "Rock",
        "Maniac",
        "Calling Station",
    ]
    assert sum(r["net_chips"] for r in result["results"]) == 0


def test_same_seed_same_match():
    assert play_match(bots(), 15, seed=4, trials=5) == play_match(
        bots(), 15, seed=4, trials=5
    )


def test_different_seeds_deal_different_hands():
    first = play_match(bots(), 15, seed=4, trials=5, history_sample=15)
    second = play_match(bots(), 15, seed=5, trials=5, history_sample=15)
    assert first["histories"] != second["histories"]


def test_button_moves_every_hand():
    result = play_match(bots(3), 6, seed=2, trials=5, history_sample=6)
    assert [h["button"] for h in result["histories"]] == [
        "Rock",
        "Maniac",
        "Calling Station",
    ] * 2


def test_history_sample_keeps_first_hands():
    result = play_match(bots(), 10, seed=3, trials=5, history_sample=4)
    assert [h["hand_no"] for h in result["histories"]] == [1, 2, 3, 4]


def test_no_histories_by_default():
    assert not play_match(bots(), 5, seed=3, trials=5)["histories"]


def test_hands_won_matches_winners():
    result = play_match(bots(), 10, seed=6, trials=5, history_sample=10)
    for row in result["results"]:
        won = sum(
            any(w["bot_id"] == row["bot_id"] for w in h["winners"])
            for h in result["histories"]
        )
        assert row["hands_won"] == won


def spy_on_decide(monkeypatch):
    used = []
    real_decide = match.decide

    def spy(view, sliders, rng, trials):
        used.append(sliders)
        return real_decide(view, sliders, rng, trials)

    monkeypatch.setattr(match, "decide", spy)
    return used


def test_calm_bots_keep_their_sliders(monkeypatch):
    used = spy_on_decide(monkeypatch)
    calm = {key: 0.5 for key in SLIDER_KEYS} | {"tilt": 0.0, "adapt": 0.0}
    play_match(
        [{"id": "a", "sliders": calm}, {"id": "b", "sliders": calm}],
        40,
        seed=8,
        trials=5,
    )
    assert all(sliders == calm for sliders in used)


def test_tilt_and_reads_shift_sliders(monkeypatch):
    used = spy_on_decide(monkeypatch)
    moody = {key: 0.5 for key in SLIDER_KEYS} | {"tilt": 1.0, "adapt": 1.0}
    play_match(
        [{"id": "a", "sliders": moody}, {"id": "b", "sliders": moody}],
        40,
        seed=8,
        trials=5,
    )
    assert any(sliders != moody for sliders in used)


def test_results_include_play_style():
    row = play_match(bots(), 20, seed=9, trials=5)["results"][0]
    assert set(row) == {
        "bot_id",
        "net_chips",
        "hands_won",
        "showdowns_won",
        "biggest_pot",
        "vpip",
        "pfr",
    }
    assert 0 <= row["vpip"] <= 1


def test_sliders_show_up_in_play_style():
    result = play_match(bots(), 60, seed=10, trials=5)
    rock, maniac = result["results"]
    assert maniac["vpip"] > rock["vpip"]
