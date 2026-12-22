"use client";

import React, { useState } from "react";
import { Calculator, ExternalLink, Info, Scale } from "lucide-react";
import { ApiError, navigoApi } from "@/lib/api";
import type { BavarianGradeResult, SperrkontoResult } from "@/lib/types";

const SPERRKONTO_MONTHLY_EUR = 992;

function computeBavarianLocal(
  obtained: number,
  max: number,
  minPass: number
): BavarianGradeResult {
  const raw = 1 + 3 * ((max - obtained) / (max - minPass));
  const clamped = Math.min(4.0, Math.max(1.0, raw));
  const rounded = Math.round(clamped * 10) / 10;
  let classification: BavarianGradeResult["classification"] = "Ausreichend";
  if (rounded <= 1.5) classification = "Sehr gut";
  else if (rounded <= 2.5) classification = "Gut";
  else if (rounded <= 3.5) classification = "Befriedigend";
  return {
    obtained_grade: obtained,
    max_grade: max,
    min_passing_grade: minPass,
    exact_german_grade: Math.round(clamped * 100) / 100,
    rounded_german_grade: rounded,
    classification,
  };
}

export default function CalculatorsPage() {
  // Bavarian Grade Calculator state
  const [scalePreset, setScalePreset] = useState<"pk_pct" | "pk_cgpa" | "custom">(
    "pk_pct"
  );
  const [obtainedGrade, setObtainedGrade] = useState("82");
  const [maxGrade, setMaxGrade] = useState("100");
  const [minPassGrade, setMinPassGrade] = useState("50");
  const [gradeResult, setGradeResult] = useState<BavarianGradeResult>(() =>
    computeBavarianLocal(82, 100, 50)
  );
  const [gradeError, setGradeError] = useState<string | null>(null);

  // Sperrkonto Calculator state
  const [durationMonths, setDurationMonths] = useState(12);
  const [monthlyScholarship, setMonthlyScholarship] = useState("0");
  const [qualifiesForVisa, setQualifiesForVisa] = useState(false);
  const [sperrResult, setSperrResult] = useState<SperrkontoResult>({
    duration_months: 12,
    monthly_rate_eur: SPERRKONTO_MONTHLY_EUR,
    effective_from: "2025-01-01",
    monthly_scholarship_eur: 0,
    scholarship_qualifies_for_visa: false,
    gross_required_eur: 11904,
    deductible_scholarship_eur: 0,
    net_required_eur: 11904,
    signature_attestation_fee_eur: 25,
    neutral_providers: [
      { name: "Expatrio", type: "Digital Blocked Account", official_url: "https://www.expatrio.com/" },
      { name: "Coracle", type: "Digital Blocked Account", official_url: "https://www.coracle.de/" },
      { name: "Fintiba", type: "Digital Blocked Account", official_url: "https://www.fintiba.com/" },
    ],
    neutrality_disclaimer:
      "BR-012: Providers are listed alphabetically/neutrally without commercial ranking or affiliate bias.",
  });

  function applyPreset(preset: "pk_pct" | "pk_cgpa" | "custom") {
    setScalePreset(preset);
    setGradeError(null);
    if (preset === "pk_pct") {
      setMaxGrade("100");
      setMinPassGrade("50");
      setObtainedGrade("82");
    } else if (preset === "pk_cgpa") {
      setMaxGrade("4.0");
      setMinPassGrade("2.0");
      setObtainedGrade("3.5");
    }
  }

  async function handleCalculateGrade(e: React.FormEvent) {
    e.preventDefault();
    setGradeError(null);
    const nd = Number(obtainedGrade);
    const nmax = Number(maxGrade);
    const nmin = Number(minPassGrade);

    if (
      Number.isNaN(nd) ||
      Number.isNaN(nmax) ||
      Number.isNaN(nmin) ||
      nmax <= nmin ||
      nd < nmin ||
      nd > nmax
    ) {
      setGradeError(
        `Invalid bounds (HTTP 422): Ensure min_passing (${nmin}) <= obtained (${nd}) <= max (${nmax}) and max > min.`
      );
      return;
    }

    try {
      const res = await navigoApi.calculateBavarianGrade({
        obtained_grade: nd,
        max_grade: nmax,
        min_passing_grade: nmin,
      });
      setGradeResult(res);
    } catch (err) {
      if (err instanceof ApiError && err.status === 422) {
        setGradeError(err.message);
      } else {
        setGradeResult(computeBavarianLocal(nd, nmax, nmin));
      }
    }
  }

  async function handleCalculateSperrkonto(e: React.FormEvent) {
    e.preventDefault();
    const months = Math.min(12, Math.max(1, Number(durationMonths) || 12));
    const schol = Math.max(0, Number(monthlyScholarship) || 0);

    try {
      const res = await navigoApi.calculateSperrkonto({
        duration_months: months,
        monthly_scholarship_eur: schol,
        scholarship_qualifies_for_visa: qualifiesForVisa,
      });
      setSperrResult(res);
    } catch {
      const gross = months * SPERRKONTO_MONTHLY_EUR;
      const deductible = qualifiesForVisa ? schol * months : 0;
      const net = Math.max(0, gross - deductible);
      setSperrResult((prev) => ({
        ...prev,
        duration_months: months,
        monthly_scholarship_eur: schol,
        scholarship_qualifies_for_visa: qualifiesForVisa,
        gross_required_eur: gross,
        deductible_scholarship_eur: deductible,
        net_required_eur: net,
      }));
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Self-Service Financial &amp; Grade Calculators
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Modified Bavarian Grade Converter (BR-013) and Blocked Account (
          <em>Sperrkonto</em>) Calculator using versioned statutory rates (BR-011).
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Bavarian Grade Calculator */}
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <Calculator className="h-5 w-5 text-navigo-600" />
            <h2 className="text-lg font-semibold text-slate-900">
              Modified Bavarian Grade Converter
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Formula: <code>1 + 3 × (N_max − N_d) / (N_max − N_min)</code>, clamped
            to <code>[1.0, 4.0]</code>.
          </p>

          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => applyPreset("pk_pct")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                scalePreset === "pk_pct"
                  ? "bg-navigo-600 text-white"
                  : "bg-slate-100 text-slate-700"
              }`}
            >
              PK Percentage (100 / 50)
            </button>
            <button
              type="button"
              onClick={() => applyPreset("pk_cgpa")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                scalePreset === "pk_cgpa"
                  ? "bg-navigo-600 text-white"
                  : "bg-slate-100 text-slate-700"
              }`}
            >
              PK CGPA (4.0 / 2.0)
            </button>
            <button
              type="button"
              onClick={() => applyPreset("custom")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                scalePreset === "custom"
                  ? "bg-navigo-600 text-white"
                  : "bg-slate-100 text-slate-700"
              }`}
            >
              Custom Scale
            </button>
          </div>

          <form onSubmit={handleCalculateGrade} className="mt-4 space-y-3">
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Obtained (N_d)
                </label>
                <input
                  type="number"
                  step="any"
                  required
                  value={obtainedGrade}
                  onChange={(e) => setObtainedGrade(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Max (N_max)
                </label>
                <input
                  type="number"
                  step="any"
                  required
                  value={maxGrade}
                  onChange={(e) => setMaxGrade(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Min Pass (N_min)
                </label>
                <input
                  type="number"
                  step="any"
                  required
                  value={minPassGrade}
                  onChange={(e) => setMinPassGrade(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            {gradeError && (
              <div
                role="alert"
                className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800"
              >
                {gradeError}
              </div>
            )}

            <button
              type="submit"
              className="w-full rounded-lg bg-navigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-navigo-700"
            >
              Convert to German Grade
            </button>
          </form>

          <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-baseline justify-between">
              <div>
                <div className="text-xs font-medium text-slate-500">
                  German Grade (Rounded / Exact)
                </div>
                <div className="mt-1 text-3xl font-bold text-slate-900">
                  {gradeResult.rounded_german_grade.toFixed(1)}{" "}
                  <span className="text-sm font-normal text-slate-500">
                    ({gradeResult.exact_german_grade.toFixed(2)})
                  </span>
                </div>
              </div>
              <span className="rounded-full bg-navigo-100 px-3 py-1 text-xs font-bold text-navigo-800">
                {gradeResult.classification}
              </span>
            </div>
          </div>
        </section>

        {/* Sperrkonto Calculator */}
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <Scale className="h-5 w-5 text-emerald-600" />
            <h2 className="text-lg font-semibold text-slate-900">
              Blocked Account (<em>Sperrkonto</em>) Calculator
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Active statutory rate: <strong>€992/month</strong> (€11,904/year),
            effective <code>2025-01-01</code> (BR-011).
          </p>

          <form onSubmit={handleCalculateSperrkonto} className="mt-4 space-y-3">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Duration (1–12 Months)
                </label>
                <input
                  type="number"
                  min={1}
                  max={12}
                  value={durationMonths}
                  onChange={(e) => setDurationMonths(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Monthly Scholarship (EUR)
                </label>
                <input
                  type="number"
                  min={0}
                  step="any"
                  value={monthlyScholarship}
                  onChange={(e) => setMonthlyScholarship(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <label className="flex cursor-pointer items-start gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
              <input
                type="checkbox"
                checked={qualifiesForVisa}
                onChange={(e) => setQualifiesForVisa(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded"
              />
              <span>
                <strong>Official Visa-Qualifying Scholarship (BR-007):</strong>{" "}
                Check only for HEC Pakistan or recognized German public/DAAD
                scholarships. Pakistani university-internal grants do not reduce
                Sperrkonto.
              </span>
            </label>

            <button
              type="submit"
              className="w-full rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
            >
              Calculate Required Sperrkonto
            </button>
          </form>

          <div className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
            <div className="text-xs font-medium text-emerald-800">
              Required Blocked Account Deposit
            </div>
            <div className="mt-1 text-3xl font-bold text-emerald-950">
              €{sperrResult.net_required_eur.toLocaleString()}
            </div>
            <div className="mt-1 text-xs text-emerald-900">
              Gross: €{sperrResult.gross_required_eur.toLocaleString()} ·
              Deductible Scholarship: €
              {sperrResult.deductible_scholarship_eur.toLocaleString()} ·
              Signature Attestation Fee (if applicable): €
              {sperrResult.signature_attestation_fee_eur}
            </div>
          </div>

          {/* BR-012 Neutral Provider List */}
          <div className="mt-4 rounded-lg border border-slate-200 p-3.5 text-xs">
            <div className="flex items-center gap-1.5 font-semibold text-slate-800">
              <Info className="h-3.5 w-3.5 text-slate-500" />
              <span>Recognized Sperrkonto Providers (Neutral Listing)</span>
            </div>
            <p className="mt-1 text-[11px] text-slate-500">
              {sperrResult.neutrality_disclaimer}
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {sperrResult.neutral_providers.map((p) => (
                <a
                  key={p.name}
                  href={p.official_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-100"
                >
                  {p.name} <ExternalLink className="h-3 w-3" />
                </a>
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
