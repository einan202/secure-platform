import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import App from "../App";
import { AuthProvider } from "../auth";
import { fakeApi } from "./fakeApi";

const user = (role: string) => ({ id: "usr-1", email: `${role}@penguwave.io`, role, status: "active" });
const hostile = '<img src="x" onerror="window.hacked=1">';
const event = {
  id: "evt-1", timestamp: "2025-02-18T14:32:01Z", severity: "HIGH", title: "Alert", description: hostile,
  assetHostname: "web-01", sourceName: "external-host-1", tags: [], userId: "usr-1",
};

function open(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}

function signedInAs(role: string) {
  localStorage.setItem("token", "t");
  return fakeApi({
    "GET /api/auth/me": [200, user(role)],
    "GET /api/events": [200, [event]],
    "GET /api/users": [200, [user("admin")]],
  });
}

describe("access", () => {
  it.each(["/", "/events", "/users", "/nope"])("shows only the login form at %s when signed out", (path) => {
    const fetchMock = fakeApi({});
    open(path);
    expect(screen.getByRole("button", { name: "Sign In" })).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("treats a rejected stored token as signed out", async () => {
    localStorage.setItem("token", "stale");
    fakeApi({ "GET /api/auth/me": [401, { error: "Authentication required" }] });
    open("/events");
    expect(await screen.findByRole("button", { name: "Sign In" })).toBeTruthy();
  });

  it.each(["analyst", "viewer"])("redirects a %s away from /users", async (role) => {
    const fetchMock = signedInAs(role);
    open("/users");
    expect(await screen.findByText("Security Events")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Users" })).toBeNull();
    expect(fetchMock.mock.calls.some(([url]) => url.endsWith("/api/users"))).toBe(false);
  });

  it("gives an admin the users page, with no password column", async () => {
    signedInAs("admin");
    open("/users");
    expect(await screen.findByRole("cell", { name: "admin@penguwave.io" })).toBeTruthy();
    expect(screen.queryByRole("columnheader", { name: "Password" })).toBeNull();
  });

  it("shows the server's message when login fails", async () => {
    fakeApi({ "POST /api/auth/login": [401, { error: "Invalid email or password" }] });
    open("/events");
    fireEvent.change(screen.getByPlaceholderText("you@company.com"), { target: { value: "a@b.io" } });
    fireEvent.change(screen.getByPlaceholderText("••••••••"), { target: { value: "wrong" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign In" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Invalid email or password");
  });
});

describe("markup in data is shown as text", () => {
  it("in an event description", async () => {
    signedInAs("analyst");
    open("/events");
    fireEvent.click(await screen.findByRole("cell", { name: "Alert" }));
    expect(screen.getByText(hostile)).toBeTruthy();
    expect(document.querySelector("img")).toBeNull();
  });

  it("in the search box", async () => {
    signedInAs("analyst");
    open("/events");
    await screen.findByRole("cell", { name: "Alert" });
    fireEvent.change(screen.getByPlaceholderText("Search events..."), { target: { value: hostile } });
    expect(screen.getByText(hostile, { selector: "strong" })).toBeTruthy();
    expect(document.querySelector("img")).toBeNull();
  });
});
