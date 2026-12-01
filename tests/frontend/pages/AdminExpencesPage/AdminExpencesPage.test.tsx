import { beforeEach, describe, expect, it, vi } from "vitest"
import { screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { AdminExpencesPage } from "../../../../src/frontend/src/pages/AdminExpencesPage"
import { renderWithProviders } from "../../test-utils"

vi.mock("../../../../src/frontend/src/api/statService", () => ({
  default: {
    getStat: vi.fn(),
  },
}))

import statService from "../../../../src/frontend/src/api/statService"

describe("AdminExpencesPage", () => {
  beforeEach(() => {
    vi.mocked(statService.getStat).mockReset()
  })

  const renderPage = async () => {
    const user = userEvent.setup()
    renderWithProviders(<AdminExpencesPage />, { route: "/admin/expenses" })
    await screen.findByRole("heading", { name: "Расходы пользователей" })
    return user
  }

  it("asks for the statistic type before sending a request", async () => {
    // Исходное состояние: открыта форма без выбранных параметров.
    const user = await renderPage()
    expect(screen.getByLabelText("Показатель")).toHaveValue("")
    expect(statService.getStat).not.toHaveBeenCalled()

    // Действие: администратор запускает поиск.
    await user.click(screen.getByRole("button", { name: "Найти" }))

    // Ожидаемый результат: показана первая ошибка, запрос отсутствует.
    expect(screen.getByText("Выберите показатель")).toBeInTheDocument()
    expect(statService.getStat).not.toHaveBeenCalled()
  })

  it("asks for the year before sending a request", async () => {
    // Исходное состояние: показатель выбран, год и месяц не выбраны.
    const user = await renderPage()
    await user.selectOptions(screen.getByLabelText("Показатель"), "Среднее")
    expect(screen.getByLabelText("Год")).toHaveValue("")

    // Действие: администратор запускает поиск.
    await user.click(screen.getByRole("button", { name: "Найти" }))

    // Ожидаемый результат: показана ошибка года, запрос отсутствует.
    expect(screen.getByText("Выберите год")).toBeInTheDocument()
    expect(statService.getStat).not.toHaveBeenCalled()
  })

  it("asks for the month before sending a request", async () => {
    // Исходное состояние: показатель и год выбраны, месяц не выбран.
    const user = await renderPage()
    await user.selectOptions(screen.getByLabelText("Показатель"), "Среднее")
    await user.selectOptions(screen.getByLabelText("Год"), "2026")
    expect(screen.getByLabelText("Месяц")).toHaveValue("")

    // Действие: администратор запускает поиск.
    await user.click(screen.getByRole("button", { name: "Найти" }))

    // Ожидаемый результат: показана ошибка месяца, запрос отсутствует.
    expect(screen.getByText("Выберите месяц")).toBeInTheDocument()
    expect(statService.getStat).not.toHaveBeenCalled()
  })

  it("shows statistics for valid input", async () => {
    // Исходное состояние: API готов вернуть набор A, форма полностью заполнена.
    const user = await renderPage()
    vi.mocked(statService.getStat).mockResolvedValueOnce({ value: 1750, count: 2 })
    await user.selectOptions(screen.getByLabelText("Показатель"), "Среднее")
    await user.selectOptions(screen.getByLabelText("Год"), "2026")
    await user.selectOptions(screen.getByLabelText("Месяц"), "Ноябрь")

    // Действие: администратор запускает поиск.
    await user.click(screen.getByRole("button", { name: "Найти" }))

    // Ожидаемый результат: один запрос с введёнными данными и результат API.
    expect(statService.getStat).toHaveBeenCalledTimes(1)
    expect(statService.getStat).toHaveBeenCalledWith("e", "Среднее", 2026, "Ноябрь")
    expect(await screen.findByText("Результат: 1750, количество пользователей: 2")).toBeInTheDocument()
  })

  it("accepts all months as a valid period", async () => {
    // Исходное состояние: выбран допустимый специальный период «Все».
    const user = await renderPage()
    vi.mocked(statService.getStat).mockResolvedValueOnce({ value: 3500, count: 2 })
    await user.selectOptions(screen.getByLabelText("Показатель"), "Сумма")
    await user.selectOptions(screen.getByLabelText("Год"), "2026")
    await user.selectOptions(screen.getByLabelText("Месяц"), "Все")

    // Действие: администратор запускает поиск.
    await user.click(screen.getByRole("button", { name: "Найти" }))

    // Ожидаемый результат: период принят и результат API отображён.
    expect(statService.getStat).toHaveBeenCalledTimes(1)
    expect(statService.getStat).toHaveBeenCalledWith("e", "Сумма", 2026, "Все")
    expect(screen.queryByText("Выберите месяц")).not.toBeInTheDocument()
    expect(await screen.findByText("Результат: 3500, количество пользователей: 2")).toBeInTheDocument()
  })

  it("clears the validation error after the form is corrected", async () => {
    // Исходное состояние: предыдущая попытка завершилась ошибкой валидации.
    const user = await renderPage()
    await user.click(screen.getByRole("button", { name: "Найти" }))
    expect(screen.getByText("Выберите показатель")).toBeInTheDocument()

    vi.mocked(statService.getStat).mockResolvedValueOnce({ value: 1750, count: 2 })
    await user.selectOptions(screen.getByLabelText("Показатель"), "Среднее")
    await user.selectOptions(screen.getByLabelText("Год"), "2026")
    await user.selectOptions(screen.getByLabelText("Месяц"), "Ноябрь")

    // Действие: администратор повторяет поиск после исправления формы.
    await user.click(screen.getByRole("button", { name: "Найти" }))

    // Ожидаемый результат: ошибка очищена, выполнен один корректный запрос.
    expect(screen.queryByText("Выберите показатель")).not.toBeInTheDocument()
    expect(statService.getStat).toHaveBeenCalledTimes(1)
    expect(await screen.findByText("Результат: 1750, количество пользователей: 2")).toBeInTheDocument()
  })
})
