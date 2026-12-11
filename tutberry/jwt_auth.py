"""Short-lived access tokens with explicit algorithm and token-type checks."""
import time

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from tutberry.secrets import reveal_secret


def issue_access_token(user):
    now = int(time.time())
    return jwt.encode(
        {"sub": str(user.pk), "iat": now, "exp": now + settings.JWT_ACCESS_SECONDS,
         "iss": "tutberry", "aud": "tutberry-api", "typ": "access"},
        reveal_secret(settings.JWT_SIGNING_KEY), algorithm="HS256", headers={"typ": "JWT"},
    )


class AccessTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != b"bearer":
            return None
        key = reveal_secret(settings.JWT_SIGNING_KEY)
        if len(parts) != 2 or len(key.encode()) < 32:
            raise AuthenticationFailed("Invalid credentials")
        try:
            token = parts[1].decode("ascii")
            header = jwt.get_unverified_header(token)
            if header.get("typ") != "JWT" or header.get("alg") != "HS256":
                raise ValueError("Invalid token header")
            claims = jwt.decode(
                token, key, algorithms=["HS256"],
                issuer="tutberry", audience="tutberry-api",
                options={"require": ["sub", "iat", "exp", "iss", "aud", "typ"]},
            )
            if claims["typ"] != "access" or not 0 < claims["exp"] - claims["iat"] <= settings.JWT_ACCESS_SECONDS:
                raise ValueError("Invalid access token")
            user = get_user_model().objects.get(pk=int(claims["sub"]), is_active=True)
        except (jwt.PyJWTError, ValueError, TypeError, OverflowError, get_user_model().DoesNotExist):
            raise AuthenticationFailed("Invalid credentials") from None
        return user, None

    def authenticate_header(self, request):
        # Keep the existing Basic challenge for legacy clients.
        return 'Basic realm="api"'


REFRESH_SECONDS = 7 * 24 * 3600


def issue_refresh_token(user):
    now = int(time.time())
    return jwt.encode(
        {"sub": str(user.pk), "iat": now, "exp": now + REFRESH_SECONDS,
         "iss": "tutberry", "aud": "tutberry-refresh", "typ": "refresh"},
        reveal_secret(settings.JWT_SIGNING_KEY), algorithm="HS256", headers={"typ": "JWT"},
    )


def refresh_user(token):
    key = reveal_secret(settings.JWT_SIGNING_KEY)
    if len(key.encode()) < 32 or not isinstance(token, str) or len(token) > 4096:
        raise AuthenticationFailed("Invalid refresh token")
    try:
        header = jwt.get_unverified_header(token)
        if header.get("typ") != "JWT" or header.get("alg") != "HS256":
            raise ValueError("Invalid token header")
        claims = jwt.decode(token, key, algorithms=["HS256"], issuer="tutberry",
                            audience="tutberry-refresh",
                            options={"require": ["sub", "iat", "exp", "iss", "aud", "typ"]})
        if claims["typ"] != "refresh" or not 0 < claims["exp"] - claims["iat"] <= REFRESH_SECONDS:
            raise ValueError("Invalid refresh token")
        return get_user_model().objects.get(pk=int(claims["sub"]), is_active=True)
    except (jwt.PyJWTError, ValueError, TypeError, OverflowError, get_user_model().DoesNotExist):
        raise AuthenticationFailed("Invalid refresh token") from None
