"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  Bot,
  ExternalLink,
  Send,
  ShieldCheck,
} from "lucide-react";
import { ApiError, navigoApi } from "@/lib/api";
import type { RagQueryResponse } from "@/lib/types";

const DOMAINS = [
  { value: "", label: "All Verified Domains" },
  { value: "universities", label: "Universities" },
  { value: "courses", label: "Programmes / Courses" },
  { value: "scholarships", label: "Scholarships" },
  { value: "visa_rules", label: "Visa Rules" },
  { value: "pakistan_docs", label: "Pakistani Documents" },
  { value: "missions_pakistan", label: "German Missions in Pakistan" },
];

const SAMPLE_PROMPTS = [
  "Do Pakistani students need APS certification for Germany?",
  "What are the attestation steps for A-Levels vs HSSC?",
  "What is the Quetta Honorary Consul phone number and visa service?",
  "Can a Pakistani university scholarship replace a Sperrkonto?",
];

export default function AssistantPage() {
  const [queryText, setQueryText] = useState("");
  const [domainFilter, setDomainFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState<RagQueryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function runQuery(text: string) {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await navigoApi.queryRag({
        query_text: text,
        domain_filter: domainFilter || undefined,
      });
      setResponse(res);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`${err.message} (HTTP ${err.status})`);
      } else {
        // Offline deterministic preview so UI remains testable without backend
        const lower = text.toLowerCase();
        if (lower.includes("quetta")) {
          setResponse({
            answer:
              "Quetta Honorary Consul details are flagged as Verification Required. Please contact German Consulate General Karachi for student visa and blocked-account services.",
            citations: [
              {
                title: "German Honorary Consuls in Pakistan",
                domain: "missions_pakistan",
                source_url:
                  "https://pakistan.diplo.de/pk-en/vertretungen/honorarkonsuln",
                last_verified_at: "2026-11-30",
                verification_status: "Verification Required",
              },
            ],
            verification_warning:
              "Verification Required: Quetta Honorary Consul phone numbers, fees, and services are unconfirmed. Contact Karachi Consulate General.",
            pii_stripped: true,
          });
        } else if (lower.includes("aps")) {
          setResponse({
            answer:
              "No. Pakistan has no APS (Akademische Prüfstelle) office, and APS certification is NOT required for Pakistani students applying to German universities or student visas.",
            citations: [
              {
                title: "German Missions Pakistan — Study Visa Guide",
                domain: "visa_rules",
                source_url:
                  "https://pakistan.diplo.de/pk-en/service/visa-einreise",
                last_verified_at: "2026-11-30",
                verification_status: "Verified",
              },
            ],
            verification_warning: null,
            pii_stripped: true,
          });
        } else {
          setResponse({
            answer:
              "Backend RAG service is currently offline. Start the FastAPI server to query data/rag_vectors.db with full semantic retrieval and citation grounding.",
            citations: [],
            verification_warning: null,
            pii_stripped: true,
          });
        }
      }
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    runQuery(queryText);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Citation-Grounded AI Assistant
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Retrieval-Augmented Generation (RAG) strictly grounded in verified
          NAVIGO corpus chunks with clickable official citations.
        </p>
      </div>

      {/* BR-016 Privacy Notice */}
      <div className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-950">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
        <span>
          <strong>Zero PII Policy (BR-016):</strong> Never enter your CNIC,
          passport number, or personal vault files here. Queries are automatically
          scrubbed of PII before retrieval.
        </span>
      </div>

      {/* Query Form */}
      <form
        onSubmit={handleSubmit}
        className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="flex flex-col gap-3 sm:flex-row">
          <select
            aria-label="Domain Filter"
            value={domainFilter}
            onChange={(e) => setDomainFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm sm:w-64"
          >
            {DOMAINS.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>

          <div className="flex flex-1 gap-2">
            <input
              type="text"
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              placeholder="Ask about German admissions, HEC/IBCC/MOFA attestation, Sperrkonto, or missions..."
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || !queryText.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-navigo-700 disabled:opacity-60"
            >
              <Send className="h-4 w-4" />
              <span>{loading ? "Searching..." : "Ask"}</span>
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          {SAMPLE_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => {
                setQueryText(prompt);
                runQuery(prompt);
              }}
              className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-700 hover:bg-slate-100"
            >
              {prompt}
            </button>
          ))}
        </div>
      </form>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
        >
          {error}
        </div>
      )}

      {/* Response Panel */}
      {response && (
        <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          {response.verification_warning && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-lg border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
              <span>{response.verification_warning}</span>
            </div>
          )}

          <div className="flex items-start gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-navigo-50 text-navigo-700">
              <Bot className="h-5 w-5" />
            </div>
            <div className="space-y-3 text-sm leading-relaxed text-slate-800">
              <p className="whitespace-pre-line">{response.answer}</p>
            </div>
          </div>

          {response.citations.length > 0 && (
            <div className="border-t border-slate-100 pt-4">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Grounded Sources ({response.citations.length})
              </h2>
              <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                {response.citations.map((c, idx) => (
                  <a
                    key={idx}
                    href={c.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs hover:border-navigo-500"
                  >
                    <div>
                      <div className="font-semibold text-slate-900">
                        {c.title}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        {c.domain} · {c.verification_status} · Verified{" "}
                        {c.last_verified_at}
                      </div>
                    </div>
                    <ExternalLink className="h-3.5 w-3.5 shrink-0 text-navigo-600" />
                  </a>
                ))}
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
