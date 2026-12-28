from django.core.cache import cache


def increment_metric(name):
    key = f"password_reset_metric:{name}"

    if not cache.add(key, 1, timeout=None):
        cache.incr(key)


def get_metric(name):
    key = f"password_reset_metric:{name}"
    return cache.get(key, 0)
