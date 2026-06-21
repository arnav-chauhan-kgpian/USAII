"use client";
import React, { useState, useRef, useEffect, useCallback } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  Send,
  Sparkles,
  ThumbsUp,
  ThumbsDown,
  Copy,
  RotateCcw,
  ChevronRight,
  Info,
  AlertCircle,
  CheckCircle2,
  Lightbulb,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceMeter } from "@sentinel/ui/components/ConfidenceMeter";
import { messageVariants, staggerContainer, staggerItem } from "@/lib/animations";
import { EligibilityResultCard } from "@/components/eligibility/EligibilityResultCard";

// ─── Types ───────────────────────────────────────────────────────────────────

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  intent?: string;
  confidence?: number;
  timestamp: Date;
  eligibilityResults?: EligibilityResult[];
  sources?: Source[];
  isStreaming?: boolean;
}

interface EligibilityResult {
  programCode: string;
  programName: string;
  eligible: boolean;
  confidence: number;
  estimatedBenefit?: string;
  reasoning: string;
}

interface Source {
  title: string;
  citation: string;
}

// ─── Typing indicator ────────────────────────────────────────────────────────

function TypingIndicator() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 8 }}
      className="flex items-end gap-3"
    >
      <div className="w-8 h-8 rounded-full bg-gradient-blue-teal flex items-center justify-center flex-shrink-0 shadow-primary">
        <Sparkles size={14} className="text-white" />
      </div>
      <div className="bg-surface border border-border/60 rounded-2xl rounded-bl-sm px-4 py-3.5 shadow-card">
        <div className="flex gap-1.5 items-center">
          <div className="w-2 h-2 rounded-full bg-primary-300 typing-dot" />
          <div className="w-2 h-2 rounded-full bg-primary-300 typing-dot" />
          <div className="w-2 h-2 rounded-full bg-primary-300 typing-dot" />
          <span className="ml-2 text-xs text-content-tertiary font-medium">AI is thinking…</span>
        </div>
      </div>
    </motion.div>
  );
}

// ─── AI Avatar ───────────────────────────────────────────────────────────────

function AIAvatar({ size = "sm" }: { size?: "sm" | "md" }) {
  const dim = size === "md" ? "w-10 h-10" : "w-8 h-8";
  const iconSize = size === "md" ? 18 : 14;
  return (
    <div
      className={cn(
        "rounded-full bg-gradient-blue-teal flex items-center justify-center flex-shrink-0 shadow-primary",
        dim
      )}
    >
      <Sparkles size={iconSize} className="text-white" />
    </div>
  );
}

// ─── Streaming text ───────────────────────────────────────────────────────────

function StreamingText({ text }: { text: string }) {
  const [displayed, setDisplayed] = useState("");
  const [done, setDone] = useState(false);

  useEffect(() => {
    setDisplayed("");
    setDone(false);
    let i = 0;
    const timer = setInterval(() => {
      i++;
      setDisplayed(text.slice(0, i));
      if (i >= text.length) {
        clearInterval(timer);
        setDone(true);
      }
    }, 18);
    return () => clearInterval(timer);
  }, [text]);

  return (
    <span>
      {displayed}
      {!done && (
        <motion.span
          animate={{ opacity: [1, 0] }}
          transition={{ repeat: Infinity, duration: 0.7 }}
          className="inline-block w-0.5 h-4 bg-content-primary ml-0.5 align-middle"
        />
      )}
    </span>
  );
}

