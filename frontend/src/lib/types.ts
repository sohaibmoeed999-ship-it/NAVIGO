export type Province =
  | "ICT"
  | "Punjab"
  | "KP"
  | "AJK"
  | "Gilgit-Baltistan"
  | "Sindh"
  | "Balochistan";

export type Qualification = "HSSC" | "A-Levels" | "BS 4-Year" | "Master";
export type TargetDegree = "Bachelor" | "Master";
export type GradingScale = "pk_pct" | "pk_cgpa";
export type IntakeSemester = "Winter" | "Summer";

export interface LoginResponse {
  user_id: string;
  email: string;
  full_name: string;
  role: "STUDENT" | "ADMIN";
  access_token: string;
  token_type: string;
}

export interface UserProfile {
  user_id: string;
  email: string;
  full_name: string;
  role: "STUDENT" | "ADMIN";
  is_verified: boolean;
  province?: Province;
  city?: string;
  qualification?: Qualification;
  target_degree?: TargetDegree;
  grading_scale?: GradingScale;
  target_intake?: IntakeSemester;
  mission_id?: string;
  mission_name?: string;
  honorary_consul_advisory?: string | null;
}

export interface OnboardingPayload {
  province: Province;
  city: string;
  qualification: Qualification;
  target_degree: TargetDegree;
  grading_scale: GradingScale;
  target_intake: IntakeSemester;
}

export interface University {
  university_id: string;
  name: string;
  city: string;
  federal_state: string;
  institution_type: string;
  ownership: string;
  tuition_free_eu: boolean;
  non_eu_tuition_eur: string;
  application_route: string;
  official_url: string;
  ranking_basis: string;
  english_program_count?: number;
  german_program_count?: number;
  last_verified_at: string;
}

export interface Course {
  course_id: string;
  university_id: string;
  university_name: string;
  program_title: string;
  degree_level: TargetDegree;
  teaching_language: "English" | "German" | "Bilingual";
  field_of_study: string;
  intake_semesters: string;
  tuition_note: string;
  deadline_summary?: string;
  eligibility_summary?: string;
  application_route?: string;
  language_cefr?: string;
  official_url: string;
  source_url?: string;
  last_verified_at: string;
}

export interface ShortlistItem {
  shortlist_id: string;
  item_type: "university" | "course";
  university_id?: string;
  course_id?: string;
  title: string;
  subtitle: string;
  tuition_note: string;
  language?: string;
  deadlines?: string;
  application_route: string;
  official_url: string;
}

export interface Scholarship {
  scholarship_id: string;
  name: string;
  provider: string;
  country_source: "Germany" | "Pakistan" | "Joint";
  eligible_degrees: string;
  stipend_amount: string;
  health_insurance_covered: boolean;
  reduces_blocked_account: boolean;
  visa_proof_note: string;
  status: "Open" | "Upcoming" | "Closed";
  official_url: string;
  last_verified_at: string;
}

export interface MissionPK {
  mission_id: string;
  office_name: string;
  office_type: string;
  head_of_mission: string;
  city: string;
  province: string;
  jurisdiction: string;
  supervising_mission: string;
  address: string;
  email: string;
  telephone: string;
  emergency_phone?: string;
  opening_hours: string;
  student_visa_supported: boolean;
  blocked_account_attestation: boolean;
  certified_study_copies: boolean;
  service_warning?: string | null;
  official_url: string;
  verification_status: string;
}

export interface PKAuthority {
  authority_id: string;
  name: string;
  short_name: string;
  category: string;
  fee_label: string;
  fee_effective_from: string;
  verification_status: string;
  official_url: string;
  required_originals: string;
  steps: string[];
  last_verified_at: string;
}

export interface DocProcedureStep {
  step_id: string;
  order: number;
  authority: string;
  title: string;
  description: string;
  mandatory: boolean;
  conditional_reason?: string;
  hard_blocking_prereq?: string | null;
  fee_note?: string;
  official_url: string;
}

export interface ConditionalDocPlan {
  qualification: Qualification;
  target_degree: TargetDegree;
  advisories: string[];
  steps: DocProcedureStep[];
}

export interface VisaRule {
  rule_id: string;
  title: string;
  summary: string;
  jurisdiction: string;
  effective_from: string;
  verification_status: string;
  source_url: string;
}

export interface BavarianGradeResult {
  obtained_grade: number;
  max_grade: number;
  min_passing_grade: number;
  exact_german_grade: number;
  rounded_german_grade: number;
  classification: "Sehr gut" | "Gut" | "Befriedigend" | "Ausreichend";
}

export interface SperrkontoResult {
  duration_months: number;
  monthly_rate_eur: number;
  effective_from: string;
  monthly_scholarship_eur: number;
  scholarship_qualifies_for_visa: boolean;
  gross_required_eur: number;
  deductible_scholarship_eur: number;
  net_required_eur: number;
  signature_attestation_fee_eur: number;
  neutral_providers: { name: string; type: string; official_url: string }[];
  neutrality_disclaimer: string;
}

export type ChecklistStatus =
  | "PENDING"
  | "IN_PROGRESS"
  | "COMPLETED"
  | "SKIPPED_NOT_APPLICABLE";

export interface ChecklistItem {
  item_id: string;
  item_key?: string | null;
  milestone_no: 1 | 2 | 3 | 4;
  sort_order?: number;
  title: string;
  description: string;
  status: ChecklistStatus;
  is_blocked: boolean;
  is_conditional?: boolean;
  official_url?: string;
}

export interface JourneyMilestone {
  milestone_no: 1 | 2 | 3 | 4;
  title: string;
  items: ChecklistItem[];
}

export interface UserJourney {
  journey_id: string;
  active_milestone: number;
  completion_pct: number;
  aps_required: boolean;
  milestones: JourneyMilestone[];
  mission_id?: string;
  mission_name?: string;
}

export interface ChecklistUpdateResponse {
  item: {
    item_id: string;
    title: string;
    status: ChecklistStatus;
    is_blocked: boolean;
  };
  journey: {
    journey_id: string;
    active_milestone: number;
    completion_pct: number;
  };
}

export type DocCategory =
  | "PASSPORT"
  | "CNIC"
  | "FRC"
  | "HSSC"
  | "DEGREE"
  | "TRANSCRIPT"
  | "SPERRKONTO"
  | "ADMISSION_LETTER"
  | "OTHER";

export type DocReadinessStatus =
  | "NOT_UPLOADED"
  | "UPLOADED"
  | "READY_FOR_PORTAL"
  | "EXPIRED";

export interface UserDocument {
  doc_id: string;
  doc_category: DocCategory;
  standardized_filename: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  sha256_hash: string;
  status: DocReadinessStatus;
  uploaded_at: string;
}

export interface RagCitation {
  title: string;
  domain: string;
  source_url: string;
  last_verified_at: string;
  verification_status: string;
}

export interface RagQueryResponse {
  answer: string;
  citations: RagCitation[];
  verification_warning: string | null;
  pii_stripped: boolean;
}
