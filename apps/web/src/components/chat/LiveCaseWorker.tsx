"use client";
import React, { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sparkles, Send, ArrowRight, Loader2, CheckCircle2 } from "lucide-react";
import Link from "next/link";
import { cn } from "@sentinel/ui/lib/utils";

interface Msg {
  role: "user" | "assistant";
  content: string;
}

type Profile = Record<string, string | number | boolean | null>;

const FIELD_LABELS: Record<string, string> = {
  age: "Age",
  state_of_residence: "State",
  household_size: "Household size",
  number_of_children: "Children",
  annual_income: "Annual income",
  citizenship_status: "Citizenship",
  housing_status: "Housing",
  is_veteran: "Veteran",
  is_disabled: "Disabled",
  is_student: "Student",
};

const GREETING =
  "Hi! I'm your AI case worker. Tell me a little about your situation — for example, who's in your household and roughly what you earn — and I'll help you understand which benefits you may qualify for.";

export function LiveCaseWorker() {
  const [messages, setMessages] = useState<Msg[]>([{ role: "assistant", content: GREETING }]);
  const [profile, setProfile] = useState<Profile>({});
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [ready, setReady] = useState(false);
  const [notice, setNotice] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const send = async () => {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setNotice("");
    const next = [...messages, { role: "user" as const, content: text }];
    setMessages(next);
    setLoading(true);
    try {
      const r = await fetch("/api/llm/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: next }),
      });
      const data = await r.json();
      if (data.error === "no_key") {
        setNotice("Live AI isn't configured — set GROQ_API_KEY on the server to enable it.");
        setMessages((m) => [...m, { role: "assistant", content: data.reply }]);
        return;
      }
      if (data.error) {
        setNotice("The AI is busy or unreachable. Try again in a moment.");
        return;
      }
      setMessages((m) => [...m, { role: "assistant", content: data.reply ?? "…" }]);
      if (data.profile && typeof data.profile === "object") {
        setProfile((p) => {
          const merged = { ...p };
          for (const [k, v] of Object.entries(data.profile)) {
            if (v !== null && v !== undefined && v !== "") merged[k] = v as never;
          }
          return merged;
        });
      }
      if (data.ready_to_check) setReady(true);
    } catch {
      setNotice("Couldn't reach the AI. Try again in a moment.");
    } finally {
      setLoading(false);
    }
  };

  const filled = Object.entries(profile).filter(([, v]) => v !== null && v !== undefined && v !== "");

  return (
    <div className="h-full flex gap-5">
      {/* Chat column */}
      <div className="flex-1 min-w-0 flex flex-col bg-surface rounded-2xl border border-border shadow-card overflow-hidden">
        <div className="flex items-center gap-3 px-5 py-4 border-b border-border bg-background/50">
          <div className="w-9 h-9 rounded-full bg-gradient-blue-teal flex items-center justify-center">
            <Sparkles size={16} className="text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold text-content-primary">AI Case Worker</p>
            <div className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
              <span className="text-2xs text-content-tertiary">Powered by Groq · llama-3.3-70b</span>
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-5 space-y-4">
          {messages.map((m, i) => (
            <div key={i} className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")}>
              {m.role === "assistant" && (
                <div className="w-7 h-7 rounded-full bg-gradient-blue-teal flex items-center justify-center mr-2 flex-shrink-0 mt-0.5">
                  <Sparkles size={12} className="text-white" />
                </div>
              )}
              <div
                className={cn(
                  "px-4 py-2.5 rounded-2xl text-sm max-w-[80%] leading-relaxed",
                  m.role === "user"
                    ? "bg-primary text-white rounded-br-sm"
                    : "bg-background border border-border/60 text-content-primary rounded-bl-sm"
                )}
              >
                {m.content}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex items-center gap-2 text-content-tertiary text-sm">
              <div className="w-7 h-7 rounded-full bg-gradient-blue-teal flex items-center justify-center mr-1">
                <Sparkles size={12} className="text-white" />
              </div>
              <Loader2 size={14} className="animate-spin" /> Thinking…
            </div>
          )}
          <div ref={endRef} />
        </div>

        {notice && (
          <p className="px-5 py-2 text-xs text-warning-dark bg-warning-light/40 border-t border-warning/20">{notice}</p>
        )}

        <div className="p-4 border-t border-border">
          <div className="flex items-center gap-2 bg-background border border-border rounded-2xl px-4 py-2.5">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder="Tell me about your situation…"
              className="flex-1 bg-transparent text-sm outline-none text-content-primary placeholder:text-content-disabled"
            />
            <button
              onClick={send}
              disabled={loading || !input.trim()}
              className="w-8 h-8 rounded-xl bg-primary flex items-center justify-center text-white disabled:opacity-40"
            >
              <Send size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* Live profile column */}
      <aside className="w-[300px] flex-shrink-0 space-y-4">
        <div className="bg-surface rounded-2xl border border-border shadow-card p-5">
          <p className="text-xs font-bold text-content-tertiary uppercase tracking-wide mb-3">
            Profile (built live by AI)
          </p>
          {filled.length === 0 ? (
            <p className="text-sm text-content-tertiary">As you chat, the AI extracts your details here.</p>
          ) : (
            <ul className="space-y-2">
              <AnimatePresence>
                {filled.map(([k, v]) => (
                  <motion.li
                    key={k}
                    initial={{ opacity: 0, x: 8 }}
                    animate={{ opacity: 1, x: 0 }}
                    className="flex items-center justify-between text-sm"
                  >
                    <span className="text-content-tertiary">{FIELD_LABELS[k] ?? k}</span>
                    <span className="font-semibold text-content-primary flex items-center gap-1.5">
                      <CheckCircle2 size={12} className="text-success" />
                      {String(v).replace(/_/g, " ")}
                    </span>
                  </motion.li>
                ))}
              </AnimatePresence>
            </ul>
          )}
        </div>

        {(ready || filled.length >= 4) && (
          <Link
            href="/check"
            className="flex items-center justify-center gap-2 bg-primary text-white font-semibold px-5 py-3 rounded-2xl shadow-primary hover:bg-primary-700 transition-all"
          >
            Run eligibility check <ArrowRight size={16} />
          </Link>
        )}
      </aside>
    </div>
  );
}
