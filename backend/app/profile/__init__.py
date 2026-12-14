"""User profiles: watched and seen movie history.

Session code should use these to keep watched movies out of new pools::

    from app.profile import get_excluded_ids, mark_seen

    pool = get_movie_pool(genres, exclude_ids=get_excluded_ids(account_id))
    mark_seen(account_id, [movie["tmdb_id"] for movie in pool])
"""

from app.profile.history import get_excluded_ids, mark_seen

__all__ = ["get_excluded_ids", "mark_seen"]
