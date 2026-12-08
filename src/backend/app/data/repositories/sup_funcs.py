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


def month_to_int(month: str):
    months_dict = {month: i + 1 for i, month in enumerate(MONTH_NAMES)}
    return months_dict[month]
