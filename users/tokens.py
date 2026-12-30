from django.core.signing import BadSignature, TimestampSigner

signer = TimestampSigner()


def create_verification_token(user):
    token = signer.sign(str(user.pk))

    return token


def verify_token(token):
    try:
        user_id = signer.unsign(token, max_age=60 * 60 * 24)
    except BadSignature:
        return None
    return user_id
