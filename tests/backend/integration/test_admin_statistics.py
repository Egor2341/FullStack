from datetime import datetime
from decimal import Decimal

import pytest

from data.entities.expense import Expense
from data.entities.user import User
from tests.backend.conftest import create_test_token, test_user


@pytest.mark.asyncio
async def test_statistics_average_counts_only_users_with_operations(client, db_session):
    now = datetime.now()
    second_user_uuid = "statistics-second-user"
    user_without_operations_uuid = "statistics-empty-user"
    db_session.add_all(
        [
            User(
                uuid=second_user_uuid,
                email="statistics.second@example.com",
                password="not-used",
            ),
            User(
                uuid=user_without_operations_uuid,
                email="statistics.empty@example.com",
                password="not-used",
            ),
            Expense(
                user_uuid=test_user["uuid"],
                name="First",
                value=Decimal("1000.00"),
                month=now.month,
                year=now.year,
            ),
            Expense(
                user_uuid=second_user_uuid,
                name="Second",
                value=Decimal("2500.00"),
                month=now.month,
                year=now.year,
            ),
        ]
    )
    await db_session.commit()

    headers = {"Authorization": f"Bearer {create_test_token(['admin'])}"}
    response = await client.get(
        "/admin/stat",
        params={
            "type_data": "e",
            "type_value": "Среднее",
            "year": now.year,
            "month": "Все",
        },
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json() == {"count": 2, "value": "1750.00"}


@pytest.mark.asyncio
async def test_statistics_rejects_invalid_period_and_non_admin(client):
    params = {
        "type_data": "e",
        "type_value": "Среднее",
        "year": datetime.now().year,
        "month": "",
    }
    admin_headers = {"Authorization": f"Bearer {create_test_token(['admin'])}"}
    invalid_response = await client.get("/admin/stat", params=params, headers=admin_headers)
    assert invalid_response.status_code == 422

    params["month"] = "Все"
    user_headers = {"Authorization": f"Bearer {create_test_token(['user'])}"}
    forbidden_response = await client.get("/admin/stat", params=params, headers=user_headers)
    assert forbidden_response.status_code == 403
