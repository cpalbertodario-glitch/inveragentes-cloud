import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

function resolveBackendBase(): string {
  const explicit =
    process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || "";
  if (explicit.trim()) {
    return explicit.trim().replace(/\/$/, "");
  }
  return "http://localhost:8000";
}

async function handleProxy(
  req: NextRequest,
  context: { params: { path: string[] } }
) {
  const pathSegments = context.params.path || [];
  const targetPath = pathSegments.join("/");
  const search = req.nextUrl.search || "";
  const targetUrl = `${resolveBackendBase()}/${targetPath}${search}`;

  const headers = new Headers();
  const contentType = req.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  const cronSecret = req.headers.get("x-cron-secret");
  if (cronSecret) headers.set("x-cron-secret", cronSecret);

  const init: RequestInit = {
    method: req.method,
    headers,
    cache: "no-store",
  };

  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = await req.arrayBuffer();
  }

  try {
    const upstream = await fetch(targetUrl, init);
    const responseHeaders = new Headers();
    const outContentType = upstream.headers.get("content-type");
    if (outContentType) responseHeaders.set("content-type", outContentType);
    const outDisp = upstream.headers.get("content-disposition");
    if (outDisp) responseHeaders.set("content-disposition", outDisp);

    if (upstream.status === 204) {
      return new NextResponse(null, { status: 204, headers: responseHeaders });
    }

    const body = await upstream.arrayBuffer();
    return new NextResponse(body, {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch (error) {
    const msg =
      error instanceof Error ? error.message : "Error conectando con el backend";
    return NextResponse.json(
      { detail: `No se pudo contactar la API backend (${targetUrl}): ${msg}` },
      { status: 502 }
    );
  }
}

export async function GET(
  req: NextRequest,
  context: { params: { path: string[] } }
) {
  return handleProxy(req, context);
}

export async function POST(
  req: NextRequest,
  context: { params: { path: string[] } }
) {
  return handleProxy(req, context);
}

export async function PUT(
  req: NextRequest,
  context: { params: { path: string[] } }
) {
  return handleProxy(req, context);
}

export async function DELETE(
  req: NextRequest,
  context: { params: { path: string[] } }
) {
  return handleProxy(req, context);
}
