import { describe, expect, it, vi, beforeEach } from "vitest"

type RejectedHandler = (error: unknown) => unknown

function makeAxiosMock() {
  let responseRejected: RejectedHandler | undefined

  const instance = {
    interceptors: {
      request: { use: vi.fn() },
      response: {
        use: vi.fn((_onFulfilled: unknown, onRejected: RejectedHandler) => {
          responseRejected = onRejected
        }),
      },
    },
  }

  const axios = {
    create: vi.fn(() => instance),
    post: vi.fn(),
  }

  return { axios, instance, getResponseRejected: () => responseRejected }
}

describe("axiosInstance (session expiry)", () => {
  beforeEach(() => {
    localStorage.clear()
    window.location.href = "http://localhost/main"
  })

  it("clears tokens and redirects to /welcome when refresh fails after 401", async () => {
    vi.resetModules()
    const mock = makeAxiosMock()

    vi.doMock("axios", () => ({ default: mock.axios }))

    localStorage.setItem("accessToken", "old")
    localStorage.setItem("refreshToken", "bad-refresh")

    mock.axios.post.mockRejectedValueOnce(new Error("refresh failed"))

    await import("../../../src/frontend/src/api/axiosInstance")

    const rejected = mock.getResponseRejected()
    expect(rejected).toBeTypeOf("function")

    await expect(
      rejected?.({
        response: { status: 401 },
        config: { headers: {} },
      })
    ).rejects.toThrow("refresh failed")

    expect(localStorage.getItem("accessToken")).toBeNull()
    expect(localStorage.getItem("refreshToken")).toBeNull()
    expect(window.location.href).toContain("/welcome")
  })

  it("clears tokens and redirects to /welcome when refresh fails for an expired token", async () => {
    vi.resetModules()
    const mock = makeAxiosMock()
    vi.doMock("axios", () => ({ default: mock.axios }))

    localStorage.setItem("accessToken", "old")
    localStorage.setItem("refreshToken", "bad-refresh")

    mock.axios.post.mockRejectedValueOnce(new Error("refresh failed"))

    await import("../../../src/frontend/src/api/axiosInstance")

    const rejected = mock.getResponseRejected()
    await expect(
      rejected?.({
        response: { status: 403, data: { detail: "The token has expired" } },
        config: { headers: {} },
      })
    ).rejects.toThrow("refresh failed")

    expect(localStorage.getItem("accessToken")).toBeNull()
    expect(localStorage.getItem("refreshToken")).toBeNull()
    expect(window.location.href).toContain("/welcome")
  })

  it("does not refresh when 403 is a permissions error", async () => {
    vi.resetModules()
    const mock = makeAxiosMock()
    vi.doMock("axios", () => ({ default: mock.axios }))

    localStorage.setItem("accessToken", "valid")
    localStorage.setItem("refreshToken", "valid-refresh")

    await import("../../../src/frontend/src/api/axiosInstance")

    const rejected = mock.getResponseRejected()
    const permissionError = {
      response: { status: 403, data: { detail: "You don't have enough permissions" } },
      config: { headers: {} },
    }

    await expect(rejected?.(permissionError)).rejects.toBe(permissionError)
    expect(mock.axios.post).not.toHaveBeenCalled()
    expect(localStorage.getItem("accessToken")).toBe("valid")
    expect(localStorage.getItem("refreshToken")).toBe("valid-refresh")
  })
})

