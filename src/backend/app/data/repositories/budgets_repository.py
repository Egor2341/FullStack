import datetime
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from data.entities.budget import Budget
from data.entities.expense import Expense
from data.entities.incomes import Income
from data.repositories.sup_funcs import MONTH_NAMES, month_to_int
from models.budgets.budget import BudgetDto
from models.budgets.list_budgets import ListBudgets
from models.budgets.search_result import SearchResultBudgets


async def get_budgets(session: AsyncSession, user_uuid: str) -> ListBudgets:
    query = select(Budget).filter_by(user_uuid=user_uuid, year=datetime.datetime.now().year)

    result = await session.execute(query)
    budgets = result.scalars().all()

    return ListBudgets(
        real=await get_real_budgets(session, user_uuid, datetime.datetime.now().year),
        theory=[
            BudgetDto(type=bud.type, month=bud.month, year=bud.year, value=bud.value)
            for bud in budgets
            if bud.type == "theory"
        ],
    )


async def get_real_budgets(session: AsyncSession, user_uuid: str, year: int):
    # Saved real budgets identify periods, but their values are only snapshots.
    # Always derive the actual balance from current operations.
    result = await session.execute(
        select(Budget.month).filter_by(user_uuid=user_uuid, year=year, type="real")
    )
    totals = {month_to_int(month): Decimal(0) for month in result.scalars().all()}
    now = datetime.datetime.now()
    if year == now.year:
        totals.setdefault(now.month, Decimal(0))

    for model, sign in ((Income, 1), (Expense, -1)):
        result = await session.execute(
            select(model.month, func.sum(model.value))
            .filter_by(user_uuid=user_uuid, year=year)
            .group_by(model.month)
        )
        for month, value in result.all():
            totals[month] = totals.get(month, Decimal(0)) + sign * value

    return [
        BudgetDto(type="real", month=MONTH_NAMES[month - 1], year=year, value=value)
        for month, value in sorted(totals.items())
    ]


async def calculate_real(session: AsyncSession, user_uuid: str, month: str, year: int):
    month_number = month_to_int(month)
    query = select(Expense).filter_by(
        user_uuid=user_uuid,
        month=month_number,
        year=year,
    )
    result = await session.execute(query)
    expenses = result.scalars().all()

    query = select(Income).filter_by(
        user_uuid=user_uuid,
        month=month_number,
        year=year,
    )
    result = await session.execute(query)
    incomes = result.scalars().all()

    return sum([inc.value for inc in incomes], Decimal(0)) - sum([exp.value for exp in expenses], Decimal(0))


async def edit_budgets(session: AsyncSession, data: BudgetDto, user_uuid: str):
    if data.type == "real":
        data.value = await calculate_real(session, user_uuid, data.month, data.year)

    query = select(Budget).filter_by(user_uuid=user_uuid, type=data.type, month=data.month, year=data.year)

    result = await session.execute(query)
    budget = result.first()

    if budget:
        await session.execute(
            update(Budget)
            .where(
                Budget.user_uuid == user_uuid,
                Budget.type == data.type,
                Budget.month == data.month,
                Budget.year == data.year,
            )
            .values(value=data.value)
        )
    else:
        new_budget = Budget(
            user_uuid=user_uuid,
            type=data.type,
            month=data.month,
            year=data.year,
            value=data.value,
        )

        session.add(new_budget)


async def search_budgets(session: AsyncSession, user_uuid: str, type: str, year: int):
    if type == "real":
        return SearchResultBudgets(budgets=await get_real_budgets(session, user_uuid, year))

    query = select(Budget).filter_by(user_uuid=user_uuid, year=year, type=type)
    result = await session.execute(query)
    budgets = result.scalars().all()

    return SearchResultBudgets(
        budgets=[BudgetDto(type=type, month=bud.month, year=bud.year, value=bud.value) for bud in budgets]
    )
