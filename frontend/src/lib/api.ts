import type {
  BavarianGradeResult,
  ChecklistStatus,
  ChecklistUpdateResponse,
  ConditionalDocPlan,
  Course,
  DocCategory,
  DocReadinessStatus,
  LoginResponse,
  MissionPK,
  OnboardingPayload,
  PKAuthority,
  Qualification,
  RagQueryResponse,
  Scholarship,
  ShortlistItem,
  SperrkontoResult,
  TargetDegree,
  University,
  UserDocument,
  UserJourney,
  UserProfile,
  VisaRule,
} from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
  "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  const text = await res.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = { detail: text };
    }
  }

  if (!res.ok) {
    const detail =
      typeof parsed === "object" && parsed !== null && "detail" in parsed
        ? (parsed as { detail: unknown }).detail
        : parsed;
    const message =
      typeof detail === "string"
        ? detail
        : typeof detail === "object" && detail !== null && "message" in detail
          ? String((detail as { message: unknown }).message)
          : `Request failed with status ${res.status}`;
    throw new ApiError(res.status, message, detail);
  }

  return parsed as T;
}

export const navigoApi = {
  // Auth & Profile
  register: (body: { email: string; password: string; full_name: string }) =>
    request<{ message: string; email: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  verifyOtp: (body: { email: string; otp_code: string }) =>
    request<{ message: string }>("/auth/verify-otp", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  requestOtp: (body: { email: string }) =>
    request<{ message: string }>("/auth/resend-otp", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  requestPasswordReset: (body: { email: string }) =>
    request<{ message: string }>("/auth/request-password-reset", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  resetPassword: (body: {
    email: string;
    otp_code: string;
    new_password: string;
  }) =>
    request<{ message: string }>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  login: (body: { email: string; password: string }) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  logout: () =>
    request<{ message: string }>("/auth/logout", { method: "POST" }),

  getProfile: () => request<UserProfile>("/profile"),

  saveOnboarding: (payload: OnboardingPayload) =>
    request<{ profile: UserProfile; mission: MissionPK }>("/profile/onboard", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  exportProfileData: () => request<Record<string, unknown>>("/profile/export"),

  deleteAccount: (password: string) =>
    request<{ message: string }>("/profile", {
      method: "DELETE",
      body: JSON.stringify({ password }),
    }),

  // Universities & Courses
  getUniversities: (params?: Record<string, string>) => {
    const qs = params ? `?${new URLSearchParams(params).toString()}` : "";
    return request<{ items: University[]; total: number }>(`/universities${qs}`);
  },

  getCourses: (params?: Record<string, string>) => {
    const qs = params ? `?${new URLSearchParams(params).toString()}` : "";
    return request<{ items: Course[]; total: number }>(`/courses${qs}`);
  },

  getShortlist: () => request<{ items: ShortlistItem[] }>("/shortlists"),

  addToShortlist: (body: {
    item_type: "university" | "course";
    university_id?: string;
    course_id?: string;
  }) =>
    request<{ item: ShortlistItem }>("/shortlists", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  removeFromShortlist: (shortlistId: string) =>
    request<{ message: string }>(`/shortlists/${shortlistId}`, {
      method: "DELETE",
    }),

  compareShortlist: (shortlistIds: string[]) =>
    request<{ items: ShortlistItem[] }>("/shortlists/compare", {
      method: "POST",
      body: JSON.stringify({ shortlist_ids: shortlistIds }),
    }),

  // Scholarships
  getScholarships: (params?: Record<string, string>) => {
    const qs = params ? `?${new URLSearchParams(params).toString()}` : "";
    return request<{ items: Scholarship[] }>(`/scholarships${qs}`);
  },

  // Documents & Missions
  getMissions: (province?: string) => {
    const qs = province ? `?province=${encodeURIComponent(province)}` : "";
    return request<{ items: MissionPK[] }>(`/missions${qs}`);
  },

  getAuthorities: () => request<{ items: PKAuthority[] }>("/pakistan-authorities"),

  getVisaRules: (jurisdiction?: string) => {
    const qs = jurisdiction
      ? `?jurisdiction=${encodeURIComponent(jurisdiction)}`
      : "";
    return request<{ items: VisaRule[] }>(`/visa-rules${qs}`);
  },

  getConditionalDocPlan: (params: {
    qualification: Qualification;
    target_degree: TargetDegree;
    pcc_requested: boolean;
    non_english_german_doc: boolean;
  }) => {
    const qs = new URLSearchParams({
      qualification: params.qualification,
      target_degree: params.target_degree,
      pcc_requested: String(params.pcc_requested),
      non_english_german_doc: String(params.non_english_german_doc),
    }).toString();
    return request<ConditionalDocPlan>(`/tools/document-dag?${qs}`);
  },

  // Calculators
  calculateBavarianGrade: (body: {
    obtained_grade: number;
    max_grade: number;
    min_passing_grade: number;
  }) =>
    request<BavarianGradeResult>("/tools/bavarian-grade", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  calculateSperrkonto: (body: {
    duration_months: number;
    monthly_scholarship_eur: number;
    scholarship_qualifies_for_visa: boolean;
  }) =>
    request<SperrkontoResult>("/tools/sperrkonto", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  // Journey
  getJourney: () => request<UserJourney>("/journey"),

  updateChecklistItem: (itemId: string, status: ChecklistStatus) =>
    request<ChecklistUpdateResponse>(
      `/checklist/${itemId}`,
      {
        method: "PUT",
        body: JSON.stringify({ status }),
      }
    ),

  // Document Vault
  getVaultDocuments: () => request<{ items: UserDocument[] }>("/vault/documents"),

  uploadVaultDocument: (file: File, docCategory: DocCategory) => {
    const form = new FormData();
    form.append("file", file);
    form.append("doc_category", docCategory);
    return request<UserDocument>("/vault/documents", {
      method: "POST",
      body: form,
    });
  },

  updateVaultDocumentStatus: (docId: string, status: DocReadinessStatus) =>
    request<UserDocument>(`/vault/documents/${docId}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    }),

  downloadVaultDocument: async (docId: string): Promise<Blob> => {
    const res = await fetch(`${API_BASE}/vault/documents/${docId}/download`, {
      credentials: "include",
    });
    if (!res.ok) {
      throw new ApiError(res.status, `Download failed with status ${res.status}`);
    }
    return res.blob();
  },

  deleteVaultDocument: (docId: string) =>
    request<{ message: string }>(`/vault/documents/${docId}`, {
      method: "DELETE",
    }),

  // RAG AI Assistant
  queryRag: (body: { query_text: string; domain_filter?: string }) =>
    request<RagQueryResponse>("/rag/query", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};
