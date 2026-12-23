from contextvars import ContextVar


# The caller's IP for the current request, forwarded upstream by the API client.
client_ip: ContextVar[str | None] = ContextVar("client_ip", default=None)
