"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  FileCheck,
  Lock,
  MapPin,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { navigoApi } from "@/lib/api";
import {
  DEMO_AUTHORITIES,
  DEMO_MISSIONS,
  DEMO_VISA_RULES,
} from "@/lib/demo-data";
import type {
  DocProcedureStep,
  MissionPK,
  PKAuthority,
  Qualification,
  TargetDegree,
  VisaRule,
} from "@/lib/types";

function computeLocalDocPlan(
  qualification: Qualification,
  targetDegree: TargetDegree,
  pccRequested: boolean,
  nonEnglishGermanDoc: boolean
): { advisories: string[]; steps: DocProcedureStep[] } {
  const advisories: string[] = [
    "Zero APS Pakistan (BR-001): Pakistan has no APS office. APS is NOT required for Pakistani applicants.",
  ];
  const steps: DocProcedureStep[] = [];
  let order = 1;

  if (qualification === "HSSC") {
    advisories.push(
      "Studienkolleg / Direct Entry Advisory: Pakistani HSSC holders typically require Studienkolleg (Feststellungsprüfung) or 1 year of recognized university study in Pakistan before direct Bachelor's admission."
    );
    steps.push({
      step_id: "bise-verify",
      order: order++,
      authority: "BISE",
      title: "BISE Board Verification (Sealed Envelope)",
      description:
        "Verify Matric (SSC) and Inter (HSSC) certificates & marksheets from your regional BISE.",
      mandatory: true,
      hard_blocking_prereq: null,
      fee_note: "Varies by regional board",
      official_url: "https://ibcc.edu.pk/",
    });
    steps.push({
      step_id: "ibcc-attest",
      order: order++,
      authority: "IBCC",
      title: "IBCC Attestation",
      description:
        "Submit the unopened BISE sealed envelope for IBCC attestation.",
      mandatory: true,
      hard_blocking_prereq: "BISE Board Verification",
      fee_note: "PKR 1,200 / document",
      official_url: "https://ibcc.edu.pk/",
    });
  } else if (qualification === "A-Levels") {
    steps.push({
      step_id: "ibcc-equiv",
      order: order++,
      authority: "IBCC",
      title: "IBCC Equivalence Certificate (O/A-Levels)",
      description:
        "Obtain IBCC Equivalence Certificate for Cambridge/Edexcel O/A-Levels. No BISE step required (BR-004).",
      mandatory: true,
      hard_blocking_prereq: null,
      fee_note: "PKR 1,200+ (check IBCC portal)",
      official_url: "https://ibcc.edu.pk/",
    });
  } else {
    steps.push({
      step_id: "hec-attest",
      order: order++,
      authority: "HEC",
      title: "HEC e-Services Degree & Transcript Attestation",
      description:
        "Attest original Bachelor's/Master's degree and official transcripts via HEC e-Services.",
      mandatory: true,
      hard_blocking_prereq: null,
      fee_note: "Rs. 3,000 / original document",
      official_url: "https://eservices.hec.gov.pk/",
    });
  }

  steps.push({
    step_id: "mofa-apostille",
    order: order++,
    authority: "MOFA",
    title: "MOFA Apostille / FALO Attestation",
    description:
      "Mandatory Apostille attestation. HARD_BLOCKING: cannot proceed until prior IBCC or HEC attestation is completed (BR-005).",
    mandatory: true,
    hard_blocking_prereq:
      qualification === "HSSC" || qualification === "A-Levels"
        ? "IBCC Attestation / Equivalence"
        : "HEC Attestation",
    fee_note: "PKR 3,000 / document",
    official_url: "https://apostille.mofa.gov.pk/",
  });

  if (nonEnglishGermanDoc) {
    steps.push({
      step_id: "sworn-translation",
      order: order++,
      authority: "Certified Copies / Sworn Translation",
      title: "Certified Copies & Sworn Translation",
      description:
        "Documents not in English or German (e.g., Urdu Nikahnama/FRC) require certified translation before submission.",
      mandatory: false,
      conditional_reason: "Triggered because non-English/German documents selected",
      official_url: "https://pakistan.diplo.de/pk-en/service",
    });
  }

  steps.push({
    step_id: "pcc-conditional",
    order: order++,
    authority: "Police Character Certificate",
    title: pccRequested
      ? "Police Character Certificate (Requested)"
      : "Police Character Certificate (Not Required by Default)",
    description: pccRequested
      ? "Obtain from your district Police Khidmat Markaz and attest as instructed."
      : "BR-006: Not a universal default requirement for German student visas; obtain only if explicitly requested by the Consular Portal, mission, or university.",
    mandatory: pccRequested,
    conditional_reason: pccRequested
      ? "Explicitly requested by portal/university"
      : "Conditional only (BR-006)",
    official_url: "https://digital.diplo.de/studium",
  });

  if (targetDegree === "Master" && qualification === "HSSC") {
    advisories.push(
      "Note: Direct Master's admission requires a 4-year Bachelor's degree (16-year education)."
    );
  }

  return { advisories, steps };
}

