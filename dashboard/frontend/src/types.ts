export interface QaPair {
  question: string;
  answer: string;
  note: string | null;
}

export interface AnswersEntry {
  date: string;
  heading: string;
  portal_raw: string;
  portal_url: string | null;
  status: string;
  cv_sent: string;
  cv_id: string | null;
  cover_letter: string;
  additional_docs: string;
  contact_submitted: string;
  why_applied: string;
  qa_pairs: QaPair[];
}

export interface CvMeta {
  cv_id: string;
  status: string;
  is_active: boolean;
  date: string;
  track_audience: string;
  external_filename: string;
  snapshot_path: string;
  sha256_short: string;
  full_sha256: string | null;
  interview_guidance: string | null;
  profile_notes: string[];
}

export interface ClMeta {
  cl_id: string;
  registry_bucket: string;
  status: string;
  date: string;
  target: string;
  paired_cv_id: string;
  external_filename: string | null;
  path: string | null;
  sha256_short: string | null;
  full_sha256: string | null;
  registry_indexed: boolean;
  notes: string[];
}

export interface ApplicationRow {
  row_key: string;
  row_index: number;
  company: string;
  contact_name: string;
  email: string;
  contact_email: string | null;
  channel: string;
  portal_url: string | null;
  raw_city: string;
  region_bucket: string;
  sub_city: string;
  segment: string;
  cv_id: string;
  cv_track: string;
  cover_letter_id: string;
  date_sent: string;
  angle: string;
  status: string;
  raw_status: string;
  followup_date: string;
  days_since_sent: number | null;
  business_days_since_sent: number | null;
  days_overdue: number | null;
  followup_eligible: boolean;
  followup_due: boolean;
  ghosting_risk: boolean;
  verify_sent: boolean;
  notes: string;
  notes_items: string[];
  has_answers: boolean;
  answers_count: number;
  cv_meta: CvMeta | null;
  cl_meta: ClMeta | null;
  answers_entry: AnswersEntry | null;
}

export interface AlertBrief {
  row_key: string;
  company: string;
  segment: string;
  status: string;
  raw_status: string;
  date_sent: string;
  followup_date: string;
  days_since_sent: number | null;
  business_days_since_sent: number | null;
  days_overdue: number | null;
  followup_eligible: boolean;
  channel: string;
  region_bucket: string;
}

export interface DashboardData {
  generated_at: string;
  today: string;
  timezone: string;
  weekend_days: number[];
  demo_mode: boolean;
  files_mtime: Record<string, number>;
  kpis: {
    total_applications: number;
    unique_companies: number;
    active_pipeline: number;
    submitted: number;
    under_consideration: number;
    calls: number;
    screening: number;
    no_reply_after_screen: number;
    calls_and_screenings_total: number;
    interview: number;
    offer: number;
    scheduled: number;
    no_reply_yet: number;
    rejected: number;
    bounced_or_skipped: number;
    followup_due: number;
    ghosting_risk: number;
    verify_sent: number;
    saved_answers_logged: number;
    cover_letters_attached: number;
    human_review_pending: number;
    ghost_days_threshold: number;
    followup_business_days_threshold: number;
  };
  funnel: { stage: string; count: number }[];
  by_city: { name: string; count: number }[];
  by_sub_city: { name: string; count: number }[];
  by_cv_track: { name: string; count: number }[];
  by_channel: { name: string; count: number }[];
  timeline_daily: { date: string; count: number }[];
  alerts: {
    followup_due: AlertBrief[];
    ghosting_risk: AlertBrief[];
    verify_sent: AlertBrief[];
    human_review: Record<string, unknown>[];
  };
  applications: ApplicationRow[];
  registries: {
    cvs: CvMeta[];
    cover_letters: ClMeta[];
    answers_count: number;
    learned_answers_count: number;
  };
}

export type Lang = "en" | "ar";
export type AlertFilter = "all" | "followup_due" | "ghosting_risk" | "verify_sent" | "has_answers";
