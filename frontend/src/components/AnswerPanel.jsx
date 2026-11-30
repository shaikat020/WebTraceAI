import { useState } from "react";
import { AlertTriangle, Check, Copy, Download, FileCode2, FileText, GitCompareArrows, Printer, ShieldCheck } from "lucide-react";
import { buildAuditReportHtml, buildAuditReportMarkdown } from "../utils/exportReport";
import PriceAnnotatedText from "./PriceAnnotatedText";

function renderInline(text, targetCurrency, rates) {
  const tokenRegex = /(\[[^\]]+\]\(https?:\/\/[^)\s]+\)|\*\*[^*]+\*\*|`[^`]+`)/g;
  const parts = text.split(tokenRegex);

  return parts.map((part, idx) => {
    const linkMatch = part.match(/^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/);
    if (linkMatch) {
      return (
        <a
          key={idx}
          href={linkMatch[2]}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center rounded bg-indigo-50 px-1.5 py-0.5 text-xs font-medium text-indigo-700 underline decoration-indigo-300 underline-offset-2 transition hover:bg-indigo-100 dark:bg-indigo-950/60 dark:text-indigo-300 dark:decoration-indigo-700 dark:hover:bg-indigo-900/60"
        >
          {linkMatch[1]}
        </a>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={idx} className="font-semibold text-slate-900 dark:text-white">
          <PriceAnnotatedText text={part.slice(2, -2)} targetCurrency={targetCurrency} rates={rates} />
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={idx}
          className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-800 dark:bg-slate-800 dark:text-slate-200"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <PriceAnnotatedText key={idx} text={part} targetCurrency={targetCurrency} rates={rates} />;
  });
}

function SimpleMarkdown({ content, targetCurrency, rates }) {
  const lines = content.split(/\r?\n/);
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i].trimEnd();
    if (!line.trim()) {
      i += 1;
      continue;
    }

    if (line.trim().startsWith("|") && i + 1 < lines.length && lines[i + 1].includes("---")) {
      const headerCells = line
        .split("|")
        .map((c) => c.trim())
        .filter(Boolean);
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        rows.push(
          lines[i]
            .split("|")
            .map((c) => c.trim())
            .filter(Boolean)
        );
        i += 1;
      }
      blocks.push(
        <div
          key={`table-${i}`}
          className="my-4 overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800"
        >
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800">
            <thead className="bg-slate-50 dark:bg-slate-950/70">
              <tr>
                {headerCells.map((cell, cIdx) => (
                  <th
                    key={cIdx}
                    className="px-4 py-2.5 text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
                  >
                    {renderInline(cell, targetCurrency, rates)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white dark:divide-slate-800/80 dark:bg-slate-900">
              {rows.map((row, rIdx) => (
                <tr key={rIdx} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} className="px-4 py-2.5 text-slate-700 dark:text-slate-300">
                      {renderInline(cell, targetCurrency, rates)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    const headingMatch = line.match(/^(#{1,3})\s+(.*)$/);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const cls =
        level === 1
          ? "mt-4 mb-2 text-lg font-bold text-slate-900 dark:text-white"
          : level === 2
          ? "mt-4 mb-1.5 text-base font-semibold text-slate-900 dark:text-white"
          : "mt-3 mb-1 text-sm font-semibold text-slate-800 dark:text-slate-100";
      blocks.push(
        <h3 key={`h-${i}`} className={cls}>
          {renderInline(headingMatch[2], targetCurrency, rates)}
        </h3>
      );
      i += 1;
      continue;
    }

    if (/^[-*]\s+/.test(line.trim())) {
      const items = [];
      while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*]\s+/, ""));
        i += 1;
      }
      blocks.push(
        <ul
          key={`ul-${i}`}
          className="my-2.5 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-slate-700 dark:text-slate-300"
        >
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item, targetCurrency, rates)}</li>
          ))}
        </ul>
      );
      continue;
    }

    if (/^\d+\.\s+/.test(line.trim())) {
      const items = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ""));
        i += 1;
      }
      blocks.push(
        <ol
          key={`ol-${i}`}
          className="my-2.5 list-decimal space-y-1.5 pl-5 text-sm leading-relaxed text-slate-700 dark:text-slate-300"
        >
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item, targetCurrency, rates)}</li>
          ))}
        </ol>
      );
      continue;
    }

    blocks.push(
      <p key={`p-${i}`} className="my-2.5 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
        {renderInline(line, targetCurrency, rates)}
      </p>
    );
    i += 1;
  }

  return <div>{blocks}</div>;
}

export default function AnswerPanel({ task, targetCurrency, rates }) {
  const [copied, setCopied] = useState(false);

  if (!task || !task.answer) return null;

  const evidenceList = task.evidence || [];
  const sourcesList = task.sources || [];
  const totalEvidence = evidenceList.length;
  const verifiedCount = evidenceList.filter((e) => e.verified).length;
  const trustScore = totalEvidence > 0 ? Math.round((verifiedCount / totalEvidence) * 100) : 0;
  const visitedCount = sourcesList.filter((s) => s.status === "visited").length;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(task.answer);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Ignore clipboard permission errors
    }
  };

  const handleExportReport = () => {
    const markdown = buildAuditReportMarkdown(task);
    const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `webtrace-report-${task.task_id}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleExportHtml = () => {
    const html = buildAuditReportHtml(task, false);
    const blob = new Blob([html], { type: "text/html;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `webtrace-report-${task.task_id}.html`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleExportPdf = () => {
    const html = buildAuditReportHtml(task, true);
    const printWin = window.open("", "_blank");
    if (!printWin) return;
    printWin.document.open();
    printWin.document.write(html);
    printWin.document.close();
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3.5 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <FileText className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Verified Research Answer
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {totalEvidence > 0 && (
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                trustScore === 100
                  ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                  : "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300"
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              {trustScore}% Trust ({verifiedCount}/{totalEvidence})
            </span>
          )}
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
            {visitedCount} source{visitedCount === 1 ? "" : "s"}
          </span>
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
          >
            {copied ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                Copied
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                Copy
              </>
            )}
          </button>
          <button
            type="button"
            onClick={handleExportReport}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 transition hover:bg-indigo-100 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300 dark:hover:bg-indigo-900/60"
          >
            <Download className="h-3.5 w-3.5" />
            .md
          </button>
          <button
            type="button"
            onClick={handleExportHtml}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 transition hover:bg-indigo-100 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300 dark:hover:bg-indigo-900/60"
          >
            <FileCode2 className="h-3.5 w-3.5" />
            .html
          </button>
          <button
            type="button"
            onClick={handleExportPdf}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 transition hover:bg-indigo-100 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300 dark:hover:bg-indigo-900/60"
          >
            <Printer className="h-3.5 w-3.5" />
            PDF
          </button>
        </div>
      </div>

      {task.conflicts?.length > 0 && (
        <div className="mb-4 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-sm text-amber-900 dark:border-amber-800/70 dark:bg-amber-950/40 dark:text-amber-200">
          <div className="mb-1 flex items-center gap-1.5 font-semibold">
            <GitCompareArrows className="h-4 w-4" />
            Conflicting Information Detected
          </div>
          <ul className="list-disc space-y-1 pl-5 text-xs">
            {task.conflicts.map((conflict, idx) => (
              <li key={idx}>{conflict}</li>
            ))}
          </ul>
        </div>
      )}

      {task.unverified_warnings?.length > 0 && (
        <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-sm text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-300">
          <div className="mb-1 flex items-center gap-1.5 font-semibold">
            <AlertTriangle className="h-4 w-4" />
            Verification Warnings
          </div>
          <ul className="list-disc space-y-1 pl-5 text-xs">
            {task.unverified_warnings.map((warning, idx) => (
              <li key={idx}>{warning}</li>
            ))}
          </ul>
        </div>
      )}

      <SimpleMarkdown content={task.answer} targetCurrency={targetCurrency} rates={rates} />
    </section>
  );
}
