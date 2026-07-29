from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class MovieCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    year: int = Field(ge=1888, le=2100)
    duration: int = Field(gt=0, le=1000)
    imdb: float = Field(ge=0, le=10)
    description: str = Field(min_length=10)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    genre: str
    director: str
    actors: str = ""
    is_available: bool = True


class MovieUpdate(BaseModel):
    name: str | None = None
    year: int | None = Field(default=None, ge=1888, le=2100)
    duration: int | None = Field(default=None, gt=0, le=1000)
    imdb: float | None = Field(default=None, ge=0, le=10)
    description: str | None = None
    price: Decimal | None = Field(default=None, gt=0)
    genre: str | None = None
    director: str | None = None
    actors: str | None = None
    is_available: bool | None = None


class MovieResponse(ORMModel):
    id: int
    name: str
    year: int
    duration: int
    imdb: float
    description: str
    price: Decimal
    genre: str
    director: str
    actors: str
    is_available: bool
