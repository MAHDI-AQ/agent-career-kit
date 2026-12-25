import type { Lang } from "./types";

export interface CopyDict {
  appTitle: string;
  appSubtitle: string;
  demoBanner: string;
  syncedLabel: string;
  autoRefreshLabel: string;
  refreshNow: string;
  refreshing: string;
  tvMode: string;
  exitTvMode: string;
  lightMode: string;
  darkMode: string;
  localPrivateBadge: string;

  kpiTotal: string;
  kpiCompaniesSub: string;
  kpiActive: string;
  kpiActiveSub: string;
  kpiUnderReview: string;
  kpiUnderReviewSub: string;
  kpiActiveShort: string;
  kpiNoReplyShort: string;
  kpiFollowupDue: string;
  kpiFollowupSub: string;
  kpiGhosting: string;
  kpiGhostingSub: string;
  kpiRejected: string;
  kpiRejectedSub: string;
  kpiQaLogged: string;
  kpiQaSub: string;

  alertsHeading: string;
  alertFollowupTab: string;
  alertGhostTab: string;
  alertVerifyTab: string;
  overdueDays: string;
  sentDaysAgo: string;
  workdaysShort: string;
  followupRuleTooltip: string;
  followupNotEligible: string;
  verifyEmailHint: string;
  filterByAlert: string;
  noAlerts: string;

  chartFunnelTitle: string;
  chartFunnelSub: string;
  chartTimelineTitle: string;
  chartTimelineSub: string;
  chartRegionTitle: string;
  chartRegionSub: string;
  chartMixTitle: string;
  chartMixTrack: string;
  chartMixChannel: string;

  ledgerHeading: string;
  searchPlaceholder: string;
  filterAll: string;
  filterActive: string;
  filterStatus: string;
  filterRegion: string;
  filterTrack: string;
  filterAlerts: string;
  filterHasQa: string;
  clearFilters: string;
  showingOf: string;
  emptyMatches: string;
  emptyMatchesHint: string;

  colCompany: string;
  colRole: string;
  colStatus: string;
  colLocation: string;
  colTrackCv: string;
  colChannel: string;
  colSent: string;
  colFollowup: string;

  drawerClose: string;
  drawerOpenPortal: string;
  drawerContact: string;
  drawerLocation: string;
  drawerDates: string;
  drawerSentOn: string;
  drawerFollowupOn: string;
  drawerRawStatus: string;
  drawerCvSection: string;
  drawerCvActive: string;
  drawerCvArchived: string;
  drawerTechnicalDetails: string;
  drawerSha: string;
  drawerSendFilename: string;
  drawerInterviewGuide: string;
  drawerClSection: string;
  drawerClNone: string;
  drawerClUnindexed: string;
  drawerNotesSection: string;
  drawerQaSection: string;
  drawerWhyApplied: string;
  drawerExtraDocs: string;
  drawerNoQa: string;

  tvQueueTitle: string;
  tvLatestTitle: string;
  tvLiveCaption: string;

  errorLoadTitle: string;
  errorLoadBody: string;
  retry: string;

  statusLabels: Record<string, string>;
  regionLabels: Record<string, string>;
  trackLabels: Record<string, string>;
}

