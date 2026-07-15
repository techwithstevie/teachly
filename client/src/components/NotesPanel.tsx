import type { Slide } from "../types/lecture";

interface NotesPanelProps {
  slide: Slide | null;
}

export default function NotesPanel({ slide }: NotesPanelProps) {
  if (!slide) return null;
  return (
    <div className="notes-panel">
      <h3>Speaker Notes</h3>
      <p>{slide.speaker_notes}</p>
    </div>
  );
}
