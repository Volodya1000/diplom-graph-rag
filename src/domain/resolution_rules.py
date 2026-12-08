"""Правила сопоставления извлечённых сущностей."""

from collections.abc import Collection

import Levenshtein

from src.domain.models.extraction import RawExtractedEntity
from src.domain.models.nodes import InstanceNode

_DEFAULT_NO_VECTOR_MERGE_TYPES = frozenset({"date", "event", "дата", "событие"})


class EntityResolutionMatcher:
    def __init__(
        self,
        levenshtein_threshold: float = 0.85,
        strict_name_threshold: float = 0.95,
        no_vector_merge_types: Collection[str] = _DEFAULT_NO_VECTOR_MERGE_TYPES,
    ):
        self.levenshtein_threshold = levenshtein_threshold
        self.strict_name_threshold = strict_name_threshold
        self._no_vector_merge_types = frozenset(name.strip().lower() for name in no_vector_merge_types)

    def allows_fuzzy_match(self, class_name: str) -> bool:
        return class_name.strip().lower() not in self._no_vector_merge_types

    @staticmethod
    def _name_similarity(a: str, b: str) -> float:
        a_clean = a.strip().lower()
        b_clean = b.strip().lower()
        if not a_clean or not b_clean:
            return 0.0
        dist = Levenshtein.distance(a_clean, b_clean)
        max_len = max(len(a_clean), len(b_clean))
        return 1.0 - (dist / max_len)

    def find_best_match(
        self,
        target: RawExtractedEntity,
        candidates: list[InstanceNode],
    ) -> str | None:
        target_name = target.name.strip().lower()
        target_type = target.type.strip().lower()
        allow_fuzzy = self.allows_fuzzy_match(target_type)

        best_id: str | None = None
        best_score: float = 0.0

        for cand in candidates:
            cand_name = cand.name.strip().lower()
            cand_type = cand.class_name.strip().lower()

            if target_name == cand_name:
                return cand.instance_id
            if not allow_fuzzy or not self.allows_fuzzy_match(cand_type):
                continue

            sim = self._name_similarity(target_name, cand_name)

            # Правило 2: Очень высокий Левенштейн
            if sim >= self.strict_name_threshold:
                if sim > best_score:
                    best_score = sim
                    best_id = cand.instance_id
                continue

            # Правило 3: Высокий Левенштейн + совпадение типа
            if sim >= self.levenshtein_threshold and target_type == cand_type and sim > best_score:
                best_score = sim
                best_id = cand.instance_id

        return best_id
