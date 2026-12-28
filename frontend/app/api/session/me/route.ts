import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { getBackendBaseUrl, jsonError, sessionCookieOptions } from "@/lib/server-api";

export const runtime = "nodejs";

export async function GET() {
  const backend = getBackendBaseUrl();
  if (!backend) {
    return jsonError("The Remit API is not configured.", 503);
  }

  const token = (await cookies()).get("remit_session")?.value;
  if (!token) {
    return jsonError("Authentication required.", 401);
  }

  try {
    const upstream = await fetch(`${backend}/auth/me`, {
      headers: { Authorization: `Bearer ${token}`, Accept: "application/json" },
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(15000),
    });

    if (upstream.status === 401 || upstream.status === 403) {
      const response = jsonError("Your session has expired.", 401);
      response.cookies.set("remit_session", "", sessionCookieOptions(0));
      return response;
    }

    const payload = await upstream.json().catch(() => null);
    return NextResponse.json(payload ?? {}, {
      status: upstream.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return jsonError("The authentication service is temporarily unavailable.", 502);
  }
}
