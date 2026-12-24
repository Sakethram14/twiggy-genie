"""Request authentication and a small login throttle."""

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import transaction
from app.errors import DomainError
from app.services import accounts

_bearer = HTTPBearer(auto_error=False)


def bearer_token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> str:
    if credentials is None:
        raise DomainError("UNAUTHENTICATED", "Send a bearer token in the Authorization header.", 401)
    return credentials.credentials


Token = Annotated[str, Depends(bearer_token)]


def current_user_id(token: Token) -> uuid.UUID:
    """The only source of user identity in the API. No endpoint accepts a user id as input."""
    with transaction() as db:
        user_id = accounts.user_id_for_token(db, token)
    if user_id is None:
        raise DomainError("UNAUTHENTICATED", "This token is invalid or has expired.", 401)
    return user_id


UserId = Annotated[uuid.UUID, Depends(current_user_id)]
