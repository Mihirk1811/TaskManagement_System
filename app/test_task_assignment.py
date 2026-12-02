from datetime import date, datetime, timedelta, timezone
import re
import smtplib

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import schemas
from app import service
from app.bootstrap_manager import bootstrap_manager
from app.database import get_db
from app.main import app
from app.oauth2 import create_access_token
from app.utils.password import hash_password, verify_password
from app.tasks import email_tasks
from app import models


@pytest.fixture
def db_session(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    models.Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()

    for user_id in (1, 2, 3):
        session.add(
            models.user(
                id=user_id,
                name=f"User {user_id}",
                email=f"user{user_id}@example.com",
                password="hashed",
                is_admin=user_id == 1,
                is_super_admin=user_id == 1,
            )
        )
    session.commit()

    monkeypatch.setattr(
        service,
        "delete_cached_task",
        lambda **_: None,
    )
    monkeypatch.setattr(
        service,
        "delete_cached_user",
        lambda _: None,
    )
    monkeypatch.setattr(
        service,
        "get_cached_task",
        lambda **_: None,
    )
    monkeypatch.setattr(
        service,
        "set_cached_task",
        lambda **_: None,
    )

    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def api_client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_assigned_task_is_visible_to_creator_and_assignee(db_session):
    task = service.create_task(
        db_session,
        schemas.taskcreate(title="Review", assignee_id=2),
        user_id=1,
        is_admin=True,
    )

    assert [item.id for item in service.get_tasks(db_session, 1)] == [task.id]
    assert [item.id for item in service.get_tasks(db_session, 2)] == [task.id]
    assert service.get_tasks(db_session, 3) == []
    assert schemas.taskresponse.model_validate(task).assignee.name == "User 2"


def test_task_cannot_be_assigned_to_missing_user_or_creator(db_session):
    for assignee_id, expected_status in ((99, 404), (1, 422)):
        with pytest.raises(HTTPException) as error:
            service.create_task(
                db_session,
                schemas.taskcreate(
                    title="Review",
                    assignee_id=assignee_id,
                ),
                user_id=1,
                is_admin=True,
            )

        assert error.value.status_code == expected_status


def test_task_deadline_is_saved_returned_and_updated(db_session):
    task = service.create_task(
        db_session,
        schemas.taskcreate(
            title="Review",
            deadline=date(2026, 12, 15),
        ),
        user_id=1,
    )

    assert task.deadline == date(2026, 12, 15)
    assert schemas.taskresponse.model_validate(task).deadline == date(2026, 12, 15)

    updated = service.patch_task(
        db_session,
        task.id,
        schemas.taskupdate(deadline=date(2026, 12, 20)),
        user_id=1,
    )

    assert updated.deadline == date(2026, 12, 20)


@pytest.mark.parametrize(
    ("schema", "task_data"),
    [
        (schemas.taskcreate, {"title": "Past deadline"}),
        (schemas.taskupdate, {}),
        (
            schemas.admin_task_create,
            {"title": "Past deadline", "assignee_id": 2},
        ),
        (schemas.admin_task_create_all, {"title": "Past deadline"}),
    ],
)
def test_task_schemas_reject_deadlines_in_the_past(schema, task_data):
    with pytest.raises(ValidationError, match="Deadline cannot be in the past"):
        schema(**task_data, deadline=date.today() - timedelta(days=1))


def test_assignee_can_complete_but_cannot_edit_or_reassign(db_session):
    task = service.create_task(
        db_session,
        schemas.taskcreate(title="Review", assignee_id=2),
        user_id=1,
        is_admin=True,
    )

    updated = service.patch_task(
        db_session,
        task.id,
        schemas.taskupdate(completed=True),
        user_id=2,
    )
    assert updated.completed is True

    with pytest.raises(HTTPException) as error:
        service.patch_task(
            db_session,
            task.id,
            schemas.taskupdate(title="Changed"),
            user_id=2,
        )

    assert error.value.status_code == 403

    reassigned = service.patch_task(
        db_session,
        task.id,
        schemas.taskupdate(assignee_id=3),
        user_id=1,
        is_admin=True,
    )
    assert reassigned.assignee_id == 3

    with pytest.raises(HTTPException) as error:
        service.get_task(db_session, task.id, user_id=2)

    assert error.value.status_code == 404


def test_assignment_api_flow(api_client, monkeypatch):
    notifications = []
    monkeypatch.setattr(
        email_tasks.send_task_assignment_email,
        "delay",
        lambda **kwargs: notifications.append(kwargs),
    )
    owner_token = create_access_token({"user_id": 1})
    assignee_token = create_access_token({"user_id": 2})

    response = api_client.get(
        "/users/assignees",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert response.status_code == 200
    assert [user["id"] for user in response.json()] == [2, 3]

    response = api_client.post(
        "/admin/tasks",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "title": "Review",
            "assignee_id": 2,
            "deadline": "2026-12-15",
        },
    )
    assert response.status_code == 201
    task = response.json()
    assert task["assignee_id"] == 2
    assert task["assignee"]["name"] == "User 2"
    assert task["deadline"] == "2026-12-15"
    assert notifications[0]["deadline"] == "2026-12-15"

    response = api_client.get(
        "/task/",
        headers={"Authorization": f"Bearer {assignee_token}"},
    )
    assert [item["id"] for item in response.json()] == [task["id"]]

    response = api_client.patch(
        f"/task/{task['id']}",
        headers={"Authorization": f"Bearer {assignee_token}"},
        json={"completed": True},
    )
    assert response.status_code == 200
    assert response.json()["completed"] is True

    response = api_client.patch(
        f"/task/{task['id']}",
        headers={"Authorization": f"Bearer {assignee_token}"},
        json={"title": "Not allowed"},
    )
    assert response.status_code == 403


def test_regular_user_cannot_assign_tasks_or_view_admin_data(api_client):
    user_token = create_access_token({"user_id": 3})
    headers = {"Authorization": f"Bearer {user_token}"}

    response = api_client.post(
        "/task/",
        headers=headers,
        json={"title": "Restricted", "assignee_id": 2},
    )
    assert response.status_code == 403

    response = api_client.get("/admin/users", headers=headers)
    assert response.status_code == 403

    response = api_client.get("/admin/tasks", headers=headers)
    assert response.status_code == 403


def test_admin_bulk_assigns_to_every_other_user_and_notifies_them(
    api_client,
    monkeypatch,
):
    notifications = []
    monkeypatch.setattr(
        email_tasks.send_task_assignment_email,
        "delay",
        lambda **kwargs: notifications.append(kwargs),
    )
    admin_token = create_access_token({"user_id": 1})

    response = api_client.post(
        "/admin/tasks/assign-all",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "title": "Team review",
            "description": "Review the launch plan",
            "deadline": "2026-12-15",
        },
    )

    assert response.status_code == 201
    tasks = response.json()
    assert {task["assignee_id"] for task in tasks} == {2, 3}
    assert {task["deadline"] for task in tasks} == {"2026-12-15"}
    assert {notification["recipient_email"] for notification in notifications} == {
        "user2@example.com",
        "user3@example.com",
    }
    assert {notification["assigned_by"] for notification in notifications} == {
        "User 1"
    }


