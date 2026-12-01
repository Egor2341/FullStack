const STATISTIC_TYPES = new Set(["Сумма", "Среднее"])
const STATISTIC_MONTHS = new Set([
  "Все",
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
])

export const validateStatisticsParams = (infoType: string, year: number, month: string): string | null => {
  if (!STATISTIC_TYPES.has(infoType)) {
    return "Выберите показатель"
  }

  if (!Number.isInteger(year) || year <= 0) {
    return "Выберите год"
  }

  if (!STATISTIC_MONTHS.has(month)) {
    return "Выберите месяц"
  }

  return null
}
