export function SkeletonLoader() {
  return (
    <div className="w-full max-w-3xl space-y-4 animate-pulse">
      <div className="h-7 bg-zinc-800 rounded-lg w-2/3" />
      <div className="h-4 bg-zinc-800 rounded w-full" />
      <div className="h-4 bg-zinc-800 rounded w-5/6" />
      <div className="h-4 bg-zinc-800 rounded w-4/6" />
      <div className="h-6 bg-zinc-800 rounded-lg w-1/2 mt-6" />
      <div className="h-4 bg-zinc-800 rounded w-full" />
      <div className="h-4 bg-zinc-800 rounded w-3/4" />
      <div className="h-6 bg-zinc-800 rounded-lg w-1/3 mt-6" />
      <div className="h-4 bg-zinc-800 rounded w-full" />
      <div className="h-4 bg-zinc-800 rounded w-5/6" />
      <div className="h-4 bg-zinc-800 rounded w-2/3" />
    </div>
  );
}
