"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  Bookmark,
  BookmarkCheck,
  Columns3,
  ExternalLink,
  Search,
  X,
} from "lucide-react";
import { navigoApi } from "@/lib/api";
import { DEMO_COURSES, DEMO_UNIVERSITIES } from "@/lib/demo-data";
import type { Course, ShortlistItem, University } from "@/lib/types";

export default function UniversitiesExplorerPage() {
  const [activeTab, setActiveTab] = useState<"universities" | "courses">(
    "universities"
  );
  const [universities, setUniversities] = useState<University[]>(DEMO_UNIVERSITIES);
  const [courses, setCourses] = useState<Course[]>(DEMO_COURSES);
  const [shortlist, setShortlist] = useState<ShortlistItem[]>([]);
  const [compareIds, setCompareIds] = useState<string[]>([]);

  // Filters
  const [searchQuery, setSearchQuery] = useState("");
  const [stateFilter, setStateFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [degreeFilter, setDegreeFilter] = useState("ALL");
  const [langFilter, setLangFilter] = useState("ALL");
  const [intakeFilter, setIntakeFilter] = useState("ALL");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [uRes, cRes] = await Promise.all([
          navigoApi.getUniversities(),
          navigoApi.getCourses(),
        ]);
        if (active) {
          if (uRes.items.length > 0) setUniversities(uRes.items);
          if (cRes.items.length > 0) setCourses(cRes.items);
        }
      } catch {
        // Use curated demo baseline when backend is offline
      }

      try {
        const sRes = await navigoApi.getShortlist();
        if (active) setShortlist(sRes.items);
      } catch {
        // Local shortlist works even if unauthenticated
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const federalStates = useMemo(
    () => Array.from(new Set(universities.map((u) => u.federal_state))).sort(),
    [universities]
  );

  const filteredUniversities = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return universities.filter((u) => {
      if (stateFilter !== "ALL" && u.federal_state !== stateFilter) return false;
      if (typeFilter !== "ALL" && u.institution_type !== typeFilter) return false;
      if (
        q &&
        !`${u.name} ${u.city} ${u.federal_state} ${u.ranking_basis}`
          .toLowerCase()
          .includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [universities, searchQuery, stateFilter, typeFilter]);

  const filteredCourses = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return courses.filter((c) => {
      if (degreeFilter !== "ALL" && c.degree_level !== degreeFilter) return false;
      if (langFilter !== "ALL" && c.teaching_language !== langFilter) return false;
      if (
        intakeFilter !== "ALL" &&
        !c.intake_semesters.toLowerCase().includes(intakeFilter.toLowerCase())
      ) {
        return false;
      }
      if (
        q &&
        !`${c.program_title} ${c.university_name} ${c.field_of_study}`
          .toLowerCase()
          .includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [courses, searchQuery, degreeFilter, langFilter, intakeFilter]);

  function isShortlisted(id: string) {
    return shortlist.some(
      (s) => s.university_id === id || s.course_id === id || s.shortlist_id === id
    );
  }

  async function toggleShortlistUniversity(u: University) {
    const existing = shortlist.find((s) => s.university_id === u.university_id);
    if (existing) {
      setShortlist((prev) =>
        prev.filter((s) => s.shortlist_id !== existing.shortlist_id)
      );
      setCompareIds((prev) => prev.filter((id) => id !== existing.shortlist_id));
      try {
        await navigoApi.removeFromShortlist(existing.shortlist_id);
      } catch {
        // local state already updated
      }
      return;
    }

    const optimistic: ShortlistItem = {
      shortlist_id: `uni-${u.university_id}`,
      item_type: "university",
      university_id: u.university_id,
      title: u.name,
      subtitle: `${u.city}, ${u.federal_state}`,
      tuition_note: u.non_eu_tuition_eur,
      language: "English / German",
      deadlines: "Varies by programme",
      application_route: u.application_route,
      official_url: u.official_url,
    };
    setShortlist((prev) => [...prev, optimistic]);
    try {
      const res = await navigoApi.addToShortlist({
        item_type: "university",
        university_id: u.university_id,
      });
      setShortlist((prev) =>
        prev.map((item) =>
          item.shortlist_id === optimistic.shortlist_id ? res.item : item
        )
      );
    } catch {
      // keep optimistic shortlist for offline preview
    }
  }

  async function toggleShortlistCourse(c: Course) {
    const existing = shortlist.find((s) => s.course_id === c.course_id);
    if (existing) {
      setShortlist((prev) =>
        prev.filter((s) => s.shortlist_id !== existing.shortlist_id)
      );
      setCompareIds((prev) => prev.filter((id) => id !== existing.shortlist_id));
      try {
        await navigoApi.removeFromShortlist(existing.shortlist_id);
      } catch {
        // ignore
      }
      return;
    }

    const optimistic: ShortlistItem = {
      shortlist_id: `course-${c.course_id}`,
      item_type: "course",
      course_id: c.course_id,
      title: c.program_title,
      subtitle: c.university_name,
      tuition_note: c.tuition_note,
      language: c.teaching_language,
      deadlines: c.deadline_summary || "Check official portal",
      application_route: c.application_route || "See official portal",
      official_url: c.official_url,
    };
    setShortlist((prev) => [...prev, optimistic]);
    try {
      const res = await navigoApi.addToShortlist({
        item_type: "course",
        course_id: c.course_id,
      });
      setShortlist((prev) =>
        prev.map((item) =>
          item.shortlist_id === optimistic.shortlist_id ? res.item : item
        )
      );
    } catch {
      // ignore
    }
  }

  function toggleCompare(shortlistId: string) {
    setCompareIds((prev) => {
      if (prev.includes(shortlistId)) {
        return prev.filter((id) => id !== shortlistId);
      }
      if (prev.length >= 4) return prev;
      return [...prev, shortlistId];
    });
  }

  const comparedItems = shortlist.filter((s) =>
    compareIds.includes(s.shortlist_id)
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Universities &amp; Programmes Explorer
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Curated Top 50 German universities (DFG, Excellence, TU9, U15, UAS7) and
            multi-discipline Bachelor&apos;s &amp; Master&apos;s programmes.
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
          <button
            type="button"
            onClick={() => setActiveTab("universities")}
            className={`rounded-md px-3.5 py-1.5 text-sm font-medium ${
              activeTab === "universities"
                ? "bg-navigo-600 text-white"
                : "text-slate-700 hover:bg-slate-100"
            }`}
          >
            Universities ({filteredUniversities.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("courses")}
            className={`rounded-md px-3.5 py-1.5 text-sm font-medium ${
              activeTab === "courses"
                ? "bg-navigo-600 text-white"
                : "text-slate-700 hover:bg-slate-100"
            }`}
          >
            Programmes ({filteredCourses.length})
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative sm:col-span-2">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={
              activeTab === "universities"
                ? "Search university, city, or alliance (TU9, U15)..."
                : "Search course title, field of study, or university..."
            }
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-navigo-500 focus:outline-none"
          />
        </div>

        {activeTab === "universities" ? (
          <>
            <select
              aria-label="Filter by Federal State"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="ALL">All Federal States</option>
              {federalStates.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
            <select
              aria-label="Filter by Institution Type"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="ALL">All Institution Types</option>
              <option value="University">University</option>
              <option value="Technical University">Technical University</option>
              <option value="University of Applied Sciences">
                University of Applied Sciences
              </option>
            </select>
          </>
        ) : (
          <>
            <select
              aria-label="Filter by Degree Level"
              value={degreeFilter}
              onChange={(e) => setDegreeFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="ALL">All Degrees</option>
              <option value="Bachelor">Bachelor&apos;s</option>
              <option value="Master">Master&apos;s</option>
            </select>
            <div className="flex gap-2">
              <select
                aria-label="Filter by Teaching Language"
                value={langFilter}
                onChange={(e) => setLangFilter(e.target.value)}
                className="w-1/2 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm"
              >
                <option value="ALL">All Languages</option>
                <option value="English">English</option>
                <option value="German">German</option>
                <option value="Bilingual">Bilingual</option>
              </select>
              <select
                aria-label="Filter by Intake"
                value={intakeFilter}
                onChange={(e) => setIntakeFilter(e.target.value)}
                className="w-1/2 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm"
              >
                <option value="ALL">All Intakes</option>
                <option value="Winter">Winter</option>
                <option value="Summer">Summer</option>
              </select>
            </div>
          </>
        )}
      </div>

      {/* Shortlist & 4-Item Comparison Matrix (FR-UNI-002) */}
      {shortlist.length > 0 && (
        <section className="rounded-xl border border-navigo-100 bg-navigo-50/60 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-navigo-900">
              <Columns3 className="h-4 w-4 text-navigo-600" />
              <span>
                Personal Shortlist ({shortlist.length}) — Select up to 4 items to
                compare side-by-side ({compareIds.length}/4 selected)
              </span>
            </div>
          </div>

          <div className="mt-3 flex flex-wrap gap-2">
            {shortlist.map((item) => {
              const selected = compareIds.includes(item.shortlist_id);
              return (
                <button
                  key={item.shortlist_id}
                  type="button"
                  onClick={() => toggleCompare(item.shortlist_id)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium transition ${
                    selected
                      ? "bg-navigo-600 text-white"
                      : "bg-white text-slate-700 ring-1 ring-slate-300 hover:bg-slate-100"
                  }`}
                >
                  <span>{item.title}</span>
                  {selected && <X className="h-3 w-3" />}
                </button>
              );
            })}
          </div>

          {comparedItems.length > 0 && (
            <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-700">
                  <tr>
                    <th className="px-4 py-2.5">Criterion</th>
                    {comparedItems.map((item) => (
                      <th key={item.shortlist_id} className="px-4 py-2.5">
                        {item.title}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  <tr>
                    <td className="px-4 py-2 font-medium text-slate-600">
                      Institution / Location
                    </td>
                    {comparedItems.map((item) => (
                      <td key={item.shortlist_id} className="px-4 py-2">
                        {item.subtitle}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-2 font-medium text-slate-600">
                      Non-EU Tuition
                    </td>
                    {comparedItems.map((item) => (
                      <td key={item.shortlist_id} className="px-4 py-2">
                        {item.tuition_note}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-2 font-medium text-slate-600">
                      Language
                    </td>
                    {comparedItems.map((item) => (
                      <td key={item.shortlist_id} className="px-4 py-2">
                        {item.language || "—"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-2 font-medium text-slate-600">
                      Deadlines
                    </td>
                    {comparedItems.map((item) => (
                      <td key={item.shortlist_id} className="px-4 py-2">
                        {item.deadlines || "—"}
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="px-4 py-2 font-medium text-slate-600">
                      Application Route
                    </td>
                    {comparedItems.map((item) => (
                      <td key={item.shortlist_id} className="px-4 py-2">
                        {item.application_route}
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* Results Grid */}
      {activeTab === "universities" ? (
        filteredUniversities.length === 0 ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
            No universities match your current filters.{" "}
            <button
              type="button"
              onClick={() => {
                setSearchQuery("");
                setStateFilter("ALL");
                setTypeFilter("ALL");
              }}
              className="font-semibold text-navigo-600 underline"
            >
              Reset filters
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {filteredUniversities.map((u) => {
              const saved = isShortlisted(u.university_id);
              return (
                <article
                  key={u.university_id}
                  className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="inline-block rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                          {u.ranking_basis}
                        </span>
                        <h2 className="mt-2 text-base font-bold text-slate-900">
                          {u.name}
                        </h2>
                        <p className="text-xs text-slate-500">
                          {u.city}, {u.federal_state} · {u.institution_type}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => toggleShortlistUniversity(u)}
                        aria-label={`Shortlist ${u.name}`}
                        className={`rounded-lg border p-2 transition ${
                          saved
                            ? "border-navigo-200 bg-navigo-50 text-navigo-700"
                            : "border-slate-200 text-slate-500 hover:bg-slate-50"
                        }`}
                      >
                        {saved ? (
                          <BookmarkCheck className="h-4 w-4" />
                        ) : (
                          <Bookmark className="h-4 w-4" />
                        )}
                      </button>
                    </div>

                    <dl className="mt-4 space-y-1.5 text-xs">
                      <div className="flex justify-between gap-2">
                        <dt className="text-slate-500">Non-EU Tuition:</dt>
                        <dd className="text-right font-medium text-slate-800">
                          {u.non_eu_tuition_eur}
                        </dd>
                      </div>
                      <div className="flex justify-between gap-2">
                        <dt className="text-slate-500">Application Route:</dt>
                        <dd className="text-right font-medium text-slate-800">
                          {u.application_route}
                        </dd>
                      </div>
                    </dl>
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
                    <span className="text-slate-500">
                      Verified: {u.last_verified_at}
                    </span>
                    <a
                      href={u.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-navigo-600 hover:underline"
                    >
                      Official Portal <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </div>
                </article>
              );
            })}
          </div>
        )
      ) : filteredCourses.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          No programmes match your filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {filteredCourses.map((c) => {
            const saved = isShortlisted(c.course_id);
            return (
              <article
                key={c.course_id}
                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap gap-1.5">
                        <span className="rounded bg-navigo-50 px-2 py-0.5 text-[11px] font-semibold text-navigo-700">
                          {c.degree_level}
                        </span>
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                          {c.teaching_language}
                        </span>
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600">
                          {c.intake_semesters}
                        </span>
                      </div>
                      <h2 className="mt-2 text-base font-bold text-slate-900">
                        {c.program_title}
                      </h2>
                      <p className="text-xs font-medium text-slate-600">
                        {c.university_name} · {c.field_of_study}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleShortlistCourse(c)}
                      aria-label={`Shortlist ${c.program_title}`}
                      className={`rounded-lg border p-2 transition ${
                        saved
                          ? "border-navigo-200 bg-navigo-50 text-navigo-700"
                          : "border-slate-200 text-slate-500 hover:bg-slate-50"
                      }`}
                    >
                      {saved ? (
                        <BookmarkCheck className="h-4 w-4" />
                      ) : (
                        <Bookmark className="h-4 w-4" />
                      )}
                    </button>
                  </div>

                  {c.eligibility_summary && (
                    <p className="mt-3 text-xs text-slate-600">
                      {c.eligibility_summary}
                    </p>
                  )}

                  <dl className="mt-3 space-y-1 text-xs">
                    <div className="flex justify-between gap-2">
                      <dt className="text-slate-500">Language Req:</dt>
                      <dd className="font-medium text-slate-800">
                        {c.language_cefr || "Check portal"}
                      </dd>
                    </div>
                    <div className="flex justify-between gap-2">
                      <dt className="text-slate-500">Deadlines:</dt>
                      <dd className="font-medium text-slate-800">
                        {c.deadline_summary || "See portal"}
                      </dd>
                    </div>
                    <div className="flex justify-between gap-2">
                      <dt className="text-slate-500">Tuition:</dt>
                      <dd className="font-medium text-slate-800">
                        {c.tuition_note}
                      </dd>
                    </div>
                  </dl>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
                  <span className="text-slate-500">
                    Verified: {c.last_verified_at}
                  </span>
                  <a
                    href={c.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 font-semibold text-navigo-600 hover:underline"
                  >
                    Official Portal <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
