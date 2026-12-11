import { describe, expect, it, vi } from "vitest";
import { getEvents, login, logout, setUnauthorizedHandler } from "../api";
import { fakeApi } from "./fakeApi";

describe("api wrapper", () => {
  it("uses the base URL from the environment and sends the token", async () => {
    localStorage.setItem("token", "abc");
    const fetchMock = fakeApi({ "GET /api/events": [200, []] });
    await getEvents();
    expect(fetchMock.mock.calls[0][0]).toBe("http://api.test/api/events");
    expect(fetchMock.mock.calls[0][1].headers).toEqual({ Authorization: "Bearer abc" });
  });

  it("fails clearly, without any request, when VITE_API_URL is missing", async () => {
    vi.stubEnv("VITE_API_URL", "");
    const fetchMock = fakeApi({});
    await expect(getEvents()).rejects.toThrow("VITE_API_URL is not set");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("does not store a token when login fails", async () => {
    fakeApi({ "POST /api/auth/login": [401, { error: "Invalid email or password" }] });
    await expect(login("a@b.io", "x")).rejects.toThrow("Invalid email or password");
    expect(localStorage.getItem("token")).toBeNull();
  });

  it("ends the session when a signed-in request gets 401", async () => {
    localStorage.setItem("token", "expired");
    const signedOut = vi.fn();
    setUnauthorizedHandler(signedOut);
    fakeApi({ "GET /api/events": [401, { error: "Authentication required" }] });
    await expect(getEvents()).rejects.toThrow();
    expect(signedOut).toHaveBeenCalledOnce();
    expect(localStorage.getItem("token")).toBeNull();
  });

  it("forgets the token on logout even if the server is unreachable", async () => {
    localStorage.setItem("token", "abc");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    await expect(logout()).rejects.toThrow("Cannot reach the server.");
    expect(localStorage.getItem("token")).toBeNull();
  });

  it("warns that a timed-out change may still have happened", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new DOMException("slow", "TimeoutError")));
    await expect(getEvents()).rejects.toThrow("may still have been applied");
  });

  it("handles an error response that is not JSON", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("<html>502</html>", { status: 502 })));
    await expect(getEvents()).rejects.toThrow("Request failed.");
  });
});
