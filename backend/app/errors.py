"""One error type for every expected failure.

REST turns it into an HTTP response, MCP turns it into an `isError` tool result. Both carry the
same stable `code`, so a client can branch on the code and show the message.
"""

from typing import Any


class DomainError(Exception):
    def __init__(self, code: str, message: str, status: int = 409, **details: Any):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details

    def as_dict(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message, "details": self.details}}
