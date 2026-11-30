import pytest
from sqlalchemy import select

from data.entities.category import Category
from data.entities.user import User
from tests.backend.conftest import create_test_token

test_category_dto = {"name": "Rent", "type": "expenses"}


@pytest.mark.asyncio
async def test_create_category(client):
    token = create_test_token(["user"])
    response = await client.post(
        "/categories",
        json=test_category_dto,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201


@pytest.mark.asyncio
async def test_get_categories(client):
    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}
    create_response = await client.post(
        "/categories",
        json=test_category_dto,
        headers=headers,
    )
    assert create_response.status_code == 201
    response = await client.get("/categories", headers=headers)

    assert response.status_code == 200
    expenses = response.json()["expenses"]
    assert test_category_dto["name"] in expenses
    assert len(expenses) == 1


@pytest.mark.asyncio
async def test_cannot_edit_or_delete_another_users_category(client, db_session):
    foreign_user_uuid = "foreign-category-user"
    foreign_category_uuid = "foreign-category"
    db_session.add(
        User(
            uuid=foreign_user_uuid,
            email="foreign.category@example.com",
            password="not-used",
        )
    )
    db_session.add(
        Category(
            uuid=foreign_category_uuid,
            name="Private category",
            type="expenses",
            user_uuid=foreign_user_uuid,
        )
    )
    await db_session.commit()

    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}

    edit_response = await client.patch(
        "/categories",
        json={"uuid": foreign_category_uuid, "name": "Changed"},
        headers=headers,
    )
    delete_response = await client.delete(
        "/categories",
        params={"uuid": foreign_category_uuid},
        headers=headers,
    )

    assert edit_response.status_code == 404
    assert delete_response.status_code == 404
    category = await db_session.scalar(select(Category).where(Category.uuid == foreign_category_uuid))
    assert category is not None
    assert category.name == "Private category"
