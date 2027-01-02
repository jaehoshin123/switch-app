import { notFound } from "next/navigation";
import { MistakesScreen } from "@/components/ResultScreen";
import { TRACKS } from "@/components/tracks";
import type { Track } from "@/domain/types";

export default async function Page({ params }: { params: Promise<{ track: string }> }) {
  const { track } = await params;
  if (!Object.hasOwn(TRACKS, track)) notFound();
  return <MistakesScreen track={track as Track} />;
}