export const COPY: Record<Lang, CopyDict> = {
  en: {
    appTitle: "Career Tracker",
    appSubtitle: "Live local view of your applications, resumes, cover letters, and saved form answers",
    demoBanner: "Demo mode — showing sample applications. Add your own rows to private/tracker.csv to track your search.",
    syncedLabel: "Updated",
    autoRefreshLabel: "Auto 15s",
    refreshNow: "Refresh",
    refreshing: "Updating...",
    tvMode: "TV View",
    exitTvMode: "Exit TV",
    lightMode: "Paper",
    darkMode: "Dark",
    localPrivateBadge: "100% Local & Private",

    kpiTotal: "Applications",
    kpiCompaniesSub: "unique companies",
    kpiActive: "Active pipeline",
    kpiActiveSub: "awaiting reply",
    kpiUnderReview: "Calls & screenings",
    kpiUnderReviewSub: "recruiter contact",
    kpiActiveShort: "active",
    kpiNoReplyShort: "no reply after screen",
    kpiFollowupDue: "Follow-up due",
    kpiFollowupSub: "Direct email only, 7+ workdays",
    kpiGhosting: "No Reply Yet (14+ days)",
    kpiGhostingSub: "days silent",
    kpiRejected: "Rejected",
    kpiRejectedSub: "explicit rejections",
    kpiQaLogged: "Saved Form Answers",
    kpiQaSub: "cover letters attached",

    alertsHeading: "Action queue",
    alertFollowupTab: "Follow-up due",
    alertGhostTab: "No Reply Yet (14+ days)",
    alertVerifyTab: "Confirm email sent",
    overdueDays: "d overdue",
    sentDaysAgo: "d ago",
    workdaysShort: "wd",
    followupRuleTooltip: "Direct email only, 7+ workdays (<14 days since sent)",
    followupNotEligible: "Portal / non-email — follow-up N/A",
    verifyEmailHint: "Scheduled date passed — confirm email sent in your Sent folder",
    filterByAlert: "Filter table",
    noAlerts: "No applications need action here right now.",

    chartFunnelTitle: "Pipeline stages",
    chartFunnelSub: "Current count per stage",
    chartTimelineTitle: "Daily submissions",
    chartTimelineSub: "Applications sent per day",
    chartRegionTitle: "City & work mode",
    chartRegionSub: "Applications by city & work mode",
    chartMixTitle: "Resume track & channel",
    chartMixTrack: "Resume Track",
    chartMixChannel: "Channel",

    ledgerHeading: "Applications",
    searchPlaceholder: "Search company, role, city, resume, notes, or saved answers...",
    filterAll: "All",
    filterActive: "Active only",
    filterStatus: "Status",
    filterRegion: "Location",
    filterTrack: "Track",
    filterAlerts: "Flags",
    filterHasQa: "Has saved answers",
    clearFilters: "Reset filters",
    showingOf: "Showing",
    emptyMatches: "No applications match the active filters.",
    emptyMatchesHint: "Reset filters or broaden your search to view all applications.",

    colCompany: "Company & industry",
    colRole: "Role / focus",
    colStatus: "Status",
    colLocation: "Location",
    colTrackCv: "Track & Resume",
    colChannel: "Channel",
    colSent: "Sent",
    colFollowup: "Follow-up",

    drawerClose: "Close panel",
    drawerOpenPortal: "Open application link",
    drawerContact: "Contact / portal",
    drawerLocation: "Location",
    drawerDates: "Timeline",
    drawerSentOn: "Sent",
    drawerFollowupOn: "Follow-up",
    drawerRawStatus: "Recorded status",
    drawerCvSection: "Resume / CV Sent",
    drawerCvActive: "Active",
    drawerCvArchived: "Archived",
    drawerTechnicalDetails: "File fingerprint (SHA-256)",
    drawerSha: "SHA-256",
    drawerSendFilename: "Filename sent",
    drawerInterviewGuide: "Interview prep notes",
    drawerClSection: "Cover letter",
    drawerClNone: "No cover letter attached",
    drawerClUnindexed: "Cover letter noted in tracker (not yet indexed in cvs/manifest.json).",
    drawerNotesSection: "Notes",
    drawerQaSection: "Saved Form Answers",
    drawerWhyApplied: "Why applied",
    drawerExtraDocs: "Additional documents",
    drawerNoQa: "No saved form answers recorded for this application.",

    tvQueueTitle: "Priority follow-ups & email checks",
    tvLatestTitle: "Latest applications",
    tvLiveCaption: "Live local wallboard (auto-updates every 15s)",

    errorLoadTitle: "Tracker is offline",
    errorLoadBody: "Tracker is offline. Double-click 'Open Career Tracker' or ask your AI assistant to open it.",
    retry: "Retry now",

    statusLabels: {
      Submitted: "Submitted",
      "Under Consideration": "Under Consideration",
      Calls: "Calls",
      Screening: "Screening",
      "No Reply After Screen": "No Reply After Screen",
      Interview: "Interview",
      Offer: "Offer",
      Scheduled: "Scheduled",
      "No Reply Yet": "No Reply Yet (14+ days)",
      Rejected: "Rejected",
      Bounced: "Bounced",
      Skipped: "Skipped",
    },
    regionLabels: {
      Remote: "Remote",
      Hybrid: "Hybrid",
      Other: "Other",
      Unspecified: "Unspecified",
    },
    trackLabels: {
      General: "General",
      None: "None",
    },
  },
  ar: {
    appTitle: "متتبع التقديمات الوظيفية",
    appSubtitle: "عرض محلي مباشر للتقديمات والسير الذاتية وخطابات التغطية وإجابات النماذج المحفوظة",
    demoBanner: "وضع العرض التجريبي — يعرض تقديمات نموذجية. أضف تقديماتك في private/tracker.csv لمتابعة بحثك الفعلي.",
    syncedLabel: "آخر تحديث",
    autoRefreshLabel: "تحديث كل 15 ث",
    refreshNow: "تحديث",
    refreshing: "جاري التحديث...",
    tvMode: "وضع التلفاز",
    exitTvMode: "خروج التلفاز",
    lightMode: "ورقي",
    darkMode: "داكن",
    localPrivateBadge: "محلي وخاص 100%",

    kpiTotal: "إجمالي التقديمات",
    kpiCompaniesSub: "شركة مختلفة",
    kpiActive: "قيد المتابعة",
    kpiActiveSub: "بانتظار الرد",
    kpiUnderReview: "مكالمات وفرز ومقابلات",
    kpiUnderReviewSub: "تواصل فعلي",
    kpiActiveShort: "نشط",
    kpiNoReplyShort: "بدون رد بعد الفرز",
    kpiFollowupDue: "مستحق للمتابعة",
    kpiFollowupSub: "بريد مباشر فقط، +7 أيام عمل",
    kpiGhosting: "بدون رد (أكثر من 14 يوماً)",
    kpiGhostingSub: "يوم بدون رد",
    kpiRejected: "مرفوض",
    kpiRejectedSub: "رفض رسمي",
    kpiQaLogged: "إجابات النماذج المحفوظة",
    kpiQaSub: "خطابات تغطية مرفقة",

    alertsHeading: "قائمة الإجراءات العاجلة",
    alertFollowupTab: "متابعة مستحقة",
    alertGhostTab: "بدون رد (أكثر من 14 يوماً)",
    alertVerifyTab: "تأكيد إرسال البريد",
    overdueDays: "يوم تأخير",
    sentDaysAgo: "يوم مضى",
    workdaysShort: "يوم عمل",
    followupRuleTooltip: "بريد مباشر فقط بعد 7+ أيام عمل (أقل من 14 يوماً من الإرسال)",
    followupNotEligible: "بوابة / غير بريدي — لا متابعة بريدية",
    verifyEmailHint: "مر موعد الإرسال المجدول — تأكد من إرسال البريد في مجلد المرسل",
    filterByAlert: "تصفية الجدول",
    noAlerts: "لا توجد تقديمات تحتاج إجراء في هذه القائمة حالياً.",

    chartFunnelTitle: "مراحل التقديم",
    chartFunnelSub: "عدد الطلبات حسب المرحلة",
    chartTimelineTitle: "وتيرة التقديم اليومية",
    chartTimelineSub: "عدد التقديمات حسب يوم الإرسال",
    chartRegionTitle: "المدينة ونمط العمل",
    chartRegionSub: "التقديمات حسب المدينة ونمط العمل",
    chartMixTitle: "مسار السيرة الذاتية والقنوات",
    chartMixTrack: "مسار السيرة",
    chartMixChannel: "قناة التقديم",

    ledgerHeading: "التقديمات",
    searchPlaceholder: "ابحث بالشركة أو الوظيفة أو المدينة أو السيرة أو الملاحظات أو الإجابات...",
    filterAll: "الكل",
    filterActive: "النشطة فقط",
    filterStatus: "الحالة",
    filterRegion: "الموقع",
    filterTrack: "المسار",
    filterAlerts: "التنبيهات",
    filterHasQa: "يحتوي إجابات محفوظة",
    clearFilters: "إعادة ضبط",
    showingOf: "عرض",
    emptyMatches: "لا توجد نتائج مطابقة للتصفية الحالية.",
    emptyMatchesHint: "أعد ضبط الفلاتر أو وسّع كلمة البحث لعرض جميع التقديمات.",

    colCompany: "الشركة والقطاع",
    colRole: "الدور / التخصص",
    colStatus: "الحالة",
    colLocation: "الموقع",
    colTrackCv: "المسار والسيرة",
    colChannel: "القناة",
    colSent: "الإرسال",
    colFollowup: "المتابعة",

    drawerClose: "إغلاق التفاصيل",
    drawerOpenPortal: "فتح رابط التقديم",
    drawerContact: "جهة التواصل / البوابة",
    drawerLocation: "الموقع",
    drawerDates: "التواريخ",
    drawerSentOn: "تاريخ الإرسال",
    drawerFollowupOn: "موعد المتابعة",
    drawerRawStatus: "الحالة المسجلة",
    drawerCvSection: "السيرة الذاتية المرسلة",
    drawerCvActive: "نشطة",
    drawerCvArchived: "مؤرشفة",
    drawerTechnicalDetails: "بصمة الملف (SHA-256)",
    drawerSha: "SHA-256",
    drawerSendFilename: "اسم الملف المرسل",
    drawerInterviewGuide: "ملاحظات التحضير للمقابلة",
    drawerClSection: "خطاب التغطية",
    drawerClNone: "لم يُرفق خطاب تغطية",
    drawerClUnindexed: "خطاب التغطية مسجل في المتتبع ولم يُفهرس بعد في cvs/manifest.json.",
    drawerNotesSection: "الملاحظات",
    drawerQaSection: "إجابات النماذج المحفوظة",
    drawerWhyApplied: "سبب التقديم",
    drawerExtraDocs: "مستندات إضافية مرفوعة",
    drawerNoQa: "لا توجد إجابات نماذج محفوظة لهذا التقديم.",

    tvQueueTitle: "أولويات المتابعة وتأكيد البريد",
    tvLatestTitle: "أحدث التقديمات",
    tvLiveCaption: "لوحة عرض محلية مباشرة (تحديث تلقائي كل 15 ثانية)",

    errorLoadTitle: "المتتبع غير متصل",
    errorLoadBody: "المتتبع غير متصل. انقر مرتين على 'Open Career Tracker' أو اطلب من مساعدك الذكي تشغيله.",
    retry: "إعادة المحاولة",

    statusLabels: {
      Submitted: "تم التقديم",
      "Under Consideration": "قيد المراجعة",
      Calls: "مكالمات",
      Screening: "فرز هاتفي",
      "No Reply After Screen": "بدون رد بعد الفرز",
      Interview: "مقابلة",
      Offer: "عرض وظيفي",
      Scheduled: "مجدول",
      "No Reply Yet": "بدون رد (أكثر من 14 يوماً)",
      Rejected: "مرفوض",
      Bounced: "بريد مرتد",
      Skipped: "متجاوز",
    },
    regionLabels: {
      Remote: "عن بُعد",
      Hybrid: "هجين",
      Other: "أخرى",
      Unspecified: "غير محدد",
    },
    trackLabels: {
      General: "عام",
      None: "بدون",
    },
  },
};
