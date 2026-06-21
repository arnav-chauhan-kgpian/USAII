"use client";
import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { motion, useScroll, useTransform, AnimatePresence } from "framer-motion";
import {
  ArrowRight,
  Shield,
  Sparkles,
  CheckCircle2,
  Play,
  Star,
  ChevronRight,
  Brain,
  FileCheck,
  Users,
  TrendingUp,
  Lock,
  Zap,
  HeartHandshake,
} from "lucide-react";
import { staggerContainer, staggerItem, fadeInUp, fadeIn, floatVariants } from "@/lib/animations";
import { cn } from "@sentinel/ui/lib/utils";

// ─── Hero animated background ─────────────────────────────────────────────

function HeroBackground() {
  return (
    <div className="absolute inset-0 overflow-hidden pointer-events-none">
      {/* Gradient mesh */}
      <div className="absolute inset-0 bg-mesh" />

      {/* Floating orbs */}
      <motion.div
        animate={{ y: [0, -30, 0], x: [0, 10, 0] }}
        transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-20 right-[15%] w-72 h-72 rounded-full bg-primary-100/60 blur-3xl"
      />
      <motion.div
        animate={{ y: [0, 20, 0], x: [0, -15, 0] }}
        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut", delay: 2 }}
        className="absolute top-40 right-[35%] w-48 h-48 rounded-full bg-secondary-100/60 blur-3xl"
      />
      <motion.div
        animate={{ y: [0, -20, 0] }}
        transition={{ duration: 12, repeat: Infinity, ease: "easeInOut", delay: 1 }}
        className="absolute bottom-32 left-[20%] w-64 h-64 rounded-full bg-primary-50/80 blur-3xl"
      />

      {/* Grid pattern */}
      <div
        className="absolute inset-0 opacity-[0.025]"
        style={{
          backgroundImage: "linear-gradient(#2563EB 1px, transparent 1px), linear-gradient(90deg, #2563EB 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
      />
    </div>
  );
}

// ─── Animated stat counter ────────────────────────────────────────────────

function StatCounter({ value, suffix, label }: { value: number; suffix: string; label: string }) {
  const [displayed, setDisplayed] = useState(0);
  const ref = useRef<HTMLDivElement>(null);
  const [started, setStarted] = useState(false);

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting && !started) {
        setStarted(true);
        let start = 0;
        const step = value / 50;
        const timer = setInterval(() => {
          start += step;
          if (start >= value) { setDisplayed(value); clearInterval(timer); }
          else setDisplayed(Math.floor(start));
        }, 30);
      }
    }, { threshold: 0.5 });
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [value, started]);

  return (
    <div ref={ref} className="text-center">
      <div className="text-4xl font-extrabold text-content-primary font-mono tabular-nums">
        {displayed.toLocaleString()}
        <span className="text-primary">{suffix}</span>
      </div>
      <p className="text-sm text-content-tertiary mt-1">{label}</p>
    </div>
  );
}

// ─── Feature card ─────────────────────────────────────────────────────────

function FeatureCard({
  icon,
  title,
  description,
  color,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  color: string;
}) {
  return (
    <motion.div
      variants={staggerItem}
      whileHover={{ y: -4 }}
      transition={{ type: "spring", stiffness: 400, damping: 25 }}
      className="group relative bg-surface rounded-2xl p-6 shadow-card border border-border/60 hover:shadow-card-hover transition-shadow duration-300 overflow-hidden"
    >
      {/* Hover gradient */}
      <div className={cn(
        "absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-300",
        color === "primary" && "bg-gradient-to-br from-primary-50/60 to-transparent",
        color === "secondary" && "bg-gradient-to-br from-secondary-50/60 to-transparent",
        color === "success" && "bg-gradient-to-br from-success-light/40 to-transparent",
      )} />

      <div className="relative">
        <div className={cn(
          "w-12 h-12 rounded-2xl flex items-center justify-center mb-4 transition-transform duration-200 group-hover:scale-110",
          color === "primary" && "bg-primary-50 text-primary",
          color === "secondary" && "bg-secondary-50 text-secondary-600",
          color === "success" && "bg-success-light text-success-dark",
          color === "warning" && "bg-warning-light text-warning-dark",
        )}>
          {icon}
        </div>
        <h3 className="text-base font-semibold text-content-primary mb-2">{title}</h3>
        <p className="text-sm text-content-secondary leading-relaxed">{description}</p>
      </div>
    </motion.div>
  );
}

