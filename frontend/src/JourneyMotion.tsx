import { useEffect, useRef } from "react";
import {
  ScanText,
  LibraryBig,
  Compass,
  Route,
  Check,
  MountainSnow,
} from "lucide-react";
const nodes = [
  [ScanText, "Profile parser", "Identify your skills and goals"],
  [LibraryBig, "Reference search", "Match study material to your role"],
  [Compass, "Career coach", "Prioritize skills to practice"],
  [Route, "Curriculum builder", "Schedule milestones and projects"],
] as const;
export default function JourneyMotion({
  count,
  role,
  cancel,
}: {
  count: number;
  role: string;
  cancel: () => void;
}) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = box.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      className="journey"
      ref={box}
      aria-labelledby="journeyTitle"
      onCancel={cancel}
    >
      <div className="summit">
        <MountainSnow size={25} /> <span>{role}</span>
      </div>
      <div className="journeyInner">
        <h2 id="journeyTitle" role="status">
          {count === 4 ? "Your roadmap is ready" : "Building your roadmap"}
        </h2>
        <div
          className="track"
          role="progressbar"
          aria-label="Roadmap stages"
          aria-valuenow={count}
          aria-valuemin={0}
          aria-valuemax={4}
        >
          <div className="trail">
            <i style={{ height: Math.min(100, (count * 100) / 3) + "%" }} />
          </div>
          {nodes.map(([Icon, title, sub], i) => (
            <div
              className={
                "station " +
                (count > i ? "passed" : count === i ? "active" : "")
              }
              key={title}
            >
              <span>{count > i ? <Check /> : <Icon />}</span>
              <div>
                <strong>{title}</strong>
                <small>{sub}</small>
              </div>
            </div>
          ))}
        </div>
        <div className="row">
          <span aria-live="polite">
            {count === 4
              ? "Opening your plan…"
              : count + " of 4 stages complete"}
          </span>
          {count < 4 && (
            <button type="button" className="text" onClick={cancel}>
              Cancel
            </button>
          )}
        </div>
      </div>
    </dialog>
  );
}
