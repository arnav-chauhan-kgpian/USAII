"use client";
import React, { useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { Shield, Eye, EyeOff, ArrowRight, Sparkles } from "lucide-react";
import { staggerContainer, staggerItem } from "@/lib/animations";
import { saveCurrentUser } from "@/lib/currentUser";
import { loginLocal } from "@/lib/localAuth";
import { cn } from "@sentinel/ui/lib/utils";

export default function LoginPage() {
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ email: "", password: "" });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    // Client-side account check — verifies the password against the stored account.
    const res = loginLocal(form.email, form.password);
    if (!res.ok || !res.user) {
      setError(res.error ?? "Incorrect email or password.");
      setLoading(false);
      return;
    }
    saveCurrentUser(res.user);
    window.location.href = "/dashboard";
  };

  return (
    <div className="min-h-screen bg-background flex">
      {/* Left panel */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-primary relative overflow-hidden flex-col justify-between p-12">
        <div className="absolute inset-0 bg-gradient-to-br from-white/10 to-transparent" />
        <div className="absolute top-0 right-0 w-64 h-64 bg-secondary/30 rounded-full blur-3xl" />
        <div className="absolute bottom-0 left-0 w-48 h-48 bg-white/10 rounded-full blur-3xl" />

        <div className="relative flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-white/20 flex items-center justify-center">
            <Shield size={18} className="text-white" />
          </div>
          <span className="text-white font-extrabold text-lg">Sentinel</span>
        </div>

        <div className="relative space-y-6">
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <Sparkles size={16} className="text-blue-200" />
              <span className="text-blue-200 text-sm font-medium">AI-Powered Benefits Navigator</span>
            </div>
            <h2 className="text-4xl font-extrabold text-white leading-tight text-balance">
              Benefits you deserve, help you can access.
            </h2>
            <p className="text-blue-100 text-lg leading-relaxed">
              Free. Private. Intelligent. Connects you to SNAP, Medicaid, SSI, and 50+ more programs in minutes.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-4">
            {[
              { value: "50+", label: "Programs" },
              { value: "94%", label: "AI Accuracy" },
              { value: "8min", label: "To eligibility" },
            ].map(({ value, label }) => (
              <div key={label} className="bg-white/15 rounded-2xl p-4 text-center">
                <p className="text-2xl font-extrabold text-white font-mono">{value}</p>
                <p className="text-xs text-blue-200 mt-1">{label}</p>
              </div>
            ))}
          </div>
        </div>

        <p className="relative text-blue-200/60 text-xs">
          Not affiliated with any government agency. Free service.
        </p>
      </div>

      {/* Right: form */}
      <div className="flex-1 flex items-center justify-center px-6 py-12">
        <motion.div
          variants={staggerContainer}
          initial="hidden"
          animate="visible"
          className="w-full max-w-[400px] space-y-7"
        >
          {/* Mobile logo */}
          <motion.div variants={staggerItem} className="flex items-center gap-2.5 lg:hidden">
            <div className="w-8 h-8 rounded-xl bg-gradient-blue-teal flex items-center justify-center shadow-primary">
              <Shield size={15} className="text-white" />
            </div>
            <span className="font-extrabold text-content-primary">Sentinel</span>
          </motion.div>

          <motion.div variants={staggerItem} className="space-y-1">
            <h1 className="text-3xl font-extrabold text-content-primary">Welcome back</h1>
            <p className="text-content-secondary">Sign in to continue your benefits journey.</p>
          </motion.div>

          <motion.form
            variants={staggerItem}
            onSubmit={handleSubmit}
            className="space-y-4"
          >
            <div className="space-y-1.5">
              <label className="text-sm font-medium text-content-primary">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm((p) => ({ ...p, email: e.target.value }))}
                placeholder="jane@example.com"
                required
                className="input-base"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium text-content-primary">Password</label>
                <Link href="/forgot-password" className="text-xs text-primary hover:text-primary-700">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  value={form.password}
                  onChange={(e) => setForm((p) => ({ ...p, password: e.target.value }))}
                  placeholder="••••••••"
                  required
                  className="input-base pr-11"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-content-tertiary hover:text-content-primary transition-colors"
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {error && (
              <p className="text-sm text-error bg-error-light/40 border border-error/20 rounded-xl px-3 py-2">
                {error}
              </p>
            )}

            <motion.button
              type="submit"
              disabled={loading}
              whileHover={{ scale: loading ? 1 : 1.01 }}
              whileTap={{ scale: loading ? 1 : 0.99 }}
              className={cn(
                "w-full flex items-center justify-center gap-2 py-3.5 rounded-2xl font-semibold text-sm transition-all duration-200",
                loading
                  ? "bg-primary-400 text-white cursor-wait"
                  : "bg-primary text-white shadow-primary hover:bg-primary-700 hover:shadow-primary-lg"
              )}
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ repeat: Infinity, duration: 0.8, ease: "linear" }}
                    className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full"
                  />
                  Signing in…
                </span>
              ) : (
                <>
                  Sign in
                  <ArrowRight size={16} />
                </>
              )}
            </motion.button>
          </motion.form>

          <motion.div variants={staggerItem} className="relative">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-border" />
            </div>
            <div className="relative flex justify-center">
              <span className="px-3 bg-background text-xs text-content-tertiary">New to Sentinel?</span>
            </div>
          </motion.div>

          <motion.div variants={staggerItem}>
            <Link
              href="/register"
              className="w-full flex items-center justify-center gap-2 py-3 rounded-2xl border border-border text-sm font-semibold text-content-secondary hover:bg-background hover:border-primary-300 hover:text-primary transition-all duration-150"
            >
              Create a free account
            </Link>
          </motion.div>

          <motion.p variants={staggerItem} className="text-center text-xs text-content-tertiary">
            By signing in, you agree to our{" "}
            <Link href="/terms" className="text-primary hover:underline">Terms</Link>
            {" "}and{" "}
            <Link href="/privacy" className="text-primary hover:underline">Privacy Policy</Link>.
          </motion.p>
        </motion.div>
      </div>
    </div>
  );
}
