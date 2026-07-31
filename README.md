# Online Cinema API

FastAPI MVP implementing eight project features:

1. User registration and account activation.
2. JWT login, refresh and logout.
3. Movies CRUD for moderators.
4. Movie search, filtering, sorting and pagination.
5. Shopping cart management.
6. Order creation, history and cancellation.
7. Payment checkout and webhook processing.
8. Swagger/OpenAPI documentation and automated coverage.

## Run locally

```bash
cp .env.example .env
poetry install
poetry run uvicorn app.main:app --reload
```

Swagger: `http://127.0.0.1:8000/docs`  
ReDoc: `http://127.0.0.1:8000/redoc`

## Run with Docker

```bash
docker compose up --build
```

## Tests and coverage

```bash
poetry run pytest
poetry run pytest --cov=app --cov-report=html
open htmlcov/index.html
```

The configured minimum coverage is 80%.

## Authentication flow

1. `POST /api/v1/auth/register` with `email` and a password containing uppercase, lowercase and numeric characters.
2. In development, inspect `users.activation_token` and call `POST /api/v1/auth/activate` with `{ "token": "..." }`. A production implementation should send this token by email.
3. `POST /api/v1/auth/login` returns access and refresh tokens.
4. Pass `Authorization: Bearer <access_token>` to protected routes.
5. Use `POST /api/v1/auth/refresh` to rotate tokens.
6. Use `POST /api/v1/auth/logout` to revoke the stored refresh token.

## Custom endpoints

### Browse movies

`GET /api/v1/movies`

Parameters:
- `search`: searches title, description, actor and director.
- `year`: exact release year.
- `min_imdb`: minimum IMDb score from 0 to 10.
- `genre`: genre filter.
- `sort_by`: `name`, `year`, `imdb` or `price`.
- `descending`: reverse sorting.
- `skip`, `limit`: pagination controls.

### Add a movie to cart

`POST /api/v1/cart/items`

```json
{"movie_id": 1}
```

The action rejects unavailable, already purchased or duplicate movies.

### Create order

`POST /api/v1/orders`

Creates one pending order from all currently valid cart items, snapshots each movie price, calculates the total and clears the cart.

### Checkout

`POST /api/v1/payments/orders/{order_id}/checkout`

Returns a development checkout URL. Replace the marked fallback with `stripe.checkout.Session.create` and validate the official Stripe signature in production.

### Payment webhook

`POST /api/v1/payments/webhook?payment_id=1&event=payment_succeeded`

Supported events are `payment_succeeded` and `payment_canceled`. A successful event marks both payment and order as successful/paid.

## Git branches

Create one branch per task:

```bash
git checkout -b feature/user-registration
git checkout -b feature/jwt-authentication
git checkout -b feature/movies-crud
git checkout -b feature/movie-search-filter
git checkout -b feature/shopping-cart
git checkout -b feature/orders
git checkout -b feature/stripe-payments
git checkout -b feature/documentation
```

Suggested commit style:

```text
feat(auth): add user registration endpoint
test(auth): cover duplicate email validation
feat(movies): add catalog filtering and sorting
docs(api): document cart and order actions
```

## GitHub protection

In repository Settings → Branches, protect `main` and `develop`:
- require a pull request,
- require at least two approving reviews,
- dismiss stale approvals,
- require CI status checks,
- require conversation resolution,
- disable direct pushes.
