import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { getBackendBaseUrl, hasSameOrigin, jsonError, sessionCookieOptions } from "@/lib/server-api";

export const runtime = "nodejs";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

async function proxy(request: NextRequest, context: RouteContext) {
  const method = request.method.toUpperCase();
  const changesState = !["GET", "HEAD", "OPTIONS"].includes(method);

  if (changesState && !hasSameOrigin(request)) {
    return jsonError("Invalid request origin.", 403);
  }

  const { path } = await context.params;
  if (
    !Array.isArray(path) ||
    path.length === 0 ||
    path.some((segment) => !segment || segment === "." || segment === "..")
  ) {
    return jsonError("Invalid API path.", 400);
  }

  const normalizedPath = path.join("/");
  if (normalizedPath === "auth/login" || normalizedPath === "auth/register") {
    return jsonError("Use the secure session endpoint.", 404);
  }

  const token = (await cookies()).get("remit_session")?.value;
  if (!token) {
    return jsonError("Authentication required.", 401);
  }

  const backend = getBackendBaseUrl();
  if (!backend) {
    return jsonError("The Remit API is not configured.", 503);
  }

  const target = new URL(
    path.map((segment) => encodeURIComponent(segment)).join("/"),
    `${backend}/`,
  );
  request.nextUrl.searchParams.forEach((value, key) => {
    target.searchParams.append(key, value);
  });

  const headers = new Headers({
    Accept: request.headers.get("accept") ?? "application/json",
    Authorization: `Bearer ${token}`,
  });
  const contentType = request.headers.get("content-type");
  const requestId = request.headers.get("x-request-id");
  const idempotencyKey = request.headers.get("idempotency-key");
  if (contentType) headers.set("Content-Type", contentType);
  if (requestId) headers.set("X-Request-ID", requestId);
  if (idempotencyKey) headers.set("Idempotency-Key", idempotencyKey);

  try {
    const upstream = await fetch(target, {
      method,
      headers,
      body: ["GET", "HEAD"].includes(method) ? undefined : await request.arrayBuffer(),
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(25000),
    });

    const responseHeaders = new Headers({
      "Cache-Control": "no-store",
    });
    for (const name of ["content-type", "x-request-id", "retry-after"]) {
      const value = upstream.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }

    if (upstream.status >= 300 && upstream.status < 400) {
      return jsonError("The API returned an unexpected redirect.", 502);
    }

    const response = new NextResponse(
      upstream.status === 204 || upstream.status === 304 ? null : upstream.body,
      { status: upstream.status, headers: responseHeaders },
    );
    if (upstream.status === 401 || upstream.status === 403) {
      response.cookies.set("remit_session", "", sessionCookieOptions(0));
    }
    return response;
  } catch {
    return jsonError("The Remit API is temporarily unavailable.", 502);
  }
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
