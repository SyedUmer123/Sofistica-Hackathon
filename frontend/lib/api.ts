const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Request failed for ${path}: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function getHealth() {
  return request<{ status: string; supplier_count: number }>("/health");
}

export function getSuppliers() {
  return request<any[]>("/suppliers");
}

export function getRequirements() {
  return request<any>("/requirements");
}

export function runEligibility() {
  return request<{ results: any[] }>("/eligibility", { method: "POST" });
}

export function runRanking(weights: Record<string, number>) {
  return request<{ weights_used: Record<string, number>; rankings: any[] }>("/rank", {
    method: "POST",
    body: JSON.stringify({ weights }),
  });
}

export function runSensitivity(custom_weights?: Record<string, number>) {
  return request<{ scenarios: any[] }>("/sensitivity", {
    method: "POST",
    body: JSON.stringify({ custom_weights }),
  });
}

export function getFacts(supplierId?: string, useLlm = true) {
  const params = new URLSearchParams();
  if (supplierId) params.set("supplier_id", supplierId);
  params.set("use_llm", String(useLlm));
  const query = params.toString() ? `?${params.toString()}` : "";
  return request<{ facts: any[]; conflicts: any[]; missing: any[] }>(`/facts${query}`);
}

export function getExplanation(supplierId: string) {
  return request<any>(`/explain/${encodeURIComponent(supplierId)}`, { method: "POST" });
}

export function runEvaluate(includeExplanations = false) {
  const params = new URLSearchParams({
    include_explanations: String(includeExplanations),
    persist: "true",
  });
  return request<{ report: any }>(`/evaluate?${params.toString()}`);
}
