import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

const { apiMock, setSessionMock, replace } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  setSessionMock: vi.fn(),
  replace: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));
vi.mock("@/lib/api", () => ({ api: apiMock, setSession: setSessionMock }));

import Login from "./page";

function fillAndSubmit(email: string, password: string) {
  // ฟอร์มจริงไม่ได้ผูก <label> กับ input ด้วย htmlFor/id (ไม่ใช่ a11y ที่ดี แต่เป็นของเดิม)
  // จึงใช้ role สำหรับช่องอีเมล (input type="email" มี role=textbox) และ query ตรงสำหรับรหัสผ่าน
  fireEvent.change(screen.getByRole("textbox"), { target: { value: email } });
  const pw = document.querySelector('input[type="password"]') as HTMLInputElement;
  fireEvent.change(pw, { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: /เข้าสู่ระบบ/ }));
}

afterEach(() => {
  apiMock.mockReset();
  setSessionMock.mockReset();
  replace.mockReset();
});

describe("Login page", () => {
  it("logs in an admin and redirects to /admin", async () => {
    apiMock.mockResolvedValue({
      access_token: "tok",
      user: { user_id: 1, name: "ผู้ดูแล", email: "admin@vris.local", role: "admin", staff_id: null },
    });
    render(<Login />);
    fillAndSubmit("admin@vris.local", "admin1234");
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/admin"));
    expect(setSessionMock).toHaveBeenCalledWith("tok", expect.objectContaining({ role: "admin" }));
  });

  it("logs in a staff user and redirects to /staff", async () => {
    apiMock.mockResolvedValue({
      access_token: "tok",
      user: { user_id: 2, name: "พนักงาน", email: "staff@vris.local", role: "staff", staff_id: 1 },
    });
    render(<Login />);
    fillAndSubmit("staff@vris.local", "staff1234");
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/staff"));
  });

  it("shows the server error message when login is rejected", async () => {
    apiMock.mockRejectedValue(new Error("อีเมลหรือรหัสผ่านไม่ถูกต้อง"));
    render(<Login />);
    fillAndSubmit("staff@vris.local", "wrong");
    expect(await screen.findByText("อีเมลหรือรหัสผ่านไม่ถูกต้อง")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });

  it("shows a friendly message when the server is unreachable", async () => {
    apiMock.mockRejectedValue(new Error("Failed to fetch"));
    render(<Login />);
    fillAndSubmit("staff@vris.local", "staff1234");
    expect(await screen.findByText(/เชื่อมต่อเซิร์ฟเวอร์ไม่ได้/)).toBeInTheDocument();
  });
});
