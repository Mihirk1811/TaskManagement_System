from datetime import date, datetime, timedelta, timezone
import re

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import app.bootstrap_manager as bootstrap_manager_module
from app import schemas
from app.service import service
from app.bootstrap_manager import bootstrap_manager
from app.oauth2 import create_access_token
from app.utils.password import hash_password, verify_password
from app.tasks import email_tasks
from app import models


def test_assigned_task_is_visible_to_creator_and_assignee(db_session):
    task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Review", assignee_id=2),
        user_id=1,
        is_admin=True,
    )

    assert [item.id for item in service.get_tasks(db_session, 1).items] == [
        task.id
    ]
    assert [item.id for item in service.get_tasks(db_session, 2).items] == [
        task.id
    ]
    assert service.get_tasks(db_session, 3).items == []
    assert schemas.TaskResponse.model_validate(task).assignee.name == "User 2"


def test_task_can_be_assigned_to_creator_but_not_missing_user(db_session):
    with pytest.raises(HTTPException) as error:
        service.create_task(
            db_session,
            schemas.TaskCreate(title="Review", assignee_id=99),
            user_id=1,
            is_admin=True,
        )
    assert error.value.status_code == 404

    self_assigned_task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Personal assignment", assignee_id=1),
        user_id=1,
        is_admin=True,
    )
    assert self_assigned_task.owner_id == 1
    assert self_assigned_task.assignee_id == 1


def test_task_deadline_is_saved_returned_and_updated(db_session):
    task = service.create_task(
        db_session,
        schemas.TaskCreate(
            title="Review",
            deadline=date(2026, 12, 15),
        ),
        user_id=1,
    )

    assert task.deadline == date(2026, 12, 15)
    assert schemas.TaskResponse.model_validate(task).deadline == date(2026, 12, 15)

    updated = service.patch_task(
        db_session,
        task.id,
        schemas.TaskUpdate(deadline=date(2026, 12, 20)),
        user_id=1,
    )

    assert updated.deadline == date(2026, 12, 20)


def test_task_priority_defaults_to_medium_and_can_be_updated(db_session):
    task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Prioritized task"),
        user_id=1,
    )

    assert task.priority == "medium"
    assert schemas.TaskResponse.model_validate(task).priority == "medium"

    updated = service.patch_task(
        db_session,
        task.id,
        schemas.TaskUpdate(priority="high"),
        user_id=1,
    )

    assert updated.priority == "high"
    assert schemas.TaskResponse.model_validate(updated).priority == "high"
    with pytest.raises(ValidationError):
        schemas.TaskCreate(title="Invalid priority", priority="urgent")


@pytest.mark.parametrize(
    ("schema", "task_data"),
    [
        (schemas.TaskCreate, {"title": "Past deadline"}),
        (schemas.TaskUpdate, {}),
        (
            schemas.AdminTaskCreate,
            {"title": "Past deadline", "assignee_id": 2},
        ),
        (schemas.AdminTaskCreateAll, {"title": "Past deadline"}),
    ],
)
def test_task_schemas_reject_deadlines_in_the_past(schema, task_data):
    with pytest.raises(ValidationError, match="Deadline cannot be in the past"):
        schema(**task_data, deadline=date.today() - timedelta(days=1))


