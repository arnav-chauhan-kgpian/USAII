"use client";
/**
 * Client-side account store (hackathon mode).
 *
 * Real account tracking with NO backend dependency: registered users are kept in
 * localStorage, login verifies the password, duplicate emails are rejected. This
 * always works on the deployed static site — no API, no cold starts. Accounts are
 * per-browser (they don't sync across devices), which is fine for a demo.
 */
import type { CurrentUser } from "./currentUser";

interface StoredUser {
  name: string;
  email: string;
  password: string;
  role: string;
}

const USERS_KEY = "sentinel_users";

function readUsers(): Record<string, StoredUser> {
  try {
    return JSON.parse(localStorage.getItem(USERS_KEY) || "{}");
  } catch {
    return {};
  }
}

function writeUsers(users: Record<string, StoredUser>): void {
  try {
    localStorage.setItem(USERS_KEY, JSON.stringify(users));
  } catch {
    /* storage disabled — ignore */
  }
}

function publicUser(u: StoredUser): CurrentUser {
  return { name: u.name, email: u.email, role: u.role };
}

export interface AuthResult {
  ok: boolean;
  error?: string;
  user?: CurrentUser;
}

export function registerLocal(email: string, password: string, name: string): AuthResult {
  const key = email.trim().toLowerCase();
  if (!key || !password) return { ok: false, error: "Email and password are required." };
  const users = readUsers();
  if (users[key]) return { ok: false, error: "That email is already registered." };
  const user: StoredUser = {
    name: name.trim() || email.split("@")[0],
    email,
    password,
    role: "citizen",
  };
  users[key] = user;
  writeUsers(users);
  return { ok: true, user: publicUser(user) };
}

export function loginLocal(email: string, password: string): AuthResult {
  const key = email.trim().toLowerCase();
  const u = readUsers()[key];
  if (!u || u.password !== password) {
    return { ok: false, error: "Incorrect email or password." };
  }
  return { ok: true, user: publicUser(u) };
}
