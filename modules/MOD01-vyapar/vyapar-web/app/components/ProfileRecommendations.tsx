"use client";

// [Profile recommendations — product owner, 2026-09-21: "like similar
// profiles, we will have other profiles for you"] One self-contained block
// for every place Vyapar recommends business/professional profiles. It is
// given only the API path that produces the cards (the backend's shared
// ProfileCard shape from app/profile_cards.py) and a heading; it fetches,
// re-fetches on a live language switch (skill names are translated
// server-side), and renders nothing when there is nothing to recommend, so
// a caller never has to handle an empty state.
//
// Every row says WHY it is shown: the skills that matched. People and businesses
// look the same here as in the directory: colour tiles, swiped sideways.
// Traces to: FR16, FR19, FR28, UX09
//
// [IMP38 — Refactor C] Split in two: <ProfileRecommendationsView> renders
// cards it is handed (no fetching — embeddable anywhere), and the default
// export stays the self-contained block: it loads through the SDK in scope
// with any loader (`load`, e.g. () => sdk.listings.similar(id)) or, for
// older call sites, a raw API path (`source`).
import { useTranslation } from "react-i18next";
import Link from "next/link";
import { BadgeCheck, Briefcase, MapPin, ThumbsUp } from "lucide-react";
import type { ProfileCardData } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
import { useProfileRecommendations } from "@/app/hooks/opportunities";
import { useRoutes } from "@/app/host/HostProvider";
import { Reveal } from "@/app/components/Motion";
import { Morph } from "@/app/components/Screen";
import Portrait, { spreadPortraits, toneAt } from "@/app/components/Portrait";

export type { ProfileCardData };

const MAX_SKILLS = 4;

export function ProfileRecommendationsView({ cards, title, help }: { cards: ProfileCardData[]; title: string; help?: string }) {
  const { t } = useTranslation(["discover", "reviews", "verification"]);
  const routes = useRoutes();

  if (cards.length === 0) return null;
  spreadPortraits(cards.map((c) => ({ id: c.id, kind: c.kind, skills: c.skills ?? [] })));

  return (
    <section className="vy-stack" style={{ gap: 12 }}>
      <div className="vy-stack" style={{ gap: 4 }}>
        <h2 className="vy-section-title">{title}</h2>
        {help && <p className="vy-muted" style={{ fontSize: 14 }}>{help}</p>}
      </div>
      <div className="vy-whos" role="list">
        {cards.map((c, i) => {
          // [Trust pack §4] a council that forbids advertising: no reputation or badges here
          const quiet = !!c.profession?.restricted;
          const rep = quiet ? null : c.reputation;
          const what = c.headline || c.matched_labels.concat(c.other_labels).slice(0, MAX_SKILLS).join(", ");
          return (
            <Reveal key={c.id} index={i} className="vy-whos-cell">
              <article className="vy-who vy-pcard" data-tone={toneAt(i)} role="listitem">
                <Portrait id={c.id} kind={c.kind} name={c.name} photo={c.photo_url} skills={c.skills ?? []} />
                <div className="vy-who-text">
                  <Morph name={`listing-${c.id}`}>
                    <h3 className="vy-who-name"><Link href={routes.listing(c.id)} transitionTypes={["vy-forward"]} className="vy-pcard-link">{c.name}</Link></h3>
                  </Morph>
                  {what && <p className="vy-pcard-what">{what}</p>}
                  <p className="vy-ocard-line"><MapPin size={15} strokeWidth={2} aria-hidden="true" /><span>{c.locality}</span></p>
                  {!!c.experience_years && <p className="vy-ocard-line"><Briefcase size={15} strokeWidth={2} aria-hidden="true" /><span>{t("discover:profiles.years", { count: c.experience_years })}</span></p>}
                  {rep && !rep.new_on_vyapar && rep.interactions > 0 && (
                    <p className="vy-ocard-line"><ThumbsUp size={15} strokeWidth={2} aria-hidden="true" /><span>{t("reviews:recommendShort", { m: rep.recommends, n: rep.interactions })}</span></p>
                  )}
                  {c.verified && <p className="vy-ocard-trust"><BadgeCheck size={16} strokeWidth={2} aria-hidden="true" />{t(c.kind === "business" ? "discover:businesses.verifiedLabel" : "verification:stateVerified")}</p>}
                </div>
              </article>
            </Reveal>
          );
        })}
      </div>
    </section>
  );
}

export default function ProfileRecommendations({
  source,
  load,
  loadKey,
  title,
  help,
}: {
  /** Legacy: a raw API path returning ProfileCard[]. */
  source?: string;
  /** Preferred: any SDK call returning ProfileCard[]. */
  load?: () => Promise<ProfileCardData[]>;
  /** Changes when `load` should run again (defaults to `source`). */
  loadKey?: string;
  title: string;
  help?: string;
}) {
  const sdk = useSdk();
  const key = loadKey ?? source ?? "";
  const { data } = useProfileRecommendations(
    () => (load ? load() : source ? sdk.client.get<ProfileCardData[]>(source) : Promise.resolve([])),
    key,
  );
  return <ProfileRecommendationsView cards={data ?? []} title={title} help={help} />;
}
