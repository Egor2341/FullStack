from datetime import datetime
from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy import select

from data.entities.expense import Expense
from data.entities.user import User
from data.repositories.category_repository import add_category
from models.categories.category import CategoryDto
from tests.backend.conftest import create_test_token, test_user

test_expense = {"name": "Fuel", "value": 1200.05}

test_category = {"name": "Fuel", "type": "expenses"}


@pytest_asyncio.fixture
async def create_category(db_session):
    await add_category(
        db_session,
        CategoryDto(name=test_category["name"], type=test_category["type"]),
        test_user["uuid"],
    )

    await db_session.commit()


@pytest.mark.asyncio
async def test_create_expense(client, db_session, create_category):
    token = create_test_token(["user"])
    response = await client.post("/expenses", json=test_expense, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 201
    assert response.json() is None

    result = await db_session.execute(
        select(Expense).where(
            Expense.user_uuid == test_user["uuid"],
            Expense.name == test_expense["name"],
        )
    )
    expense = result.scalar_one()

    assert expense.value == Decimal("1200.05")
    assert (expense.year, expense.month) == (datetime.now().year, datetime.now().month)


@pytest.mark.asyncio
async def test_create_expense_returns_422_when_category_does_not_exist(client, db_session):
    token = create_test_token(["user"])
    missing_category_expense = {"name": "Missing category", "value": 150000.00}

    response = await client.post(
        "/expenses",
        json=missing_category_expense,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "The category does not exist"}

    result = await db_session.execute(
        select(Expense).where(
            Expense.user_uuid == test_user["uuid"],
            Expense.name == missing_category_expense["name"],
        )
    )
    assert result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_create_expense_rejects_income_category(client, db_session):
    await add_category(
        db_session,
        CategoryDto(name="Salary only", type="incomes"),
        test_user["uuid"],
    )
    await db_session.commit()
    token = create_test_token(["user"])

    response = await client.post(
        "/expenses",
        json={"name": "Salary only", "value": 100},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "The category does not exist"}


@pytest.mark.asyncio
async def test_get_expenses(client, create_category):
    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}
    create_response = await client.post("/expenses", json=test_expense, headers=headers)
    assert create_response.status_code == 201
    response = await client.get("/expenses", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200

    expenses = response.json()["items"]

    assert {"name": "Fuel", "value": "1200.05"} in expenses
    assert len(expenses) == 1


@pytest.mark.asyncio
async def test_search_expenses(client, create_category):
    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}
    create_response = await client.post("/expenses", json=test_expense, headers=headers)
    assert create_response.status_code == 201
    response = await client.get(
        "/expenses/search",
        params={"title": test_expense["name"], "year": 2026, "month": "Все"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["value"] == "1200.05"


@pytest.mark.asyncio
async def test_edit_delete_and_user_isolation(client, db_session, create_category):
    foreign_user_uuid = "foreign-expense-user"
    db_session.add_all(
        [
            User(
                uuid=foreign_user_uuid,
                email="foreign.expense@example.com",
                password="not-used",
            ),
            Expense(
                user_uuid=foreign_user_uuid,
                name="Private expense",
                value=Decimal("999.00"),
                month=datetime.now().month,
                year=datetime.now().year,
            ),
        ]
    )
    await db_session.commit()

    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}
    create_response = await client.post("/expenses", json=test_expense, headers=headers)
    assert create_response.status_code == 201

    edit_response = await client.patch(
        "/expenses",
        json={"name": test_expense["name"], "value": 1250.25},
        headers=headers,
    )
    assert edit_response.status_code == 200
    edited = await db_session.scalar(
        select(Expense).where(
            Expense.user_uuid == test_user["uuid"],
            Expense.name == test_expense["name"],
        )
    )
    assert edited.value == Decimal("1250.25")

    list_response = await client.get("/expenses", headers=headers)
    assert list_response.json()["items"] == [{"name": "Fuel", "value": "1250.25"}]

    delete_response = await client.delete(
        "/expenses",
        params={"title": test_expense["name"]},
        headers=headers,
    )
    assert delete_response.status_code == 200
    assert await db_session.scalar(select(Expense).where(Expense.uuid == edited.uuid)) is None
    assert await db_session.scalar(select(Expense).where(Expense.user_uuid == foreign_user_uuid)) is not None
