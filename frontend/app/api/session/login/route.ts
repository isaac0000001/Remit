import { NextRequest, NextResponse } from "next/server";
import {
  getBackendBaseUrl,
  hasSameOrigin,
  jsonError,
  sessionCookieOptions,
} from "@/lib/server-api";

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
    return jsonError("Invalid sign-in request.", 400);
  }

  try {
    const upstream = await fetch(`${backend}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(20000),
    });

    const payload = await upstream.json().catch(() => null);
    if (!upstream.ok) {
      const message =
        typeof payload?.detail === "string"
          ? payload.detail
          : "Unable to sign in.";
      return jsonError(message, upstream.status);
    }

    const token = payload?.access_token;
    const expiresIn = Number(payload?.expires_in);
    if (
      typeof token !== "string" ||
      token.length < 20 ||
      token.length > 8192 ||
      !Number.isFinite(expiresIn) ||
      expiresIn <= 0
    ) {
      return jsonError("The authentication service returned an invalid session.", 502);
    }

    const response = NextResponse.json(
      { success: true, expires_in: Math.min(Math.floor(expiresIn), 86400) },
      { headers: { "Cache-Control": "no-store" } },
    );
    response.cookies.set(
      "remit_session",
      token,
      sessionCookieOptions(Math.min(Math.floor(expiresIn), 86400)),
    );
    return response;
  } catch {
    return jsonError("The authentication service is temporarily unavailable.", 502);
  }
}
