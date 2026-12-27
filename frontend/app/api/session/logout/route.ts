import { NextRequest, NextResponse } from "next/server";
import { hasSameOrigin, jsonError, sessionCookieOptions } from "@/lib/server-api";

export async function POST(request: NextRequest) {
  if (!hasSameOrigin(request)) {
    return jsonError("Invalid request origin.", 403);
  }

  const response = NextResponse.json(
    { success: true },
    { headers: { "Cache-Control": "no-store" } },
  );
  response.cookies.set("remit_session", "", sessionCookieOptions(0));
  return response;
}
