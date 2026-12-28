import axe from "axe-core";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DEFAULT_SETTINGS } from "@/lib/settings";

const push = vi.fn();
const replace = vi.fn();
// RequireAuth now renders the app frame (AppShell), which reads the current path.
vi.mock("next/navigation", () => ({ useRouter: () => ({ push, replace }), usePathname: () => "/dashboard" }));
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

import { AuthForm } from "./AuthForm";
import { OnboardingWizard } from "./OnboardingWizard";
import { RequireAuth } from "./RequireAuth";
import { SettingsForm } from "./SettingsForm";

function json(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
}

let fetchMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  push.mockReset();
  replace.mockReset();
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function expectNoAxeViolations(container: HTMLElement) {
  // color-contrast needs a real layout engine; contrast is checked on the tokens in lib.test.ts.
  const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
}

describe("AuthForm", () => {
  it("shows field errors tied to the inputs and does not call the API", async () => {
    render(<AuthForm mode="register" />);
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    const email = screen.getByLabelText("Email address");
    const password = screen.getByLabelText("Password");
    expect(email.getAttribute("aria-invalid")).toBe("true");
    expect(email.getAttribute("aria-describedby")).toBe("email-error");
    expect(document.getElementById("email-error")?.textContent).toMatch(/Enter your email/);
    expect(password.getAttribute("aria-describedby")).toContain("password-error");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("rejects a short password on register", () => {
    render(<AuthForm mode="register" />);
    fireEvent.change(screen.getByLabelText("Email address"), { target: { value: "a@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "short" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    expect(screen.getByText("Use at least 10 characters.", { selector: "p.error" })).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("goes to onboarding after register", async () => {
    fetchMock.mockReturnValueOnce(json({ id: "1", email: "a@example.com" }, 201));
    render(<AuthForm mode="register" />);
    fireEvent.change(screen.getByLabelText("Email address"), { target: { value: "a@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "correct-horse-battery" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/onboarding"));
  });

  it("shows the server's generic message on a failed login", async () => {
    fetchMock.mockReturnValueOnce(json({ detail: "Invalid email or password." }, 401));
    render(<AuthForm mode="login" />);
    fireEvent.change(screen.getByLabelText("Email address"), { target: { value: "a@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "whatever-password" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Invalid email or password.");
    expect(push).not.toHaveBeenCalled();
  });

  it("returns to the requested page after login", async () => {
    fetchMock
      .mockReturnValueOnce(json({ id: "1", email: "a@example.com" }))
      .mockReturnValueOnce(json({ ...DEFAULT_SETTINGS, onboarding_completed: true }));
    render(<AuthForm mode="login" nextPath="/read/p1?mode=rsvp" />);
    fireEvent.change(screen.getByLabelText("Email address"), { target: { value: "a@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "correct-horse-battery" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/read/p1?mode=rsvp"));
  });

  it("stores nothing in local or session storage", async () => {
    fetchMock.mockReturnValueOnce(json({ id: "1", email: "a@example.com" })).mockReturnValueOnce(json({ ...DEFAULT_SETTINGS, onboarding_completed: true }));
    render(<AuthForm mode="login" />);
    fireEvent.change(screen.getByLabelText("Email address"), { target: { value: "a@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "correct-horse-battery" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/dashboard"));
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });

  it("shows honest reset guidance when clicking Forgot password? on login", () => {
    render(<AuthForm mode="login" />);
    fireEvent.click(screen.getByRole("button", { name: "Forgot password?" }));
    expect(screen.getByText(/email password reset is not enabled/i)).toBeTruthy();
  });

  it.each(["login", "register"] as const)("has no axe violations (%s)", async (mode) => {
    const { container } = render(<AuthForm mode={mode} />);
    await expectNoAxeViolations(container);
  });
});

describe("RequireAuth", () => {
  it("redirects signed-out visitors to /login", async () => {
    fetchMock.mockImplementation(() => json({ detail: "Not signed in." }, 401));
    render(<RequireAuth>{() => <p>secret page</p>}</RequireAuth>);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/login"));
    expect(screen.queryByText("secret page")).toBeNull();
  });

  it("shows a loading skeleton with a status message instead of a blank screen", () => {
    fetchMock.mockImplementation(() => new Promise(() => undefined));
    render(<RequireAuth>{() => <p>secret page</p>}</RequireAuth>);
    expect(screen.getByRole("status").textContent).toBe("Loading");
    expect(screen.queryByText("secret page")).toBeNull();
  });

  it("wraps signed-in pages in the app frame and marks the current page", async () => {
    fetchMock.mockImplementation((url: string) =>
      url.endsWith("/me") ? json({ id: "1", email: "a@example.com" }) : json(DEFAULT_SETTINGS),
    );
    const { container } = render(
      <RequireAuth>
        {() => (
          <main>
            <h1>Page</h1>
          </main>
        )}
      </RequireAuth>,
    );
    await screen.findByText("Page");
    const nav = screen.getByRole("navigation", { name: "Main" });
    const current = nav.querySelector('[aria-current="page"]');
    expect(current?.textContent).toBe("Progress");
    for (const label of ["Read", "Practice", "Progress", "Settings"]) {
      expect(screen.getByRole("link", { name: label })).toBeTruthy();
    }
    expect(screen.getByText("Account")).toBeTruthy();
    await expectNoAxeViolations(container);
  });

  it("renders content for a signed-in user and applies the theme", async () => {
    fetchMock.mockImplementation((url: string) =>
      url.endsWith("/me") ? json({ id: "1", email: "a@example.com" }) : json({ ...DEFAULT_SETTINGS, theme: "dark" }),
    );
    render(<RequireAuth>{({ user }) => <p>hi {user.email}</p>}</RequireAuth>);
    expect(await screen.findByText("hi a@example.com")).toBeTruthy();
    expect(document.documentElement.dataset.theme).toBe("dark");
  });
});

describe("Onboarding", () => {
  it("updates the live preview when typography changes", () => {
    render(<OnboardingWizard />);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    fireEvent.change(screen.getByLabelText(/Text size/, { selector: "input" }), { target: { value: "30" } });
    fireEvent.change(screen.getByLabelText("Font"), { target: { value: "serif" } });
    const preview = screen.getByTestId("preview-text");
    expect(preview.style.fontSize).toBe("30px");
    expect(preview.style.fontFamily).toContain("Georgia");
  });

  it("previews Tamil text with a Tamil lang attribute", () => {
    render(<OnboardingWizard />);
    fireEvent.change(screen.getByLabelText("I want to read in"), { target: { value: "ta" } });
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    const preview = screen.getByTestId("preview-text");
    expect(preview.getAttribute("lang")).toBe("ta");
    expect(preview.textContent).toMatch(/வாசிப்பு/);
  });

  it("saves with onboarding_completed and goes to the dashboard", async () => {
    fetchMock.mockReturnValueOnce(json({ ...DEFAULT_SETTINGS, onboarding_completed: true }));
    render(<OnboardingWizard />);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    fireEvent.click(screen.getByRole("button", { name: "Finish setup" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/dashboard"));
    const [, init] = fetchMock.mock.calls[0];
    expect(JSON.parse(init.body).onboarding_completed).toBe(true);
    expect(init.method).toBe("PUT");
  });

  it("has no axe violations on any step", async () => {
    const { container } = render(<OnboardingWizard />);
    await expectNoAxeViolations(container);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await expectNoAxeViolations(container);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await expectNoAxeViolations(container);
  });
});

describe("SettingsForm", () => {
  it("resets display settings through the API", async () => {
    fetchMock.mockReturnValueOnce(json({ ...DEFAULT_SETTINGS, font_size: 20 }));
    render(<SettingsForm initial={{ ...DEFAULT_SETTINGS, font_size: 30 }} />);
    fireEvent.click(screen.getByRole("button", { name: "Reset display to defaults" }));
    await waitFor(() => expect(screen.getByTestId("preview-text").style.fontSize).toBe("20px"));
    expect(fetchMock.mock.calls[0][0]).toBe("/api/settings/reset");
    // <output> elements also have the status role, so look for the message itself.
    expect(await screen.findByText("Display settings reset to defaults.")).toBeTruthy();
  });

  it("shows a server validation error", async () => {
    fetchMock.mockReturnValueOnce(json({ detail: [{ msg: "Input should be less than or equal to 1500" }] }, 422));
    render(<SettingsForm initial={DEFAULT_SETTINGS} />);
    fireEvent.click(screen.getByRole("button", { name: "Save settings" }));
    expect(await screen.findByText(/less than or equal to 1500/)).toBeTruthy();
  });

  it("deletes the account after entering the current password", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    render(<SettingsForm initial={DEFAULT_SETTINGS} />);
    fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));
    fireEvent.change(screen.getByLabelText("Current password"), { target: { value: "correct-horse-battery" } });
    fireEvent.click(screen.getByRole("button", { name: "Confirm delete account" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/"));
    expect(fetchMock.mock.calls[0][0]).toBe("/api/auth/me");
    expect(fetchMock.mock.calls[0][1].method).toBe("DELETE");
  });

  it("has no axe violations", async () => {
    const { container } = render(<SettingsForm initial={DEFAULT_SETTINGS} />);
    await expectNoAxeViolations(container);
  });
});
