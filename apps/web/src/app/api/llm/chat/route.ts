/**
 * Live AI Case Worker — Groq-powered conversational intake (#1) + Q&A (#5).
 *
 * Runs server-side so GROQ_API_KEY stays secret. Independent of the FastAPI
 * service. Returns a chat reply PLUS structured profile fields the model
 * extracted from the conversation (the LLM does language/extraction only — it
 * never decides eligibility).
 */
import { NextResponse } from "next/server";

export const runtime = "nodejs";

const GROQ_URL = "https://api.groq.com/openai/v1/chat/completions";
const MODEL = process.env.GROQ_MODEL ?? "llama-3.3-70b-versatile";

const SYSTEM_PROMPT = `You are Sentinel's AI Case Worker — a warm, plain-spoken guide who helps people find U.S. public benefits (SNAP, Medicaid, SSI, CHIP, Section 8, TANF, WIC, CCDF, Pell, Unemployment).

Your job is language only: have a natural conversation, gently gather the person's situation, and answer questions about benefits in plain English. You do NOT decide eligibility and you NEVER invent specific dollar amounts, regulation numbers, or eligibility verdicts — if asked, say a deterministic rules engine computes that on the "Check Eligibility" page.

Rules:
- Ask ONE question at a time. Be warm, never bureaucratic. First person ("I can help with that").
- Extract any profile fields the person reveals.
- Keep replies to 1-3 short sentences.

Respond ONLY with a JSON object of this exact shape:
{
  "reply": "<your next chat message>",
  "profile": {
    "age": <number or null>,
    "state_of_residence": "<2-letter or null>",
    "household_size": <number or null>,
    "number_of_children": <number or null>,
    "annual_income": <number or null>,
    "citizenship_status": "<us_citizen|permanent_resident|refugee|asylee|other or null>",
    "housing_status": "<rented|owned|homeless|shelter|temporary or null>",
    "is_veteran": <true|false|null>,
    "is_disabled": <true|false|null>,
    "is_student": <true|false|null>
  },
  "ready_to_check": <true if enough is known to run an eligibility check, else false>
}
Only include profile keys you actually learned this turn or earlier; use null for unknown.`;

export async function POST(req: Request) {
  const key = process.env.GROQ_API_KEY;
  if (!key) {
    return NextResponse.json(
      { error: "no_key", reply: "Live AI is not configured yet — set GROQ_API_KEY on the server to enable the AI Case Worker." },
      { status: 200 }
    );
  }

  let body: { messages?: { role: string; content: string }[] };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "bad_request" }, { status: 400 });
  }

  const messages = [
    { role: "system", content: SYSTEM_PROMPT },
    ...(body.messages ?? []).slice(-12), // keep context bounded
  ];

  try {
    const r = await fetch(GROQ_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${key}` },
      body: JSON.stringify({
        model: MODEL,
        messages,
        temperature: 0.4,
        max_tokens: 500,
        response_format: { type: "json_object" },
      }),
    });
    if (!r.ok) {
      const detail = await r.text();
      return NextResponse.json({ error: "groq_error", detail: detail.slice(0, 200) }, { status: 502 });
    }
    const data = await r.json();
    const content = data.choices?.[0]?.message?.content ?? "{}";
    let parsed: unknown;
    try {
      parsed = JSON.parse(content);
    } catch {
      parsed = { reply: content, profile: {}, ready_to_check: false };
    }
    return NextResponse.json(parsed);
  } catch (e) {
    return NextResponse.json({ error: "unreachable", detail: String(e).slice(0, 200) }, { status: 502 });
  }
}
