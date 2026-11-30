import { useState } from "react";
import { ExternalLink, Loader2, MessageSquarePlus, Quote, Send } from "lucide-react";
import { extractApiError } from "../services/api";
import BackendStatusCard from "./BackendStatusCard";
import PriceAnnotatedText from "./PriceAnnotatedText";

export default function FollowUpChat({
  task,
  health,
  healthError,
  checkingHealth,
  onRetryHealth,
  onAskFollowUp,
  targetCurrency,
  rates,
}) {
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  if (!task || task.status !== "completed") return null;

  const followUps = task.follow_ups || [];
  const backendOffline = Boolean(healthError) && !health && !checkingHealth;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!question.trim() || sending || backendOffline) return;
    setError("");
    setSending(true);
    try {
      await onAskFollowUp(task.task_id, question.trim());
      setQuestion("");
    } catch (err) {
      setError(extractApiError(err, "Could not answer follow-up question."));
    } finally {
      setSending(false);
    }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex items-center justify-between gap-2 border-b border-slate-100 pb-3 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <MessageSquarePlus className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Follow-Up Research Chat
            </h2>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Ask follow-up questions grounded strictly in this session's verified evidence.
            </p>
          </div>
        </div>
      </div>

      {followUps.length > 0 && (
        <div className="mb-4 space-y-3">
          {followUps.map((msg, idx) => (
            <div
              key={`${msg.created_at}-${idx}`}
              className={`rounded-xl border p-3.5 text-sm ${
                msg.role === "user"
                  ? "ml-6 border-indigo-200 bg-indigo-50/70 text-indigo-950 dark:border-indigo-900/60 dark:bg-indigo-950/30 dark:text-indigo-100"
                  : "mr-4 border-slate-200 bg-slate-50/80 text-slate-800 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-200"
              }`}
            >
              <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                {msg.role === "user" ? "You" : "WebTrace AI"}
              </div>
              <p className="whitespace-pre-line text-xs leading-relaxed">
                <PriceAnnotatedText
                  text={msg.content}
                  targetCurrency={targetCurrency}
                  rates={rates}
                />
              </p>

              {msg.citations?.length > 0 && (
                <div className="mt-2.5 space-y-1.5 border-t border-slate-200/80 pt-2 dark:border-slate-800">
                  {msg.citations.map((cit, cIdx) => (
                    <div
                      key={`${cit.evidence_id}-${cIdx}`}
                      className="flex items-start gap-1.5 text-[11px] text-slate-600 dark:text-slate-400"
                    >
                      <Quote className="mt-0.5 h-3 w-3 shrink-0 text-slate-400" />
                      <div className="min-w-0 flex-1">
                        <span className="italic">"{cit.quote}"</span>{" "}
                        <a
                          href={cit.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-0.5 font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                        >
                          [{cit.source_title || cit.source_url}]
                          <ExternalLink className="h-2.5 w-2.5" />
                        </a>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <BackendStatusCard
        variant="banner"
        health={health}
        healthError={healthError}
        checkingHealth={checkingHealth}
        onRetry={onRetryHealth}
        maintenanceMessage="Follow-up chat is paused while the backend is under maintenance."
      />

      {error && (
        <div className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a follow-up question about these findings..."
          minLength={2}
          required
          className="flex-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
        />
        <button
          type="submit"
          disabled={backendOffline || sending || !question.trim()}
          className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {sending ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Asking...
            </>
          ) : (
            <>
              <Send className="h-3.5 w-3.5" />
              Ask
            </>
          )}
        </button>
      </form>
    </section>
  );
}
