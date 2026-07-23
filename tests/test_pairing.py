import random
from typing import Any

from app.models import NameRating, Person
from app.pairing import PairSelector


def rating(
    name_id: int,
    score: float = 1500,
    comparisons: int = 0,
    person: Person = Person.ALISTAIR,
) -> NameRating:
    return NameRating(
        name_id=name_id,
        person=person,
        rating=score,
        comparison_count=comparisons,
    )


class LastChoiceRandom:
    def choice(self, sequence: list[Any]) -> Any:
        return sequence[-1]

    def random(self) -> float:
        return 0


def test_always_returns_two_different_names_for_active_person() -> None:
    selector = PairSelector(rng=random.Random(1))

    first, second = selector.select(
        [rating(1), rating(2), rating(3, person=Person.SOPHIE)], Person.ALISTAIR
    )

    assert first != second
    assert {first, second} == {1, 2}


def test_under_sampled_name_is_selected_first() -> None:
    selector = PairSelector(random_pair_probability=1, rng=random.Random(1))

    first, _ = selector.select(
        [rating(1, comparisons=0), rating(2, comparisons=3), rating(3, comparisons=4)],
        Person.ALISTAIR,
    )

    assert first == 1


def test_prefers_similar_opponent() -> None:
    selector = PairSelector(
        similarity_window=100,
        random_pair_probability=0,
        rng=random.Random(1),
    )

    pair = selector.select(
        [rating(1, 1500), rating(2, 1540, comparisons=1), rating(3, 1900, comparisons=1)],
        Person.ALISTAIR,
    )

    assert pair == (1, 2)


def test_broad_pairing_can_select_outside_similarity_window() -> None:
    selector = PairSelector(
        similarity_window=10,
        random_pair_probability=1,
        rng=LastChoiceRandom(),  # type: ignore[arg-type]
    )

    first, second = selector.select(
        [rating(1, 1500), rating(2, 1505, comparisons=1), rating(3, 1900, comparisons=1)],
        Person.ALISTAIR,
    )

    assert first == 1
    assert second == 3


def test_recent_names_are_deprioritized() -> None:
    selector = PairSelector(recent_name_cooldown=1, rng=random.Random(1))
    ratings = [rating(name_id) for name_id in range(1, 5)]

    first_pair = selector.select(ratings, Person.ALISTAIR)
    second_pair = selector.select(ratings, Person.ALISTAIR)

    assert set(first_pair).isdisjoint(second_pair)


def test_previously_seen_pair_remains_eligible() -> None:
    selector = PairSelector(recent_name_cooldown=2, rng=random.Random(1))
    ratings = [rating(1), rating(2)]

    assert set(selector.select(ratings, Person.ALISTAIR)) == {1, 2}
    assert set(selector.select(ratings, Person.ALISTAIR)) == {1, 2}
