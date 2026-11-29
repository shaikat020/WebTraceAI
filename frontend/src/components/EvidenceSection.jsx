import { AlertTriangle, CheckCircle2, ExternalLink, Globe, Quote } from "lucide-react";

export default function EvidenceSection({ task }) {
  if (!task || (task.evidence.length === 0 && task.sources.length === 0)) {
    return null;
  }

  return (
    <div className="space-y-5">
      {task.evidence.length > 0 && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              Supporting Evidence & Quotations ({task.evidence.length})
            </h2>
            <span className="text-xs text-slate-500">
              {task.evidence.filter((e) => e.verified).length} verified verbatim
            </span>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            {task.evidence.map((item, idx) => (
              <article
                key={idx}
                className={`rounded-lg border p-4 ${
                  item.verified
                    ? "border-emerald-200 bg-emerald-50/30"
                    : "border-amber-200 bg-amber-50/40"
                }`}
              >
                <div className="mb-2 flex items-start justify-between gap-2">
                  <p className="text-sm font-semibold text-slate-900">{item.fact}</p>
                  {item.verified ? (
                    <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-800">
                      <CheckCircle2 className="h-3 w-3" /> Verified
                    </span>
                  ) : (
                    <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800">
                      <AlertTriangle className="h-3 w-3" /> Unverified
                    </span>
                  )}
                </div>

                <blockquote className="mb-3 flex gap-2 rounded border-l-2 border-slate-300 bg-white/80 p-2.5 text-xs italic text-slate-700">
                  <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                  <span>"{item.quote}"</span>
                </blockquote>

                <div className="flex flex-col gap-1 text-xs">
                  <a
                    href={item.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-blue-600 hover:text-blue-800 hover:underline"
                  >
                    <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                    <span className="truncate">{item.page_title || item.source_url}</span>
                  </a>
                  {item.verification_note && (
                    <span className="text-[11px] text-slate-500">{item.verification_note}</span>
                  )}
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {task.sources.length > 0 && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Globe className="h-4 w-4 text-slate-600" />
            Inspected Sources ({task.sources.length})
          </h2>
          <ul className="divide-y divide-slate-100 text-sm">
            {task.sources.map((src, idx) => (
              <li key={idx} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <a
                  href={src.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-blue-600 hover:underline"
                >
                  <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                  <span>{src.title || src.url}</span>
                </a>
                <div className="flex items-center gap-2">
                  {src.error && <span className="text-xs text-rose-600">{src.error}</span>}
                  <span
                    className={`rounded px-2 py-0.5 text-[11px] font-medium capitalize ${
                      src.status === "visited"
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-rose-50 text-rose-700"
                    }`}
                  >
                    {src.status}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
