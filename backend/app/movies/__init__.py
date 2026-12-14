"""Movie data: TMDB source plus a MongoDB cache.

Other backend code should import from here, e.g.::

    from app.movies import get_movie_pool, get_movies
"""

from app.movies.repository import get_genres, get_movie, get_movie_pool, get_movies

__all__ = ["get_genres", "get_movie", "get_movie_pool", "get_movies"]