// ─── Message bubble ───────────────────────────────────────────────────────────

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";
  const [copied, setCopied] = useState(false);

  const copy = useCallback(async () => {
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }, [message.content]);

  return (
    <motion.div
      variants={messageVariants}
      initial="hidden"
      animate="visible"
      className={cn("flex gap-3", isUser ? "flex-row-reverse" : "flex-row")}
    >
      {/* Avatar */}
      {!isUser && <AIAvatar />}

      <div className={cn("flex flex-col gap-1.5 max-w-[85%]", isUser && "items-end")}>
        {/* Bubble */}
        <div
          className={cn(
            "relative group px-4 py-3.5 rounded-2xl text-sm leading-relaxed",
            isUser
              ? "bg-primary text-white rounded-br-sm"
              : "bg-surface border border-border/60 text-content-primary shadow-card rounded-bl-sm"
          )}
        >
          {message.isStreaming ? (
            <StreamingText text={message.content} />
          ) : (
            <span className="whitespace-pre-wrap">{message.content}</span>
          )}

          {/* Copy button on hover */}
          {!isUser && !message.isStreaming && (
            <button
              onClick={copy}
              className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded hover:bg-background"
            >
              {copied
                ? <CheckCircle2 size={12} className="text-success" />
                : <Copy size={12} className="text-content-tertiary" />
              }
            </button>
          )}
        </div>

        {/* Confidence indicator */}
        {!isUser && message.confidence !== undefined && (
          <div className="px-1">
            <ConfidenceMeter score={message.confidence} size="sm" showLabel={false} />
          </div>
        )}

        {/* Eligibility results embedded in chat */}
        {!isUser && message.eligibilityResults && message.eligibilityResults.length > 0 && (
          <div className="space-y-2 w-full mt-1">
            {message.eligibilityResults.slice(0, 3).map((result) => (
              <InlineBenefitChip key={result.programCode} result={result} />
            ))}
            {message.eligibilityResults.length > 3 && (
              <Link href="/eligibility" className="text-xs text-primary font-medium flex items-center gap-1 hover:gap-2 transition-all">
                See all {message.eligibilityResults.length} results
                <ChevronRight size={12} />
              </Link>
            )}
          </div>
        )}

        {/* Sources */}
        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="flex flex-wrap gap-1.5 px-1">
            {message.sources.map((src, i) => (
              <span
                key={i}
                className="text-2xs px-2 py-0.5 bg-background border border-border rounded-md text-content-tertiary flex items-center gap-1"
              >
                <Info size={9} />
                {src.citation}
              </span>
            ))}
          </div>
        )}

        {/* Action buttons */}
        {!isUser && !message.isStreaming && (
          <div className="flex items-center gap-1 px-1 opacity-0 group-hover:opacity-100">
            {/* These show on parent hover — handled by CSS group */}
          </div>
        )}

        {/* Timestamp — rendered client-side only to avoid SSR/locale hydration mismatch */}
        <span className="text-2xs text-content-disabled px-1">
          <ClientTime date={message.timestamp} />
        </span>
      </div>
    </motion.div>
  );
}

// ─── Inline benefit chip ──────────────────────────────────────────────────────

function InlineBenefitChip({ result }: { result: EligibilityResult }) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className={cn(
        "flex items-center justify-between px-3 py-2.5 rounded-xl border text-sm",
        result.eligible
          ? "bg-success-light border-success/30"
          : "bg-background border-border"
      )}
    >
      <div className="flex items-center gap-2">
        {result.eligible
          ? <CheckCircle2 size={14} className="text-success flex-shrink-0" />
          : <AlertCircle size={14} className="text-content-tertiary flex-shrink-0" />
        }
        <span className={cn("font-medium", result.eligible ? "text-success-dark" : "text-content-secondary")}>
          {result.programName}
        </span>
      </div>
      <div className="flex items-center gap-2">
        {result.estimatedBenefit && (
          <span className="text-xs font-bold text-success-dark">{result.estimatedBenefit}</span>
        )}
        <Badge variant={result.eligible ? "success" : "neutral"} className="text-2xs">
          {Math.round(result.confidence * 100)}%
        </Badge>
      </div>
    </motion.div>
  );
}

// ─── Suggested prompts ────────────────────────────────────────────────────────

const SUGGESTED_PROMPTS = [
  "What benefits am I eligible for?",
  "Help me apply for SNAP",
  "What documents do I need?",
  "Explain the income requirements",
  "Check my Medicaid eligibility",
  "How long does approval take?",
];

function SuggestedPrompts({ onSelect }: { onSelect: (p: string) => void }) {
  return (
    <motion.div
      variants={staggerContainer}
      initial="hidden"
      animate="visible"
      className="flex flex-wrap gap-2 justify-center"
    >
      {SUGGESTED_PROMPTS.map((prompt) => (
        <motion.button
          key={prompt}
          variants={staggerItem}
          onClick={() => onSelect(prompt)}
          className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-border bg-surface text-sm text-content-secondary hover:border-primary-300 hover:text-primary hover:bg-primary-50 transition-all duration-150 group"
        >
          <Lightbulb size={13} className="text-content-tertiary group-hover:text-primary transition-colors" />
          {prompt}
        </motion.button>
      ))}
    </motion.div>
  );
}

// Renders a formatted time only after mount, so server HTML (empty) matches the
// first client render — preventing hydration mismatches from Date/locale/timezone.
function ClientTime({ date }: { date: Date }) {
  const [text, setText] = useState("");
  useEffect(() => {
    setText(date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }));
  }, [date]);
  return <>{text}</>;
}

// ─── Main chat interface ──────────────────────────────────────────────────────

