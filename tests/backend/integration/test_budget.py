from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from data.entities.budget import Budget
from data.entities.expense import Expense
from data.entities.incomes import Income
from data.entities.user import User
from data.repositories.budgets_repository import calculate_real
from tests.backend.conftest import create_test_token, test_user

MONTH_NAMES = [
    "Январь",
    "Февраль",
    "Март",
    "Апрель",
    "Май",
    "Июнь",
    "Июль",
    "Август",
    "Сентябрь",
    "Октябрь",
    "Ноябрь",
    "Декабрь",
]


@pytest.mark.asyncio
async def test_real_budget_uses_only_requested_month(db_session):
    now = datetime.now()
    user_uuid = "budget-period-user"
    db_session.add(
        User(
            uuid=user_uuid,
            email="budget.period@example.com",
            password="not-used",
        )
    )
    db_session.add_all(
        [
            Income(
                user_uuid=user_uuid,
                name="Current income",
                value=Decimal("100.00"),
                month=now.month,
                year=now.year,
            ),
            Expense(
                user_uuid=user_uuid,
                name="Current expense",
                value=Decimal("30.00"),
                month=now.month,
                year=now.year,
            ),
            Income(
                user_uuid=user_uuid,
                name="Previous income",
                value=Decimal("1000.00"),
                month=12 if now.month == 1 else now.month - 1,
                year=now.year,
            ),
        ]
    )
    await db_session.commit()

    result = await calculate_real(
        db_session,
        user_uuid,
        MONTH_NAMES[now.month - 1],
        now.year,
    )

    assert result == Decimal("70.00")


@pytest.mark.asyncio
async def test_plan_actual_and_search_by_type_and_year(client, db_session):
    now = datetime.now()
    month = MONTH_NAMES[now.month - 1]
    db_session.add_all(
        [
            Income(
                user_uuid=test_user["uuid"],
                name="Salary",
                value=Decimal("120000.00"),
                month=now.month,
                year=now.year,
            ),
            Expense(
                user_uuid=test_user["uuid"],
                name="Costs",
                value=Decimal("35000.00"),
                month=now.month,
                year=now.year,
            ),
        ]
    )
    await db_session.commit()

    headers = {"Authorization": f"Bearer {create_test_token(['user'])}"}
    real_response = await client.patch(
        "/budgets",
        json={"type": "real", "month": month, "year": now.year, "value": 0},
        headers=headers,
    )
    theory_response = await client.patch(
        "/budgets",
        json={"type": "theory", "month": month, "year": now.year, "value": 50000},
        headers=headers,
    )
    assert real_response.status_code == 200
    assert theory_response.status_code == 200

    real_search = await client.get(
        "/budgets/search",
        params={"type": "real", "year": now.year},
        headers=headers,
    )
    theory_search = await client.get(
        "/budgets/search",
        params={"type": "theory", "year": now.year},
        headers=headers,
    )
    assert real_search.json()["budgets"] == [{"type": "real", "month": month, "year": now.year, "value": "85000.00"}]
    assert theory_search.json()["budgets"] == [
        {"type": "theory", "month": month, "year": now.year, "value": "50000.00"}
    ]
    assert len((await db_session.execute(select(Budget))).scalars().all()) == 2
