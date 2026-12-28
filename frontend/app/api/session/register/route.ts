import { NextRequest, NextResponse } from "next/server";
import { getBackendBaseUrl, hasSameOrigin, jsonError } from "@/lib/server-api";

export const runtime = "nodejs";

export async function POST(request: NextRequest) {
  if (!hasSameOrigin(request)) {
    return jsonError("Invalid request origin.", 403);
  }

  const backend = getBackendBaseUrl();
  if (!backend) {
    return jsonError("The Remit API is not configured.", 503);
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return jsonError("Invalid registration request.", 400);
  }

  try {
    const upstream = await fetch(`${backend}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(20000),
    });

    const payload = await upstream.json().catch(() => null);
    return NextResponse.json(payload ?? {}, {
      status: upstream.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return jsonError("The authentication service is temporarily unavailable.", 502);
  }
}
