"use client";

import React, { useEffect, useState } from "react";
import {
  AlertOctagon,
  Download,
  FileLock2,
  Lock,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { ApiError, navigoApi } from "@/lib/api";
import type {
  ChecklistItem,
  ChecklistStatus,
  DocCategory,
  DocReadinessStatus,
  UserDocument,
  UserJourney,
} from "@/lib/types";

const DEMO_JOURNEY: UserJourney = {
  journey_id: "demo-journey",
  active_milestone: 1,
  completion_pct: 25,
  aps_required: false,
  mission_id: "DE-PAK-ISLAMABAD-EMB",
  mission_name: "Embassy of the Federal Republic of Germany, Islamabad",
  milestones: [
    {
      milestone_no: 1,
      title: "Milestone 1: Identity & Academic Attestation",
      items: [
        {
          item_id: "m1-hec",
          item_key: "HEC_ATTEST",
          milestone_no: 1,
          title: "HEC e-Services Degree & Transcript Attestation",
          description: "[HEC_ATTEST] Attest Bachelor's/Master's degree & transcripts via HEC.",
          status: "PENDING",
          is_blocked: false,
        },
        {
          item_id: "m1-mofa",
          item_key: "MOFA_APOSTILLE",
          milestone_no: 1,
          title: "MOFA Apostille / FALO Attestation",
          description:
            "[MOFA_APOSTILLE] HARD_BLOCKING: Cannot be completed until HEC or IBCC attestation is COMPLETED (Depends on: HEC_ATTEST [HARD_BLOCKING]).",
          status: "PENDING",
          is_blocked: true,
        },
      ],
    },
    {
      milestone_no: 2,
      title: "Milestone 2: University Applications & Admission",
      items: [
        {
          item_id: "m2-apps",
          item_key: "UNI_APPS",
          milestone_no: 2,
          title: "Submit Applications via uni-assist / Direct Portals",
          description: "[UNI_APPS] Track VPD and direct portal deadlines for shortlisted courses.",
          status: "PENDING",
          is_blocked: false,
        },
      ],
    },
    {
      milestone_no: 3,
      title: "Milestone 3: Financial Proof & Consular Visa",
      items: [
        {
          item_id: "m3-sperrkonto",
          item_key: "SPERRKONTO_VISA",
          milestone_no: 3,
          title: "Open Sperrkonto (€11,904/yr) & Apply on digital.diplo.de/studium",
          description:
            "[SPERRKONTO_VISA] Mandatory upload of previous degree & transcripts even if optional (Depends on: MOFA_APOSTILLE [HARD_BLOCKING]).",
          status: "PENDING",
          is_blocked: true,
        },
      ],
    },
    {
      milestone_no: 4,
      title: "Milestone 4: Arrival & Residence Legalization",
      items: [
        {
          item_id: "m4-anmeldung",
          item_key: "ANMELDUNG",
          milestone_no: 4,
          title: "Anmeldung (within 14 days) → Aufenthaltstitel (§ 16b)",
          description:
            "[ANMELDUNG] Register residence in Germany and apply for residence permit (Depends on: SPERRKONTO_VISA [HARD_BLOCKING]).",
          status: "PENDING",
          is_blocked: true,
        },
      ],
    },
  ],
};

const DOC_CATEGORIES: DocCategory[] = [
  "PASSPORT",
  "CNIC",
  "FRC",
  "HSSC",
  "DEGREE",
  "TRANSCRIPT",
  "SPERRKONTO",
  "ADMISSION_LETTER",
  "OTHER",
];

const READINESS_STATES: DocReadinessStatus[] = [
  "NOT_UPLOADED",
  "UPLOADED",
  "READY_FOR_PORTAL",
  "EXPIRED",
];

export default function JourneyAndVaultPage() {
  const [journey, setJourney] = useState<UserJourney>(DEMO_JOURNEY);
  const [conflictError, setConflictError] = useState<string | null>(null);
  const [documents, setDocuments] = useState<UserDocument[]>([]);
  const [selectedCategory, setSelectedCategory] =
    useState<DocCategory>("DEGREE");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [vaultMsg, setVaultMsg] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const j = await navigoApi.getJourney();
        if (active) setJourney(j);
      } catch {
        // fallback to demo journey
      }
      try {
        const d = await navigoApi.getVaultDocuments();
        if (active) setDocuments(d.items);
      } catch {
        // empty if unauthenticated/offline
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  async function handleStatusChange(
    item: ChecklistItem,
    targetStatus: ChecklistStatus
  ) {
    setConflictError(null);
    try {
      const res = await navigoApi.updateChecklistItem(item.item_id, targetStatus);
      setJourney((prev) => ({
        ...prev,
        active_milestone: res.journey.active_milestone,
        completion_pct: res.journey.completion_pct,
        milestones: prev.milestones.map((m) => ({
          ...m,
          items: m.items.map((i) =>
            i.item_id === item.item_id
              ? { ...i, status: res.item.status, is_blocked: res.item.is_blocked }
              : i
          ),
        })),
      }));
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setConflictError(
          `HTTP 409 HARD_BLOCKING Conflict: ${err.message}`
        );
        return;
      }
      // Offline demo enforcement of BR-005 HARD_BLOCKING
      if (targetStatus === "COMPLETED" && item.is_blocked) {
        setConflictError(
          `HTTP 409 HARD_BLOCKING Conflict: Cannot mark "${item.title}" COMPLETED while prerequisite(s) are not COMPLETED.`
        );
        return;
      }
      setJourney((prev) => {
        const updatedMilestones = prev.milestones.map((m) => ({
          ...m,
          items: m.items.map((i) =>
            i.item_id === item.item_id ? { ...i, status: targetStatus } : i
          ),
        }));
        const allItems = updatedMilestones.flatMap((m) => m.items);
        const completed = allItems.filter((i) => i.status === "COMPLETED").length;
        return {
          ...prev,
          completion_pct: Math.round((completed / allItems.length) * 100),
          milestones: updatedMilestones,
        };
      });
    }
  }

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    setVaultMsg(null);
    if (!selectedFile) {
      setVaultMsg({ type: "error", text: "Please select a PDF, PNG, or JPEG file." });
      return;
    }
    if (selectedFile.size > 10 * 1024 * 1024) {
      setVaultMsg({
        type: "error",
        text: "File exceeds 10 MB limit (FR-VLT-001).",
      });
      return;
    }
    setUploading(true);
    try {
      const doc = await navigoApi.uploadVaultDocument(
        selectedFile,
        selectedCategory
      );
      setDocuments((prev) => [doc, ...prev]);
      setSelectedFile(null);
      setVaultMsg({
        type: "success",
        text: `Uploaded and encrypted as ${doc.standardized_filename}.`,
      });
    } catch (err) {
      setVaultMsg({
        type: "error",
        text:
          err instanceof ApiError
            ? `${err.message} (HTTP ${err.status})`
            : "Sign in with backend running to upload to the AES-256 Document Vault.",
      });
    } finally {
      setUploading(false);
    }
  }

  async function handleDocReadiness(docId: string, status: DocReadinessStatus) {
    try {
      const updated = await navigoApi.updateVaultDocumentStatus(docId, status);
      setDocuments((prev) => prev.map((d) => (d.doc_id === docId ? updated : d)));
    } catch {
      // ignore if offline
    }
  }

  async function handleDownload(doc: UserDocument) {
    try {
      const blob = await navigoApi.downloadVaultDocument(doc.doc_id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = doc.standardized_filename || doc.original_filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setVaultMsg({
        type: "error",
        text: err instanceof ApiError ? err.message : "Download failed.",
      });
    }
  }

  async function handleDeleteDoc(docId: string) {
    try {
      await navigoApi.deleteVaultDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.doc_id !== docId));
    } catch (err) {
      setVaultMsg({
        type: "error",
        text: err instanceof ApiError ? err.message : "Delete failed.",
      });
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          4-Milestone Journey &amp; Encrypted Document Vault
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Dependency-enforced checklist (BR-005 <code>HARD_BLOCKING</code>) and
          AES-256 encrypted student document storage (never shared with external AI).
        </p>
      </div>

      {/* Journey Section */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              Personalized Roadmap ({journey.mission_name || "4-Milestone Journey"})
            </h2>
            <p className="text-xs text-slate-500">
              Overall Completion: {journey.completion_pct}%
            </p>
          </div>
        </div>

        {conflictError && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2.5 rounded-lg border border-rose-300 bg-rose-50 p-3.5 text-xs text-rose-900"
          >
            <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" />
            <span>{conflictError}</span>
          </div>
        )}

        <div className="mt-5 space-y-6">
          {journey.milestones.map((m) => (
            <div key={m.milestone_no} className="space-y-2.5">
              <h3 className="text-sm font-bold text-slate-800">{m.title}</h3>
              <div className="space-y-2">
                {m.items.map((item) => (
                  <div
                    key={item.item_id}
                    className="flex flex-col justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5 sm:flex-row sm:items-center"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-slate-900">
                          {item.title}
                        </span>
                        {item.is_blocked && (
                          <span className="inline-flex items-center gap-1 rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                            <Lock className="h-3 w-3" />
                            HARD_BLOCKING Prereq
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-xs text-slate-600">
                        {item.description}
                      </p>
                    </div>

                    <select
                      aria-label={`Status for ${item.title}`}
                      value={item.status}
                      onChange={(e) =>
                        handleStatusChange(
                          item,
                          e.target.value as ChecklistStatus
                        )
                      }
                      className="shrink-0 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800"
                    >
                      <option value="PENDING">PENDING</option>
                      <option value="IN_PROGRESS">IN_PROGRESS</option>
                      <option value="COMPLETED">COMPLETED</option>
                      <option value="SKIPPED_NOT_APPLICABLE">
                        SKIPPED_NOT_APPLICABLE
                      </option>
                    </select>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Document Vault Section */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2">
          <FileLock2 className="h-5 w-5 text-navigo-600" />
          <h2 className="text-lg font-semibold text-slate-900">
            Encrypted Student Document Vault (FR-VLT-001 / FR-VLT-002)
          </h2>
        </div>
        <p className="mt-1 text-xs text-slate-500">
          PDF, PNG, or JPEG ≤ 10 MB. Automatically renamed to{" "}
          <code>LastName_FirstName_&lt;Category&gt;_&lt;seq&gt;.&lt;ext&gt;</code>{" "}
          and encrypted at rest (BR-016: never sent to external AI).
        </p>

        {vaultMsg && (
          <div
            className={`mt-3 rounded-lg border px-3 py-2 text-xs ${
              vaultMsg.type === "success"
                ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                : "border-rose-200 bg-rose-50 text-rose-900"
            }`}
          >
            {vaultMsg.text}
          </div>
        )}

        <form
          onSubmit={handleUpload}
          className="mt-4 flex flex-col gap-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4 sm:flex-row sm:items-end"
        >
          <div className="sm:w-52">
            <label className="block text-xs font-medium text-slate-700">
              Document Category
            </label>
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value as DocCategory)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              {DOC_CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div className="flex-1">
            <label className="block text-xs font-medium text-slate-700">
              Scan File (PDF / PNG / JPEG, max 10 MB)
            </label>
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="mt-1 block w-full text-xs text-slate-600 file:mr-3 file:rounded-md file:border-0 file:bg-navigo-50 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-navigo-700"
            />
          </div>

          <button
            type="submit"
            disabled={uploading}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-navigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-navigo-700 disabled:opacity-60"
          >
            <UploadCloud className="h-4 w-4" />
            {uploading ? "Uploading..." : "Upload"}
          </button>
        </form>

        {/* Uploaded Files Table */}
        <div className="mt-5 overflow-x-auto">
          {documents.length === 0 ? (
            <p className="text-xs text-slate-500">
              No documents uploaded yet. Sign in and upload your scans above.
            </p>
          ) : (
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 font-semibold text-slate-700">
                <tr>
                  <th className="px-3 py-2">Standardized Name</th>
                  <th className="px-3 py-2">Category</th>
                  <th className="px-3 py-2">Readiness</th>
                  <th className="px-3 py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {documents.map((doc) => (
                  <tr key={doc.doc_id}>
                    <td className="px-3 py-2.5 font-medium text-slate-900">
                      {doc.standardized_filename}
                    </td>
                    <td className="px-3 py-2.5 text-slate-600">
                      {doc.doc_category}
                    </td>
                    <td className="px-3 py-2.5">
                      <select
                        value={doc.status}
                        onChange={(e) =>
                          handleDocReadiness(
                            doc.doc_id,
                            e.target.value as DocReadinessStatus
                          )
                        }
                        className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                      >
                        {READINESS_STATES.map((st) => (
                          <option key={st} value={st}>
                            {st}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="px-3 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleDownload(doc)}
                        className="mr-2 inline-flex items-center gap-1 text-navigo-600 hover:underline"
                      >
                        <Download className="h-3.5 w-3.5" /> Download
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteDoc(doc.doc_id)}
                        className="inline-flex items-center gap-1 text-rose-600 hover:underline"
                      >
                        <Trash2 className="h-3.5 w-3.5" /> Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </section>
    </div>
  );
}
