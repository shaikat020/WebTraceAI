import { Calendar, ExternalLink, Quote } from "lucide-react";

export default function TimelineSection({ task }) {
  const timeline = task?.timeline;
  if (!timeline || (!timeline.events?.length && !timeline.note)) return null;

  const events = timeline.events || [];

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <Calendar className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Chronological Timeline ({events.length})
            </h2>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Dated events extracted strictly from verified webpage quotations.
            </p>
          </div>
        </div>
      </div>

      {events.length === 0 ? (
        <p className="text-xs text-slate-500 dark:text-slate-400">{timeline.note}</p>
      ) : (
        <ol className="relative ml-2 space-y-4 border-l-2 border-indigo-200 pl-5 dark:border-indigo-900/70">
          {events.map((ev, idx) => (
            <li key={`${ev.date_label}-${idx}`} className="relative">
              <span className="absolute -left-[27px] top-1 h-3 w-3 rounded-full border-2 border-white bg-indigo-600 dark:border-slate-900 dark:bg-indigo-400" />
              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 dark:border-slate-800 dark:bg-slate-950/50">
                <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                  <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300">
                    {ev.date_label}
                  </span>
                  {ev.evidence_id && (
                    <span className="rounded bg-slate-200/70 px-1.5 py-0.5 font-mono text-[10px] text-slate-600 dark:bg-slate-800 dark:text-slate-400">
                      {ev.evidence_id}
                    </span>
                  )}
                </div>

                <p className="text-sm font-medium text-slate-900 dark:text-slate-100">{ev.event}</p>

                <blockquote className="mt-2 flex items-start gap-1.5 text-xs italic text-slate-600 dark:text-slate-400">
                  <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                  <span>"{ev.quote}"</span>
                </blockquote>

                <a
                  href={ev.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-2 inline-flex items-center gap-1 text-[11px] font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  <span>{ev.source_title || ev.source_url}</span>
                  <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
