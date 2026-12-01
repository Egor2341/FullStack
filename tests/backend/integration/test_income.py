from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from data.entities.category import Category
from data.entities.incomes import Income
from data.entities.user import User
from tests.backend.conftest import create_test_token, test_user


@pytest.mark.asyncio
async def test_income_crud_search_and_user_isolation(client, db_session):
    foreign_user_uuid = "foreign-income-user"
    db_session.add_all(
        [
            Category(
                name="Salary",
                type="incomes",
                user_uuid=test_user["uuid"],
            ),
            User(
                uuid=foreign_user_uuid,
                email="foreign.income@example.com",
                password="not-used",
            ),
            Income(
                user_uuid=foreign_user_uuid,
                name="Private income",
                value=Decimal("999.00"),
                month=datetime.now().month,
                year=datetime.now().year,
            ),
        ]
    )
    await db_session.commit()

    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}
    create_response = await client.post(
        "/incomes",
        json={"name": "Salary", "value": 120000},
        headers=headers,
    )
    assert create_response.status_code == 201

    list_response = await client.get("/incomes", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()["items"] == [{"name": "Salary", "value": "120000.00"}]

    edit_response = await client.patch(
        "/incomes",
        json={"name": "Salary", "value": 125000},
        headers=headers,
    )
    assert edit_response.status_code == 200

    search_response = await client.get(
        "/incomes/search",
        params={
            "title": "Salary",
            "year": datetime.now().year,
            "month": "Все",
        },
        headers=headers,
    )
    assert search_response.status_code == 200
    assert search_response.json()["value"] == "125000.00"

    delete_response = await client.delete(
        "/incomes",
        params={"title": "Salary"},
        headers=headers,
    )
    assert delete_response.status_code == 200
    assert (
        await db_session.scalar(
            select(Income).where(
                Income.user_uuid == test_user["uuid"],
                Income.name == "Salary",
            )
        )
        is None
    )
    assert (
        await db_session.scalar(
            select(Income).where(
                Income.user_uuid == foreign_user_uuid,
                Income.name == "Private income",
            )
        )
        is not None
    )
