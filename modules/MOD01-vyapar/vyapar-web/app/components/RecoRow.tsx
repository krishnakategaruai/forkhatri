"use client";

// One suggested post or profile as a row: the same icon tile as its card, the
// name, the facts, and in green why it is here. Used for "Similar posts",
// "Similar profiles" and "Profiles that match", which were plain text cards.
import type { ReactNode } from "react";
import Link from "next/link";
import { BadgeCheck, Check, ChevronRight, type LucideIcon } from "lucide-react";
import { TradeArt } from "@/app/components/art/Scene";
import type { IconArt } from "@/app/components/discover/trades";
import { Reveal } from "@/app/components/Motion";
import { Morph } from "@/app/components/Screen";

export default function RecoRow({ href, index, morphName, icon: Icon, art, family, title, verified, facts, highlight, why, children }: {
  href: string;
  index: number;
  morphName: string;
  icon: LucideIcon;
  art?: IconArt;
  family: string;
  title: string;
  /** The verified label, when verified. */
  verified?: string | false;
  facts: (string | null | undefined | false)[];
  /** Pay, in the pay colour. */
  highlight?: string | null;
  why?: string | null;
  children?: ReactNode;
}) {
  return (
    <Reveal index={index} className="vy-reco-cell">
      <Link href={href} className="vy-act-row vy-reco-row" transitionTypes={["vy-forward"]}>
        <span className={`vy-trade-tile vy-trade-${family}`} aria-hidden="true">{art ? <TradeArt name={art} /> : <Icon size={22} strokeWidth={1.9} />}</span>
        <span className="vy-act-text">
          <Morph name={morphName}><strong>{title}</strong></Morph>
          {highlight && <span className="vy-reco-pay">{highlight}</span>}
          <small>{facts.filter(Boolean).map((f) => <span key={String(f)}>{f}</span>)}</small>
          {why && <span className="vy-reco-why"><Check size={14} strokeWidth={2.6} aria-hidden="true" />{why}</span>}
          {verified && <span className="vy-reco-why"><BadgeCheck size={15} strokeWidth={2} aria-hidden="true" />{verified}</span>}
          {children}
        </span>
        <ChevronRight className="vy-act-chev" size={18} strokeWidth={2} aria-hidden="true" />
      </Link>
    </Reveal>
  );
}