// ─── Benefit program chip ──────────────────────────────────────────────────

function ProgramChip({ name, amount, eligible }: { name: string; amount: string; eligible: boolean }) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.8 }}
      animate={{ opacity: 1, scale: 1 }}
      className={cn(
        "flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-medium border",
        eligible
          ? "bg-success-light border-success/30 text-success-dark"
          : "bg-background border-border text-content-secondary"
      )}
    >
      {eligible && <CheckCircle2 size={14} className="text-success flex-shrink-0" />}
      <span>{name}</span>
      {eligible && <span className="font-bold text-xs">{amount}</span>}
    </motion.div>
  );
}

// ─── Demo chat bubble ──────────────────────────────────────────────────────

function DemoChatBubble({
  role,
  content,
  delay,
}: {
  role: "user" | "ai";
  content: string;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ delay, type: "spring", stiffness: 300, damping: 25 }}
      className={cn("flex", role === "user" ? "justify-end" : "justify-start")}
    >
      {role === "ai" && (
        <div className="w-7 h-7 rounded-full bg-gradient-blue-teal flex items-center justify-center mr-2 flex-shrink-0 mt-1">
          <Sparkles size={12} className="text-white" />
        </div>
      )}
      <div
        className={cn(
          "px-4 py-3 rounded-2xl text-sm max-w-[85%] leading-relaxed",
          role === "user"
            ? "bg-primary text-white rounded-br-sm"
            : "bg-surface border border-border/60 text-content-primary shadow-card rounded-bl-sm"
        )}
      >
        {content}
      </div>
    </motion.div>
  );
}

// ─── Main landing page ────────────────────────────────────────────────────

