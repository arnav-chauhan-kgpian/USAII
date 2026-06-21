"use client";
import React, { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Sparkles, Send, MapPin, Calendar, Users, Baby, Briefcase,
  DollarSign, Shield, Home, ArrowRight,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { CONVERSATION, PROFILE_REVEAL_ORDER, SARAH_PROFILE } from "../seed";
import { useDemoStore } from "../story/useDemoStore";
import { TypewriterText } from "../animations/TypewriterText";
import { scaledDelay } from "../mock_api/mock_client";
import { staggerContainer, staggerContainerFast, fadeInUp, popIn, dropIn, scaleIn } from "../animations/variants";

const ICON_MAP: Record<string, React.FC<{ size?: number; className?: string }>> = {
  MapPin, Calendar, Users, Baby, Briefcase, DollarSign, Shield, Home,
};

export function IntakeScene() {
  const { nextStep, profileFieldsRevealed, setProfileFieldsRevealed } = useDemoStore();
  const [turnIndex, setTurnIndex] = useState(0);
  const [completedTurns, setCompletedTurns] = useState<Set<number>>(new Set());
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const visibleTurns = CONVERSATION.slice(0, turnIndex + 1);

  // Auto-advance non-user turns
  useEffect(() => {
    if (turnIndex >= CONVERSATION.length - 1) return;
    const current = CONVERSATION[turnIndex];
    if (completedTurns.has(turnIndex)) {
      const delay = current.role === "user" ? 600 : 1200;
      const t = setTimeout(() => setTurnIndex((i) => i + 1), scaledDelay(delay));
      return () => clearTimeout(t);
    }
  }, [turnIndex, completedTurns]);

  // Mark user turns as completed automatically
  useEffect(() => {
    const current = CONVERSATION[turnIndex];
    if (current?.role === "user" && !completedTurns.has(turnIndex)) {
      const t = setTimeout(() => {
        setCompletedTurns((prev) => new Set(prev).add(turnIndex));
      }, scaledDelay(1200));
      return () => clearTimeout(t);
    }
  }, [turnIndex, completedTurns]);

  // Animate profile fields as AI extracts them
  useEffect(() => {
    const current = CONVERSATION[turnIndex];
    if (current?.role === "ai" && current.extracts && completedTurns.has(turnIndex)) {
      const fieldsBefore = profileFieldsRevealed;
      const fieldsAfter = Math.min(
        fieldsBefore + current.extracts.length,
        PROFILE_REVEAL_ORDER.length,
      );
      // Stagger reveal
      current.extracts.forEach((_, i) => {
        setTimeout(() => {
          setProfileFieldsRevealed(Math.min(fieldsBefore + i + 1, PROFILE_REVEAL_ORDER.length));
        }, scaledDelay(i * 200));
      });
    }
  }, [turnIndex, completedTurns]);

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turnIndex, completedTurns]);

  const conversationDone = turnIndex >= CONVERSATION.length - 1 && completedTurns.has(turnIndex);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6 max-w-2xl"
      >
        <h2 className="text-3xl font-extrabold text-content-primary">AI Intake</h2>
        <p className="text-content-secondary mt-1">
          The AI extracts Sarah's life situation through natural conversation —
          watch the profile build itself in real-time.
        </p>
      </motion.div>

      <div className="grid lg:grid-cols-[1fr,400px] gap-6">
        {/* ── Conversation ─────────────────────────────────────────────── */}
        <div className="bg-surface rounded-3xl border border-border shadow-card overflow-hidden flex flex-col h-[640px]">
          {/* Header */}
          <div className="flex items-center justify-between px-5 py-4 border-b border-border/60 bg-background/40">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-gradient-blue-teal flex items-center justify-center shadow-primary">
                <Sparkles size={15} className="text-white" />
              </div>
              <div>
                <p className="text-sm font-semibold text-content-primary">AI Case Worker</p>
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
                  <span className="text-2xs text-content-tertiary">Online · GPT-4.1</span>
                </div>
              </div>
            </div>
            <Badge variant="primary" dot>Live extraction</Badge>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            <AnimatePresence>
              {visibleTurns.map((turn, i) => (
                <MessageBubble
                  key={turn.id}
                  turn={turn}
                  isCompleted={completedTurns.has(i)}
                  onCompleted={() => setCompletedTurns((prev) => new Set(prev).add(i))}
                />
              ))}
            </AnimatePresence>
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <div className="border-t border-border/60 bg-surface p-4">
            <div className="flex items-end gap-3 bg-background border border-border rounded-2xl px-4 py-3">
              <div className="flex-1 text-sm text-content-disabled">
                {conversationDone ? "Conversation complete — ready to check eligibility." : "Sarah is typing…"}
              </div>
              <div className="w-8 h-8 rounded-xl bg-primary flex items-center justify-center">
                <Send size={14} className="text-white" />
              </div>
            </div>
          </div>
        </div>

        {/* ── Live Profile Builder ─────────────────────────────────────── */}
        <ProfileBuilder revealed={profileFieldsRevealed} />
      </div>

      {/* Continue CTA */}
      {conversationDone && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="mt-6 flex justify-center"
        >
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={nextStep}
            className="inline-flex items-center gap-2 bg-primary text-white font-semibold px-7 py-3 rounded-2xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all"
          >
            See what Sarah qualifies for
            <ArrowRight size={16} />
          </motion.button>
        </motion.div>
      )}
    </div>
  );
}

