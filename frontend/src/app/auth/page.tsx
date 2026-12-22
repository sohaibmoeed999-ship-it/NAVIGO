"use client";

import React, { useState } from "react";
import { CheckCircle2, KeyRound, MapPin, ShieldAlert, UserPlus } from "lucide-react";
import { ApiError, navigoApi } from "@/lib/api";
import type {
  GradingScale,
  IntakeSemester,
  MissionPK,
  Province,
  Qualification,
  TargetDegree,
  UserProfile,
} from "@/lib/types";

const PROVINCES: Province[] = [
  "ICT",
  "Punjab",
  "KP",
  "AJK",
  "Gilgit-Baltistan",
  "Sindh",
  "Balochistan",
];

function previewMissionForProvince(province: Province, city: string) {
  const isKarachi = province === "Sindh" || province === "Balochistan";
  const normalizedCity = city.trim().toLowerCase();
  let advisory: string | null = null;
  if (province === "Punjab" && (normalizedCity === "lahore" || normalizedCity === "sargodha")) {
    advisory =
      "Honorary Consul Lahore handles blocked-account signature attestations & certified study copies for Lahore/Sargodha divisions only (No visas/passports).";
  } else if (province === "Balochistan") {
    advisory =
      "Quetta Honorary Consul is flagged 'Verification Required' — contact German Consulate General Karachi for student visa & blocked-account services.";
  }

  return {
    office_id: isKarachi ? "DE-PAK-KARACHI-CG" : "DE-PAK-ISLAMABAD-EMB",
    office_name: isKarachi
      ? "German Consulate General, Karachi"
      : "German Embassy, Islamabad",
    advisory,
  };
}