def test_assignee_can_complete_but_cannot_edit_or_reassign(db_session):
    task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Review", assignee_id=2),
        user_id=1,
        is_admin=True,
    )

    updated = service.patch_task(
        db_session,
        task.id,
        schemas.TaskUpdate(completed=True),
        user_id=2,
    )
    assert updated.completed is True

    with pytest.raises(HTTPException) as error:
        service.patch_task(
            db_session,
            task.id,
            schemas.TaskUpdate(title="Changed"),
            user_id=2,
        )

    assert error.value.status_code == 403

    reassigned = service.patch_task(
        db_session,
        task.id,
        schemas.TaskUpdate(assignee_id=3),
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
    assert response.json()["total"] == 2
    assert [user["id"] for user in response.json()["items"]] == [2, 3]

    second_assignee_page = api_client.get(
        "/users/assignees?page=2&page_size=1",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert second_assignee_page.status_code == 200
    assert [user["id"] for user in second_assignee_page.json()["items"]] == [3]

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
    assert [item["id"] for item in response.json()["items"]] == [task["id"]]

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


def test_task_and_admin_list_endpoints_paginate_and_report_totals(
    api_client,
    db_session,
):
    admin_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
    }

    created_tasks = [
        service.create_task(
            db_session,
            schemas.TaskCreate(title=f"Task {index}"),
            user_id=1,
        )
        for index in range(3)
    ]
    created_tasks[0].completed = True
    db_session.commit()

    task_page = api_client.get(
        "/admin/tasks?page=1&page_size=2",
        headers=admin_headers,
    )
    assert task_page.status_code == 200
    assert task_page.json()["total"] == 3
    assert task_page.json()["page"] == 1
    assert task_page.json()["page_size"] == 2
    assert task_page.json()["total_pages"] == 2
    assert task_page.json()["completed_count"] == 1
    assert task_page.json()["in_progress_count"] == 2
    assert len(task_page.json()["items"]) == 2

    second_task_page = api_client.get(
        "/admin/tasks?page=2&page_size=2",
        headers=admin_headers,
    )
    assert len(second_task_page.json()["items"]) == 1
    assert not {
        item["id"] for item in task_page.json()["items"]
    }.intersection(
        item["id"] for item in second_task_page.json()["items"]
    )

    db_session.query(models.User).filter_by(id=2).update(
        {"role": models.ROLE_TEAM_LEADER}
    )
    db_session.commit()
    user_page = api_client.get(
        "/admin/users?page=1&page_size=1",
        headers=admin_headers,
    )
    assert user_page.status_code == 200
    assert user_page.json()["total"] == 3
    assert user_page.json()["total_pages"] == 3
    assert user_page.json()["team_leader_count"] == 1
    assert user_page.json()["member_count"] == 1
    assert len(user_page.json()["items"]) == 1

    user_alias_page = api_client.get(
        "/users/?page=2&page_size=2",
        headers=admin_headers,
    )
    assert user_alias_page.status_code == 200
    assert user_alias_page.json()["total"] == 3
    assert len(user_alias_page.json()["items"]) == 1

    invalid_page = api_client.get(
        "/task/?page=0",
        headers=admin_headers,
    )
    assert invalid_page.status_code == 422
    invalid_page_size = api_client.get(
        "/admin/users?page_size=101",
        headers=admin_headers,
    )
    assert invalid_page_size.status_code == 422


def test_task_pagination_scope_filters_before_counting(api_client, db_session):
    task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Assigned", assignee_id=2),
        user_id=1,
        is_admin=True,
    )
    service.create_task(
        db_session,
        schemas.TaskCreate(title="Owned but unassigned"),
        user_id=2,
    )
    assignee_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
    }

    response = api_client.get(
        "/task/?scope=assigned_to_me&page=1&page_size=1",
        headers=assignee_headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == task.id


def test_assigned_by_me_excludes_tasks_assigned_to_self(api_client, db_session):
    self_assigned_task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Self-assigned", assignee_id=1),
        user_id=1,
        is_admin=True,
    )
    assigned_to_teammate = service.create_task(
        db_session,
        schemas.TaskCreate(title="Assigned to teammate", assignee_id=2),
        user_id=1,
        is_admin=True,
    )
    headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
    }

    assigned_response = api_client.get(
        "/task/?scope=assigned_by_me",
        headers=headers,
    )
    my_tasks_response = api_client.get(
        "/task/?scope=dashboard_mine",
        headers=headers,
    )

    assert assigned_response.status_code == 200
    assert [task["id"] for task in assigned_response.json()["items"]] == [
        assigned_to_teammate.id
    ]
    assert my_tasks_response.status_code == 200
    assert self_assigned_task.id in {
        task["id"] for task in my_tasks_response.json()["items"]
    }


def test_my_tasks_endpoint_includes_personal_and_assigned_tasks(
    api_client,
    db_session,
):
    assigned_to_user = service.create_task(
        db_session,
        schemas.TaskCreate(title="Assigned to user 2", assignee_id=2),
        user_id=1,
        is_admin=True,
    )
    personal_task = service.create_task(
        db_session,
        schemas.TaskCreate(title="User 2 personal task"),
        user_id=2,
    )
    assigned_by_user = service.create_task(
        db_session,
        schemas.TaskCreate(title="Assigned by user 2", assignee_id=3),
        user_id=2,
        is_admin=True,
    )
    service.create_task(
        db_session,
        schemas.TaskCreate(title="Another user's personal task"),
        user_id=3,
    )

    response = api_client.get(
        "/task/?scope=dashboard_mine",
        headers={
            "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
        },
    )

    assert response.status_code == 200
    assert {task["id"] for task in response.json()["items"]} == {
        assigned_to_user.id,
        personal_task.id,
    }


