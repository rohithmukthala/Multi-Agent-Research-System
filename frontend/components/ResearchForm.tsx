"use client";

import { useState } from "react";
import { Search, Loader2 } from "lucide-react";

interface Props {
  onSubmit: (query: string) => void;
  isLoading: boolean;
}

export function ResearchForm({ onSubmit, isLoading }: Props) {
  const [query, setQuery] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = query.trim();
    if (trimmed.length >= 3) onSubmit(trimmed);
  }

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-2xl">
      <div className="relative flex items-center">
        <Search className="absolute left-4 h-5 w-5 text-zinc-500 pointer-events-none" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Enter a research topic…"
          disabled={isLoading}
          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl py-4 pl-12 pr-36 text-zinc-100 placeholder-zinc-600 focus:outline-none focus:ring-2 focus:ring-violet-500 focus:border-transparent transition-all disabled:opacity-50 disabled:cursor-not-allowed"
        />
        <button
          type="submit"
          disabled={isLoading || query.trim().length < 3}
          className="absolute right-2 flex items-center gap-2 bg-violet-600 hover:bg-violet-500 active:bg-violet-700 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-semibold px-5 py-2.5 rounded-lg transition-all"
        >
          {isLoading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Researching
            </>
          ) : (
            "Research"
          )}
        </button>
      </div>
      <p className="mt-2 text-xs text-zinc-600 pl-1">
        Try: &ldquo;The future of quantum computing&rdquo; or &ldquo;Climate change mitigation strategies&rdquo;
      </p>
    </form>
  );
}