def test_team_leader_can_assign_a_task_to_everyone_else(api_client, monkeypatch):
    notifications = []
    monkeypatch.setattr(
        email_tasks.send_task_assignment_email,
        "delay",
        lambda **kwargs: notifications.append(kwargs),
    )
    admin_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
    }
    response = api_client.patch(
        "/admin/users/2/role",
        headers=admin_headers,
        json={"role": "team_leader"},
    )
    assert response.status_code == 200

    leader_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
    }
    response = api_client.post(
        "/admin/tasks/assign-all",
        headers=leader_headers,
        json={"title": "Team task"},
    )

    assert response.status_code == 201
    assert {task["assignee_id"] for task in response.json()} == {1, 3}
    assert {notification["assigned_by"] for notification in notifications} == {
        "User 2"
    }


def test_team_leader_only_sees_and_manages_tasks_they_created(
    api_client,
    db_session,
):
    service.update_team_leader_role(db_session, 2, "team_leader")
    leader_task = service.create_task(
        db_session,
        schemas.taskcreate(title="Leader task"),
        user_id=2,
        is_admin=True,
    )
    main_admin_task = service.create_task(
        db_session,
        schemas.taskcreate(title="Main admin task"),
        user_id=1,
        is_admin=True,
    )
    leader_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
    }

    response = api_client.get("/admin/tasks", headers=leader_headers)
    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == [leader_task.id]

    main_admin_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
    }
    response = api_client.get("/admin/tasks", headers=main_admin_headers)
    assert response.status_code == 200
    assert {task["id"] for task in response.json()} == {
        leader_task.id,
        main_admin_task.id,
    }

    response = api_client.patch(
        f"/admin/tasks/{main_admin_task.id}/assignee",
        headers=leader_headers,
        json={"assignee_id": 3},
    )
    assert response.status_code == 404

    response = api_client.delete(
        f"/admin/tasks/{main_admin_task.id}",
        headers=leader_headers,
    )
    assert response.status_code == 404
    assert db_session.get(models.task, main_admin_task.id) is not None


