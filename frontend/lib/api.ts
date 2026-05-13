const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface ResearchEvent {
  step: "start" | "planner" | "researcher" | "writer" | "complete" | "error" | "done";
  status?: "running" | "searching" | "found" | "complete" | "error";
  message: string;
  data?: {
    sub_topics?: string[];
    topic?: string;
    index?: number;
    total?: number;
    word_count?: number;
    [key: string]: unknown;
  };
  report?: string;
}

export async function startResearch(query: string): Promise<string> {
  const res = await fetch(`${API_URL}/api/research`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Unknown server error" }));
    throw new Error(String(err.detail ?? "Failed to start research"));
  }

  const data = await res.json();
  return data.job_id as string;
}

export function createResearchStream(
  jobId: string,
  onEvent: (event: ResearchEvent) => void,
  onError: (error: Error) => void,
  onDone: () => void
): () => void {
  const url = `${API_URL}/api/research/stream?job_id=${encodeURIComponent(jobId)}`;
  const source = new EventSource(url);

  source.addEventListener("update", (e: MessageEvent) => {
    try {
      onEvent(JSON.parse(e.data) as ResearchEvent);
    } catch {
      onError(new Error("Failed to parse stream event"));
    }
  });

  source.addEventListener("done", () => {
    source.close();
    onDone();
  });

  source.addEventListener("error", () => {
    source.close();
    onError(new Error("Stream connection lost — please try again."));
  });

  return () => source.close();
}
