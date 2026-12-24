/** Each page fades in as it opens. Opacity only: a transform here would trap the call room's full-screen view. */
export default function Template({ children }: { children: React.ReactNode }) {
  return <div className="page-enter">{children}</div>;
}
