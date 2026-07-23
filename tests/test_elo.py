import pytest

from app.elo import combined_score, expected_score, updated_ratings


def test_equal_ratings_update_by_sixteen_points() -> None:
    winner, loser = updated_ratings(1500, 1500)

    assert winner == pytest.approx(1516)
    assert loser == pytest.approx(1484)


def test_rating_update_matches_expected_score_formula() -> None:
    winner, loser = updated_ratings(1600, 1400)

    assert winner == pytest.approx(1600 + 32 * (1 - expected_score(1600, 1400)))
    assert loser == pytest.approx(1400 - 32 * expected_score(1400, 1600))


def test_combined_score_is_arithmetic_mean() -> None:
    assert combined_score(1512, 1488) == 1500