def test_admin_assignment_and_reassignment_notify_the_assignee(
    api_client,
    monkeypatch,
):
    notifications = []
    monkeypatch.setattr(
        email_tasks.send_task_assignment_email,
        "delay",
        lambda **kwargs: notifications.append(kwargs),
    )
    admin_token = create_access_token({"user_id": 1})
    headers = {"Authorization": f"Bearer {admin_token}"}

    response = api_client.post(
        "/admin/tasks",
        headers=headers,
        json={"title": "Review", "assignee_id": 2},
    )
    assert response.status_code == 201
    task_id = response.json()["id"]

    response = api_client.patch(
        f"/admin/tasks/{task_id}/assignee",
        headers=headers,
        json={"assignee_id": 3},
    )
    assert response.status_code == 200
    assert [item["recipient_email"] for item in notifications] == [
        "user2@example.com",
        "user3@example.com",
    ]
    assert {item["assigned_by"] for item in notifications} == {"User 1"}


def test_assignment_email_identifies_the_team_leader(monkeypatch):
    sent_emails = []
    monkeypatch.setattr(
        email_tasks,
        "_send_email",
        lambda recipient, subject, body: sent_emails.append(
            (recipient, subject, body)
        ),
    )

    email_tasks.send_task_assignment_email.run(
        recipient_email="member@example.com",
        recipient_name="Member Name",
        task_title="Prepare report",
        assigned_by="Team Leader Name",
        deadline="2026-12-15",
    )

    recipient, subject, body = sent_emails[0]
    assert recipient == "member@example.com"
    assert subject == "Task assigned to you by Team Leader Name"
    assert "Task assigned to you by Team Leader Name" in body
    assert "Prepare report" in body
    assert "Deadline: 2026-12-15" in body


def test_main_admin_can_promote_team_leaders_but_leaders_cannot_manage_roles(
    api_client,
):
    admin_token = create_access_token({"user_id": 1})
    response = api_client.patch(
        "/admin/users/2/role",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role": "team_leader"},
    )
    assert response.status_code == 200
    assert response.json()["is_admin"] is True
    assert response.json()["is_team_leader"] is True

    response = api_client.patch(
        "/admin/users/3/role",
        headers={
            "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
        },
        json={"role": "team_leader"},
    )
    assert response.status_code == 403

    response = api_client.get(
        "/admin/tasks",
        headers={
            "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
        },
    )
    assert response.status_code == 200

    response = api_client.delete(
        "/admin/users/3",
        headers={
            "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
        },
    )
    assert response.status_code == 403


def test_main_admin_can_remove_member_and_preserve_related_tasks(
    api_client,
    db_session,
):
    task_owned_by_member = service.create_task(
        db_session,
        schemas.taskcreate(title="Member task"),
        user_id=2,
    )
    task_assigned_to_member = service.create_task(
        db_session,
        schemas.taskcreate(title="Assigned task", assignee_id=2),
        user_id=1,
        is_admin=True,
    )

    response = api_client.delete(
        "/admin/users/2",
        headers={
            "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
        },
    )

    assert response.status_code == 200
    assert response.json()["tasks_preserved"] == 2
    assert db_session.query(models.user).filter_by(id=2).first() is None

    db_session.refresh(task_owned_by_member)
    db_session.refresh(task_assigned_to_member)
    assert task_owned_by_member.owner_id == 1
    assert task_assigned_to_member.assignee_id is None

    response = api_client.delete(
        "/admin/users/1",
        headers={
            "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
        },
    )
    assert response.status_code == 409


def test_manager_bootstrap_promotes_existing_user_without_losing_tasks(
    db_session,
    monkeypatch,
):
    task = service.create_task(
        db_session,
        schemas.taskcreate(title="Keep this task"),
        user_id=2,
    )
    monkeypatch.setattr("app.bootstrap_manager.delete_cached_user", lambda _: None)

    manager = bootstrap_manager(
        db_session,
        "user2@example.com",
        "new-secure-password",
    )

    assert manager.id == 2
    assert manager.is_admin is True
    assert manager.is_team_leader is False
    assert manager.is_super_admin is True
    assert verify_password("new-secure-password", manager.password)
    assert db_session.query(models.task).filter_by(id=task.id).one()


