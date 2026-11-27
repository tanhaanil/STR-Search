"use client";
export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return <main className="p-8"><h1 className="text-xl font-bold">Something went wrong</h1><p className="my-3 text-mute">Try again or reload the workspace.</p><button className="rounded-md bg-moss px-4 py-2 text-white" onClick={reset}>Try again</button></main>;
}
