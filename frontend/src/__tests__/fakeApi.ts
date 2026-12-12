import { vi } from "vitest";

type Reply = [status: number, body: unknown];

/** Replaces fetch. Routes are keyed "METHOD /path"; anything else is a 404. */
export function fakeApi(routes: Record<string, Reply>) {
  const fetchMock = vi.fn(async (url: string, init: RequestInit) => {
    const key = `${init.method} ${new URL(url).pathname}`;
    const [status, body] = routes[key] ?? [404, { error: "Not found" }];
    return new Response(JSON.stringify(body), { status });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}
