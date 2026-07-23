import random
from collections import deque

from app.models import NameRating, Person


class PairSelectionError(RuntimeError):
    pass


class PairSelector:
    def __init__(
        self,
        similarity_window: float = 150.0,
        random_pair_probability: float = 0.15,
        recent_name_cooldown: int = 2,
        rng: random.Random | None = None,
    ) -> None:
        self.similarity_window = similarity_window
        self.random_pair_probability = random_pair_probability
        self.rng = rng or random.Random()
        self._recent: dict[Person, deque[tuple[int, int]]] = {
            person: deque(maxlen=recent_name_cooldown) for person in Person
        }

    def select(self, ratings: list[NameRating], person: Person) -> tuple[int, int]:
        eligible = [rating for rating in ratings if rating.person == person]
        if len(eligible) < 2:
            raise PairSelectionError("At least two names are required to select a comparison")

        recent_ids = {name_id for pair in self._recent[person] for name_id in pair}
        cooled = [rating for rating in eligible if rating.name_id not in recent_ids]
        pool = cooled if len(cooled) >= 2 else eligible

        fewest_comparisons = min(rating.comparison_count for rating in pool)
        first_pool = [rating for rating in pool if rating.comparison_count == fewest_comparisons]
        first = self.rng.choice(first_pool)

        opponents = [rating for rating in pool if rating.name_id != first.name_id]
        use_broad_pairing = self.rng.random() < self.random_pair_probability
        if not use_broad_pairing:
            nearby = [
                rating
                for rating in opponents
                if abs(rating.rating - first.rating) <= self.similarity_window
            ]
            if nearby:
                opponents = nearby

        second = self.rng.choice(opponents)
        pair = (first.name_id, second.name_id)
        self._recent[person].append(pair)
        return pair
