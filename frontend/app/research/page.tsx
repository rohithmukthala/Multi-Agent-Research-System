"use client";

import { useState, useCallback } from "react";
import { Brain, AlertCircle, RotateCcw } from "lucide-react";
import { ResearchForm } from "@/components/ResearchForm";
import { AgentTimeline } from "@/components/AgentTimeline";
import { ReportViewer } from "@/components/ReportViewer";
import { SkeletonLoader } from "@/components/SkeletonLoader";
import { startResearch, createResearchStream } from "@/lib/api";
import type { ResearchEvent } from "@/lib/api";

type Phase = "idle" | "streaming" | "complete" | "error";

export default function ResearchPage() {
  const [phase, setPhase] = useState<Phase>("idle");
  const [events, setEvents] = useState<ResearchEvent[]>([]);
  const [report, setReport] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = useCallback(async (query: string) => {
    setPhase("streaming");
    setEvents([]);
    setReport("");
    setError("");

    try {
      const jobId = await startResearch(query);

      createResearchStream(
        jobId,
        (event) => {
          setEvents((prev) => [...prev, event]);
          if (event.step === "complete" && event.report) {
            setReport(event.report);
          }
        },
        (err) => {
          setError(err.message);
          setPhase("error");
        },
        () => {
          setPhase((prev) => (prev === "streaming" ? "complete" : prev));
        }
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start research");
      setPhase("error");
    }
  }, []);

  const isWriterRunning = events.some((e) => e.step === "writer" && e.status === "running");
  const showTimeline = phase !== "idle";

  return (
    <main className="min-h-screen bg-zinc-950 flex flex-col items-center px-4 py-16">
      {/* header */}
      <header className="mb-10 text-center">
        <div className="inline-flex items-center justify-center gap-3 mb-3">
          <div className="p-2 rounded-xl bg-violet-500/10 border border-violet-500/20">
            <Brain className="h-6 w-6 text-violet-400" />
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-zinc-100">Research Agent</h1>
        </div>
        <p className="text-sm text-zinc-500 max-w-sm">
          Multi-agent AI: a Planner, Researcher, and Writer work together to produce a deep-dive report.
        </p>
      </header>

      {/* search form */}
      <ResearchForm onSubmit={handleSubmit} isLoading={phase === "streaming"} />

      {/* results area */}
      {showTimeline && (
        <div className="mt-14 w-full flex flex-col items-center gap-10">
          {/* agent timeline stepper */}
          <div className="w-full max-w-xl bg-zinc-900/60 border border-zinc-800 rounded-2xl p-6">
            <p className="text-xs font-semibold uppercase tracking-widest text-zinc-600 mb-5">
              Agent Pipeline
            </p>
            <AgentTimeline events={events} />
          </div>

          {/* skeleton while writer is running */}
          {isWriterRunning && (
            <div className="w-full max-w-3xl bg-zinc-900/60 border border-zinc-800 rounded-2xl p-6">
              <p className="text-xs font-semibold uppercase tracking-widest text-zinc-600 mb-5">
                Generating Report…
              </p>
              <SkeletonLoader />
            </div>
          )}

          {/* completed report */}
          {phase === "complete" && report && <ReportViewer report={report} />}

          {/* error state */}
          {phase === "error" && (
            <div className="w-full max-w-xl flex flex-col gap-4">
              <div className="flex items-start gap-3 bg-red-950/40 border border-red-900/60 rounded-xl px-5 py-4">
                <AlertCircle className="h-5 w-5 text-red-400 shrink-0 mt-0.5" />
                <p className="text-sm text-red-300">{error}</p>
              </div>
              <button
                onClick={() => setPhase("idle")}
                className="self-start flex items-center gap-2 text-sm text-zinc-400 hover:text-zinc-200 transition-colors"
              >
                <RotateCcw className="h-4 w-4" />
                Try again
              </button>
            </div>
          )}
        </div>
      )}
    </main>
  );
}
