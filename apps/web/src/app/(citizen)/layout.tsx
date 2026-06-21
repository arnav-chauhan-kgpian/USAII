"use client";
import { AppLayout } from "@/components/layout/AppLayout";
import { useCurrentUser } from "@/lib/currentUser";

const DEFAULT_USER = {
  name: "Guest",
  email: "guest@example.com",
  role: "citizen",
};

export default function CitizenLayout({ children }: { children: React.ReactNode }) {
  const user = useCurrentUser(DEFAULT_USER);
  return <AppLayout user={user}>{children}</AppLayout>;
}
