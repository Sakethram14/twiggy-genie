"""Users, profiles and bearer tokens."""

import hashlib
import secrets
import uuid
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app import geo
from app.config import get_settings
from app.errors import DomainError
from app.guardrails import normalize_allergens, normalize_diet
from app.models import AccessToken, Cart, LoginAttempt, Profile, User, utcnow
from app.money import to_paise, to_rupees
from app.schemas import AccountIn, MeOut, ProfileIn, ProfileOut, SignupIn
from app.services.taste import usual_cuisines

MAX_LOGINS = 10
LOGIN_WINDOW = timedelta(minutes=5)

_hasher = PasswordHasher()
# Checked when the email is unknown, so both kinds of failed login take the same time.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def _apply_profile(profile: Profile, data: ProfileIn) -> Profile:
    city = geo.normalize_city(data.city)
    pin = geo.check_pin(city, data.lat, data.lng)
    profile.city = city
    profile.address = data.address or f"{city} city centre"
    profile.lat, profile.lng = pin.lat, pin.lng
    profile.diet = normalize_diet(data.diet)
    profile.allergens = normalize_allergens(data.allergens)
    profile.budget_paise = to_paise(data.budget) if data.budget is not None else None
    profile.use_order_history = data.use_order_history
    return profile


def _create_user(db: Session, user: User, data: ProfileIn) -> User:
    profile = _apply_profile(Profile(), data)  # validates before anything is written
    db.add(user)
    db.flush()
    profile.user_id = user.id
    db.add_all([profile, Cart(user_id=user.id, version=0)])
    db.flush()
    return user


def _require_free_email(db: Session, email: str) -> None:
    if db.scalar(select(User.id).where(User.email == email)):
        raise DomainError("EMAIL_TAKEN", "An account with this email already exists. Log in instead.")


def signup(db: Session, data: SignupIn) -> User:
    _require_free_email(db, data.email)
    user = User(email=data.email, name=data.name, password_hash=_hasher.hash(data.password))
    return _create_user(db, user, data)


def keep_guest(db: Session, user_id: uuid.UUID, data: AccountIn) -> None:
    """Give a guest a login. The cart, orders and preferences stay, because the user stays the same."""
    user = db.scalars(select(User).where(User.id == user_id).with_for_update()).one()
    if user.email is not None:
        raise DomainError("ALREADY_REGISTERED", "This account already has an email.")
    _require_free_email(db, data.email)
    user.email, user.name, user.password_hash = data.email, data.name, _hasher.hash(data.password)


def create_eval_user(db: Session, data: ProfileIn) -> User:
    return _create_user(db, User(email=None, name="Evaluation user", password_hash=None), data)


def record_login_attempt(db: Session, email: str) -> None:
    """At most MAX_LOGINS attempts per account and window. Keyed by email, not by address, so using many
    addresses does not help a guesser."""
    now = utcnow()
    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email, LoginAttempt.at < now - LOGIN_WINDOW))
    recent = db.scalar(select(func.count()).select_from(LoginAttempt).where(LoginAttempt.email == email)) or 0
    if recent >= MAX_LOGINS:
        raise DomainError("TOO_MANY_ATTEMPTS", "Too many attempts. Wait a few minutes and try again.", 429)
    db.add(LoginAttempt(email=email, at=now))


def login(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    try:
        _hasher.verify(user.password_hash if user and user.password_hash else _DUMMY_HASH, password)
    except VerifyMismatchError:
        user = None
    if user is None:
        raise DomainError("BAD_CREDENTIALS", "Email or password is wrong.", 401)
    return user


def _hash_token(token: str) -> str:
    # The token is 256 random bits, so a plain fast hash is enough; there is nothing to brute-force.
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(db: Session, user_id: uuid.UUID, label: str) -> str:
    token = "twg_" + secrets.token_urlsafe(32)
    expires = utcnow() + timedelta(days=get_settings().token_ttl_days)
    db.add(AccessToken(token_hash=_hash_token(token), user_id=user_id, label=label, expires_at=expires))
    return token


def user_id_for_token(db: Session, token: str) -> uuid.UUID | None:
    return db.scalar(
        select(AccessToken.user_id).where(
            AccessToken.token_hash == _hash_token(token), AccessToken.expires_at > utcnow()
        )
    )


def revoke_token(db: Session, token: str) -> None:
    db.execute(delete(AccessToken).where(AccessToken.token_hash == _hash_token(token)))


def get_profile(db: Session, user_id: uuid.UUID) -> Profile:
    return db.get_one(Profile, user_id)


def update_profile(db: Session, user_id: uuid.UUID, data: ProfileIn) -> Profile:
    return _apply_profile(get_profile(db, user_id), data)


def profile_out(profile: Profile) -> ProfileOut:
    return ProfileOut(
        diet=profile.diet,
        city=profile.city,
        allergens=profile.allergens,
        budget=to_rupees(profile.budget_paise) if profile.budget_paise else None,
        address=profile.address,
        lat=profile.lat,
        lng=profile.lng,
        use_order_history=profile.use_order_history,
    )


def me(db: Session, user_id: uuid.UUID) -> MeOut:
    user = db.get_one(User, user_id)
    profile = get_profile(db, user_id)
    return MeOut(
        name=user.name,
        email=user.email,
        profile=profile_out(profile),
        usual_cuisines=usual_cuisines(db, profile),
    )
