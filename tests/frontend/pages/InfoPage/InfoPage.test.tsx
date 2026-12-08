import { beforeEach, describe, expect, it, vi } from "vitest"
import { screen } from "@testing-library/react"
import { renderWithProviders } from "../../test-utils"
import { InfoPage } from "../../../../src/frontend/src/pages/InfoPage"
import infoService from "../../../../src/frontend/src/api/infoService"

vi.mock("../../../../src/frontend/src/api/infoService", () => ({
  default: { getExchange: vi.fn() },
}))

const exchange = {
  rates: { USD: 83.71, EUR: 90, CNY: 11 },
  updated_at: "2026-12-08T10:00:00Z",
  stale: false,
  message: null,
}

describe("InfoPage", () => {
  beforeEach(() => {
    vi.mocked(infoService.getExchange).mockReset()
  })

  it("shows loading without hiding navigation", () => {
    vi.mocked(infoService.getExchange).mockReturnValue(new Promise(() => {}))
    renderWithProviders(<InfoPage />)
    expect(screen.getByRole("status")).toHaveTextContent("Загрузка курсов")
    expect(screen.getByRole("button", { name: "На главную" })).toBeInTheDocument()
  })

  it("shows rates in RUB and their update time", async () => {
    vi.mocked(infoService.getExchange).mockResolvedValue(exchange)
    renderWithProviders(<InfoPage />)
    expect(await screen.findByText(/USD: 83,71 RUB/)).toBeInTheDocument()
    expect(screen.getByText(/Данные на/)).toBeInTheDocument()
    expect(screen.queryByRole("alert")).not.toBeInTheDocument()
  })

  it("keeps stale rates visible with a warning", async () => {
    vi.mocked(infoService.getExchange).mockResolvedValue({
      ...exchange, stale: true, message: "Обновление временно недоступно.",
    })
    renderWithProviders(<InfoPage />)
    expect(await screen.findByText(/USD: 83,71 RUB/)).toBeInTheDocument()
    expect(screen.getByRole("status")).toHaveTextContent("Показаны последние полученные курсы")
  })

  it("shows a friendly error instead of breaking the page", async () => {
    vi.mocked(infoService.getExchange).mockRejectedValue(new Error("network"))
    renderWithProviders(<InfoPage />)
    expect(await screen.findByRole("alert")).toHaveTextContent("Курсы валют временно недоступны")
    expect(screen.getByRole("button", { name: "На главную" })).toBeInTheDocument()
    expect(screen.queryByText(/USD:/)).not.toBeInTheDocument()
  })

  it("shows the backend explanation when no API key is configured", async () => {
    vi.mocked(infoService.getExchange).mockRejectedValue({
      isAxiosError: true,
      response: { status: 503, data: { detail: "Курсы валют недоступны: на сервере не настроен ключ API." } },
    })
    renderWithProviders(<InfoPage />)
    expect(await screen.findByRole("alert")).toHaveTextContent("не настроен ключ API")
  })
})
