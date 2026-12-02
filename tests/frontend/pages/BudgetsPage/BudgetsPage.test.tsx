import { beforeEach, describe, expect, it, vi } from "vitest"
import { screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { BudgetsPage } from "../../../../src/frontend/src/pages/BudgetsPage"
import { renderWithProviders } from "../../test-utils"

vi.mock("../../../../src/frontend/src/api/budgetService", () => ({
  default: {
    editBudget: vi.fn(),
    getBudgets: vi.fn(),
    getSearch: vi.fn(),
  },
}))

import budgetService from "../../../../src/frontend/src/api/budgetService"

describe("BudgetsPage", () => {
  beforeEach(() => {
    vi.mocked(budgetService.editBudget).mockReset()
    vi.mocked(budgetService.getBudgets).mockReset()
    vi.mocked(budgetService.getSearch).mockReset()
    vi.mocked(budgetService.editBudget).mockResolvedValue(undefined)
    vi.mocked(budgetService.getBudgets).mockResolvedValue({
      real: [],
      theory: [],
    })
  })

  it("shows every month returned by a yearly budget search", async () => {
    const user = userEvent.setup()
    vi.mocked(budgetService.getSearch).mockResolvedValueOnce({
      budgets: [
        {
          type: "real",
          month: "Январь",
          year: new Date().getFullYear(),
          value: "85000.00",
        },
      ],
    })

    renderWithProviders(<BudgetsPage />)
    await screen.findByRole("heading", { name: "Бюджет" })

    await user.selectOptions(
      screen.getAllByRole("combobox")[0],
      String(new Date().getFullYear())
    )
    await user.click(screen.getAllByRole("button", { name: "Поиск" })[0])

    expect(await screen.findByText(`Январь ${new Date().getFullYear()}`)).toBeInTheDocument()
    expect(screen.getByText("85000.00")).toBeInTheDocument()
  })
})
