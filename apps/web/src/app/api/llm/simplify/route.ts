/**
 * Plain-language / translation helper (#6 — accessibility).
 *
 * Rewrites an explanation at a lower reading level or translates it, without
 * changing any facts. Server-side so GROQ_API_KEY stays secret.
 */
import { NextResponse } from "next/server";

export const runtime = "nodejs";

const GROQ_URL = "https://api.groq.com/openai/v1/chat/completions";
const MODEL = process.env.GROQ_MODEL ?? "llama-3.3-70b-versatile";

export async function POST(req: Request) {
  const key = process.env.GROQ_API_KEY;
  if (!key) {
    return NextResponse.json({ error: "no_key", result: "" }, { status: 200 });
  }

  let body: { text?: string; mode?: "simplify" | "translate"; language?: string };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "bad_request" }, { status: 400 });
  }
  const text = (body.text ?? "").slice(0, 4000);
  if (!text) return NextResponse.json({ result: "" });

  const instruction =
    body.mode === "translate"
      ? `Translate the following benefits explanation into ${body.language ?? "Spanish"}. Keep every fact, number, and program name exactly the same. Do not add or remove information.`
      : `Rewrite the following benefits explanation at a 6th-grade reading level. Keep every fact, number, and program name exactly the same — only make the language simpler and warmer.`;

  try {
    const r = await fetch(GROQ_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${key}` },
      body: JSON.stringify({
        model: MODEL,
        messages: [
          { role: "system", content: instruction },
          { role: "user", content: text },
        ],
        temperature: 0.2,
        max_tokens: 600,
      }),
    });
    if (!r.ok) {
      return NextResponse.json({ error: "groq_error" }, { status: 502 });
    }
    const data = await r.json();
    return NextResponse.json({ result: data.choices?.[0]?.message?.content ?? "" });
  } catch (e) {
    return NextResponse.json({ error: "unreachable", detail: String(e).slice(0, 120) }, { status: 502 });
  }
}
