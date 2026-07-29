from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_moderator
from app.db.session import get_db
from app.models import Movie, User
from app.schemas.movies import MovieCreate, MovieResponse, MovieUpdate

router = APIRouter(prefix="/movies", tags=["Movies"])


@router.get("", response_model=list[MovieResponse], summary="Browse, search, filter and sort movies")
def list_movies(
    search: str | None = Query(default=None, description="Search title, description, actor or director"),
    year: int | None = None,
    min_imdb: float | None = Query(default=None, ge=0, le=10),
    genre: str | None = None,
    sort_by: str = Query(default="name", pattern="^(name|year|imdb|price)$"),
    descending: bool = False,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(Movie)
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(or_(
            Movie.name.ilike(pattern), Movie.description.ilike(pattern),
            Movie.actors.ilike(pattern), Movie.director.ilike(pattern),
        ))
    if year is not None:
        stmt = stmt.where(Movie.year == year)
    if min_imdb is not None:
        stmt = stmt.where(Movie.imdb >= min_imdb)
    if genre:
        stmt = stmt.where(Movie.genre.ilike(genre))
    column = getattr(Movie, sort_by)
    stmt = stmt.order_by(column.desc() if descending else column.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt))


@router.get("/{movie_id}", response_model=MovieResponse, summary="Get movie details")
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


@router.post("", response_model=MovieResponse, status_code=201, summary="Create a movie")
def create_movie(
    payload: MovieCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_moderator),
):
    movie = Movie(**payload.model_dump())
    db.add(movie)
    db.commit()
    db.refresh(movie)
    return movie


@router.patch("/{movie_id}", response_model=MovieResponse, summary="Update a movie")
def update_movie(
    movie_id: int,
    payload: MovieUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_moderator),
):
    movie = db.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(movie, field, value)
    db.commit()
    db.refresh(movie)
    return movie


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a movie")
def delete_movie(
    movie_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_moderator),
):
    movie = db.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    db.delete(movie)
    db.commit()
