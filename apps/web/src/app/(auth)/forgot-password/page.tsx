"use client";
import React, { useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { Shield, ArrowRight, ArrowLeft, MailCheck } from "lucide-react";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    await new Promise((r) => setTimeout(r, 1200));
    setLoading(false);
    setSent(true);
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-6 py-12">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-[400px] space-y-7"
      >
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-gradient-blue-teal flex items-center justify-center shadow-primary">
            <Shield size={15} className="text-white" />
          </div>
          <span className="font-extrabold text-content-primary">Sentinel</span>
        </div>

        {sent ? (
          <div className="space-y-4 text-center">
            <div className="w-14 h-14 rounded-2xl bg-success-light flex items-center justify-center mx-auto">
              <MailCheck size={26} className="text-success-dark" />
            </div>
            <h1 className="text-2xl font-extrabold text-content-primary">Check your email</h1>
            <p className="text-content-secondary">
              If an account exists for <strong>{email}</strong>, we&apos;ve sent a link to reset
              your password.
            </p>
            <Link href="/login" className="inline-flex items-center gap-2 text-primary font-semibold hover:text-primary-700">
              <ArrowLeft size={16} /> Back to sign in
            </Link>
          </div>
        ) : (
          <>
            <div className="space-y-1">
              <h1 className="text-3xl font-extrabold text-content-primary">Reset your password</h1>
              <p className="text-content-secondary">
                Enter your email and we&apos;ll send you a reset link.
              </p>
            </div>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-sm font-medium text-content-primary">Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="jane@example.com"
                  required
                  className="input-base"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl font-semibold text-sm bg-primary text-white shadow-primary hover:bg-primary-700 transition-all disabled:opacity-60"
              >
                {loading ? "Sending…" : <>Send reset link <ArrowRight size={16} /></>}
              </button>
            </form>
            <Link href="/login" className="inline-flex items-center gap-2 text-sm text-content-secondary hover:text-content-primary">
              <ArrowLeft size={14} /> Back to sign in
            </Link>
          </>
        )}
      </motion.div>
    </div>
  );
}
