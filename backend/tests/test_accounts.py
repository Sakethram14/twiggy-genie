import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import code
from sqlalchemy import select, text

from app.db import transaction
from app.models import AccessToken, User
from app.services.accounts import MAX_LOGINS

EXAMPLE = {"diet": "veg", "allergens": ["peanuts"], "city": "Hyderabad", "budget": 500}


def new_account(client, **extra):
    body = {**EXAMPLE, "email": f"{uuid.uuid4().hex}@example.com", "password": "correct horse", "name": "Asha", **extra}
    return body, client.post("/api/auth/signup", json=body)


def test_eval_token_contract(client):
    response = client.post("/api/eval/token", json=EXAMPLE)
    assert response.status_code == 200
    assert list(response.json()) == ["token"]
    me = client.get("/api/me", headers={"Authorization": f"Bearer {response.json()['token']}"}).json()
    assert me["profile"]["diet"] == "veg"
    assert me["profile"]["allergens"] == ["peanut"]
    assert me["profile"]["city"] == "Hyderabad"
    assert me["profile"]["budget"] == 500


def test_eval_token_makes_a_fresh_user_each_time(person):
    first, second = person(), person()
    first.add("T100")
    assert first.token != second.token
    assert second.get("/cart").json()["items"] == []


@pytest.mark.parametrize("diet", ["veg", "nonveg", "jain", "eggetarian"])
def test_eval_token_supports_every_diet(client, diet):
    assert client.post("/api/eval/token", json={**EXAMPLE, "diet": diet}).status_code == 200


@pytest.mark.parametrize(
    "change",
    [
        {"diet": "keto"},
        {"city": "Atlantis"},
        {"city": None},
        {"budget": 0},
        {"budget": -5},
        {"budget": "lots"},
        {"allergens": ["sesame"]},
    ],
)
def test_eval_token_rejects_bad_profiles(client, change):
    assert client.post("/api/eval/token", json={**EXAMPLE, **change}).status_code == 422


def test_eval_token_city_is_required_but_budget_is_not(client):
    assert client.post("/api/eval/token", json={"diet": "veg", "allergens": []}).status_code == 422
    assert client.post("/api/eval/token", json={"diet": "veg", "city": "bangalore"}).status_code == 200


def test_signup_login_logout(client):
    body, response = new_account(client)
    assert response.status_code == 201
    login = client.post("/api/auth/login", json={"email": body["email"].upper(), "password": body["password"]})
    headers = {"Authorization": f"Bearer {login.json()['token']}"}
    assert client.get("/api/me", headers=headers).json()["name"] == "Asha"
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/me", headers=headers).status_code == 401


def test_signup_rejects_duplicates_and_weak_passwords(client):
    body, _ = new_account(client)
    assert code(client.post("/api/auth/signup", json=body)) == "EMAIL_TAKEN"
    _, weak = new_account(client, password="short")
    assert weak.status_code == 422
    assert "short" not in weak.text  # the rejected password is never echoed back


def test_wrong_password_and_unknown_email_look_the_same(client):
    body, _ = new_account(client)
    wrong = client.post("/api/auth/login", json={"email": body["email"], "password": "nope nope"})
    unknown = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "nope nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_login_is_throttled_per_account(client):
    body, _ = new_account(client)
    for _ in range(MAX_LOGINS):
        client.post("/api/auth/login", json={"email": body["email"], "password": "wrong"})
    blocked = client.post("/api/auth/login", json={"email": body["email"], "password": body["password"]})
    assert code(blocked) == "TOO_MANY_ATTEMPTS"


def test_secrets_are_stored_hashed(client):
    body, response = new_account(client)
    token = response.json()["token"]
    with transaction() as db:
        user = db.scalars(select(User).where(User.email == body["email"])).one()
        assert user.password_hash.startswith("$argon2id$")
        hashes = db.scalars(select(AccessToken.token_hash).where(AccessToken.user_id == user.id)).all()
    assert token not in hashes


def test_missing_bad_and_expired_tokens_are_rejected(client, person):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers={"Authorization": "Bearer nope"}).status_code == 401
    someone = person()
    latest = "(SELECT id FROM users ORDER BY created_at DESC LIMIT 1)"
    with transaction() as db:
        db.execute(text(f"UPDATE access_tokens SET expires_at = now() - interval '1 second' WHERE user_id = {latest}"))
    assert someone.get("/me").status_code == 401


def test_profile_update(client, person):
    someone = person(city="Pune")
    body = {"diet": "jain", "city": "Mumbai", "allergens": ["milk"], "address": "12 Hill Road", "budget": 299.5}
    me = client.put("/api/me/profile", headers=someone.headers, json=body).json()["profile"]
    assert me == {
        "diet": "jain",
        "city": "Mumbai",
        "allergens": ["dairy"],
        "budget": 299.5,
        "address": "12 Hill Road",
        "lat": 19.076,
        "lng": 72.8777,
        "use_order_history": True,
    }
    far = client.put("/api/me/profile", headers=someone.headers, json={**body, "lat": 28.6, "lng": 77.2})
    assert code(far) == "ADDRESS_OUTSIDE_CITY"


def test_a_guest_can_keep_their_account(client, person):
    guest = person(diet="veg", city="Pune")
    guest.add("T100")
    account = {"email": f"guest-{uuid.uuid4().hex}@example.com", "password": "long enough", "name": "Asha"}
    assert guest.post("/me/account", **account).json()["name"] == "Asha"
    login = client.post("/api/auth/login", json={k: account[k] for k in ("email", "password")})
    headers = {"Authorization": f"Bearer {login.json()['token']}"}
    assert client.get("/api/cart", headers=headers).json()["items"][0]["dish_id"] == "T100"
    assert code(guest.post("/me/account", **account)) == "ALREADY_REGISTERED"
    assert code(person().post("/me/account", **account)) == "EMAIL_TAKEN"


def test_two_sign_ups_with_one_email_at_once(client):
    """Only the database can settle this race. The loser gets a clear answer, not a crash."""
    body = {**EXAMPLE, "email": f"race-{uuid.uuid4().hex}@example.com", "password": "long enough", "name": "R"}
    with ThreadPoolExecutor(6) as pool:
        codes = sorted(r.status_code for r in pool.map(lambda _: client.post("/api/auth/signup", json=body), range(6)))
    assert codes[0] == 201 and set(codes[1:]) == {409}