export default function AuthAndOnboardingPage() {
  const [authTab, setAuthTab] = useState<"login" | "register" | "verify" | "reset">(
    "login"
  );
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [authFeedback, setAuthFeedback] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const [authBusy, setAuthBusy] = useState(false);

  // Onboarding state
  const [province, setProvince] = useState<Province>("Punjab");
  const [city, setCity] = useState("Lahore");
  const [qualification, setQualification] = useState<Qualification>("BS 4-Year");
  const [targetDegree, setTargetDegree] = useState<TargetDegree>("Master");
  const [gradingScale, setGradingScale] = useState<GradingScale>("pk_cgpa");
  const [targetIntake, setTargetIntake] = useState<IntakeSemester>("Winter");
  const [onboardingResult, setOnboardingResult] = useState<{
    profile: UserProfile;
    mission: MissionPK;
  } | null>(null);
  const [onboardingError, setOnboardingError] = useState<string | null>(null);
  const [onboardingBusy, setOnboardingBusy] = useState(false);

  const missionPreview = previewMissionForProvince(province, city);

  async function handleAuthSubmit(e: React.FormEvent) {
    e.preventDefault();
    setAuthFeedback(null);
    setAuthBusy(true);
    try {
      if (authTab === "register") {
        const res = await navigoApi.register({
          email,
          password,
          full_name: fullName,
        });
        setAuthFeedback({
          type: "success",
          text: `${res.message || "Registered!"} Check your email for the 6-digit OTP.`,
        });
        setAuthTab("verify");
      } else if (authTab === "verify") {
        const res = await navigoApi.verifyOtp({ email, otp_code: otpCode });
        setAuthFeedback({
          type: "success",
          text: res.message || "Email verified! You can now log in.",
        });
        setAuthTab("login");
      } else if (authTab === "login") {
        const res = await navigoApi.login({ email, password });
        setAuthFeedback({
          type: "success",
          text: `Signed in as ${res.full_name} (${res.role}). Complete onboarding below if needed.`,
        });
      } else if (authTab === "reset") {
        const res = await navigoApi.resetPassword({
          email,
          otp_code: otpCode,
          new_password: newPassword,
        });
        setAuthFeedback({
          type: "success",
          text: res.message || "Password updated. You can now sign in.",
        });
        setAuthTab("login");
      }
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? `${err.message} (HTTP ${err.status})`
          : "Unable to reach NAVIGO backend API. Ensure FastAPI is running on port 8000.";
      setAuthFeedback({ type: "error", text: msg });
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleOnboardingSubmit(e: React.FormEvent) {
    e.preventDefault();
    setOnboardingError(null);
    setOnboardingBusy(true);
    try {
      const res = await navigoApi.saveOnboarding({
        province,
        city,
        qualification,
        target_degree: targetDegree,
        grading_scale: gradingScale,
        target_intake: targetIntake,
      });
      setOnboardingResult(res);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? `${err.message} (HTTP ${err.status})`
          : "Backend API unreachable. Previewing local jurisdiction assignment above.";
      setOnboardingError(msg);
    } finally {
      setOnboardingBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Account &amp; Student Onboarding
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Authenticate with Argon2id + HTTP-only JWT cookies and configure your
          Pakistani academic profile for automatic German Mission assignment.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Auth Card */}
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex flex-wrap gap-2 border-b border-slate-100 pb-3">
            {(
              [
                ["login", "Sign In"],
                ["register", "Register"],
                ["verify", "Verify OTP"],
                ["reset", "Reset Password"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => {
                  setAuthTab(key);
                  setAuthFeedback(null);
                }}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                  authTab === key
                    ? "bg-navigo-600 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {authFeedback && (
            <div
              role="alert"
              className={`mb-4 rounded-lg border px-3.5 py-2.5 text-sm ${
                authFeedback.type === "success"
                  ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                  : "border-rose-200 bg-rose-50 text-rose-900"
              }`}
            >
              {authFeedback.text}
            </div>
          )}

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            {authTab === "register" && (
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Ayesha Khan"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none focus:ring-2 focus:ring-navigo-100"
                />
              </div>
            )}

            <div>
              <label className="block text-sm font-medium text-slate-700">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@example.edu.pk"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none focus:ring-2 focus:ring-navigo-100"
              />
            </div>

            {(authTab === "login" || authTab === "register") && (
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  Password
                </label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min 8 chars, mixed case + digit"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none focus:ring-2 focus:ring-navigo-100"
                />
              </div>
            )}

            {(authTab === "verify" || authTab === "reset") && (
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  6-Digit OTP Code (10-min TTL)
                </label>
                <input
                  type="text"
                  required
                  maxLength={6}
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value)}
                  placeholder="123456"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tracking-widest focus:border-navigo-500 focus:outline-none focus:ring-2 focus:ring-navigo-100"
                />
              </div>
            )}

            {authTab === "reset" && (
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  New Password (cannot reuse last 3)
                </label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none focus:ring-2 focus:ring-navigo-100"
                />
              </div>
            )}

            <button
              type="submit"
              disabled={authBusy}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-navigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-navigo-700 disabled:opacity-60"
            >
              {authTab === "register" ? (
                <UserPlus className="h-4 w-4" />
              ) : (
                <KeyRound className="h-4 w-4" />
              )}
              <span>
                {authBusy
                  ? "Processing..."
                  : authTab === "login"
                    ? "Sign In"
                    : authTab === "register"
                      ? "Create Student Account"
                      : authTab === "verify"
                        ? "Verify Email OTP"
                        : "Reset Password"}
              </span>
            </button>
          </form>
        </section>

        {/* Onboarding & Mission Assignment Card */}
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-slate-900">
            Onboarding &amp; Jurisdiction Assignment
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Automatically maps your province to German Embassy Islamabad or Consulate
            General Karachi (BR-002 / BR-003) and generates your 4-milestone journey.
          </p>

          <form onSubmit={handleOnboardingSubmit} className="mt-4 space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  Province / Territory
                </label>
                <select
                  value={province}
                  onChange={(e) => setProvince(e.target.value as Province)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none"
                >
                  {PROVINCES.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  City
                </label>
                <input
                  type="text"
                  required
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  Current Qualification
                </label>
                <select
                  value={qualification}
                  onChange={(e) =>
                    setQualification(e.target.value as Qualification)
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none"
                >
                  <option value="HSSC">HSSC (FSc / ICS / FA)</option>
                  <option value="A-Levels">O/A-Levels (Cambridge / Edexcel)</option>
                  <option value="BS 4-Year">BS 4-Year (16-Year Education)</option>
                  <option value="Master">Master&apos;s Degree</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  Target Degree in Germany
                </label>
                <select
                  value={targetDegree}
                  onChange={(e) =>
                    setTargetDegree(e.target.value as TargetDegree)
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none"
                >
                  <option value="Bachelor">Bachelor&apos;s</option>
                  <option value="Master">Master&apos;s</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  Grading Scale
                </label>
                <select
                  value={gradingScale}
                  onChange={(e) =>
                    setGradingScale(e.target.value as GradingScale)
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none"
                >
                  <option value="pk_pct">Percentage (0–100%)</option>
                  <option value="pk_cgpa">CGPA (out of 4.0)</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">
                  Target Intake
                </label>
                <select
                  value={targetIntake}
                  onChange={(e) =>
                    setTargetIntake(e.target.value as IntakeSemester)
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-navigo-500 focus:outline-none"
                >
                  <option value="Winter">Winter Semester (Oct)</option>
                  <option value="Summer">Summer Semester (Apr)</option>
                </select>
              </div>
            </div>

            {/* Live Jurisdiction Preview */}
            <div className="rounded-lg border border-navigo-100 bg-navigo-50 p-3.5 text-sm">
              <div className="flex items-center gap-2 font-semibold text-navigo-900">
                <MapPin className="h-4 w-4 text-navigo-600" />
                <span>Assigned Mission: {missionPreview.office_name}</span>
              </div>
              <div className="mt-1 text-xs text-navigo-700">
                Office ID: <code>{missionPreview.office_id}</code>
              </div>
              {missionPreview.advisory && (
                <div className="mt-2 flex items-start gap-2 rounded border border-amber-200 bg-amber-50 p-2 text-xs text-amber-900">
                  <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                  <span>{missionPreview.advisory}</span>
                </div>
              )}
            </div>

            {onboardingError && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
                {onboardingError}
              </div>
            )}

            {onboardingResult && (
              <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-900">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  Profile saved! Assigned to{" "}
                  <strong>{onboardingResult.mission.office_name}</strong> and
                  initialized 4-milestone journey.
                </span>
              </div>
            )}

            <button
              type="submit"
              disabled={onboardingBusy}
              className="w-full rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
            >
              {onboardingBusy
                ? "Saving Profile & Generating Journey..."
                : "Save Onboarding & Generate Journey"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
