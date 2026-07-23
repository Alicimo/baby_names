def expected_score(rating: float, opponent_rating: float) -> float:
    return 1 / (1 + 10 ** ((opponent_rating - rating) / 400))


def updated_ratings(
    winner_rating: float,
    loser_rating: float,
    k_factor: float = 32.0,
) -> tuple[float, float]:
    winner_expected = expected_score(winner_rating, loser_rating)
    loser_expected = expected_score(loser_rating, winner_rating)
    return (
        winner_rating + k_factor * (1 - winner_expected),
        loser_rating + k_factor * (0 - loser_expected),
    )


def combined_score(alistair_rating: float, sophie_rating: float) -> float:
    return (alistair_rating + sophie_rating) / 2
