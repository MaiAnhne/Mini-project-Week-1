import { NextRequest, NextResponse } from "next/server";

const cookieName = "auth_refresh";

export async function POST(request: NextRequest) {
  // Require a custom header and reject cross-origin browser requests.
  const action = request.headers.get("X-Session-Action");
  const site = request.headers.get("sec-fetch-site");
  if ((site && site !== "same-origin") ||
      (action !== "login" && action !== "refresh" && action !== "logout")) {
    return new NextResponse(null, { status: 403 });
  }
  const refresh = request.cookies.get(cookieName)?.value;
  if (action === "refresh" && !refresh) {
    return new NextResponse(null, { status: 204 });
  }
  const api = (process.env.INTERNAL_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const path = action === "refresh" ? "token/refresh" : action;
  const headers = new Headers({ "Content-Type": "application/json" });
  if (action === "logout") {
    headers.set("Authorization", request.headers.get("authorization") || "");
  }
  const upstream = await fetch(`${api}/${path}`, {
    method: "POST",
    headers,
    cache: "no-store",
    body: action === "login" ? await request.text() : JSON.stringify({ refresh_token: refresh }),
  });
  const { refresh_token, ...data } = await upstream.json();
  const response = NextResponse.json(data, {
    status: upstream.status,
    headers: { "Cache-Control": "no-store" },
  });
  const clear = (action === "logout" && upstream.ok) ||
    (action === "refresh" && [401, 403].includes(upstream.status));
  if (clear || (action === "login" && upstream.ok && refresh_token)) {
    response.cookies.set(cookieName, clear ? "" : refresh_token, {
      httpOnly: true,
      sameSite: "strict",
      secure: request.headers.get("x-forwarded-proto") === "https" || request.nextUrl.protocol === "https:",
      path: "/session",
      ...(clear ? { maxAge: 0 } : {}),
    });
  }
  return response;
}