def test_deleted_user_token_is_rejected_by_task_and_user_routes(
    api_client,
    db_session,
):
    task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Existing task"),
        user_id=1,
    )
    deleted_user = models.User(
        id=99,
        name="Deleted user",
        email="deleted@example.com",
        password="hashed",
    )
    db_session.add(deleted_user)
    db_session.commit()
    token = create_access_token({"user_id": deleted_user.id})
    db_session.delete(deleted_user)
    db_session.commit()

    headers = {"Authorization": f"Bearer {token}"}
    responses = (
        api_client.get("/task/", headers=headers),
        api_client.get(f"/task/{task.id}", headers=headers),
        api_client.delete(f"/task/{task.id}", headers=headers),
        api_client.post(
            "/users/",
            headers=headers,
            json={
                "name": "Another user",
                "email": "another@example.com",
                "password": "password123",
            },
        ),
    )

    assert [response.status_code for response in responses] == [
        401,
        401,
        401,
        401,
    ]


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
            "priority": "high",
        },
    )

    assert response.status_code == 201
    tasks = response.json()
    assert {task["assignee_id"] for task in tasks} == {2, 3}
    assert {task["deadline"] for task in tasks} == {"2026-12-15"}
    assert {task["priority"] for task in tasks} == {"high"}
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
        schemas.TaskCreate(title="Leader task"),
        user_id=2,
        is_admin=True,
    )
    main_admin_task = service.create_task(
        db_session,
        schemas.TaskCreate(title="Main admin task"),
        user_id=1,
        is_admin=True,
    )
    leader_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 2})}"
    }

    response = api_client.get("/admin/tasks", headers=leader_headers)
    assert response.status_code == 200
    assert [task["id"] for task in response.json()["items"]] == [
        leader_task.id
    ]

    main_admin_headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
    }
    response = api_client.get("/admin/tasks", headers=main_admin_headers)
    assert response.status_code == 200
    assert {task["id"] for task in response.json()["items"]} == {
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
    assert db_session.get(models.Task, main_admin_task.id) is not None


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


def test_password_reset_email_task_sends_reset_link(monkeypatch):
    sent_emails = []
    monkeypatch.setattr(
        email_tasks,
        "_send_email",
        lambda recipient, subject, body: sent_emails.append(
            (recipient, subject, body)
        ),
    )

    result = email_tasks.send_password_reset_email.run(
        recipient_email="member@example.com",
        username="Member Name",
        reset_url="https://example.com/reset-password?token=secret",
    )

    recipient, subject, body = sent_emails[0]
    assert result == {"status": "success"}
    assert recipient == "member@example.com"
    assert subject == "Reset your Taskflow password"
    assert "https://example.com/reset-password?token=secret" in body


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
    assert response.json()["role"] == "team_leader"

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
        schemas.TaskCreate(title="Member task"),
        user_id=2,
    )
    task_assigned_to_member = service.create_task(
        db_session,
        schemas.TaskCreate(title="Assigned task", assignee_id=2),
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
    assert db_session.query(models.User).filter_by(id=2).first() is None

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
        schemas.TaskCreate(title="Keep this task"),
        user_id=2,
    )
    monkeypatch.setattr("app.bootstrap_manager.delete_cached_user", lambda _: None)

    manager = bootstrap_manager(
        db_session,
        "user2@example.com",
        "new-secure-password",
    )

    assert manager.id == 2
    assert manager.role == models.ROLE_SUPER_ADMIN
    assert verify_password("new-secure-password", manager.password)
    assert db_session.query(models.Task).filter_by(id=task.id).one()


