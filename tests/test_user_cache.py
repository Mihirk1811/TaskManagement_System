from app.cache import user_cache
from redis.exceptions import TimeoutError


class FakeRedis:
    def __init__(self):
        self.values = {}

    def get(self, key):
        return self.values.get(key)

    def setex(self, key, ttl, value):
        self.values[key] = value

    def delete(self, *keys):
        for key in keys:
            self.values.pop(key, None)


def test_user_cache_round_trip_and_invalidation(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(user_cache, "redis_client", fake_redis)
    user = {"id": 7, "name": "Example", "tasks": []}
    users = [user]

    user_cache.set_cached_user(7, user)
    user_cache.set_cached_users(users)

    assert user_cache.get_cached_user(7) == user
    assert user_cache.get_cached_users() == users

    user_cache.delete_cached_user(7)

    assert user_cache.get_cached_user(7) is None
    assert user_cache.get_cached_users() is None


def test_admin_user_list_cache_round_trip(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(user_cache, "redis_client", fake_redis)
    users = {"items": [{"id": 7}], "total": 1}

    user_cache.set_cached_admin_users(1, 20, users)

    assert user_cache.get_cached_admin_users(1, 20) == users


def test_redis_timeout_skips_following_cache_commands(monkeypatch):
    from app.cache import redis_client as redis_state

    class UnavailableRedis:
        def __init__(self):
            self.delete_calls = 0

        def delete(self, *keys):
            self.delete_calls += 1
            raise TimeoutError("Redis unavailable")

    unavailable_redis = UnavailableRedis()
    monkeypatch.setattr(user_cache, "redis_client", unavailable_redis)
    monkeypatch.setattr(redis_state, "_redis_unavailable_until", 0.0)

    user_cache.delete_cached_user(7)
    user_cache.delete_cached_user(8)

    assert unavailable_redis.delete_calls == 1