// ─── Message bubble ──────────────────────────────────────────────────────────

function MessageBubble({
  turn, isCompleted, onCompleted,
}: {
  turn: (typeof CONVERSATION)[number];
  isCompleted: boolean;
  onCompleted: () => void;
}) {
  const isUser = turn.role === "user";

  return (
    <motion.div
      variants={dropIn}
      initial="hidden"
      animate="visible"
      className={cn("flex gap-3", isUser ? "flex-row-reverse" : "flex-row")}
    >
      {!isUser && (
        <div className="w-8 h-8 rounded-full bg-gradient-blue-teal flex items-center justify-center flex-shrink-0 mt-0.5 shadow-primary">
          <Sparkles size={12} className="text-white" />
        </div>
      )}
      <div className={cn("flex flex-col gap-1.5", isUser ? "items-end max-w-[80%]" : "items-start max-w-[85%]")}>
        <div
          className={cn(
            "px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap",
            isUser
              ? "bg-primary text-white rounded-br-sm"
              : "bg-background border border-border/60 text-content-primary rounded-bl-sm shadow-sm",
          )}
        >
          {!isUser && !isCompleted ? (
            <TypewriterText
              text={turn.content}
              charsPerStep={4}
              stepMs={14}
              onComplete={onCompleted}
            />
          ) : (
            turn.content
          )}
        </div>

        {/* Confidence pill on AI messages */}
        {!isUser && turn.confidence !== undefined && isCompleted && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="px-1 flex items-center gap-1.5"
          >
            <span className="text-2xs text-content-tertiary font-medium">Confidence:</span>
            <span className="text-2xs font-bold font-mono text-success-dark">
              {Math.round(turn.confidence * 100)}%
            </span>
          </motion.div>
        )}

        {/* Extraction chips */}
        {!isUser && turn.extracts && isCompleted && (
          <motion.div
            variants={staggerContainerFast}
            initial="hidden"
            animate="visible"
            className="flex flex-wrap gap-1.5 mt-1"
          >
            {turn.extracts.map((extract) => (
              <motion.span
                key={extract.field}
                variants={popIn}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-secondary-50 border border-secondary-200 text-2xs font-medium text-secondary-700"
              >
                <Sparkles size={9} />
                {extract.label}
              </motion.span>
            ))}
          </motion.div>
        )}
      </div>
    </motion.div>
  );
}

// ─── Live profile builder ────────────────────────────────────────────────────

function ProfileBuilder({ revealed }: { revealed: number }) {
  const completenessPct = Math.round((revealed / PROFILE_REVEAL_ORDER.length) * 100);

  return (
    <div className="bg-surface rounded-3xl border border-border shadow-card overflow-hidden h-fit lg:sticky lg:top-20">
      {/* Header */}
      <div className="px-5 py-4 border-b border-border/60 bg-background/40 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-content-primary">Citizen Profile</h3>
          <p className="text-2xs text-content-tertiary mt-0.5">Built live as Sarah talks</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold text-primary font-mono">{completenessPct}%</span>
          <Badge variant="primary" dot>
            {revealed}/{PROFILE_REVEAL_ORDER.length}
          </Badge>
        </div>
      </div>

      {/* Progress bar */}
      <div className="px-5 pt-3">
        <div className="h-1.5 bg-background-secondary rounded-full overflow-hidden">
          <motion.div
            className="h-full bg-gradient-blue-teal rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${completenessPct}%` }}
            transition={{ duration: 0.6, ease: [0.4, 0, 0.2, 1] }}
          />
        </div>
      </div>

      {/* Fields */}
      <div className="p-4 space-y-2.5 min-h-[420px]">
        <AnimatePresence>
          {PROFILE_REVEAL_ORDER.slice(0, revealed).map((field, i) => {
            const Icon = ICON_MAP[field.icon] ?? Sparkles;
            return (
              <motion.div
                key={field.field}
                initial={{ opacity: 0, x: 16, scale: 0.95 }}
                animate={{ opacity: 1, x: 0, scale: 1 }}
                transition={{ type: "spring", stiffness: 350, damping: 26 }}
                className="flex items-center gap-3 px-3 py-2 rounded-xl bg-background hover:bg-background-secondary transition-colors"
              >
                <div className="w-8 h-8 rounded-lg bg-primary-50 flex items-center justify-center flex-shrink-0">
                  <Icon size={14} className="text-primary" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-2xs text-content-tertiary font-medium">{field.label}</p>
                  <p className="text-sm font-semibold text-content-primary truncate">{field.value}</p>
                </div>
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: 0.15, type: "spring", stiffness: 500, damping: 18 }}
                  className="w-4 h-4 rounded-full bg-success flex items-center justify-center flex-shrink-0"
                >
                  <svg width="10" height="10" viewBox="0 0 24 24" fill="none">
                    <path d="M5 13l4 4L19 7" stroke="white" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </motion.div>
              </motion.div>
            );
          })}
        </AnimatePresence>

        {/* Pending skeleton fields */}
        {PROFILE_REVEAL_ORDER.slice(revealed).map((field) => (
          <div
            key={field.field}
            className="flex items-center gap-3 px-3 py-2 rounded-xl opacity-30"
          >
            <div className="w-8 h-8 rounded-lg bg-background-secondary flex-shrink-0" />
            <div className="flex-1 space-y-1">
              <div className="h-2 w-16 rounded-full bg-background-secondary" />
              <div className="h-3 w-24 rounded-full bg-background-secondary" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
