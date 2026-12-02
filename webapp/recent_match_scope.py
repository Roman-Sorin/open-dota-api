from __future__ import annotations

from datetime import date

from models.dtos import MatchSummary, QueryFilters


SELECTED_HERO_SCOPE = "Selected Hero"
ALL_HEROES_SCOPE = "All Heroes"
RECENT_MATCH_SCOPES = (SELECTED_HERO_SCOPE, ALL_HEROES_SCOPE)


def recent_scope_request_key(hero_snapshot_key: tuple[object, ...], scope: str, schema_version: int) -> tuple[object, ...]:
    if scope not in RECENT_MATCH_SCOPES:
        raise ValueError(f"Unknown recent match scope: {scope}")
    return (*hero_snapshot_key, scope, schema_version)


def load_recent_scope_matches(
    service: object,
    *,
    player_id: int,
    scope: str,
    selected_hero_matches: list[MatchSummary],
    days: int | None,
    active_patches: list[str],
    active_start_date: date | None,
    patch_filtered_matches: list[MatchSummary] | None = None,
) -> list[MatchSummary]:
    if scope == SELECTED_HERO_SCOPE:
        return selected_hero_matches
    if scope != ALL_HEROES_SCOPE:
        raise ValueError(f"Unknown recent match scope: {scope}")
    if patch_filtered_matches is not None:
        matches = patch_filtered_matches
    else:
        matches = service.get_cached_matches(
            QueryFilters(
                player_id=player_id,
                game_mode=23,
                game_mode_name="Turbo",
                days=days,
                start_date=active_start_date,
                patch_names=active_patches,
            )
        )
    return sorted(matches, key=lambda match: int(match.start_time), reverse=True)
