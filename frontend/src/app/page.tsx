"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Calculator,
  CheckCircle2,
  Download,
  FileCheck2,
  GraduationCap,
  MapPin,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { ApiError, navigoApi } from "@/lib/api";
import type { ChecklistItem, UserJourney, UserProfile } from "@/lib/types";

const DEMO_DASHBOARD_ITEMS: ChecklistItem[] = [
  {
    item_id: "m1-hec",
    milestone_no: 1,
    title: "HEC e-Services Degree & Transcript Attestation",
    description: "Required before MOFA Apostille (HARD_BLOCKING prerequisite).",
    status: "IN_PROGRESS",
    is_blocked: false,
    official_url: "https://eservices.hec.gov.pk/",
  },
  {
    item_id: "m1-mofa",
    milestone_no: 1,
    title: "MOFA Apostille / FALO Attestation",
    description: "Blocked until HEC or IBCC attestation is COMPLETED (BR-005).",
    status: "PENDING",
    is_blocked: true,
    official_url: "https://apostille.mofa.gov.pk/",
  },
  {
    item_id: "m2-shortlist",
    milestone_no: 2,
    title: "Finalize Top 4 University & Programme Shortlist",
    description: "Compare tuition, language CEFR, and uni-assist vs direct portals.",
    status: "PENDING",
    is_blocked: false,
  },
];

