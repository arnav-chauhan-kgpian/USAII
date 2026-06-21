import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Demo — Sarah's Journey | Sentinel",
  description: "Watch Sarah Johnson discover $1,616/month in benefits in 5 minutes — the future of public benefits.",
};

export default function DemoLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
