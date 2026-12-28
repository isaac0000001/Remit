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

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  authenticated = true,
): Promise<T> {
  let endpoint: string;

  if (!authenticated && path === "/auth/login") {
    endpoint = "/api/session/login";
  } else if (!authenticated && path === "/auth/register") {
    endpoint = "/api/session/register";
  } else if (!authenticated) {
    throw new Error("This public API operation is not permitted.");
  } else {
    if (!path.startsWith("/") || path.startsWith("//")) {
      throw new Error("Invalid API path.");
    }
    endpoint = `/api/backend${path}`;
  }

  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(endpoint, {
    ...options,
    headers,
    credentials: "same-origin",
    cache: "no-store",
  });

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload?.detail ?? payload?.error?.message;
    throw new Error(
      typeof detail === "string"
        ? detail
        : "The request could not be completed.",
    );
  }
  return payload as T;
}

export async function hasSession(): Promise<boolean> {
  try {
    const response = await fetch("/api/session/me", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
    });
    return response.ok;
  } catch {
    return false;
  }
}
