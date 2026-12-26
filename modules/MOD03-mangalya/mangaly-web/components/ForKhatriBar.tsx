// The same bar in all four parts of ForKhatri (owner, 26 Dec 2026: opening Mangalya felt like leaving for another
// app). It says where you are, and one tap goes home or to another part. Each part keeps its own copy.
// A real build that was not told the address uses its own site ("/"), never a developer's machine.
const HOME = (process.env.NEXT_PUBLIC_FORKHATRI_ENTRANCE_URL ?? (process.env.NODE_ENV === "production" ? "" : "http://localhost:3100")).replace(/\/+$/, "");
const PARTS = [
  ["mangaly", "Mangalya", 3000],
  ["milavn", "Milavn", 3001],
  ["vyapar", "Vyapar", 3011],
  ["counsel", "Counsel", 3014],
] as const;
// On the hosted site every part lives under the one address; on a developer's machine each has its own port.
const href = (key: string, port: number) => (HOME.includes("localhost") ? `http://localhost:${port}` : `${HOME}/${key}`);

export default function ForKhatriBar() {
  return (
    <nav className="fkbar" aria-label="ForKhatri">
      <a className="fkbar__home" href={`${HOME}/`}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={`${HOME}/assets/logo-forkhatri.png`} alt="" width={28} height={28} />For<b>Khatri</b>
      </a>
      {PARTS.map(([key, name, port]) => (
        <a key={key} href={href(key, port)} data-part={key} aria-current={key === "mangaly" ? "page" : undefined}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`${HOME}/assets/logo-${key}.png`} alt="" width={20} height={20} />{name}
        </a>
      ))}
    </nav>
  );
}
