import { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  GitCompareArrows,
  HelpCircle,
  Info,
  Quote,
  Scale,
  XCircle,
} from "lucide-react";
import PriceAnnotatedText from "./PriceAnnotatedText";

const CLASSIFICATION_STYLES = {
  agreement: {
    label: "Agreement",
    icon: CheckCircle2,
    badge:
      "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-300",
    border:
      "border-emerald-200 bg-emerald-50/25 dark:border-emerald-900/50 dark:bg-emerald-950/15",
  },
  contradiction: {
    label: "Contradiction",
    icon: XCircle,
    badge: "bg-rose-100 text-rose-800 dark:bg-rose-900/60 dark:text-rose-300",
    border: "border-rose-200 bg-rose-50/30 dark:border-rose-900/50 dark:bg-rose-950/20",
  },
  unique: {
    label: "Unique Evidence",
    icon: Info,
    badge: "bg-indigo-100 text-indigo-800 dark:bg-indigo-900/60 dark:text-indigo-300",
    border: "border-slate-200 bg-slate-50/50 dark:border-slate-800 dark:bg-slate-950/40",
  },
  uncertain: {
    label: "Uncertain",
    icon: HelpCircle,
    badge: "bg-amber-100 text-amber-800 dark:bg-amber-900/60 dark:text-amber-300",
    border: "border-amber-200 bg-amber-50/30 dark:border-amber-900/50 dark:bg-amber-950/20",
  },
};

