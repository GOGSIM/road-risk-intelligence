"""Public errors disclose resource identities, never local exception strings."""
from dataclasses import dataclass, field


@dataclass
class ApiError(Exception):
    status: int
    code: str
    message: str
    details: dict = field(default_factory=dict)
    next_action: str = "Check the request and retry."


def unavailable(resource, status="UNAVAILABLE"):
    return ApiError(503, "RESOURCE_UNAVAILABLE", "Required verified local resource is unavailable.", {"resource":resource,"status":status}, "Check /api/v1/status and docs/BACKEND_API.md; prepare or restore the registered resource.")
