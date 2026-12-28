import { NextRequest, NextResponse } from "next/server";

export function getBackendBaseUrl(): string | null {
  const configured =
    process.env.REMIT_API_BASE_URL ??
    process.env.NEXT_PUBLIC_API_BASE_URL;

  const value = configured?.trim().replace(/\/+$/, "");
  if (!value) return null;

  try {
    const url = new URL(value);
    if (url.protocol !== "https:" && process.env.NODE_ENV === "production") {
      return null;
    }
    if (url.protocol !== "https:" && url.protocol !== "http:") return null;
    return url.origin;
  } catch {
    return null;
  }
}

export function hasSameOrigin(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  return Boolean(origin && origin === request.nextUrl.origin);
}

export function jsonError(message: string, status: number): NextResponse {
  return NextResponse.json(
    { detail: message },
    { status, headers: { "Cache-Control": "no-store" } },
  );
}

export function sessionCookieOptions(maxAge: number) {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax" as const,
    path: "/api",
    maxAge,
    priority: "high" as const,
  };
}
