import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Sentinel — Your AI Case Worker for Public Benefits",
    template: "%s | Sentinel",
  },
  description:
    "Find and apply for government benefits you qualify for. AI-powered eligibility determination, document assistance, and application filing — private, free, and instant.",
  keywords: ["benefits", "SNAP", "Medicaid", "SSI", "government assistance", "AI", "eligibility"],
  authors: [{ name: "Sentinel" }],
  openGraph: {
    type: "website",
    siteName: "Sentinel",
    title: "Sentinel — Your AI Case Worker",
    description: "Understand benefits. Check eligibility. Apply confidently.",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#2563EB",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head />
      <body className="antialiased">{children}</body>
    </html>
  );
}