def test_registration_delivers_welcome_email_without_redis(
    api_client,
    monkeypatch,
):
    delivered = []
    monkeypatch.setattr(
        email_tasks,
        "_send_email",
        lambda recipient, subject, body: delivered.append(
            (recipient, subject, body)
        ),
    )

    response = api_client.post(
        "/users/register",
        json={
            "name": "New User",
            "email": "new-user@example.com",
            "password": "secure-password",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "new-user@example.com"
    assert delivered[0][0] == "new-user@example.com"
    assert delivered[0][1] == "Welcome to Task Management App"
    assert "New User" in delivered[0][2]


def test_registration_succeeds_when_welcome_email_fails(
    api_client,
    monkeypatch,
    caplog,
):
    def fail_to_send(*args, **kwargs):
        raise smtplib.SMTPException("SMTP unavailable")

    monkeypatch.setattr(email_tasks, "_send_email", fail_to_send)

    response = api_client.post(
        "/users/register",
        json={
            "name": "New User",
            "email": "new-user@example.com",
            "password": "secure-password",
        },
    )

    assert response.status_code == 201
    assert "Welcome email delivery failed" in caplog.text


def test_registration_requires_a_full_name(api_client, monkeypatch):
    monkeypatch.setattr(
        email_tasks,
        "_send_email",
        lambda *args, **kwargs: None,
    )
    response = api_client.post(
        "/users/register",
        json={
            "name": "Madonna",
            "email": "single-name@example.com",
            "password": "secure-password",
        },
    )
    assert response.status_code == 422

    response = api_client.post(
        "/users/register",
        json={
            "name": "  Alex   Morgan  ",
            "email": "full-name@example.com",
            "password": "secure-password",
        },
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Alex Morgan"


def test_user_can_update_profile(api_client, db_session):
    headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
    }

    response = api_client.patch(
        "/users/me",
        headers=headers,
        json={
            "name": "Updated Member",
            "email": "updated-member@example.com",
            "bio": "  Working with the team.  ",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Member"
    assert response.json()["email"] == "updated-member@example.com"
    assert response.json()["bio"] == "Working with the team."
    assert db_session.query(models.user).filter_by(id=2).one().bio == (
        "Working with the team."
    )


def test_profile_update_rejects_an_email_used_by_another_user(api_client):
    headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
    }

    response = api_client.patch(
        "/users/me",
        headers=headers,
        json={
            "name": "Updated Member",
            "email": "user3@example.com",
            "bio": None,
        },
    )

    assert response.status_code == 409


def test_user_can_change_password_with_their_current_password(
    api_client,
    db_session,
):
    user = db_session.query(models.user).filter_by(id=2).one()
    user.password = hash_password("current-password")
    db_session.commit()
    headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
    }

    response = api_client.post(
        "/users/me/password",
        headers=headers,
        json={
            "current_password": "current-password",
            "new_password": "new-secure-password",
        },
    )

    assert response.status_code == 200
    assert verify_password(
        "new-secure-password",
        db_session.query(models.user).filter_by(id=2).one().password,
    )


def test_password_reset_link_is_generic_single_use_and_expires(
    api_client,
    db_session,
    monkeypatch,
):
    delivered = []
    monkeypatch.setattr(
        email_tasks,
        "_send_email",
        lambda recipient, subject, body: delivered.append(
            (recipient, subject, body)
        ),
    )

    unknown_response = api_client.post(
        "/users/forgot-password",
        json={"email": "unknown@example.com"},
    )
    response = api_client.post(
        "/users/forgot-password",
        json={"email": "user2@example.com"},
    )

    assert unknown_response.status_code == 202
    assert response.status_code == 202
    assert response.json() == unknown_response.json()
    assert delivered[0][0] == "user2@example.com"
    assert delivered[0][1] == "Reset your Taskflow password"
    token = re.search(
        r"/reset-password\?token=([A-Za-z0-9_-]+)",
        delivered[0][2],
    ).group(1)

    reset_response = api_client.post(
        "/users/reset-password",
        json={"token": token, "new_password": "new-secure-password"},
    )
    repeated_response = api_client.post(
        "/users/reset-password",
        json={"token": token, "new_password": "another-secure-password"},
    )

    assert reset_response.status_code == 200
    assert repeated_response.status_code == 400
    assert verify_password(
        "new-secure-password",
        db_session.query(models.user).filter_by(id=2).one().password,
    )

    api_client.post(
        "/users/forgot-password",
        json={"email": "user2@example.com"},
    )
    reset_user = db_session.query(models.user).filter_by(id=2).one()
    reset_user.password_reset_expires_at = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    )
    db_session.commit()
    expired_token = re.search(
        r"/reset-password\?token=([A-Za-z0-9_-]+)",
        delivered[-1][2],
    ).group(1)
    expired_response = api_client.post(
        "/users/reset-password",
        json={
            "token": expired_token,
            "new_password": "expired-secure-password",
        },
    )

    assert expired_response.status_code == 400
