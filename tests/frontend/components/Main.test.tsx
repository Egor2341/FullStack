import { describe, expect, it, vi } from "vitest"
import { MemoryRouter, Route, Routes } from "react-router-dom"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import authService from "../../../src/frontend/src/api/authService"
import { Main } from "../../../src/frontend/src/components/main"

vi.mock("../../../src/frontend/src/api/authService", () => ({
  default: {
    hasRole: vi.fn(),
  },
}))

describe("Main button navigation", () => {
  it.each([
    { roles: ["user"], destination: "USER_HOME" },
    { roles: ["admin"], destination: "ADMIN_HOME" },
    { roles: ["user", "admin"], destination: "ADMIN_HOME" },
  ])("returns $roles to $destination", async ({ roles, destination }) => {
    vi.mocked(authService.hasRole).mockImplementation(role => roles.includes(role))
    const user = userEvent.setup()

    render(
      <MemoryRouter initialEntries={["/categories"]}>
        <Routes>
          <Route path="/categories" element={<Main />} />
          <Route path="/main" element={<div>USER_HOME</div>} />
          <Route path="/admin/main" element={<div>ADMIN_HOME</div>} />
        </Routes>
      </MemoryRouter>
    )

    await user.click(screen.getByRole("button", { name: "На главную" }))

    expect(await screen.findByText(destination)).toBeInTheDocument()
  })
})
