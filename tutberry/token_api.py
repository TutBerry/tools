"""Exchange valid credentials for a short-lived access token."""
from django.conf import settings
from django.contrib.auth import authenticate
from redis.exceptions import RedisError
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from tutberry.adapters.valkey_cache import client_for
from tutberry.jwt_auth import issue_access_token
from tutberry.rate_limit import limit_headers
from tutberry.secrets import reveal_secret


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def obtain_token(request):
    if len(reveal_secret(settings.JWT_SIGNING_KEY).encode()) < 32:
        return Response({"detail": "Token service unavailable"}, status=503)
    client = client_for(settings.CACHE_URL)
    try:
        # Fixed-window global cap: shared across workers, fail closed.
        count = client.eval(
            "local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n",
            1, "rate:token:global",
        )
        if int(count) > 60:
            return Response({"detail": "Too many requests"}, status=429, headers=limit_headers(60, 0, 60))
    except RedisError:
        return Response({"detail": "Token service unavailable"}, status=503)
    finally:
        client.close()
    if not isinstance(request.data, dict) or set(request.data) != {"username", "password"}:
        return Response({"detail": "Invalid credentials"}, status=401)
    username, password = request.data["username"], request.data["password"]
    if not isinstance(username, str) or not isinstance(password, str) or len(username) > 150 or len(password) > 1024:
        return Response({"detail": "Invalid credentials"}, status=401)
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({"detail": "Invalid credentials"}, status=401)
    return Response({"access_token": issue_access_token(user), "token_type": "Bearer", "expires_in": settings.JWT_ACCESS_SECONDS})
