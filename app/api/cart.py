from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import CartItem, Movie, OrderItem, OrderStatus, User
from app.schemas.shop import CartAddRequest, CartItemResponse

router = APIRouter(prefix="/cart", tags=["Shopping Cart"])


@router.get("", response_model=list[CartItemResponse], summary="View current user's cart")
def get_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(CartItem).where(CartItem.user_id == user.id)))


@router.post("/items", response_model=CartItemResponse, status_code=201, summary="Add a movie to cart")
def add_to_cart(
    payload: CartAddRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    movie = db.get(Movie, payload.movie_id)
    if not movie or not movie.is_available:
        raise HTTPException(status_code=404, detail="Movie unavailable")
    purchased = db.scalar(
        select(OrderItem.id).join(OrderItem.order).where(
            OrderItem.movie_id == movie.id,
            OrderItem.order.has(user_id=user.id, status=OrderStatus.PAID),
        )
    )
    if purchased:
        raise HTTPException(status_code=409, detail="Movie already purchased")
    exists = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.movie_id == movie.id))
    if exists:
        raise HTTPException(status_code=409, detail="Movie already in cart")
    item = CartItem(user_id=user.id, movie_id=movie.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/items/{movie_id}", status_code=204, summary="Remove a movie from cart")
def remove_from_cart(movie_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.movie_id == movie_id))
    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found")
    db.delete(item)
    db.commit()


@router.delete("", status_code=status.HTTP_204_NO_CONTENT, summary="Clear the cart")
def clear_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
