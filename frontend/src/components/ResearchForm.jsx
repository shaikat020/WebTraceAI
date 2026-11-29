import { useState } from "react";
import { AlertTriangle, Globe, Link2, Plus, Search, Send, Trash2 } from "lucide-react";

const EXAMPLE_QUESTIONS = [
  "Compare the annual subscription prices of three hosting providers and tell me which one is the cheapest.",
  "What are the key differences between Python 3.12 and Python 3.13?",
  "Summarize the pricing plans and free tier limits on the provided URLs.",
];

export default function ResearchForm({ health, isSubmitting, isRunning, submitError, onSubmit }) {
  const [question, setQuestion] = useState("");
  const [urls, setUrls] = useState([""]);
  const [maxPages, setMaxPages] = useState(5);

  const handleUrlChange = (index, value) => {
    setUrls((prev) => prev.map((item, i) => (i === index ? value : item)));
  };

  const addUrlField = () => {
    if (urls.length < 10) {
      setUrls((prev) => [...prev, ""]);
    }
  };

  const removeUrlField = (index) => {
    if (urls.length === 1) {
      setUrls([""]);
      return;
    }
    setUrls((prev) => prev.filter((_, i) => i !== index));
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    if (!question.trim() || isSubmitting || isRunning) return;
    const cleanedUrls = urls.map((u) => u.trim()).filter(Boolean);
    onSubmit({
      question: question.trim(),
      urls: cleanedUrls,
      maxPages,
    });
  };

  const hasCustomUrls = urls.some((u) => u.trim().length > 0);
  const geminiMissing = health && !health.gemini_configured;

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      {geminiMissing && (
        <div className="mb-4 flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-800">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <span>
            <strong>GEMINI_API_KEY is not configured.</strong> Add your key to{" "}
            <code className="rounded bg-amber-100 px-1 py-0.5">backend/.env</code> and restart the
            backend before starting a research task.
          </span>
        </div>
      )}
      <form onSubmit={handleFormSubmit} className="space-y-4">
        <div>
          <label
            htmlFor="research-question"
            className="mb-1.5 block text-sm font-semibold text-slate-800"
          >
            Research Question
          </label>
          <textarea
            id="research-question"
            rows={3}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a natural-language question, e.g. Compare annual subscription prices of three hosting providers..."
            className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-slate-900 focus:outline-none focus:ring-1 focus:ring-slate-900"
            required
          />
          <div className="mt-2 flex flex-wrap gap-2">
            {EXAMPLE_QUESTIONS.map((sample) => (
              <button
                key={sample}
                type="button"
                onClick={() => setQuestion(sample)}
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-600 transition hover:border-slate-300 hover:bg-slate-100"
              >
                {sample.length > 68 ? `${sample.slice(0, 68)}...` : sample}
              </button>
            ))}
          </div>
        </div>

        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <label className="flex items-center gap-1.5 text-sm font-semibold text-slate-800">
              <Link2 className="h-4 w-4 text-slate-500" />
              Target URLs <span className="font-normal text-slate-400">(optional)</span>
            </label>
            <button
              type="button"
              onClick={addUrlField}
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
            >
              <Plus className="h-3.5 w-3.5" /> Add URL
            </button>
          </div>

          <div className="space-y-2">
            {urls.map((url, idx) => (
              <div key={idx} className="flex items-center gap-2">
                <input
                  type="url"
                  value={url}
                  onChange={(e) => handleUrlChange(idx, e.target.value)}
                  placeholder="https://example.com/pricing (leave empty for automatic web search)"
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-slate-900 focus:outline-none focus:ring-1 focus:ring-slate-900"
                />
                {(urls.length > 1 || url.trim()) && (
                  <button
                    type="button"
                    onClick={() => removeUrlField(idx)}
                    aria-label="Remove URL"
                    className="rounded-lg border border-slate-200 p-2 text-slate-400 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        {submitError && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
            {submitError}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
          <div className="flex items-center gap-4 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              {hasCustomUrls ? (
                <>
                  <Globe className="h-3.5 w-3.5 text-slate-600" />
                  Mode: User-provided URLs
                </>
              ) : (
                <>
                  <Search className="h-3.5 w-3.5 text-slate-600" />
                  Mode: Automatic web search
                </>
              )}
            </span>

            <label className="inline-flex items-center gap-1.5">
              Max pages:
              <select
                value={maxPages}
                onChange={(e) => setMaxPages(Number(e.target.value))}
                className="rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700"
              >
                {[2, 3, 5, 8, 10].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <button
            type="submit"
            disabled={isSubmitting || isRunning || !question.trim()}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {isSubmitting ? "Starting..." : isRunning ? "Researching..." : "Start Research"}
          </button>
        </div>
      </form>
    </section>
  );
}
