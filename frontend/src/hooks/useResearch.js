import { useCallback, useEffect, useRef, useState } from "react";
import {
  assignTaskCollection,
  createCollection,
  deleteCollection,
  deleteResearchTask,
  extractApiError,
  getHealth,
  getResearchEventsUrl,
  getResearchTask,
  listCollections,
  listResearchHistory,
  sendFollowUp,
  startResearch,
} from "../services/api";

export function useResearch(userId) {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");
  const [checkingHealth, setCheckingHealth] = useState(true);
  const [history, setHistory] = useState([]);
  const [collections, setCollections] = useState([]);
  const [selectedCollectionFilter, setSelectedCollectionFilter] = useState("ALL");
  const [activeTask, setActiveTask] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");

  const eventSourceRef = useRef(null);
  const pollTimerRef = useRef(null);
  const healthRetryRef = useRef(null);

  const stopLiveUpdates = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const refreshHealthAndHistory = useCallback(async (attempt = 0) => {
    if (healthRetryRef.current) {
      clearTimeout(healthRetryRef.current);
      healthRetryRef.current = null;
    }
    if (attempt === 0) {
      setCheckingHealth(true);
    }
    try {
      const healthData = await getHealth();
      setHealth(healthData);
      setHealthError("");
      setCheckingHealth(false);
    } catch (err) {
      setHealth(null);
      const isInitialRetry = attempt === 0;
      if (!isInitialRetry) {
        setHealthError(
          extractApiError(err, "Backend is currently under maintenance.")
        );
        setCheckingHealth(false);
      }
      // Retry quickly once during cold start, then keep checking every 12s until Render recovers
      healthRetryRef.current = setTimeout(
        () => {
          refreshHealthAndHistory(attempt + 1);
        },
        isInitialRetry ? 6000 : 12000
      );
    }

    if (!userId) {
      setHistory([]);
      setCollections([]);
      return;
    }

    try {
      const [historyData, collectionsData] = await Promise.all([
        listResearchHistory(25),
        listCollections(),
      ]);
      setHistory(historyData);
      setCollections(collectionsData);
    } catch {
      setHistory([]);
      setCollections([]);
    }
  }, [userId]);

  useEffect(() => {
    stopLiveUpdates();
    setActiveTask(null);
    setSelectedCollectionFilter("ALL");
    setSubmitError("");
    refreshHealthAndHistory(0);
    return () => {
      stopLiveUpdates();
      if (healthRetryRef.current) {
        clearTimeout(healthRetryRef.current);
        healthRetryRef.current = null;
      }
    };
  }, [userId, refreshHealthAndHistory, stopLiveUpdates]);

  const startPollingFallback = useCallback(
    (taskId) => {
      if (pollTimerRef.current) return;
      pollTimerRef.current = setInterval(async () => {
        try {
          const updated = await getResearchTask(taskId);
          setActiveTask(updated);
          if (updated.status === "completed" || updated.status === "failed") {
            stopLiveUpdates();
            const historyData = await listResearchHistory(25);
            setHistory(historyData);
          }
        } catch {
          // Keep polling quietly on transient hiccup
        }
      }, 1500);
    },
    [stopLiveUpdates]
  );

  const subscribeToTask = useCallback(
    (taskId) => {
      stopLiveUpdates();

      const source = new EventSource(getResearchEventsUrl(taskId));
      eventSourceRef.current = source;

      source.addEventListener("progress", (event) => {
        try {
          const progressItem = JSON.parse(event.data);
          setActiveTask((prev) => {
            if (!prev || prev.task_id !== taskId) return prev;
            const prevProgress = prev.progress || [];
            const exists = prevProgress.some(
              (p) => p.timestamp === progressItem.timestamp && p.message === progressItem.message
            );
            if (exists) return prev;
            return {
              ...prev,
              status: prev.status === "pending" ? "running" : prev.status,
              progress: [...prevProgress, progressItem],
            };
          });
        } catch {
          // Ignore malformed event chunk
        }
      });

      source.addEventListener("done", async (event) => {
        try {
          const completedTask = JSON.parse(event.data);
          setActiveTask(completedTask);
        } finally {
          stopLiveUpdates();
          try {
            const historyData = await listResearchHistory(25);
            setHistory(historyData);
          } catch {
            // Non-fatal history refresh failure
          }
        }
      });

      source.onerror = () => {
        source.close();
        eventSourceRef.current = null;
        startPollingFallback(taskId);
      };
    },
    [startPollingFallback, stopLiveUpdates]
  );

  const launchResearch = useCallback(
    async ({ question, urls, maxPages, collectionId }) => {
      setIsSubmitting(true);
      setSubmitError("");
      try {
        const task = await startResearch({
          question,
          urls,
          max_pages: maxPages || null,
          collection_id: collectionId || null,
        });
        setActiveTask(task);
        setHistory((prev) => [task, ...prev.filter((t) => t.task_id !== task.task_id)]);
        subscribeToTask(task.task_id);
        return task;
      } catch (err) {
        setSubmitError(extractApiError(err, "Failed to start research task."));
        return null;
      } finally {
        setIsSubmitting(false);
      }
    },
    [subscribeToTask]
  );

  const selectTask = useCallback(
    async (task) => {
      stopLiveUpdates();
      setSubmitError("");
      try {
        const fresh = await getResearchTask(task.task_id);
        setActiveTask(fresh);
        if (fresh.status === "pending" || fresh.status === "running") {
          subscribeToTask(fresh.task_id);
        }
      } catch {
        setActiveTask(task);
      }
    },
    [stopLiveUpdates, subscribeToTask]
  );

  const startNewResearch = useCallback(() => {
    stopLiveUpdates();
    setSubmitError("");
    setActiveTask(null);
  }, [stopLiveUpdates]);

  const removeTask = useCallback(
    async (taskId) => {
      try {
        await deleteResearchTask(taskId);
        setHistory((prev) => prev.filter((item) => item.task_id !== taskId));
        setActiveTask((prev) => {
          if (prev?.task_id === taskId) {
            stopLiveUpdates();
            return null;
          }
          return prev;
        });
      } catch {
        // Non-fatal delete error
      }
    },
    [stopLiveUpdates]
  );

  const addCollection = useCallback(async (name, description = "") => {
    const created = await createCollection({ name, description });
    setCollections((prev) => [created, ...prev]);
    return created;
  }, []);

  const removeCollection = useCallback(async (collectionId) => {
    await deleteCollection(collectionId);
    setCollections((prev) => prev.filter((c) => c.collection_id !== collectionId));
    setHistory((prev) =>
      prev.map((t) => (t.collection_id === collectionId ? { ...t, collection_id: null } : t))
    );
    setActiveTask((prev) =>
      prev?.collection_id === collectionId ? { ...prev, collection_id: null } : prev
    );
    setSelectedCollectionFilter((prev) => (prev === collectionId ? "ALL" : prev));
  }, []);

  const moveTaskToCollection = useCallback(async (taskId, collectionId) => {
    const updated = await assignTaskCollection(taskId, collectionId);
    setActiveTask((prev) => (prev?.task_id === taskId ? updated : prev));
    setHistory((prev) => prev.map((t) => (t.task_id === taskId ? updated : t)));
    return updated;
  }, []);

  const askFollowUp = useCallback(async (taskId, question) => {
    const updated = await sendFollowUp(taskId, question);
    setActiveTask(updated);
    setHistory((prev) => prev.map((t) => (t.task_id === taskId ? updated : t)));
    return updated;
  }, []);

  return {
    health,
    healthError,
    checkingHealth,
    history,
    collections,
    selectedCollectionFilter,
    setSelectedCollectionFilter,
    activeTask,
    isSubmitting,
    submitError,
    launchResearch,
    selectTask,
    startNewResearch,
    removeTask,
    addCollection,
    removeCollection,
    moveTaskToCollection,
    askFollowUp,
    refreshHealthAndHistory,
  };
}
