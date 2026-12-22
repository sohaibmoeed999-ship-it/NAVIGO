"use client";

import React, { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, ExternalLink, Info } from "lucide-react";
import { navigoApi } from "@/lib/api";
import { DEMO_SCHOLARSHIPS } from "@/lib/demo-data";
import type { Scholarship } from "@/lib/types";

export default function ScholarshipsPage() {
  const [scholarships, setScholarships] =
    useState<Scholarship[]>(DEMO_SCHOLARSHIPS);
  const [countryFilter, setCountryFilter] = useState("ALL");
  const [degreeFilter, setDegreeFilter] = useState("ALL");
  const [visaProofOnly, setVisaProofOnly] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const res = await navigoApi.getScholarships();
        if (active && res.items.length > 0) {
          setScholarships(res.items);
        }
      } catch {
        // Use curated fallback
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    return scholarships.filter((s) => {
      if (countryFilter !== "ALL" && s.country_source !== countryFilter)
        return false;
      if (
        degreeFilter !== "ALL" &&
        !s.eligible_degrees.toLowerCase().includes(degreeFilter.toLowerCase())
      ) {
        return false;
      }
      if (visaProofOnly && !s.reduces_blocked_account) return false;
      return true;
    });
  }, [scholarships, countryFilter, degreeFilter, visaProofOnly]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Dual-Country Scholarship Directory
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          German &amp; Pakistani scholarships with explicit{" "}
          <strong>BR-007</strong> visa financial-proof compliance flagging.
        </p>
      </div>

      {/* BR-007 Policy Banner */}
      <div className="flex items-start gap-3 rounded-xl border border-blue-200 bg-blue-50 p-4 text-xs text-blue-950 sm:text-sm">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
        <div>
          <strong>German Missions Pakistan Rule (BR-007):</strong> Only
          scholarships awarded by <strong>HEC Pakistan</strong> or recognized
          German public/DAAD bodies qualify as official financial proof for a
          German student visa. Pakistani university-internal scholarships are{" "}
          <strong>not</strong> sufficient alone — a full{" "}
          <em>Sperrkonto</em> (€11,904/year) is still required.
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <select
          aria-label="Filter by Country Source"
          value={countryFilter}
          onChange={(e) => setCountryFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="ALL">All Countries (DE &amp; PK)</option>
          <option value="Germany">Germany (DAAD / Foundations)</option>
          <option value="Pakistan">Pakistan (HEC / National)</option>
          <option value="Joint">Joint</option>
        </select>

        <select
          aria-label="Filter by Eligible Degree"
          value={degreeFilter}
          onChange={(e) => setDegreeFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="ALL">All Degrees</option>
          <option value="Bachelor">Bachelor&apos;s</option>
          <option value="Master">Master&apos;s</option>
        </select>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-700">
          <input
            type="checkbox"
            checked={visaProofOnly}
            onChange={(e) => setVisaProofOnly(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-navigo-600"
          />
          <span>Reduces Sperrkonto / Accepted for Visa Proof</span>
        </label>
      </div>

      {/* Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {filtered.map((s) => (
          <article
            key={s.scholarship_id}
            className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                  {s.country_source} · {s.eligible_degrees}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                    s.status === "Open"
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  {s.status}
                </span>
              </div>

              <h2 className="mt-2.5 text-base font-bold text-slate-900">
                {s.name}
              </h2>
              <p className="text-xs text-slate-500">{s.provider}</p>

              {/* Visa Financial-Proof Compliance Badge (FR-SCHOL-002) */}
              <div
                title="Source: pakistan.diplo.de — Official financial proof policy (BR-007)"
                className={`mt-3 flex items-start gap-2 rounded-lg border p-2.5 text-xs ${
                  s.reduces_blocked_account
                    ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                    : "border-amber-200 bg-amber-50 text-amber-950"
                }`}
              >
                {s.reduces_blocked_account ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                ) : (
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                )}
                <div>
                  <div className="font-semibold">
                    {s.reduces_blocked_account
                      ? "Accepted for Visa Financial Proof"
                      : "Not Sufficient Alone for Visa Proof — Sperrkonto Required"}
                  </div>
                  <div className="mt-0.5 opacity-90">{s.visa_proof_note}</div>
                </div>
              </div>

              <dl className="mt-3 space-y-1 text-xs">
                <div className="flex justify-between gap-2">
                  <dt className="text-slate-500">Stipend:</dt>
                  <dd className="text-right font-medium text-slate-800">
                    {s.stipend_amount}
                  </dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-slate-500">Health Insurance:</dt>
                  <dd className="font-medium text-slate-800">
                    {s.health_insurance_covered ? "Included" : "Not Included"}
                  </dd>
                </div>
              </dl>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
              <span className="text-slate-500">
                Verified: {s.last_verified_at}
              </span>
              <a
                href={s.official_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 font-semibold text-navigo-600 hover:underline"
              >
                Official Portal <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
