import { ViewTransition } from "react";

/** One page gives way to the next with a short, soft rise. The menu stays still; nothing waits for it. */
export default function Template({ children }: { children: React.ReactNode }) {
  return (
    <ViewTransition enter="page" exit="page" default="none">
      {children}
    </ViewTransition>
  );
}
