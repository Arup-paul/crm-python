import { describe, expect, it, vi } from "vitest";

import { fetchHealth, HEALTH_URL } from "./health";

// vi.stubGlobal() stubs are undone after each test by `unstubGlobals: true` in vite.config.ts.

/** Make the next fetch() answer with this status and body. */
function answer(status: number, body: unknown): void {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status }))),
  );
}

/** A fetch() that never answers, but rejects as soon as its signal aborts (like the real one). */
function hang(): void {
  vi.stubGlobal(
    "fetch",
    vi.fn(
      (_url: string, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            const reason: unknown = init.signal?.reason; // a DOMException (an Error) named AbortError or TimeoutError
            reject(reason instanceof Error ? reason : new Error("aborted"));
          });
        }),
    ),
  );
}

describe("fetchHealth", () => {
  it("is ok when the backend answers 200 with every service ok", async () => {
    answer(200, { db: "ok", redis: "ok" });

    await expect(fetchHealth()).resolves.toEqual({ state: "ok", health: { db: "ok", redis: "ok" } });
    // a signal is always passed: the timeout and the caller's abort depend on it
    const [url, init] = vi.mocked(fetch).mock.calls[0] ?? [];
    expect(url).toBe(HEALTH_URL);
    expect(init?.signal).toBeInstanceOf(AbortSignal);
  });

  it("is degraded on 503 and names the service that is down", async () => {
    answer(503, { db: "ok", redis: "error" });

    await expect(fetchHealth()).resolves.toEqual({
      state: "degraded",
      health: { db: "ok", redis: "error" },
      down: ["redis"],
    });
  });

  it("is unreachable when the network fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))),
    );

    await expect(fetchHealth()).resolves.toEqual({ state: "unreachable", reason: "There is no connection to it." });
  });

  it("is unreachable with an unexpected answer when the body is not JSON", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(new Response("<html>Bad gateway</html>", { status: 502 }))),
    );

    await expect(fetchHealth()).resolves.toEqual({
      state: "unreachable",
      reason: "It sent an unexpected answer (HTTP 502).",
    });
  });

  it("is unreachable on another status, even with a valid body", async () => {
    answer(500, { db: "ok", redis: "ok" });

    await expect(fetchHealth()).resolves.toEqual({
      state: "unreachable",
      reason: "It sent an unexpected answer (HTTP 500).",
    });
  });

  it("is unreachable on 200 with the wrong shape", async () => {
    answer(200, { db: "ok" }); // redis missing

    await expect(fetchHealth()).resolves.toEqual({
      state: "unreachable",
      reason: "It sent an unexpected answer (HTTP 200).",
    });
  });

  it.each([
    ["200 although a service is down", 200, { db: "ok", redis: "error" }],
    ["503 although every service is ok", 503, { db: "ok", redis: "ok" }],
  ])("is unreachable when status and body disagree: %s", async (_name, status, body) => {
    answer(status, body);

    await expect(fetchHealth()).resolves.toEqual({
      state: "unreachable",
      reason: `It sent an unexpected answer (HTTP ${status}).`,
    });
  });

  it("is unreachable when the backend does not answer in time", async () => {
    hang();

    await expect(fetchHealth({ timeoutMs: 20 })).resolves.toEqual({
      state: "unreachable",
      reason: "It did not answer in time.",
    });
  });

  it("rethrows when the caller aborts, instead of reporting unreachable", async () => {
    hang();
    const controller = new AbortController();

    const result = fetchHealth({ signal: controller.signal });
    controller.abort();

    await expect(result).rejects.toMatchObject({ name: "AbortError" });
  });
});
