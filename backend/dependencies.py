"""Application-scoped resource owners supplied by the factory."""
from fastapi import Request


def services(request: Request):
    return request.app.state.services
