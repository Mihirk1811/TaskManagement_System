from app.cache import task_cache
from app.service import service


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


def test_task_list_cache_round_trip(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(task_cache, "redis_client", fake_redis)
    task_list = {"items": [{"id": 4}], "total": 1}

    task_cache.set_cached_task_list(
        user_id=7,
        scope="dashboard_mine",
        page=1,
        page_size=20,
        task_list_data=task_list,
    )

    assert task_cache.get_cached_task_list(
        user_id=7,
        scope="dashboard_mine",
        page=1,
        page_size=20,
    ) == task_list


def test_get_task_cache_hit_skips_database(monkeypatch):
    task = {"id": 4, "title": "Example"}
    monkeypatch.setattr(
        service,
        "get_cached_task",
        lambda user_id, task_id: task,
    )

    class DatabaseMustNotBeQueried:
        def query(self, *_):
            raise AssertionError("Cache hit should not query the database")

    assert service.get_task(DatabaseMustNotBeQueried(), 4, 7) == task