const MOCK_MESSAGES: Message[] = [
  {
    id: "1",
    role: "assistant",
    content: "Hi! I'm your AI case worker. I'll help you understand and apply for the public benefits you deserve. Everything you share is private and secure.\n\nTo get started — can you tell me a bit about your current situation?",
    timestamp: new Date(Date.now() - 60000),
    confidence: 0.99,
  },
];

export function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>(MOCK_MESSAGES);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  const handleSend = useCallback(async (text: string = input) => {
    if (!text.trim()) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      role: "user",
      content: text.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsTyping(true);

    // Simulate AI response
    await new Promise((r) => setTimeout(r, 1500));
    setIsTyping(false);

    const aiMsg: Message = {
      id: (Date.now() + 1).toString(),
      role: "assistant",
      content: "Based on what you've shared, I'm checking your eligibility across all available federal and state programs. I can see that your household size and income level put you in range for several key programs. Let me walk you through what I found...",
      timestamp: new Date(),
      confidence: 0.91,
      isStreaming: true,
      eligibilityResults: [
        { programCode: "SNAP", programName: "SNAP Food Benefits", eligible: true, confidence: 0.94, estimatedBenefit: "$586/mo", reasoning: "Income below 130% FPL" },
        { programCode: "MEDICAID", programName: "Medicaid", eligible: true, confidence: 0.89, estimatedBenefit: "Free coverage", reasoning: "Household income qualifies" },
        { programCode: "TANF", programName: "TANF Cash Assistance", eligible: true, confidence: 0.76, estimatedBenefit: "$400/mo", reasoning: "Children under 18, income below threshold" },
      ],
      sources: [
        { title: "SNAP Eligibility Rules", citation: "7 CFR 273.9(a)" },
        { title: "Medicaid Income Limits", citation: "42 CFR 435.903" },
      ],
    };

    setMessages((prev) => [...prev, aiMsg]);
  }, [input]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [input]);

  const isEmpty = messages.length <= 1;

  return (
    <div className="flex flex-col h-full bg-background rounded-3xl border border-border overflow-hidden shadow-card">

      {/* Header */}
      <div className="flex items-center justify-between px-5 py-4 bg-surface border-b border-border/60">
        <div className="flex items-center gap-3">
          <AIAvatar size="md" />
          <div>
            <h2 className="text-sm font-semibold text-content-primary">AI Case Worker</h2>
            <div className="flex items-center gap-1.5 mt-0.5">
              <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
              <span className="text-2xs text-content-tertiary">Online · Powered by GPT-4.1</span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="primary" dot>Session active</Badge>
          <button
            onClick={() => { setMessages(MOCK_MESSAGES); setInput(""); setIsTyping(false); }}
            title="Reset conversation"
            className="p-2 rounded-xl hover:bg-background transition-colors text-content-tertiary hover:text-content-primary"
          >
            <RotateCcw size={15} />
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-5 py-6 space-y-5">
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        <AnimatePresence>
          {isTyping && <TypingIndicator />}
        </AnimatePresence>

        <div ref={messagesEndRef} />
      </div>

      {/* Suggested prompts when empty */}
      <AnimatePresence>
        {isEmpty && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="px-5 pb-4"
          >
            <p className="text-xs text-content-tertiary text-center mb-3 font-medium">Suggested questions</p>
            <SuggestedPrompts onSelect={handleSend} />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Input */}
      <div className="px-4 pb-4 pt-2 border-t border-border/60 bg-surface">
        <div className="flex items-end gap-3 bg-background border border-border rounded-2xl px-4 py-3 focus-within:border-primary-400 focus-within:ring-2 focus-within:ring-primary-500/20 transition-all duration-200">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about your benefits, eligibility, or documents…"
            rows={1}
            className="flex-1 bg-transparent text-sm text-content-primary placeholder:text-content-disabled resize-none outline-none leading-relaxed"
            style={{ minHeight: "24px", maxHeight: "160px" }}
          />
          <motion.button
            onClick={() => handleSend()}
            disabled={!input.trim()}
            whileHover={{ scale: input.trim() ? 1.05 : 1 }}
            whileTap={{ scale: input.trim() ? 0.95 : 1 }}
            className={cn(
              "w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 transition-all duration-200",
              input.trim()
                ? "bg-primary text-white shadow-primary"
                : "bg-background-secondary text-content-disabled cursor-not-allowed"
            )}
          >
            <Send size={15} />
          </motion.button>
        </div>
        <p className="text-2xs text-content-disabled text-center mt-2">
          Enter to send · Shift+Enter for new line · Your data is private and encrypted
        </p>
      </div>
    </div>
  );
}
