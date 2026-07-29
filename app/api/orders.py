from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import CartItem, Order, OrderItem, OrderStatus, User
from app.schemas.shop import OrderResponse

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=201, summary="Create an order from the cart")
def create_order(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cart_items = list(db.scalars(select(CartItem).where(CartItem.user_id == user.id)))
    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")
    valid_items = [item for item in cart_items if item.movie.is_available]
    if not valid_items:
        raise HTTPException(status_code=400, detail="No purchasable movies in cart")
    total = sum((item.movie.price for item in valid_items), start=Decimal("0"))
    order = Order(user_id=user.id, total_amount=total)
    db.add(order)
    db.flush()
    for item in valid_items:
        db.add(OrderItem(order_id=order.id, movie_id=item.movie_id, price_at_order=item.movie.price))
        db.delete(item)
    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=list[OrderResponse], summary="List current user's orders")
def list_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())))


@router.post("/{order_id}/cancel", response_model=OrderResponse, summary="Cancel a pending order")
def cancel_order(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != OrderStatus.PENDING:
        raise HTTPException(status_code=409, detail="Only pending orders can be canceled")
    order.status = OrderStatus.CANCELED
    db.commit()
    db.refresh(order)
    return order
