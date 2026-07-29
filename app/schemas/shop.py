from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.common import ORMModel
from app.schemas.movies import MovieResponse


class CartAddRequest(BaseModel):
    movie_id: int


class CartItemResponse(ORMModel):
    id: int
    added_at: datetime
    movie: MovieResponse


class OrderItemResponse(ORMModel):
    id: int
    movie_id: int
    price_at_order: Decimal
    movie: MovieResponse


class OrderResponse(ORMModel):
    id: int
    status: str
    total_amount: Decimal
    created_at: datetime
    items: list[OrderItemResponse]


class CheckoutResponse(BaseModel):
    payment_id: int
    checkout_url: str
    status: str
