import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, baht, dt, getToken, setSession } from "./api";

const ORIGINAL_LOCATION = window.location;

function mockFetchOnce(status: number, body: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: status >= 200 && status < 300,
      status,
      statusText: "",
      json: async () => body,
    }),
  );
}

beforeEach(() => {
  localStorage.clear();
  // logout() เขียน window.location.href -> ต้อง mock ไว้ไม่ให้ jsdom พยายาม navigate จริง
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { ...ORIGINAL_LOCATION, href: "" },
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  Object.defineProperty(window, "location", { configurable: true, value: ORIGINAL_LOCATION });
});

describe("baht", () => {
  it("formats with thousands separators and a baht sign", () => {
    expect(baht(1234567)).toBe("1,234,567 ฿");
  });

  it("treats null/undefined as zero", () => {
    expect(baht(null)).toBe("0 ฿");
    expect(baht(undefined)).toBe("0 ฿");
  });
});

describe("dt", () => {
  it("shows a dash for null/undefined", () => {
    expect(dt(null)).toBe("-");
    expect(dt(undefined)).toBe("-");
  });

  it("formats a valid ISO date string", () => {
    expect(dt("2024-01-05T09:03:00")).not.toBe("-");
  });
});

describe("api()", () => {
  it("returns parsed JSON on success", async () => {
    mockFetchOnce(200, { ok: true });
    await expect(api("/api/ping")).resolves.toEqual({ ok: true });
  });

  it("logs out and throws on 401", async () => {
    mockFetchOnce(401, {});
    setSession("tok", { user_id: 1, name: "x", email: "x@x.com", role: "staff", staff_id: 1 });
    await expect(api("/api/secret")).rejects.toThrow("กรุณาเข้าสู่ระบบใหม่");
    expect(getToken()).toBeNull();
    expect(window.location.href).toBe("/login");
  });

  it("extracts the FastAPI detail message on error responses", async () => {
    mockFetchOnce(400, { detail: "ข้อมูลไม่ถูกต้อง" });
    await expect(api("/api/x", { auth: false })).rejects.toThrow("ข้อมูลไม่ถูกต้อง");
  });
});
