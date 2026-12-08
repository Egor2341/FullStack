import { afterEach, describe, expect, it, vi } from "vitest"
import type { InternalAxiosRequestConfig } from "axios"
import axiosInstance from "../../../src/frontend/src/api/axiosInstance"
import receiptService from "../../../src/frontend/src/api/receiptService"

describe("receipt upload request format", () => {
  const originalAdapter = axiosInstance.defaults.adapter

  afterEach(() => {
    axiosInstance.defaults.adapter = originalAdapter
    vi.restoreAllMocks()
    localStorage.clear()
  })

  it("preserves the file as FormData instead of serializing it to JSON", async () => {
    const file = new File(["receipt-content"], "receipt.jpg", { type: "image/jpeg" })
    const formData = new FormData()
    formData.append("file", file)
    localStorage.setItem("accessToken", "test-token")
    let request: InternalAxiosRequestConfig | undefined
    axiosInstance.defaults.adapter = async config => {
      request = config
      return { data: null, status: 201, statusText: "Created", headers: {}, config }
    }

    await receiptService.addReceipt(formData)

    expect(request?.url).toBe("/receipts")
    expect(request?.data).toBe(formData)
    expect((request?.data as FormData).get("file")).toBe(file)
    expect(request?.headers.get("Content-Type")).not.toBe("application/json")
    expect(request?.headers.get("Authorization")).toBe("Bearer test-token")
  })
})
