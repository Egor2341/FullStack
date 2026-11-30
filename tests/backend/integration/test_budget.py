from datetime import datetime
from decimal import Decimal

import pytest

from data.entities.expense import Expense
from data.entities.incomes import Income
from data.entities.user import User
from data.repositories.budgets_repository import calculate_real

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
