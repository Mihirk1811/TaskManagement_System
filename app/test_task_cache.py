from app.cache import task_cache


class FakeRedis:
    def __init__(self):
        self.values = {}

    def get(self, key):
        return self.values.get(key)

    def setex(self, key, ttl, value):
        self.values[key] = value

    def delete(self, key):
        self.values.pop(key, None)


def test_task_cache_round_trip_and_invalidation(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(task_cache, "redis_client", fake_redis)
    task = {"id": 4, "title": "Example"}

    task_cache.set_cached_task(7, 4, task)

    assert task_cache.get_cached_task(7, 4) == task

    task_cache.delete_cached_task(7, 4)

    assert task_cache.get_cached_task(7, 4) is None
