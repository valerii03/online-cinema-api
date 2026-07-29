from app.db.session import SessionLocal
from app.models import User
from tests.conftest import login


def test_registration_activation_and_login(client):
    response = client.post("/api/v1/auth/register", json={"email": "new@example.com", "password": "Strong123"})
    assert response.status_code == 201
    with SessionLocal() as db:
        token = db.query(User).filter_by(email="new@example.com").one().activation_token
    assert client.post("/api/v1/auth/activate", json={"token": token}).status_code == 200
    login_response = client.post("/api/v1/auth/login", json={"email": "new@example.com", "password": "Strong123"})
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()


def test_duplicate_registration(client):
    payload = {"email": "same@example.com", "password": "Strong123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_movie_search(client, movie):
    response = client.get("/api/v1/movies?search=Nolan&min_imdb=8&sort_by=year")
    assert response.status_code == 200
    assert response.json()[0]["name"] == "Interstellar"


def test_moderator_can_create_movie(client, moderator):
    headers = login(client, "mod@example.com")
    payload = {"name":"Dune","year":2021,"duration":155,"imdb":8.0,
               "description":"A large-scale science fiction epic.","price":"12.50",
               "genre":"Sci-Fi","director":"Denis Villeneuve","actors":"Timothee Chalamet"}
    response = client.post("/api/v1/movies", json=payload, headers=headers)
    assert response.status_code == 201


def test_cart_order_payment_flow(client, active_user, movie):
    headers = login(client, "user@example.com")
    assert client.post("/api/v1/cart/items", json={"movie_id": movie}, headers=headers).status_code == 201
    order = client.post("/api/v1/orders", headers=headers)
    assert order.status_code == 201
    order_id = order.json()["id"]
    checkout = client.post(f"/api/v1/payments/orders/{order_id}/checkout", headers=headers)
    assert checkout.status_code == 200
    payment_id = checkout.json()["payment_id"]
    webhook = client.post(f"/api/v1/payments/webhook?payment_id={payment_id}&event=payment_succeeded")
    assert webhook.status_code == 200
    assert webhook.json()["order_status"] == "paid"


def test_duplicate_cart_item_rejected(client, active_user, movie):
    headers = login(client, "user@example.com")
    assert client.post("/api/v1/cart/items", json={"movie_id": movie}, headers=headers).status_code == 201
    assert client.post("/api/v1/cart/items", json={"movie_id": movie}, headers=headers).status_code == 409


def test_empty_cart_order_rejected(client, active_user):
    headers = login(client, "user@example.com")
    assert client.post("/api/v1/orders", headers=headers).status_code == 400


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_refresh_logout_and_me(client, active_user):
    tokens = client.post("/api/v1/auth/login", json={"email":"user@example.com","password":"Strong123"}).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    new_headers = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}
    assert client.post("/api/v1/auth/logout", headers=new_headers).status_code == 204
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refreshed.json()["refresh_token"]}).status_code == 401


def test_cart_list_remove_and_clear(client, active_user, movie):
    headers = login(client, "user@example.com")
    client.post("/api/v1/cart/items", json={"movie_id": movie}, headers=headers)
    assert len(client.get("/api/v1/cart", headers=headers).json()) == 1
    assert client.delete(f"/api/v1/cart/items/{movie}", headers=headers).status_code == 204
    assert client.delete("/api/v1/cart", headers=headers).status_code == 204


def test_movie_permissions_update_delete(client, active_user, moderator, movie):
    user_headers = login(client, "user@example.com")
    assert client.post("/api/v1/movies", json={
        "name":"X","year":2020,"duration":90,"imdb":5,"description":"A sufficiently long description.",
        "price":"1.00","genre":"Drama","director":"D","actors":"A"
    }, headers=user_headers).status_code == 403
    mod_headers = login(client, "mod@example.com")
    assert client.patch(f"/api/v1/movies/{movie}", json={"imdb": 9.0}, headers=mod_headers).json()["imdb"] == 9.0
    assert client.get(f"/api/v1/movies/{movie}").status_code == 200
    assert client.delete(f"/api/v1/movies/{movie}", headers=mod_headers).status_code == 204
    assert client.get(f"/api/v1/movies/{movie}").status_code == 404


def test_cancel_order(client, active_user, movie):
    headers = login(client, "user@example.com")
    client.post("/api/v1/cart/items", json={"movie_id": movie}, headers=headers)
    order = client.post("/api/v1/orders", headers=headers).json()
    canceled = client.post(f"/api/v1/orders/{order['id']}/cancel", headers=headers)
    assert canceled.status_code == 200
    assert canceled.json()["status"] == "canceled"
    assert len(client.get("/api/v1/orders", headers=headers).json()) == 1
