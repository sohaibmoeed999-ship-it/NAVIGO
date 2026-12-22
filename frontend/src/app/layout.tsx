import type { Metadata } from "next";
import { DisclaimerBanner } from "@/components/DisclaimerBanner";
import { NavShell } from "@/components/NavShell";
import "./globals.css";

export const metadata: Metadata = {
  title: "NAVIGO — Pakistan to Germany Higher Education Intelligence",
  description:
    "Self-service Global Mobility Intelligence Platform for Pakistani students pursuing Bachelor's and Master's degrees in Germany.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <DisclaimerBanner />
        <NavShell>{children}</NavShell>
      </body>
    </html>
  );
}
