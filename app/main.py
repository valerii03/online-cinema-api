from fastapi import FastAPI

from app.api import auth, cart, movies, orders, payments
from app.core.config import settings
from app.db.session import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=(
        "Online Cinema MVP. Use `/auth/register`, activate the account, login, "
        "then pass `Authorization: Bearer <access_token>` to protected endpoints."
    ),
)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(movies.router, prefix="/api/v1")
app.include_router(cart.router, prefix="/api/v1")
app.include_router(orders.router, prefix="/api/v1")
app.include_router(payments.router, prefix="/api/v1")


@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}
