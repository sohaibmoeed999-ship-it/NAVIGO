"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bot,
  Calculator,
  CheckSquare,
  Compass,
  FileText,
  GraduationCap,
  LayoutDashboard,
  Menu,
  ShieldCheck,
  UserCheck,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/universities", label: "Universities & Courses", icon: GraduationCap },
  { href: "/scholarships", label: "Scholarships", icon: ShieldCheck },
  { href: "/documents-missions", label: "Docs & Missions", icon: FileText },
  { href: "/calculators", label: "Calculators", icon: Calculator },
  { href: "/journey", label: "Journey & Vault", icon: CheckSquare },
  { href: "/assistant", label: "AI Assistant", icon: Bot },
  { href: "/auth", label: "Account & Onboarding", icon: UserCheck },
];

export function NavShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-[calc(100vh-40px)] flex-col lg:flex-row">
      {/* Mobile & Tablet Top Bar */}
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:hidden">
        <Link href="/" className="flex items-center gap-2 font-bold text-navigo-900">
          <Compass className="h-6 w-6 text-navigo-600" aria-hidden="true" />
          <span>NAVIGO</span>
          <span className="rounded bg-navigo-50 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-navigo-700">
            PK → DE
          </span>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-expanded={mobileOpen}
          aria-label="Toggle navigation menu"
          className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-100 focus:outline-none focus:ring-2 focus:ring-navigo-500"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </header>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <nav
          aria-label="Mobile navigation"
          className="border-b border-slate-200 bg-white px-3 py-3 lg:hidden"
        >
          <ul className="grid grid-cols-1 gap-1 sm:grid-cols-2">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                      active
                        ? "bg-navigo-50 text-navigo-700"
                        : "text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>{item.label}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      )}

      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white lg:flex lg:flex-col">
        <div className="border-b border-slate-100 px-5 py-5">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-navigo-600 text-white shadow-sm">
              <Compass className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <div className="text-lg font-bold leading-none text-slate-900">
                NAVIGO
              </div>
              <div className="mt-1 text-[11px] font-medium text-slate-500">
                From Plans to Possibilities
              </div>
            </div>
          </Link>
        </div>

        <nav aria-label="Primary navigation" className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-navigo-50 text-navigo-700 shadow-sm ring-1 ring-navigo-100"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-slate-100 p-4 text-xs text-slate-500">
          <div className="font-semibold text-slate-700">Corridor: Pakistan → Germany</div>
          <div className="mt-0.5">Bachelor&apos;s &amp; Master&apos;s (§ 16b AufenthG)</div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-6xl">{children}</div>
      </main>
    </div>
  );
}
