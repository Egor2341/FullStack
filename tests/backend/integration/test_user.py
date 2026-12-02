import pytest
import jwt
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from data.entities.role import Role
from data.entities.user import User
from services.security import ALGORITHM, SECRET_KEY
from tests.backend.conftest import create_test_token

test_user_data = {"email": "test@example.com", "password": "password123"}


@pytest.mark.asyncio
async def test_roles(db_session):
    result = await db_session.execute(select(Role))
    roles = result.scalars().all()

    names = [r.name for r in roles]

    assert len(roles) == 2
    assert "admin" in names
    assert "user" in names


@pytest.mark.asyncio
async def test_create_user(client):
    response = await client.post("/auth/register", json=test_user_data)
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_invalid_user(client):
    response = await client.post("/auth/register", json={"email": "1231231", "password": "123123123"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_login_and_reject_wrong_password(client):
    register_response = await client.post("/auth/register", json=test_user_data)
    assert register_response.status_code == 201

    login_response = await client.post(
        "/auth/login",
        data={"username": test_user_data["email"], "password": test_user_data["password"]},
    )
    assert login_response.status_code == 200
    body = login_response.json()
    assert body["token_type"] == "bearer"
    assert body["refresh_token"]
    payload = jwt.decode(body["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
    assert payload["roles"] == ["user"]
    assert payload["sub"]

    invalid_response = await client.post(
        "/auth/login",
        data={"username": test_user_data["email"], "password": "wrong123"},
    )
    assert invalid_response.status_code == 422
    assert invalid_response.json() == {"detail": "User not exist"}


@pytest.mark.asyncio
async def test_get_users(client):
    create_response = await client.post("/auth/register", json=test_user_data)
    assert create_response.status_code == 201
    token = create_test_token(["admin"])
    response = await client.get("/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == [{"email": "test@example.com", "roles": ["user"]}]


@pytest.mark.asyncio
async def test_add_admin(client):
    token = create_test_token(["admin"])
    response = await client.post(
        "/admin/add",
        json={"email": "user@example.com"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_delete_admin(client):
    create_response = await client.post("/auth/register", json=test_user_data)
    assert create_response.status_code == 201
    token = create_test_token(["admin"])
    response = await client.post(
        "/admin/delete",
        json={"email": test_user_data["email"]},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_admin_role_lifecycle_protection_and_access_control(client, db_session):
    create_response = await client.post("/auth/register", json=test_user_data)
    assert create_response.status_code == 201

    user_headers = {"Authorization": f"Bearer {create_test_token(['user'])}"}
    forbidden_response = await client.get("/admin/users", headers=user_headers)
    assert forbidden_response.status_code == 403

    admin_headers = {"Authorization": f"Bearer {create_test_token(['admin'])}"}
    add_response = await client.post(
        "/admin/add",
        json={"email": test_user_data["email"]},
        headers=admin_headers,
    )
    assert add_response.status_code == 200
    user = await db_session.scalar(
        select(User).options(selectinload(User.roles)).where(User.email == test_user_data["email"])
    )
    assert {role.name for role in user.roles} == {"user", "admin"}

    delete_response = await client.post(
        "/admin/delete",
        json={"email": test_user_data["email"]},
        headers=admin_headers,
    )
    assert delete_response.status_code == 200
    await db_session.refresh(user, attribute_names=["roles"])
    assert [role.name for role in user.roles] == ["user"]

    protected_response = await client.post(
        "/admin/delete",
        json={"email": "admin@treasury.com"},
        headers=admin_headers,
    )
    assert protected_response.status_code == 403
