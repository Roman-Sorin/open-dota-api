from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pytest

from webapp.recent_match_scope import (
    ALL_HEROES_SCOPE,
    SELECTED_HERO_SCOPE,
    load_recent_scope_matches,
    recent_scope_request_key,
)


class FakeCachedService:
    def __init__(self, matches: list[object]) -> None:
        self.matches = matches
        self.filters = []

    def get_cached_matches(self, filters):
        self.filters.append(filters)
        return self.matches


def _match(match_id: int, hero_id: int, start_time: int) -> object:
    return SimpleNamespace(match_id=match_id, hero_id=hero_id, start_time=start_time)


def test_recent_scope_uses_selected_hero_without_querying_store() -> None:
    selected = [_match(12, 42, 120)]
    service = FakeCachedService([_match(13, 99, 130), *selected])

    result = load_recent_scope_matches(
        service,
        player_id=123,
        scope=SELECTED_HERO_SCOPE,
        selected_hero_matches=selected,
        days=30,
        active_patches=[],
        active_start_date=None,
    )

    assert result is selected
    assert service.filters == []


def test_all_heroes_uses_cached_turbo_matches_and_sorts_newest_first() -> None:
    service = FakeCachedService([_match(12, 42, 120), _match(13, 99, 130)])

    result = load_recent_scope_matches(
        service,
        player_id=123,
        scope=ALL_HEROES_SCOPE,
        selected_hero_matches=[_match(12, 42, 120)],
        days=30,
        active_patches=["7.40"],
        active_start_date=date(2026, 3, 1),
    )

    assert [match.match_id for match in result] == [13, 12]
    assert len(service.filters) == 1
    assert service.filters[0].hero_id is None
    assert service.filters[0].game_mode == 23
    assert service.filters[0].days == 30
    assert service.filters[0].patch_names == ["7.40"]
    assert service.filters[0].start_date == date(2026, 3, 1)


def test_all_heroes_reuses_cached_patch_snapshot_when_patch_query_is_unavailable() -> None:
    service = FakeCachedService([])
    patch_matches = [_match(12, 42, 120), _match(13, 99, 130)]

    result = load_recent_scope_matches(
        service,
        player_id=123,
        scope=ALL_HEROES_SCOPE,
        selected_hero_matches=[],
        days=None,
        active_patches=["7.40"],
        active_start_date=None,
        patch_filtered_matches=patch_matches,
    )

    assert [match.match_id for match in result] == [13, 12]
    assert service.filters == []


def test_recent_scope_cache_keys_are_independent() -> None:
    snapshot = (123, 42, "dashboard-sync")
    selected_key = recent_scope_request_key(snapshot, SELECTED_HERO_SCOPE, 5)
    all_key = recent_scope_request_key(snapshot, ALL_HEROES_SCOPE, 5)

    assert selected_key != all_key
    assert recent_scope_request_key((*snapshot[:-1], "next-sync"), ALL_HEROES_SCOPE, 5) != all_key
    with pytest.raises(ValueError, match="Unknown recent match scope"):
        recent_scope_request_key(snapshot, "Invalid", 5)
