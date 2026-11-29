import { AlertTriangle, FileText, GitCompareArrows } from "lucide-react";

function renderInline(text) {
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
          className="font-medium text-blue-600 underline decoration-blue-300 underline-offset-2 hover:text-blue-800"
        >
          {linkMatch[1]}
        </a>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={idx} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code key={idx} className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-800">
          {part.slice(1, -1)}
        </code>
      );
    }
    return part;
  });
}

function SimpleMarkdown({ content }) {
  const lines = content.split(/\r?\n/);
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i].trimEnd();
    if (!line.trim()) {
      i += 1;
      continue;
    }

    // Markdown table detection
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
        <div key={`table-${i}`} className="my-3 overflow-x-auto rounded-lg border border-slate-200">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50">
              <tr>
                {headerCells.map((cell, cIdx) => (
                  <th key={cIdx} className="px-3.5 py-2 font-semibold text-slate-700">
                    {renderInline(cell)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {rows.map((row, rIdx) => (
                <tr key={rIdx}>
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} className="px-3.5 py-2 text-slate-700">
                      {renderInline(cell)}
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

    // Headings
    const headingMatch = line.match(/^(#{1,3})\s+(.*)$/);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const cls =
        level === 1
          ? "mt-3 mb-1.5 text-lg font-bold text-slate-900"
          : level === 2
          ? "mt-3 mb-1 text-base font-semibold text-slate-900"
          : "mt-2 mb-1 text-sm font-semibold text-slate-800";
      blocks.push(
        <h3 key={`h-${i}`} className={cls}>
          {renderInline(headingMatch[2])}
        </h3>
      );
      i += 1;
      continue;
    }

    // Bullet list
    if (/^[-*]\s+/.test(line.trim())) {
      const items = [];
      while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*]\s+/, ""));
        i += 1;
      }
      blocks.push(
        <ul key={`ul-${i}`} className="my-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ul>
      );
      continue;
    }

    // Ordered list
    if (/^\d+\.\s+/.test(line.trim())) {
      const items = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ""));
        i += 1;
      }
      blocks.push(
        <ol key={`ol-${i}`} className="my-2 list-decimal space-y-1 pl-5 text-sm text-slate-700">
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ol>
      );
      continue;
    }

    blocks.push(
      <p key={`p-${i}`} className="my-2 text-sm leading-relaxed text-slate-700">
        {renderInline(line)}
      </p>
    );
    i += 1;
  }

  return <div>{blocks}</div>;
}

export default function AnswerPanel({ task }) {
  if (!task || !task.answer) return null;

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3 flex items-center gap-2 border-b border-slate-100 pb-3">
        <FileText className="h-5 w-5 text-slate-700" />
        <h2 className="text-base font-semibold text-slate-900">Verified Research Answer</h2>
      </div>

      {task.conflicts?.length > 0 && (
        <div className="mb-4 rounded-lg border border-amber-300 bg-amber-50 p-3.5 text-sm text-amber-900">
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
        <div className="mb-4 rounded-lg border border-amber-200 bg-amber-50/70 p-3.5 text-sm text-amber-800">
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

      <SimpleMarkdown content={task.answer} />
    </section>
  );
}
