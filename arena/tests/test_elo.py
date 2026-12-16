from pytest import approx

from arena.elo import (
    K_FACTOR,
    START_RATING,
    expected_score,
    match_score,
    update_ratings,
)


def test_contract_constants():
    assert START_RATING == 1200
    assert K_FACTOR == 32


def test_equal_ratings_expect_half():
    assert expected_score(1200, 1200) == approx(0.5)


def test_400_point_gap_expects_ten_to_one():
    assert expected_score(1600, 1200) == approx(10 / 11)
    assert expected_score(1200, 1600) == approx(1 / 11)


def test_match_score_uses_sign_of_net_chips():
    assert match_score(500) == 1.0
    assert match_score(1) == 1.0
    assert match_score(-3) == 0.0
    assert match_score(0) == 0.5


def test_win_between_equals_moves_half_k():
    assert update_ratings(1200, 1200, 250) == (approx(1216), approx(1184))


def test_loss_between_equals_moves_half_k():
    assert update_ratings(1200, 1200, -250) == (approx(1184), approx(1216))


def test_draw_between_equals_changes_nothing():
    assert update_ratings(1200, 1200, 0) == (approx(1200), approx(1200))


def test_draw_pulls_ratings_together():
    high, low = update_ratings(1400, 1200, 0)
    assert high < 1400
    assert low > 1200


def test_upset_moves_more_than_expected_win():
    favourite_win, _ = update_ratings(1400, 1200, 100)
    underdog_win, _ = update_ratings(1200, 1400, 100)
    assert underdog_win - 1200 > favourite_win - 1400


def test_ratings_are_zero_sum():
    new_a, new_b = update_ratings(1350, 1180, 75)
    assert new_a + new_b == approx(1350 + 1180)
