import Link from "next/link";

/** One line of money: what it was, where it stands, how much. Used by earnings and transactions. */
export function MoneyRow({ href, title, sub, state, amount, note }: { href?: string; title: React.ReactNode; sub: React.ReactNode; state?: React.ReactNode; amount: string; note?: React.ReactNode }) {
  const body = (
    <>
      <div className="mrow-what"><div className="mrow-title">{title}</div><div className="tiny muted">{sub}</div></div>
      <div className="mrow-state">{state}</div>
      <div className="mrow-money"><div className="mrow-amount num">{amount}</div>{note && <div className="tiny muted num">{note}</div>}</div>
    </>
  );
  return href ? <Link href={href} className="mrow">{body}</Link> : <div className="mrow">{body}</div>;
}
