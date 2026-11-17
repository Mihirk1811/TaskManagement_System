from app.cache import user_cache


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
