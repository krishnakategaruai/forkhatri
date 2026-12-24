import { ViewTransition } from "react";

/**
 * Each page flows into the next: sideways between the main tabs and into a person's page, a soft rise otherwise.
 * The browser animates pictures of the pages, so nothing here can trap the call room's full-screen view.
 */
export default function Template({ children }: { children: React.ReactNode }) {
  return (
    <ViewTransition enter={MOVES} exit={MOVES} default="none">
      <div className="page-enter">{children}</div>
    </ViewTransition>
  );
}
const MOVES = { forward: "go-forward", back: "go-back", default: "go" };