function SourceRefList({ title, toneClass, sources }) {
  if (!sources || sources.length === 0) return null;

  return (
    <div className="space-y-1.5">
      <h4 className={`text-[11px] font-semibold uppercase tracking-wide ${toneClass}`}>
        {title} ({sources.length})
      </h4>
      <ul className="space-y-2">
        {sources.map((src, idx) => (
          <li
            key={`${src.source_url}-${idx}`}
            className="rounded-lg border border-slate-200/80 bg-white/90 p-2.5 text-xs dark:border-slate-800 dark:bg-slate-900/90"
          >
            <div className="mb-1.5 flex items-start gap-1.5 italic text-slate-700 dark:text-slate-300">
              <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400 dark:text-slate-500" />
              <span>"{src.quote}"</span>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <a
                href={src.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-w-0 items-center gap-1 font-medium text-indigo-600 hover:underline dark:text-indigo-400"
              >
                <span className="truncate">{src.source_title || src.source_url}</span>
                <ExternalLink className="h-3 w-3 shrink-0" />
              </a>
              {src.evidence_id && (
                <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-mono text-slate-500 dark:bg-slate-800 dark:text-slate-400">
                  {src.evidence_id}
                </span>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ClaimCard({ item, defaultExpanded, targetCurrency, rates }) {
  const [expanded, setExpanded] = useState(defaultExpanded);
  const style = CLASSIFICATION_STYLES[item.classification] || CLASSIFICATION_STYLES.uncertain;
  const Icon = style.icon;

  return (
    <article className={`rounded-xl border p-4 transition ${style.border}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          className="flex flex-1 items-start gap-2 text-left"
        >
          <span className="mt-0.5 shrink-0">
            {expanded ? (
              <ChevronUp className="h-4 w-4 text-slate-500 dark:text-slate-400" />
            ) : (
              <ChevronDown className="h-4 w-4 text-slate-500 dark:text-slate-400" />
            )}
          </span>
          <span className="text-sm font-semibold leading-snug text-slate-900 dark:text-slate-100">
            <PriceAnnotatedText
              text={item.claim}
              targetCurrency={targetCurrency}
              rates={rates}
            />
          </span>
        </button>

        <span
          className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${style.badge}`}
        >
          <Icon className="h-3 w-3" />
          {style.label}
        </span>
      </div>

      <p className="mt-2 pl-6 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
        <PriceAnnotatedText
          text={item.explanation}
          targetCurrency={targetCurrency}
          rates={rates}
        />
      </p>

      {expanded && (
        <div className="mt-3.5 space-y-3 border-t border-slate-200/70 pl-6 pt-3 dark:border-slate-800">
          <SourceRefList
            title="Supporting Sources"
            toneClass="text-emerald-700 dark:text-emerald-400"
            sources={item.supporting_sources}
          />
          <SourceRefList
            title="Contradicting Sources"
            toneClass="text-rose-700 dark:text-rose-400"
            sources={item.contradicting_sources}
          />
          <SourceRefList
            title="Related / Context Sources"
            toneClass="text-slate-600 dark:text-slate-400"
            sources={item.related_sources}
          />

          {item.confidence && (
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              <strong>Assessment note:</strong> {item.confidence}
            </p>
          )}

          {item.limitations?.length > 0 && (
            <div className="rounded-lg border border-amber-200/70 bg-amber-50/60 px-3 py-2 text-[11px] text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-300">
              <span className="font-semibold">Limitations: </span>
              {item.limitations.join(" ")}
            </div>
          )}
        </div>
      )}
    </article>
  );
}

export default function EvidenceAnalysisSection({ task, targetCurrency, rates }) {
  const [filter, setFilter] = useState("all");
  const analysis = task?.evidence_analysis;

  if (!analysis) return null;

  const summary = analysis.summary || {
    total_claims: 0,
    agreement_count: 0,
    contradiction_count: 0,
    unique_count: 0,
    uncertain_count: 0,
  };
  const claims = analysis.claims || [];

  const filteredClaims = claims.filter((c) => {
    if (filter === "all") return true;
    return c.classification === filter;
  });

  const filterTabs = [
    { id: "all", label: `All (${summary.total_claims})` },
    { id: "agreement", label: `Agreement (${summary.agreement_count})` },
    { id: "contradiction", label: `Contradiction (${summary.contradiction_count})` },
    { id: "unique", label: `Unique (${summary.unique_count})` },
    { id: "uncertain", label: `Uncertain (${summary.uncertain_count})` },
  ];

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3.5 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <Scale className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Evidence Analysis (Contradiction &amp; Consensus)
            </h2>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Cross-source semantic comparison of verified evidence only. Consensus does not
              independently guarantee factual truth.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
          <GitCompareArrows className="h-3.5 w-3.5 text-indigo-500" />
          {summary.total_claims} claim{summary.total_claims === 1 ? "" : "s"} analyzed
        </span>
      </div>

      <div className="mb-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 px-3 py-2 dark:border-emerald-900/50 dark:bg-emerald-950/20">
          <span className="block text-[11px] font-medium text-emerald-700 dark:text-emerald-400">
            Agreement
          </span>
          <span className="text-lg font-bold text-emerald-900 dark:text-emerald-200">
            {summary.agreement_count}
          </span>
        </div>
        <div className="rounded-xl border border-rose-200 bg-rose-50/40 px-3 py-2 dark:border-rose-900/50 dark:bg-rose-950/20">
          <span className="block text-[11px] font-medium text-rose-700 dark:text-rose-400">
            Contradiction
          </span>
          <span className="text-lg font-bold text-rose-900 dark:text-rose-200">
            {summary.contradiction_count}
          </span>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-950/50">
          <span className="block text-[11px] font-medium text-slate-600 dark:text-slate-400">
            Unique Evidence
          </span>
          <span className="text-lg font-bold text-slate-900 dark:text-slate-100">
            {summary.unique_count}
          </span>
        </div>
        <div className="rounded-xl border border-amber-200 bg-amber-50/40 px-3 py-2 dark:border-amber-900/50 dark:bg-amber-950/20">
          <span className="block text-[11px] font-medium text-amber-700 dark:text-amber-400">
            Uncertain
          </span>
          <span className="text-lg font-bold text-amber-900 dark:text-amber-200">
            {summary.uncertain_count}
          </span>
        </div>
      </div>

      {analysis.analysis_note && (
        <div className="mb-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-950/50 dark:text-slate-300">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
          <span>{analysis.analysis_note}</span>
        </div>
      )}

      {claims.length > 0 && (
        <>
          <div className="mb-4 flex flex-wrap gap-1.5 rounded-xl border border-slate-200 bg-slate-50 p-1 text-xs dark:border-slate-800 dark:bg-slate-950">
            {filterTabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setFilter(tab.id)}
                className={`rounded-lg px-2.5 py-1 font-medium transition ${
                  filter === tab.id
                    ? "bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-white"
                    : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {filteredClaims.length === 0 ? (
            <p className="py-3 text-xs text-slate-500 dark:text-slate-400">
              No analyzed claims match this classification filter.
            </p>
          ) : (
            <div className="space-y-3">
              {filteredClaims.map((claim, idx) => (
                <ClaimCard
                  key={`${claim.claim}-${idx}`}
                  item={claim}
                  defaultExpanded={
                    claim.classification === "contradiction" || idx === 0
                  }
                  targetCurrency={targetCurrency}
                  rates={rates}
                />
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
