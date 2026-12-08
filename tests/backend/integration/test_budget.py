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


@pytest.mark.asyncio
@pytest.mark.parametrize("operation,sign", [("expenses", -1), ("incomes", 1)])
async def test_real_budget_tracks_operation_crud_without_explicit_recalculation(client, operation, sign):
    now = datetime.now()
    month = MONTH_NAMES[now.month - 1]
    headers = {"Authorization": f"Bearer {create_test_token(['user'])}"}
    period = {"month": month, "year": now.year}
    for budget_type, value in (("real", 999), ("theory", 50000)):
        response = await client.patch(
            "/budgets",
            json={"type": budget_type, **period, "value": value},
            headers=headers,
        )
        assert response.status_code == 200

    response = await client.post(
        "/categories", json={"name": "Budget check", "type": operation}, headers=headers
    )
    assert response.status_code == 201

    async def assert_balance(value):
        response = await client.get("/budgets", headers=headers)
        assert response.status_code == 200
        current = next(b for b in response.json()["real"] if b["month"] == month)
        assert Decimal(current["value"]) == value
        assert response.json()["theory"][0]["value"] == "50000.00"
        response = await client.get(
            "/budgets/search", params={"type": "real", "year": now.year}, headers=headers
        )
        assert response.status_code == 200
        current = next(b for b in response.json()["budgets"] if b["month"] == month)
        assert Decimal(current["value"]) == value

    await assert_balance(Decimal("0"))
    response = await client.post(
        f"/{operation}", json={"name": "Budget check", "value": "1200.05"}, headers=headers
    )
    assert response.status_code == 201
    await assert_balance(sign * Decimal("1200.05"))
    response = await client.patch(
        f"/{operation}", json={"name": "Budget check", "value": "1250.25"}, headers=headers
    )
    assert response.status_code == 200
    await assert_balance(sign * Decimal("1250.25"))
    response = await client.delete(
        f"/{operation}", params={"title": "Budget check"}, headers=headers
    )
    assert response.status_code == 200
    await assert_balance(Decimal("0"))


@pytest.mark.asyncio
async def test_real_budget_search_derives_unsaved_periods_and_isolates_users(client, db_session):
    year = datetime.now().year - 1
    db_session.add(User(uuid="foreign-budget-user", email="foreign.budget@example.com", password="unused"))
    db_session.add_all([
        Income(user_uuid=test_user["uuid"], name="Salary", value=100, month=1, year=year),
        Expense(user_uuid=test_user["uuid"], name="Costs", value=30, month=1, year=year),
        Expense(user_uuid=test_user["uuid"], name="Costs", value=5, month=2, year=year),
        Income(user_uuid="foreign-budget-user", name="Private", value=999, month=1, year=year),
        Income(user_uuid=test_user["uuid"], name="Other year", value=999, month=1, year=year - 1),
    ])
    await db_session.commit()
    headers = {"Authorization": f"Bearer {create_test_token(['user'])}"}
    response = await client.get(
        "/budgets/search", params={"type": "real", "year": year}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["budgets"] == [
        {"type": "real", "month": "Январь", "year": year, "value": "70.00"},
        {"type": "real", "month": "Февраль", "year": year, "value": "-5.00"},
    ]
