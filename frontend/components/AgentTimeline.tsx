"use client";

import { CheckCircle2, Circle, Loader2, AlertCircle } from "lucide-react";
import { clsx } from "clsx";
import type { ResearchEvent } from "@/lib/api";

type StepId = "planner" | "researcher" | "writer";
type StepStatus = "pending" | "running" | "complete" | "error";

const STEPS: { id: StepId; label: string; description: string }[] = [
  { id: "planner", label: "Planner", description: "Break query into sub-topics" },
  { id: "researcher", label: "Researcher", description: "Gather data from the web" },
  { id: "writer", label: "Writer", description: "Synthesize final report" },
];

interface Props {
  events: ResearchEvent[];
}

export function AgentTimeline({ events }: Props) {
  function getStatus(id: StepId): StepStatus {
    const stepEvents = events.filter((e) => e.step === id);
    if (!stepEvents.length) return "pending";
    const last = stepEvents[stepEvents.length - 1];
    if (last.status === "complete") return "complete";
    if (last.status === "error") return "error";
    return "running";
  }

  function getLatestMessage(id: StepId): string | null {
    const stepEvents = events.filter((e) => e.step === id);
    return stepEvents.length ? stepEvents[stepEvents.length - 1].message : null;
  }

  function getSubTopics(): string[] {
    const e = events.find((ev) => ev.step === "planner" && ev.data?.sub_topics);
    return (e?.data?.sub_topics as string[]) ?? [];
  }

  function getResearchProgress(): { topic: string; done: boolean }[] {
    return getSubTopics().map((topic) => ({
      topic,
      done: events.some((e) => e.step === "researcher" && e.status === "found" && e.data?.topic === topic),
    }));
  }

  const subTopics = getSubTopics();
  const researchProgress = getResearchProgress();

  return (
    <div className="w-full max-w-xl">
      {STEPS.map((step, i) => {
        const status = getStatus(step.id);
        const message = getLatestMessage(step.id);
        const isLast = i === STEPS.length - 1;

        return (
          <div key={step.id} className="flex gap-4">
            {/* connector column */}
            <div className="flex flex-col items-center pt-0.5">
              <StepIcon status={status} />
              {!isLast && (
                <div
                  className={clsx(
                    "w-px flex-1 mt-1 min-h-[2rem]",
                    status === "complete" ? "bg-violet-600" : "bg-zinc-800"
                  )}
                />
              )}
            </div>

            {/* content column */}
            <div className="flex-1 pb-6">
              <div className="flex items-center gap-2">
                <span
                  className={clsx("text-sm font-semibold", {
                    "text-zinc-600": status === "pending",
                    "text-violet-300": status === "running",
                    "text-green-400": status === "complete",
                    "text-red-400": status === "error",
                  })}
                >
                  {step.label}
                </span>
                {status === "pending" && (
                  <span className="text-xs text-zinc-700">{step.description}</span>
                )}
              </div>

              {message && status !== "pending" && (
                <p className="mt-0.5 text-xs text-zinc-500">{message}</p>
              )}

              {/* planner sub-topics */}
              {step.id === "planner" && status === "complete" && subTopics.length > 0 && (
                <ul className="mt-2 space-y-1">
                  {subTopics.map((t, idx) => (
                    <li key={idx} className="flex items-center gap-1.5 text-xs text-zinc-400">
                      <span className="text-violet-500">›</span>
                      {t}
                    </li>
                  ))}
                </ul>
              )}

              {/* researcher per-topic progress */}
              {step.id === "researcher" && status !== "pending" && researchProgress.length > 0 && (
                <ul className="mt-2 space-y-1.5">
                  {researchProgress.map(({ topic, done }, idx) => (
                    <li key={idx} className="flex items-center gap-1.5 text-xs">
                      {done ? (
                        <CheckCircle2 className="h-3 w-3 text-green-400 shrink-0" />
                      ) : (
                        <Loader2 className="h-3 w-3 text-violet-400 animate-spin shrink-0" />
                      )}
                      <span className={done ? "text-zinc-500" : "text-zinc-300"}>{topic}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function StepIcon({ status }: { status: StepStatus }) {
  const base = "h-5 w-5 shrink-0";
  if (status === "complete") return <CheckCircle2 className={clsx(base, "text-green-400")} />;
  if (status === "running") return <Loader2 className={clsx(base, "text-violet-400 animate-spin")} />;
  if (status === "error") return <AlertCircle className={clsx(base, "text-red-400")} />;
  return <Circle className={clsx(base, "text-zinc-700")} />;
}