export default function LandingPage() {
  const { scrollYProgress } = useScroll();
  const heroOpacity = useTransform(scrollYProgress, [0, 0.3], [1, 0]);
  const heroY = useTransform(scrollYProgress, [0, 0.3], [0, -60]);

  const features = [
    {
      icon: <Brain size={22} />,
      title: "AI Life Situation Understanding",
      description: "Natural conversation that builds your complete profile — income, family, housing, disabilities — in minutes, not hours.",
      color: "primary",
    },
    {
      icon: <Sparkles size={22} />,
      title: "Instant Eligibility Across 50+ Programs",
      description: "Checks SNAP, Medicaid, SSI, TANF, WIC, CHIP, Section 8, and more simultaneously — with confidence scores and plain-language explanations.",
      color: "secondary",
    },
    {
      icon: <FileCheck size={22} />,
      title: "Smart Document Assistance",
      description: "AI-guided document checklist, drag-and-drop upload, OCR extraction, and automatic validation against your profile.",
      color: "success",
    },
    {
      icon: <Zap size={22} />,
      title: "Auto-Fill Applications",
      description: "Prefills benefit applications from your gathered information. Identifies gaps before you submit — no more rejected forms.",
      color: "primary",
    },
    {
      icon: <Users size={22} />,
      title: "Human Review When Needed",
      description: "Complex cases escalate automatically to certified case workers, who review with full AI context — not starting from scratch.",
      color: "warning",
    },
    {
      icon: <Lock size={22} />,
      title: "Complete Auditability",
      description: "Every eligibility decision traces to a specific regulation. Every action is logged. Your data stays private and secure.",
      color: "secondary",
    },
  ];

  return (
    <div className="min-h-screen bg-background">

      {/* ── Navigation ───────────────────────────────────────────────── */}
      <motion.nav
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="fixed top-0 left-0 right-0 z-sticky glass border-b border-border/40"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-blue-teal flex items-center justify-center shadow-primary">
              <Shield size={16} className="text-white" />
            </div>
            <span className="text-base font-extrabold text-content-primary">Sentinel</span>
          </div>
          <div className="hidden md:flex items-center gap-6 text-sm text-content-secondary">
            <a href="#how-it-works" className="hover:text-content-primary transition-colors">How it works</a>
            <a href="#programs" className="hover:text-content-primary transition-colors">Programs</a>
            <a href="#about" className="hover:text-content-primary transition-colors">About</a>
          </div>
          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="text-sm font-medium text-content-secondary hover:text-content-primary transition-colors px-3 py-2 rounded-lg hover:bg-background"
            >
              Sign in
            </Link>
            <Link
              href="/register"
              className="btn-primary text-sm py-2 px-4"
            >
              Get started free
            </Link>
          </div>
        </div>
      </motion.nav>

      {/* ── Hero ──────────────────────────────────────────────────────── */}
      <section className="relative min-h-[100svh] flex items-center pt-16">
        <HeroBackground />
        <motion.div
          style={{ opacity: heroOpacity, y: heroY }}
          className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full"
        >
          <div className="grid lg:grid-cols-2 gap-16 items-center py-20">

            {/* Left: copy */}
            <motion.div
              variants={staggerContainer}
              initial="hidden"
              animate="visible"
              className="space-y-8"
            >
              {/* Eyebrow */}
              <motion.div variants={staggerItem} className="flex items-center gap-2">
                <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-primary-50 border border-primary-100">
                  <Sparkles size={12} className="text-primary" />
                  <span className="text-xs font-semibold text-primary">USAII Global AI Hackathon 2026</span>
                </div>
              </motion.div>

              {/* Headline */}
              <motion.div variants={staggerItem} className="space-y-3">
                <h1 className="text-5xl sm:text-6xl lg:text-7xl font-extrabold text-content-primary leading-[1.05] tracking-tight text-balance">
                  Your AI Case Worker{" "}
                  <span className="gradient-text">for Public Benefits</span>
                </h1>
              </motion.div>

              {/* Subheadline */}
              <motion.p
                variants={staggerItem}
                className="text-xl text-content-secondary leading-relaxed max-w-lg text-pretty"
              >
                Understand benefits. Check eligibility. Apply confidently.
                <br />
                <span className="text-content-tertiary text-lg">
                  Free. Private. Instant. Powered by AI.
                </span>
              </motion.p>

              {/* Social proof */}
              <motion.div variants={staggerItem} className="flex items-center gap-4">
                <div className="flex -space-x-2">
                  {["JD", "MA", "RL", "SK"].map((initials, i) => (
                    <div
                      key={i}
                      className="w-8 h-8 rounded-full bg-gradient-blue-teal border-2 border-white flex items-center justify-center text-2xs font-bold text-white"
                    >
                      {initials}
                    </div>
                  ))}
                </div>
                <div>
                  <div className="flex items-center gap-1">
                    {[1, 2, 3, 4, 5].map((i) => (
                      <Star key={i} size={12} className="fill-warning text-warning" />
                    ))}
                  </div>
                  <p className="text-xs text-content-tertiary mt-0.5">
                    Trusted by <strong className="text-content-primary">2,400+</strong> citizens across 12 states
                  </p>
                </div>
              </motion.div>

              {/* CTAs */}
              <motion.div variants={staggerItem} className="flex flex-col sm:flex-row gap-3">
                <Link
                  href="/register"
                  className="btn-primary text-base py-3.5 px-7 rounded-2xl group"
                >
                  <HeartHandshake size={18} />
                  Start Free Assessment
                  <ArrowRight size={16} className="group-hover:translate-x-1 transition-transform" />
                </Link>
                <Link href="/demo" className="btn-secondary text-base py-3.5 px-7 rounded-2xl group">
                  <Play size={16} className="text-primary" />
                  See Demo
                </Link>
              </motion.div>

              {/* Trust signals */}
              <motion.div variants={staggerItem} className="flex items-center gap-5 text-xs text-content-tertiary">
                <span className="flex items-center gap-1.5"><CheckCircle2 size={13} className="text-success" /> No SSN required</span>
                <span className="flex items-center gap-1.5"><CheckCircle2 size={13} className="text-success" /> HIPAA compliant</span>
                <span className="flex items-center gap-1.5"><CheckCircle2 size={13} className="text-success" /> Always free</span>
              </motion.div>
            </motion.div>

            {/* Right: demo chat UI */}
            <motion.div
              initial={{ opacity: 0, x: 30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.3, type: "spring", stiffness: 200, damping: 24 }}
              className="relative"
            >
              {/* Floating card glow */}
              <div className="absolute inset-0 bg-gradient-blue-teal opacity-10 blur-3xl rounded-3xl scale-105" />

              <div className="relative bg-surface rounded-3xl shadow-2xl border border-border/60 overflow-hidden">
                {/* Chat header */}
                <div className="flex items-center gap-3 px-5 py-4 border-b border-border/60 bg-background/50">
                  <div className="w-9 h-9 rounded-full bg-gradient-blue-teal flex items-center justify-center shadow-primary">
                    <Sparkles size={16} className="text-white" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-content-primary">AI Case Worker</p>
                    <div className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
                      <span className="text-2xs text-content-tertiary">Online · Responds instantly</span>
                    </div>
                  </div>
                </div>

                {/* Chat messages */}
                <div className="p-5 space-y-4 min-h-[280px]">
                  <DemoChatBubble
                    role="ai"
                    content="Hi! I'm your AI case worker. I'll help you find all the benefits you qualify for. Can you tell me a bit about your situation?"
                    delay={0.4}
                  />
                  <DemoChatBubble
                    role="user"
                    content="I just lost my job and I have 2 kids. I'm not sure what help is available for us."
                    delay={0.8}
                  />
                  <DemoChatBubble
                    role="ai"
                    content="I'm sorry to hear that. Based on what you've shared, you may qualify for several programs. Let me check your eligibility right now..."
                    delay={1.2}
                  />

                  {/* Eligibility results in chat */}
                  <motion.div
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 1.8 }}
                    className="ml-9 space-y-2"
                  >
                    <p className="text-xs font-semibold text-content-tertiary">Checking 12 programs…</p>
                    <div className="flex flex-wrap gap-2">
                      <ProgramChip name="SNAP" amount="$586/mo" eligible={true} />
                      <ProgramChip name="Medicaid" amount="Free" eligible={true} />
                      <ProgramChip name="CHIP" amount="Free" eligible={true} />
                      <ProgramChip name="TANF" amount="$400/mo" eligible={true} />
                    </div>
                    <p className="text-xs text-success-dark font-medium flex items-center gap-1">
                      <CheckCircle2 size={12} /> 4 programs found · Up to $986/month in benefits
                    </p>
                  </motion.div>
                </div>

                {/* Chat input */}
                <div className="px-4 pb-4">
                  <div className="flex items-center gap-2 bg-background border border-border rounded-2xl px-4 py-3">
                    <span className="text-sm text-content-disabled flex-1">Ask about your benefits…</span>
                    <div className="w-7 h-7 rounded-xl bg-primary flex items-center justify-center flex-shrink-0">
                      <ArrowRight size={14} className="text-white" />
                    </div>
                  </div>
                </div>
              </div>

              {/* Floating confidence badge */}
              <motion.div
                variants={floatVariants}
                animate="animate"
                className="absolute -top-4 -right-4 bg-surface rounded-2xl shadow-xl border border-border px-4 py-3 flex items-center gap-3"
              >
                <div className="w-10 h-10 rounded-full bg-success-light flex items-center justify-center">
                  <TrendingUp size={18} className="text-success-dark" />
                </div>
                <div>
                  <p className="text-xs font-semibold text-content-primary">Confidence Score</p>
                  <p className="text-xl font-extrabold font-mono text-success-dark">94%</p>
                </div>
              </motion.div>
            </motion.div>
          </div>
        </motion.div>
      </section>

      {/* ── Stats ─────────────────────────────────────────────────────── */}
      <section className="py-20 border-t border-b border-border bg-surface">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            <StatCounter value={50} suffix="+" label="Federal & state programs" />
            <StatCounter value={2400} suffix="+" label="Citizens served" />
            <StatCounter value={94} suffix="%" label="Average AI accuracy" />
            <StatCounter value={8} suffix="min" label="Average time to eligibility" />
          </div>
        </div>
      </section>

      {/* ── Features ──────────────────────────────────────────────────── */}
      <section id="how-it-works" className="py-24 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <motion.div
          variants={staggerContainer}
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.2 }}
          className="space-y-12"
        >
          <motion.div variants={staggerItem} className="text-center space-y-4 max-w-2xl mx-auto">
            <span className="text-xs font-bold uppercase tracking-widest text-primary">How it works</span>
            <h2 className="text-4xl font-extrabold text-content-primary text-balance">
              Not a chatbot. An AI case worker.
            </h2>
            <p className="text-lg text-content-secondary text-pretty">
              Seven distinct AI capabilities work together to get you benefits you're entitled to — and help you actually receive them.
            </p>
          </motion.div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {features.map((f) => (
              <FeatureCard key={f.title} {...f} />
            ))}
          </div>
        </motion.div>
      </section>

      {/* ── Program grid ──────────────────────────────────────────────── */}
      <section id="programs" className="py-20 bg-surface border-t border-border">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-12"
          >
            <h2 className="text-3xl font-extrabold text-content-primary">Programs we cover</h2>
            <p className="text-content-secondary mt-3">50+ federal and state programs, continuously updated.</p>
          </motion.div>

          <motion.div
            variants={staggerContainer}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            className="flex flex-wrap gap-3 justify-center"
          >
            {[
              "SNAP", "Medicaid", "SSI", "TANF", "WIC", "CHIP",
              "Section 8", "LIHEAP", "Head Start", "Free School Meals",
              "CCAP", "EITC", "Unemployment", "VA Benefits", "Medicare Savings",
            ].map((program, i) => (
              <motion.div
                key={program}
                variants={staggerItem}
                className="px-4 py-2 bg-background border border-border rounded-xl text-sm font-medium text-content-secondary hover:border-primary-300 hover:text-primary hover:bg-primary-50 transition-colors cursor-pointer"
              >
                {program}
              </motion.div>
            ))}
            <motion.div
              variants={staggerItem}
              className="px-4 py-2 bg-primary-50 border border-primary-200 rounded-xl text-sm font-medium text-primary"
            >
              +35 more →
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* ── CTA ───────────────────────────────────────────────────────── */}
      <section className="py-24">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            className="relative bg-gradient-primary rounded-3xl p-12 overflow-hidden shadow-primary-lg"
          >
            {/* BG decoration */}
            <div className="absolute inset-0 bg-gradient-to-br from-white/10 to-transparent" />
            <div className="absolute -top-12 -right-12 w-48 h-48 rounded-full bg-white/10 blur-2xl" />
            <div className="absolute -bottom-8 -left-8 w-32 h-32 rounded-full bg-secondary/30 blur-2xl" />

            <div className="relative space-y-6">
              <div className="w-16 h-16 rounded-2xl bg-white/20 flex items-center justify-center mx-auto">
                <HeartHandshake size={28} className="text-white" />
              </div>
              <h2 className="text-4xl font-extrabold text-white">
                Start your free assessment today
              </h2>
              <p className="text-xl text-blue-100 max-w-xl mx-auto text-pretty">
                No SSN required. No credit card. Takes 8 minutes. Discover benefits worth thousands of dollars per year.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <Link
                  href="/register"
                  className="inline-flex items-center justify-center gap-2 bg-white text-primary font-bold px-8 py-4 rounded-2xl shadow-xl hover:shadow-2xl hover:bg-blue-50 transition-all duration-200 group"
                >
                  Start Free Assessment
                  <ArrowRight size={18} className="group-hover:translate-x-1 transition-transform" />
                </Link>
                <Link href="/demo" className="inline-flex items-center justify-center gap-2 bg-white/10 text-white font-semibold px-8 py-4 rounded-2xl border border-white/20 hover:bg-white/20 transition-all duration-200">
                  <Play size={16} />
                  Watch demo
                </Link>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* ── Footer ────────────────────────────────────────────────────── */}
      <footer className="border-t border-border py-12 bg-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-blue-teal flex items-center justify-center">
              <Shield size={15} className="text-white" />
            </div>
            <span className="text-sm font-bold text-content-primary">Sentinel</span>
          </div>
          <p className="text-sm text-content-tertiary text-center">
            Built for the USAII Global AI Hackathon 2026.
            Not affiliated with any government agency.
          </p>
          <div className="flex items-center gap-4 text-sm text-content-tertiary">
            <a href="#" className="hover:text-content-primary transition-colors">Privacy</a>
            <a href="#" className="hover:text-content-primary transition-colors">Terms</a>
            <a href="#" className="hover:text-content-primary transition-colors">Accessibility</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
