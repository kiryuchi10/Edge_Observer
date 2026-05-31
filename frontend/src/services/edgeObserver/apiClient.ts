import { api, checkApiHealth } from "../../api/client";
import type { ApiSource } from "../../types/edgeObserver";

export async function withFixtureFallback<T extends object>(
  live: () => Promise<T>,
  fixture: T,
): Promise<T & { source: ApiSource }> {
  try {
    const health = await checkApiHealth();
    if (!health.ok) return { ...fixture, source: "fixture" };
    const data = await live();
    return { ...data, source: "live" };
  } catch {
    return { ...fixture, source: "fixture" };
  }
}

export { api, checkApiHealth };
