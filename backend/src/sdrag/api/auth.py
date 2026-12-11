"""Who is calling: a Cognito user, proven by the ID token that the browser sends.

The web page signs in with the Cognito hosted login page. It then sends the ID token
with every request, as ``Authorization: Bearer <jwt>``. The API checks the token with
PyJWT and the user pool's public keys (JWKS, fetched once and then cached). It checks:

- the signature (RS256, made with a key of this user pool),
- that the token has not expired,
- the issuer (must be this user pool),
- the audience (must be our app client),
- token_use (must be "id").

The user id is the token's ``sub`` field. Nothing else in the request is trusted to
say who the user is, so a user cannot act as someone else by changing a header or a
parameter.

The groups the user belongs to come from the same token (``cognito:groups``). Members
of the log-viewer group (named "evaluators") may also read the service logs (logs_api.py).

Locally (settings.auth_mode = "dev"), the user is taken from the X-Dev-User header
(default "dev-user") and the groups from X-Dev-Groups. The setting cannot be "dev" in
AWS: config.py refuses it.
"""

from functools import lru_cache

import jwt
from fastapi import Header, HTTPException

from sdrag.common.config import settings


def _issuer() -> str:
    """The user pool's URL: the "iss" field of its tokens, and where its keys are."""
    return (
        f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}"
    )


@lru_cache(maxsize=1)
def _jwks() -> jwt.PyJWKClient:
    # the user pool's public keys, which sign its tokens
    return jwt.PyJWKClient(f"{_issuer()}/.well-known/jwks.json", cache_keys=True)


def claims_of(token: str) -> dict:
    """The claims (the fields) of a valid ID token. For any other token it raises
    jwt.PyJWTError. Note: an unknown key id, or a failed fetch of the keys, raises
    PyJWKClientError, which is a PyJWTError but not an InvalidTokenError."""
    key = _jwks().get_signing_key_from_jwt(token).key
    claims = jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        audience=settings.cognito_client_id,
        issuer=_issuer(),
        options={"require": ["exp", "sub", "iss", "aud"]},
    )
    if claims.get("token_use") != "id":
        raise jwt.InvalidTokenError("not an ID token")
    return claims


def _claims(authorization: str | None, x_dev_user: str | None, x_dev_groups: str | None) -> dict:
    """The signed-in user's claims, from the token (or from the dev headers locally).
    Raises a 401 error when there is no valid token."""
    if settings.auth_mode == "dev":
        # The header "a,b" gives the groups ["a", "b"]. No header gives no groups.
        groups = []
        for g in (x_dev_groups or "").split(","):
            if g:
                groups.append(g)
        return {"sub": x_dev_user or "dev-user", "cognito:groups": groups}
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "sign-in required")
    try:
        token = authorization.split(" ", 1)[1]  # the part after "Bearer "
        return claims_of(token)
    except jwt.PyJWTError as e:  # a made-up key id also lands here: 401, not 500
        raise HTTPException(401, "invalid or expired token") from e


def current_claims(
    authorization: str | None = Header(default=None),
    x_dev_user: str | None = Header(default=None),
    x_dev_groups: str | None = Header(default=None),
) -> dict:
    """All the claims of the signed-in user (for /api/me, which needs the groups too)."""
    return _claims(authorization, x_dev_user, x_dev_groups)


def current_user(
    authorization: str | None = Header(default=None),
    x_dev_user: str | None = Header(default=None),
    x_dev_groups: str | None = Header(default=None),
) -> str:
    return _claims(authorization, x_dev_user, x_dev_groups)["sub"]


# The Cognito group of the log-viewer accounts. Its members may read the logs.
EVALUATORS = "evaluators"


def is_evaluator(claims: dict) -> bool:
    return EVALUATORS in claims.get("cognito:groups", [])


def current_evaluator(
    authorization: str | None = Header(default=None),
    x_dev_user: str | None = Header(default=None),
    x_dev_groups: str | None = Header(default=None),
) -> str:
    """The user id of a signed-in member of the evaluators group. Anyone else gets a
    403 error."""
    claims = _claims(authorization, x_dev_user, x_dev_groups)
    if not is_evaluator(claims):
        raise HTTPException(403, "evaluators only")
    return claims["sub"]
