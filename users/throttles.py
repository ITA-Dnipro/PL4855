from rest_framework.throttling import SimpleRateThrottle


class PasswordResetEmailThrottle(SimpleRateThrottle):
    scope = "password_reset_email"

    def get_cache_key(self, request, view):
        # The body can be a JSON list, which has no email.
        if not hasattr(request.data, "get"):
            return None

        email = request.data.get("email")
        if not email:
            return None

        return self.cache_format % {
            "scope": self.scope,
            "ident": str(email).strip().lower(),
        }