export default function DocumentsAndMissionsPage() {
  const [qualification, setQualification] = useState<Qualification>("HSSC");
  const [targetDegree, setTargetDegree] = useState<TargetDegree>("Bachelor");
  const [pccRequested, setPccRequested] = useState(false);
  const [nonEnglishGermanDoc, setNonEnglishGermanDoc] = useState(false);

  const [authorities, setAuthorities] = useState<PKAuthority[]>(DEMO_AUTHORITIES);
  const [missions, setMissions] = useState<MissionPK[]>(DEMO_MISSIONS);
  const [visaRules, setVisaRules] = useState<VisaRule[]>(DEMO_VISA_RULES);
  const [remotePlan, setRemotePlan] = useState<{
    advisories: string[];
    steps: DocProcedureStep[];
  } | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [a, m, v] = await Promise.all([
          navigoApi.getAuthorities(),
          navigoApi.getMissions(),
          navigoApi.getVisaRules(),
        ]);
        if (active) {
          if (a.items.length) setAuthorities(a.items);
          if (m.items.length) setMissions(m.items);
          if (v.items.length) setVisaRules(v.items);
        }
      } catch {
        // fallback to curated demo data
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    async function fetchPlan() {
      try {
        const res = await navigoApi.getConditionalDocPlan({
          qualification,
          target_degree: targetDegree,
          pcc_requested: pccRequested,
          non_english_german_doc: nonEnglishGermanDoc,
        });
        if (active) {
          setRemotePlan({ advisories: res.advisories, steps: res.steps });
        }
      } catch {
        if (active) setRemotePlan(null);
      }
    }
    fetchPlan();
    return () => {
      active = false;
    };
  }, [qualification, targetDegree, pccRequested, nonEnglishGermanDoc]);

  const localPlan = useMemo(
    () =>
      computeLocalDocPlan(
        qualification,
        targetDegree,
        pccRequested,
        nonEnglishGermanDoc
      ),
    [qualification, targetDegree, pccRequested, nonEnglishGermanDoc]
  );

  const plan = remotePlan ?? localPlan;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Conditional Documents &amp; German Missions
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Dependency-aware Pakistani attestation sequences (BR-004, BR-005, BR-006),
          versioned authority fees, and jurisdiction-aware German Missions in
          Pakistan (BR-002, BR-003).
        </p>
      </div>

      {/* Conditional Procedure Engine */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-900">
          Conditional Document Procedure Engine
        </h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Qualification
            </label>
            <select
              value={qualification}
              onChange={(e) => setQualification(e.target.value as Qualification)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="HSSC">HSSC (BISE → IBCC → MOFA)</option>
              <option value="A-Levels">O/A-Levels (IBCC Equiv → MOFA)</option>
              <option value="BS 4-Year">BS 4-Year (HEC → MOFA)</option>
              <option value="Master">Master (HEC → MOFA)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Target Degree
            </label>
            <select
              value={targetDegree}
              onChange={(e) => setTargetDegree(e.target.value as TargetDegree)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="Bachelor">Bachelor&apos;s</option>
              <option value="Master">Master&apos;s</option>
            </select>
          </div>

          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={pccRequested}
              onChange={(e) => setPccRequested(e.target.checked)}
              className="h-4 w-4 rounded"
            />
            <span>Police Cert explicitly requested</span>
          </label>

          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={nonEnglishGermanDoc}
              onChange={(e) => setNonEnglishGermanDoc(e.target.checked)}
              className="h-4 w-4 rounded"
            />
            <span>Non-English/German docs</span>
          </label>
        </div>

        {/* Advisories */}
        <div className="mt-4 space-y-2">
          {plan.advisories.map((adv, idx) => (
            <div
              key={idx}
              className="flex items-start gap-2 rounded-lg border border-blue-200 bg-blue-50 px-3.5 py-2 text-xs text-blue-950"
            >
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
              <span>{adv}</span>
            </div>
          ))}
        </div>

        {/* Ordered Steps */}
        <ol className="mt-5 space-y-3">
          {plan.steps.map((step) => (
            <li
              key={step.step_id}
              className="flex flex-col justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-center"
            >
              <div className="flex items-start gap-3">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-navigo-600 text-xs font-bold text-white">
                  {step.order}
                </span>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-bold text-slate-900">
                      {step.title}
                    </span>
                    <span
                      className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                        step.mandatory
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-200 text-slate-700"
                      }`}
                    >
                      {step.mandatory ? "Mandatory" : "Conditional"}
                    </span>
                    {step.hard_blocking_prereq && (
                      <span className="inline-flex items-center gap-1 rounded bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-800">
                        <Lock className="h-3 w-3" />
                        Requires: {step.hard_blocking_prereq}
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-600">{step.description}</p>
                  {step.fee_note && (
                    <p className="mt-1 text-xs font-medium text-slate-700">
                      Fee: {step.fee_note}
                    </p>
                  )}
                </div>
              </div>
              <a
                href={step.official_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-navigo-600 hover:underline"
              >
                Portal <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </li>
          ))}
        </ol>
      </section>

      {/* Pakistani Authorities Directory */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-slate-900">
          Pakistani Document Authorities (Versioned Fees)
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {authorities.map((auth) => (
            <article
              key={auth.authority_id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-bold text-slate-800">
                    {auth.short_name}
                  </span>
                  <span className="text-[11px] font-medium text-emerald-700">
                    {auth.verification_status} · eff. {auth.fee_effective_from}
                  </span>
                </div>
                <h3 className="mt-2 text-sm font-bold text-slate-900">
                  {auth.name}
                </h3>
                <p className="mt-1 text-xs font-semibold text-navigo-700">
                  Fee: {auth.fee_label}
                </p>
                <p className="mt-2 text-xs text-slate-600">
                  <strong>Originals:</strong> {auth.required_originals}
                </p>
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
                <span className="text-slate-500">
                  Verified: {auth.last_verified_at}
                </span>
                <a
                  href={auth.official_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 font-semibold text-navigo-600 hover:underline"
                >
                  Official Site <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* German Missions in Pakistan */}
      <section className="space-y-4">
        <h2 className="text-lg font-semibold text-slate-900">
          German Missions in Pakistan (Jurisdiction &amp; Boundaries)
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {missions.map((m) => {
            const isQuetta = m.mission_id === "DE-PAK-QUETTA-HC";
            const isLahore = m.mission_id === "DE-PAK-LAHORE-HC";
            return (
              <article
                key={m.mission_id}
                className={`rounded-xl border bg-white p-5 shadow-sm ${
                  isQuetta ? "border-amber-300" : "border-slate-200"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="rounded bg-navigo-50 px-2 py-0.5 text-[11px] font-semibold text-navigo-700">
                      {m.office_type}
                    </span>
                    <h3 className="mt-1.5 text-base font-bold text-slate-900">
                      {m.office_name}
                    </h3>
                    <p className="mt-0.5 flex items-center gap-1 text-xs text-slate-600">
                      <MapPin className="h-3.5 w-3.5 text-slate-400" />
                      {m.jurisdiction}
                    </p>
                  </div>
                </div>

                {/* Service Capability Badges */}
                <div className="mt-3 flex flex-wrap gap-2 text-xs">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-medium ${
                      m.student_visa_supported
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-rose-100 text-rose-800"
                    }`}
                  >
                    {m.student_visa_supported ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : (
                      <XCircle className="h-3.5 w-3.5" />
                    )}
                    Student Visas:{" "}
                    {m.student_visa_supported ? "Supported" : "Not Supported"}
                  </span>

                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-medium ${
                      m.blocked_account_attestation
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-slate-100 text-slate-700"
                    }`}
                  >
                    Sperrkonto Sig:{" "}
                    {m.blocked_account_attestation ? "Yes" : "No / Unconfirmed"}
                  </span>
                </div>

                {(isLahore || isQuetta) && (
                  <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-950">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                    <span>{m.verification_status}</span>
                  </div>
                )}

                <dl className="mt-3 space-y-1 text-xs text-slate-600">
                  <div>
                    <strong className="text-slate-800">Address:</strong> {m.address}
                  </div>
                  <div>
                    <strong className="text-slate-800">Hours:</strong>{" "}
                    {m.opening_hours}
                  </div>
                  <div>
                    <strong className="text-slate-800">Phone:</strong> {m.telephone}
                  </div>
                </dl>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
                  <code className="text-slate-500">{m.mission_id}</code>
                  <a
                    href={m.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 font-semibold text-navigo-600 hover:underline"
                  >
                    Mission Page <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      {/* Consular Rules */}
      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-slate-900">
          Student Visa &amp; Consular Rules
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {visaRules.map((rule) => (
            <div
              key={rule.rule_id}
              className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
            >
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-navigo-700">{rule.rule_id}</span>
                <span className="text-slate-500">
                  Effective: {rule.effective_from}
                </span>
              </div>
              <h3 className="mt-1 flex items-center gap-1.5 text-sm font-bold text-slate-900">
                <FileCheck className="h-4 w-4 text-slate-500" />
                {rule.title}
              </h3>
              <p className="mt-1 text-xs text-slate-600">{rule.summary}</p>
              <a
                href={rule.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-navigo-600 hover:underline"
              >
                Official Source <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
