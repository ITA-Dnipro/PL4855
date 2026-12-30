from django.core.cache import cache


def increment_metric(name):
    key = f"password_reset_metric:{name}"

    if not cache.add(key, 1, timeout=None):
        try:
            cache.incr(key)
        except ValueError:
            cache.add(key, 1, timeout=None)


def get_metric(name):
    key = f"password_reset_metric:{name}"
    return cache.get(key, 0)
