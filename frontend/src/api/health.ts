// GET /api/health/ (backend spec: health). The first typed API call of the frontend.

/** One backend service's state, as the health endpoint reports it. A union of literals, so a `type`. */
export type ServiceStatus = "ok" | "error";

/**
 * The services the endpoint reports. The runtime list is the single source of truth: the `Service` type and the
 * `Health` shape are derived from it, so the type guard below can never check fewer keys than the type promises.
 */
export const SERVICES = ["db", "redis"] as const;
export type Service = (typeof SERVICES)[number]; // "db" | "redis"
export type Health = Record<Service, ServiceStatus>;

/** What the start page needs to know. A discriminated union: `state` tells the cases apart. */
export type HealthResult =
  | { state: "ok"; health: Health }
  | { state: "degraded"; health: Health; down: Service[] }
  | { state: "unreachable"; reason: string };

/** Options for fetchHealth. An object shape you might extend, so an `interface`. */
export interface FetchHealthOptions {
  signal?: AbortSignal; // the caller's cancel switch (for example a component unmounting)
  timeoutMs?: number;
}

export const HEALTH_URL = "/api/health/";
export const HEALTH_TIMEOUT_MS = 5000;

function isServiceStatus(value: unknown): value is ServiceStatus {
  return value === "ok" || value === "error";
}

/** Type guard: the only place where untyped JSON becomes a `Health`. A cast (`as Health`) would prove nothing. */
export function isHealth(value: unknown): value is Health {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return SERVICES.every((service) => isServiceStatus(record[service]));
}

/**
 * Ask the backend how it is. Never throws for a backend problem: every failure becomes `unreachable`.
 * It throws only when the caller's own `signal` aborts, so a cancelled call is never shown as "unreachable".
 */
export async function fetchHealth({
  signal,
  timeoutMs = HEALTH_TIMEOUT_MS,
}: FetchHealthOptions = {}): Promise<HealthResult> {
  const timeout = AbortSignal.timeout(timeoutMs);
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout;

  /** No usable answer at all: our caller cancelled (rethrow), the time ran out, or there was no connection. */
  function noAnswer(error: unknown): HealthResult {
    if (signal?.aborted) throw error;
    if (timeout.aborted) return { state: "unreachable", reason: "It did not answer in time." };
    return { state: "unreachable", reason: "There is no connection to it." };
  }

  let response: Response;
  try {
    response = await fetch(HEALTH_URL, { signal: combined, headers: { Accept: "application/json" } });
  } catch (error) {
    return noAnswer(error);
  }

  let body: unknown;
  try {
    body = await response.json();
  } catch (error) {
    if (signal?.aborted || timeout.aborted) return noAnswer(error); // cut off while reading the body
    body = undefined; // an answer, but not JSON (for example an HTML error page): handled below
  }

  const unexpected: HealthResult = {
    state: "unreachable",
    reason: `It sent an unexpected answer (HTTP ${response.status}).`,
  };
  if (!isHealth(body)) return unexpected;

  const health = body;
  const down = SERVICES.filter((service) => health[service] !== "ok");
  // Status and body must agree: "200 but Redis is down" or "503 but all ok" break the contract.
  if (response.status === 200 && down.length === 0) return { state: "ok", health };
  if (response.status === 503 && down.length > 0) return { state: "degraded", health, down };
  return unexpected;
}