def test_manager_bootstrap_cli_reads_credentials_from_project_env(
    tmp_path,
    monkeypatch,
):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TASK_MANAGER_EMAIL=manager@example.com\n"
        "TASK_MANAGER_PASSWORD=temporary-test-password\n",
        encoding="utf-8",
    )
    manager = type("Manager", (), {"id": 7})()
    database = type("Database", (), {"close": lambda self: None})()
    captured = {}

    def fake_bootstrap(db, email, password):
        captured.update(db=db, email=email, password=password)
        return manager

    monkeypatch.setattr(bootstrap_manager_module, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(bootstrap_manager_module, "SessionLocal", lambda: database)
    monkeypatch.setattr(bootstrap_manager_module, "bootstrap_manager", fake_bootstrap)
    monkeypatch.delenv("TASK_MANAGER_EMAIL", raising=False)
    monkeypatch.delenv("TASK_MANAGER_PASSWORD", raising=False)

    bootstrap_manager_module.main()

    assert captured == {
        "db": database,
        "email": "manager@example.com",
        "password": "temporary-test-password",
    }


def test_registration_queues_welcome_email_with_celery(
    api_client,
    monkeypatch,
):
    queued = []
    monkeypatch.setattr(
        email_tasks.send_welcome_email,
        "delay",
        lambda **kwargs: queued.append(kwargs),
    )

    response = api_client.post(
        "/users/register",
        json={
            "name": "New User",
            "email": "New-User@Example.com",
            "password": "secure-password",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "new-user@example.com"
    assert queued == [
        {
            "user_email": "new-user@example.com",
            "username": "New User",
        }
    ]


def test_email_is_lowercase_unique_and_login_is_case_insensitive(
    api_client,
    monkeypatch,
):
    monkeypatch.setattr(
        email_tasks.send_welcome_email,
        "delay",
        lambda **kwargs: None,
    )

    response = api_client.post(
        "/users/register",
        json={
            "name": "Mihir Example",
            "email": "Mihir@Example.com",
            "password": "secure-password",
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == "mihir@example.com"

    duplicate_response = api_client.post(
        "/users/register",
        json={
            "name": "Other Example",
            "email": "mihir@example.com",
            "password": "secure-password",
        },
    )
    assert duplicate_response.status_code == 409

    login_response = api_client.post(
        "/users/token",
        data={
            "username": "MIHIR@EXAMPLE.COM",
            "password": "secure-password",
        },
    )
    assert login_response.status_code == 200

    current_user_response = api_client.get(
        "/users/me",
        headers={
            "Authorization": (
                f"Bearer {login_response.json()['access_token']}"
            )
        },
    )
    assert current_user_response.status_code == 200
    assert current_user_response.json()["role"] == "member"


def test_registration_succeeds_when_welcome_email_cannot_be_queued(
    api_client,
    monkeypatch,
    caplog,
):
    def fail_to_queue(**kwargs):
        raise email_tasks.OperationalError("Broker unavailable")

    monkeypatch.setattr(
        email_tasks.send_welcome_email,
        "delay",
        fail_to_queue,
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
    assert "Welcome email could not be queued" in caplog.text


def test_registration_requires_a_full_name(api_client, monkeypatch):
    monkeypatch.setattr(
        email_tasks.send_welcome_email,
        "delay",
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
            "email": "Updated-Member@Example.com",
            "bio": "  Working with the team.  ",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Member"
    assert response.json()["email"] == "updated-member@example.com"
    assert response.json()["bio"] == "Working with the team."
    assert db_session.query(models.User).filter_by(id=2).one().bio == (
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
            "email": "USER3@EXAMPLE.COM",
            "bio": None,
        },
    )

    assert response.status_code == 409


def test_admin_user_update_normalizes_email(api_client, db_session):
    headers = {
        "Authorization": f"Bearer {create_access_token({'user_id': 1})}"
    }

    response = api_client.put(
        "/users/2",
        headers=headers,
        json={
            "name": "Updated Member",
            "email": "Updated-Member@Example.com",
            "password": "new-secure-password",
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == "updated-member@example.com"
    assert db_session.query(models.User).filter_by(id=2).one().email == (
        "updated-member@example.com"
    )


def test_user_can_change_password_with_their_current_password(
    api_client,
    db_session,
):
    user = db_session.query(models.User).filter_by(id=2).one()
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
        db_session.query(models.User).filter_by(id=2).one().password,
    )


def test_password_reset_link_is_generic_single_use_and_expires(
    api_client,
    db_session,
    monkeypatch,
):
    queued = []
    monkeypatch.setattr(
        email_tasks.send_password_reset_email,
        "delay",
        lambda **kwargs: queued.append(kwargs),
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
    assert queued[0]["recipient_email"] == "user2@example.com"
    token = re.search(
        r"/reset-password\?token=([A-Za-z0-9_-]+)",
        queued[0]["reset_url"],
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
        db_session.query(models.User).filter_by(id=2).one().password,
    )

    api_client.post(
        "/users/forgot-password",
        json={"email": "user2@example.com"},
    )
    reset_user = db_session.query(models.User).filter_by(id=2).one()
    reset_user.password_reset_expires_at = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    )
    db_session.commit()
    expired_token = re.search(
        r"/reset-password\?token=([A-Za-z0-9_-]+)",
        queued[-1]["reset_url"],
    ).group(1)
    expired_response = api_client.post(
        "/users/reset-password",
        json={
            "token": expired_token,
            "new_password": "expired-secure-password",
        },
    )

    assert expired_response.status_code == 400
