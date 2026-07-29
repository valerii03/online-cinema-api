from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models import Order, OrderStatus, Payment, PaymentStatus, User
from app.schemas.shop import CheckoutResponse

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/orders/{order_id}/checkout", response_model=CheckoutResponse, summary="Create a Stripe checkout session")
def create_checkout(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != OrderStatus.PENDING:
        raise HTTPException(status_code=409, detail="Order is not payable")
    payment = db.scalar(select(Payment).where(Payment.order_id == order.id))
    if not payment:
        payment = Payment(user_id=user.id, order_id=order.id, amount=order.total_amount)
        db.add(payment)
        db.commit()
        db.refresh(payment)
    # Safe development fallback; replace with stripe.checkout.Session.create in production.
    checkout_url = f"https://checkout.stripe.test/session/{payment.id}"
    return CheckoutResponse(payment_id=payment.id, checkout_url=checkout_url, status=payment.status)


@router.post("/webhook", summary="Handle a payment provider webhook")
def payment_webhook(
    payment_id: int,
    event: str,
    x_webhook_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if settings.stripe_webhook_secret and x_webhook_secret != settings.stripe_webhook_secret:
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    order = db.get(Order, payment.order_id)
    if event == "payment_succeeded":
        payment.status = PaymentStatus.SUCCESSFUL
        order.status = OrderStatus.PAID
    elif event == "payment_canceled":
        payment.status = PaymentStatus.CANCELED
    else:
        raise HTTPException(status_code=400, detail="Unsupported event")
    db.commit()
    return {"payment_id": payment.id, "status": payment.status, "order_status": order.status}
