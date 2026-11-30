from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from data.repositories.user_repository import get_statistics


@pytest.mark.asyncio
async def test_average_statistics_is_zero_when_there_are_no_users():
    session = AsyncMock()
    query_result = MagicMock()
    query_result.all.return_value = []
    session.execute.return_value = query_result

    result = await get_statistics(
        session,
        type_data="e",
        type_value="Среднее",
        year=2026,
        month="Все",
    )

    assert result.count == 0
    assert result.value == Decimal(0)
