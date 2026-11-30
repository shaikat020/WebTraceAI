import { ExternalLink, ShieldAlert, ShieldCheck, ShieldHalf } from "lucide-react";

const TIER_STYLES = {
  high: {
    label: "High Quality",
    icon: ShieldCheck,
    badge: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-300",
  },
  moderate: {
    label: "Moderate",
    icon: ShieldHalf,
    badge: "bg-indigo-100 text-indigo-800 dark:bg-indigo-900/60 dark:text-indigo-300",
  },
  limited: {
    label: "Limited",
    icon: ShieldAlert,
    badge: "bg-amber-100 text-amber-800 dark:bg-amber-900/60 dark:text-amber-300",
  },
};

export default function SourceQualitySection({ task }) {
  const items = task?.source_quality || [];
  if (items.length === 0) return null;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3 dark:border-slate-800">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Source Quality Analysis ({items.length})
          </h2>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Evaluates visited sources on authorship, publication date, primary-source status,
            verified quotes, and cross-source corroboration.
          </p>
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-2">
        {items.map((src, idx) => {
          const style = TIER_STYLES[src.quality_tier] || TIER_STYLES.limited;
          const Icon = style.icon;
          return (
            <article
              key={`${src.source_url}-${idx}`}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/50"
            >
              <div className="mb-2 flex items-start justify-between gap-2">
                <a
                  href={src.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-w-0 flex-1 items-center gap-1 text-sm font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  <span className="truncate">{src.source_title}</span>
                  <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                </a>
                <span
                  className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${style.badge}`}
                >
                  <Icon className="h-3 w-3" />
                  {style.label}
                </span>
              </div>

              <div className="mb-2.5 flex flex-wrap gap-1.5 text-[11px]">
                <span className="rounded bg-white px-2 py-0.5 font-medium text-slate-700 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700">
                  {src.is_primary_source ? "Primary Source" : (src.source_type || "general").replace(/_/g, " ")}
                </span>
                <span className="rounded bg-white px-2 py-0.5 text-slate-600 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700">
                  Author: {src.author}
                </span>
                <span className="rounded bg-white px-2 py-0.5 text-slate-600 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700">
                  Date: {src.published_date}
                </span>
              </div>

              <div className="mb-2 flex flex-wrap gap-3 text-[11px] text-slate-600 dark:text-slate-400">
                <span>
                  <strong className="text-slate-800 dark:text-slate-200">{src.evidence_count}</strong>{" "}
                  verified quote(s)
                </span>
                <span>
                  <strong className="text-emerald-700 dark:text-emerald-400">
                    {src.corroboration_count}
                  </strong>{" "}
                  corroborated
                </span>
                <span>
                  <strong className="text-rose-700 dark:text-rose-400">{src.conflict_count}</strong>{" "}
                  conflicts
                </span>
              </div>

              {src.rationale && (
                <p className="text-[11px] leading-relaxed text-slate-500 dark:text-slate-400">
                  {src.rationale}
                </p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
