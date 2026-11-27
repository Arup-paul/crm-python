import { useEffect, useState } from "react";

import { fetchHealth, SERVICES, type Health, type HealthResult, type Service } from "./api/health";

/** The whole page state is one value, so "loading and error at the same time" cannot happen. */
type ViewState = { state: "loading" } | HealthResult;

const SERVICE_NAMES: Record<Service, string> = { db: "Database", redis: "Redis" }; // complete: checked by the compiler

/** Makes the `switch` below exhaustive: a new, unhandled state becomes a compile error. */
function assertNever(value: never): never {
  throw new Error(`Unhandled state: ${JSON.stringify(value)}`);
}

export default function App() {
  const [view, setView] = useState<ViewState>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);

  // TODO(add-server-state): server state belongs in TanStack Query (CLAUDE.md "State rules"). This effect is a
  // documented, temporary exception until Day 23 moves fetchHealth behind useQuery (design: add-frontend-scaffold, D5).
  useEffect(() => {
    const controller = new AbortController();
    fetchHealth({ signal: controller.signal })
      .then((result) => {
        if (!controller.signal.aborted) setView(result);
      })
      .catch(() => {
        // fetchHealth only rejects when our own signal aborted (unmount, StrictMode re-run): nothing to show
      });
    return () => controller.abort();
  }, [attempt]);

  const loading = view.state === "loading";

  function tryAgain() {
    if (loading) return;
    setView({ state: "loading" });
    setAttempt((n) => n + 1);
  }

  // The button stays mounted while a retry is loading, so keyboard focus stays on it instead of falling to <body>.
  const showTryAgain = view.state === "degraded" || view.state === "unreachable" || (loading && attempt > 0);

  return (
    <main>
      <h1>CRM</h1>
      {/* One live region in every state, holding only the one-line message: screen readers announce a change only
          inside a region that already exists, and role="status" re-reads the whole region on each change. */}
      <p role="status" className={messageClass(view)}>
        {message(view)}
      </p>
      {(view.state === "ok" || view.state === "degraded") && <ServiceList health={view.health} />}
      {showTryAgain && (
        <button type="button" onClick={tryAgain} aria-disabled={loading}>
          Try again
        </button>
      )}
    </main>
  );
}

function message(view: ViewState): string {
  switch (view.state) {
    case "loading":
      return "Checking the backend…";
    case "ok":
      return "The backend is ok.";
    case "degraded":
      return `The backend is degraded: ${view.down.map((service) => SERVICE_NAMES[service]).join(", ")} is down.`;
    case "unreachable":
      return `The backend cannot be reached. ${view.reason}`;
    default:
      return assertNever(view);
  }
}

function messageClass(view: ViewState): string | undefined {
  if (view.state === "ok") return "ok";
  if (view.state === "degraded") return "warn";
  if (view.state === "unreachable") return "error";
  return undefined;
}

function ServiceList({ health }: { health: Health }) {
  return (
    <ul>
      {SERVICES.map((service) => (
        <li key={service}>
          {SERVICE_NAMES[service]}: {health[service]}
        </li>
      ))}
    </ul>
  );
}
