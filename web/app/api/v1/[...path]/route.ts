// Server-side proxy to the router API (oneiu_router). Keeps the backend off the public
// internet, avoids CORS, and is the one place to attach the signed-in user's identity
// once IU SSO is added. Only the endpoints the UI needs are forwarded.

import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

const ALLOWED: Record<string, string[]> = {
  route: ["POST"],
  feedback: ["POST"],
  apps: ["GET"],
};

function apiUrl(): string {
  return (process.env.ONEIU_API_URL ?? "http://127.0.0.1:8765").replace(/\/+$/, "");
}

async function forward(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  const endpoint = path.join("/");
  if (!ALLOWED[endpoint]?.includes(req.method)) {
    return NextResponse.json({ detail: "Not found" }, { status: 404 });
  }

  try {
    const upstream = await fetch(`${apiUrl()}/v1/${endpoint}`, {
      method: req.method,
      headers: { "content-type": "application/json" },
      body: req.method === "POST" ? await req.text() : undefined,
      signal: AbortSignal.timeout(20_000),
      cache: "no-store",
    });
    const body = await upstream.text();
    return new NextResponse(body || null, {
      status: upstream.status,
      headers: { "content-type": upstream.headers.get("content-type") ?? "application/json" },
    });
  } catch {
    return NextResponse.json({ detail: "The routing service is unavailable." }, { status: 503 });
  }
}

export { forward as GET, forward as POST };
