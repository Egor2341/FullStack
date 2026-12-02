import { beforeEach, describe, expect, it, vi } from "vitest"
import authService from "../../../src/frontend/src/api/authService"

describe("authService logout", () => {
  beforeEach(() => {
    localStorage.clear()
  })

  it("clears both tokens and redirects to welcome", () => {
    localStorage.setItem("accessToken", "access")
    localStorage.setItem("refreshToken", "refresh")
    const redirect = vi.fn()

    authService.logout(redirect)

    expect(localStorage.getItem("accessToken")).toBeNull()
    expect(localStorage.getItem("refreshToken")).toBeNull()
    expect(redirect).toHaveBeenCalledOnce()
    expect(redirect).toHaveBeenCalledWith("/welcome")
  })
})
