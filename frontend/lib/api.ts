const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\\/$/, "");

export type Customer = {
  id: string;
  first_name: string;
  last_name: string;
  email: string;
  country: string;
  status: string;
};

export type Wallet = {
  wallet_id: string;
  currency: string;
  status: string;
  balance?: string;
};

export type Transfer = {
  id: string;
  source_currency: string;
  destination_currency: string;
  source_amount: string;
  destination_amount: string;
  fee_amount: string;
  exchange_rate: string;
  beneficiary_name: string;
  beneficiary_country: string;
  status: string;
  created_at: string;
};

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem("remit_access_token");
}

export function saveToken(token: string): void {
  window.sessionStorage.setItem("remit_access_token", token);
}

export function clearToken(): void {
  if (typeof window !== "undefined") {
    window.sessionStorage.removeItem("remit_access_token");
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  authenticated = true,
): Promise<T> {
  if (!API_BASE_URL) {
    throw new Error("The API address has not been configured. Set NEXT_PUBLIC_API_BASE_URL in the frontend hosting settings.");
  }

  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (options.body) headers.set("Content-Type", "application/json");
  if (authenticated) {
    const token = getToken();
    if (!token) throw new Error("Please sign in to continue.");
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload?.detail ?? payload?.error?.message;
    if (response.status === 401 && authenticated) clearToken();
    throw new Error(typeof detail === "string" ? detail : "The request could not be completed.");
  }
  return payload as T;
}
