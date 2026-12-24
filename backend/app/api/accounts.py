from fastapi import APIRouter

from app.api.deps import Token, UserId
from app.db import transaction
from app.schemas import AccountIn, LoginIn, MeOut, ProfileIn, SignupIn, TokenOut
from app.services import accounts

router = APIRouter(prefix="/api", tags=["accounts"])


@router.post("/auth/signup", status_code=201)
def signup(body: SignupIn) -> TokenOut:
    with transaction() as db:
        user = accounts.signup(db, body)
        return TokenOut(token=accounts.issue_token(db, user.id, "web"))


@router.post("/auth/login")
def login(body: LoginIn) -> TokenOut:
    with transaction() as db:  # saved on its own, so a failed login still counts
        accounts.record_login_attempt(db, body.email)
    with transaction() as db:
        user = accounts.login(db, body.email, body.password)
        return TokenOut(token=accounts.issue_token(db, user.id, "web"))


@router.post("/auth/logout", status_code=204)
def logout(token: Token) -> None:
    with transaction() as db:
        accounts.revoke_token(db, token)


@router.post("/auth/mcp-token", status_code=201)
def create_mcp_token(user_id: UserId) -> TokenOut:
    """A separate token to paste into Claude, Cursor or another MCP client."""
    with transaction() as db:
        return TokenOut(token=accounts.issue_token(db, user_id, "mcp"))


@router.get("/me")
def me(user_id: UserId) -> MeOut:
    with transaction() as db:
        return accounts.me(db, user_id)


@router.put("/me/profile")
def update_profile(user_id: UserId, body: ProfileIn) -> MeOut:
    with transaction() as db:
        accounts.update_profile(db, user_id, body)
        return accounts.me(db, user_id)


@router.post("/me/account", status_code=201)
def keep_guest_account(user_id: UserId, body: AccountIn) -> MeOut:
    """Turn the guest who is signed in into a registered user."""
    with transaction() as db:
        accounts.keep_guest(db, user_id, body)
        return accounts.me(db, user_id)


@router.post("/eval/token")
def evaluation_token(body: ProfileIn) -> TokenOut:
    """Competition contract: every call creates a fresh user with this profile and returns a bearer token.

    Open by design so automated tests can run. It can only create new empty users, never reach existing ones.
    """
    with transaction() as db:
        user = accounts.create_eval_user(db, body)
        return TokenOut(token=accounts.issue_token(db, user.id, "eval"))