export default function DashboardPage() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [journey, setJourney] = useState<UserJourney | null>(null);
  const [offlineMode, setOfflineMode] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [p, j] = await Promise.all([
          navigoApi.getProfile(),
          navigoApi.getJourney(),
        ]);
        if (active) {
          setProfile(p);
          setJourney(j);
        }
      } catch {
        if (active) {
          setOfflineMode(true);
        }
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const items = journey
    ? journey.milestones.flatMap((m) => m.items)
    : DEMO_DASHBOARD_ITEMS;
  const unblockedNext = items.filter(
    (item) =>
      !item.is_blocked &&
      item.status !== "COMPLETED" &&
      item.status !== "SKIPPED_NOT_APPLICABLE"
  );
  const completionPct = journey?.completion_pct ?? 15;
  const missionLabel =
    profile?.mission_name ||
    journey?.mission_name ||
    "Embassy of the Federal Republic of Germany, Islamabad";
  const missionId =
    profile?.mission_id || journey?.mission_id || "DE-PAK-ISLAMABAD-EMB";

  async function handleExportJson() {
    setActionMsg(null);
    try {
      const data = await navigoApi.exportProfileData();
      const blob = new Blob([JSON.stringify(data, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "navigo-profile-export.json";
      a.click();
      URL.revokeObjectURL(url);
      setActionMsg("Exported profile, journey, and document metadata JSON.");
    } catch (err) {
      setActionMsg(
        err instanceof ApiError
          ? `Export failed: ${err.message}`
          : "Sign in with backend running to export your live account JSON."
      );
    }
  }

  async function handleDeleteAccount(e: React.FormEvent) {
    e.preventDefault();
    setActionMsg(null);
    try {
      await navigoApi.deleteAccount(deletePassword);
      setShowDeleteModal(false);
      setProfile(null);
      setActionMsg("Account and all vault objects permanently deleted.");
    } catch (err) {
      setActionMsg(
        err instanceof ApiError
          ? `Deletion failed: ${err.message}`
          : "Sign in with backend running to delete account."
      );
    }
  }

  return (
    <div className="space-y-6">
      {/* Header & Mission Badge */}
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Student Mobility Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {profile
              ? `Welcome back, ${profile.full_name} (${profile.qualification || "Student"} → ${profile.target_degree || "Germany"})`
              : "Your deterministic Pakistan → Germany higher education command center."}
          </p>
        </div>

        <div className="flex items-start gap-2.5 rounded-lg border border-navigo-100 bg-navigo-50 px-4 py-3 text-sm">
          <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-navigo-600" />
          <div>
            <div className="text-xs font-semibold uppercase tracking-wide text-navigo-700">
              Competent German Mission
            </div>
            <div className="font-semibold text-navigo-900">{missionLabel}</div>
            <div className="text-xs text-navigo-700">
              <code>{missionId}</code>
              {offlineMode ? " (Preview)" : ""}
            </div>
          </div>
        </div>
      </div>

      {actionMsg && (
        <div className="rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm text-slate-800 shadow-sm">
          {actionMsg}
        </div>
      )}

      {/* 4-Milestone Progress */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              4-Milestone Journey Progress
            </h2>
            <p className="text-xs text-slate-500">
              1. Attestation → 2. Admissions → 3. Sperrkonto &amp; Visa → 4. Arrival
              (§ 16b)
            </p>
          </div>
          <span className="text-xl font-bold text-navigo-600">
            {completionPct}%
          </span>
        </div>

        <div className="mt-3 h-3 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-navigo-600 transition-all"
            style={{ width: `${Math.min(100, Math.max(0, completionPct))}%` }}
          />
        </div>

        <div className="mt-5">
          <h3 className="text-sm font-semibold text-slate-800">
            Next Unblocked Actions
          </h3>
          <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
            {unblockedNext.slice(0, 4).map((item) => (
              <div
                key={item.item_id}
                className="flex items-start justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5"
              >
                <div className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                  <div>
                    <div className="text-xs font-medium text-slate-500">
                      Milestone {item.milestone_no}
                    </div>
                    <div className="text-sm font-semibold text-slate-900">
                      {item.title}
                    </div>
                    <div className="mt-0.5 text-xs text-slate-600">
                      {item.description}
                    </div>
                  </div>
                </div>
                <Link
                  href="/journey"
                  className="shrink-0 rounded-md bg-white px-2.5 py-1 text-xs font-semibold text-navigo-700 ring-1 ring-slate-200 hover:bg-navigo-50"
                >
                  Open
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Quick Access Modules */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Link
          href="/universities"
          className="group rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-navigo-500"
        >
          <GraduationCap className="h-6 w-6 text-navigo-600" />
          <h3 className="mt-3 font-semibold text-slate-900">
            Universities &amp; Courses
          </h3>
          <p className="mt-1 text-xs text-slate-600">
            Explore Top 50 German universities, 2,141+ courses, and compare up to 4
            side-by-side.
          </p>
          <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-navigo-600 group-hover:underline">
            Explore <ArrowRight className="h-3.5 w-3.5" />
          </span>
        </Link>

        <Link
          href="/scholarships"
          className="group rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-navigo-500"
        >
          <ShieldCheck className="h-6 w-6 text-emerald-600" />
          <h3 className="mt-3 font-semibold text-slate-900">
            Scholarships &amp; Visa Proof
          </h3>
          <p className="mt-1 text-xs text-slate-600">
            DAAD &amp; HEC calls with explicit BR-007 visa financial-proof badges.
          </p>
          <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-navigo-600 group-hover:underline">
            View Scholarships <ArrowRight className="h-3.5 w-3.5" />
          </span>
        </Link>

        <Link
          href="/calculators"
          className="group rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-navigo-500"
        >
          <Calculator className="h-6 w-6 text-indigo-600" />
          <h3 className="mt-3 font-semibold text-slate-900">
            Bavarian &amp; Sperrkonto
          </h3>
          <p className="mt-1 text-xs text-slate-600">
            Convert %/CGPA to German 1.0–4.0 scale and plan your €11,904/yr blocked
            account.
          </p>
          <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-navigo-600 group-hover:underline">
            Open Calculators <ArrowRight className="h-3.5 w-3.5" />
          </span>
        </Link>

        <Link
          href="/assistant"
          className="group rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-navigo-500"
        >
          <Bot className="h-6 w-6 text-purple-600" />
          <h3 className="mt-3 font-semibold text-slate-900">
            Citation-Grounded AI
          </h3>
          <p className="mt-1 text-xs text-slate-600">
            Ask corpus-grounded questions with official source links and zero PII.
          </p>
          <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-navigo-600 group-hover:underline">
            Ask Assistant <ArrowRight className="h-3.5 w-3.5" />
          </span>
        </Link>
      </section>

      {/* Self-Service Data Export & Account Deletion (FR-AUTH-006) */}
      <section className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center">
        <div className="flex items-start gap-3">
          <FileCheck2 className="mt-0.5 h-5 w-5 text-slate-600" />
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Privacy &amp; Data Controls (FR-AUTH-006)
            </h2>
            <p className="text-xs text-slate-600">
              Export your profile, journey checklist, and document metadata as JSON,
              or permanently delete your account and encrypted vault files.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleExportJson}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" />
            Export My Data (JSON)
          </button>
          <button
            type="button"
            onClick={() => setShowDeleteModal(true)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Delete Account
          </button>
        </div>
      </section>

      {showDeleteModal && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <form
            onSubmit={handleDeleteAccount}
            className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl"
          >
            <h3 className="text-lg font-bold text-slate-900">
              Confirm Permanent Account Deletion
            </h3>
            <p className="mt-1 text-xs text-slate-600">
              This will cascade-delete your profile, journey checklist, shortlists,
              and all encrypted vault objects. Re-enter your password to confirm.
            </p>
            <input
              type="password"
              required
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              placeholder="Enter your password"
              className="mt-4 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowDeleteModal(false)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-rose-600 px-3 py-2 text-xs font-semibold text-white hover:bg-rose-700"
              >
                Permanently Delete
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
