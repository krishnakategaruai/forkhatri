import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { OPERATOR, IS_PREVIEW, POLICY_VERSION } from "@/lib/policy";
import "./privacy.css";

/**
 * The privacy policy for ForKhatri and its four apps. Every sentence describes what the code does
 * today: change it together with the code, and raise POLICY_VERSION when the meaning changes.
 */
export const metadata: Metadata = {
  title: "Privacy policy | ForKhatri",
  description: "What ForKhatri keeps about you, why, who sees it, and how to delete it.",
  robots: IS_PREVIEW ? { index: false } : undefined,
};

const updated = new Date(`${POLICY_VERSION}T00:00:00Z`).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

const contactEmail = <a href={`mailto:${OPERATOR.email}`}>{OPERATOR.email}</a>;

const SECTIONS: { id: string; title: string; body: ReactNode }[] = [
  {
    id: "who",
    title: "Who we are",
    body: IS_PREVIEW ? (
      <p>
        ForKhatri is a project that is still being prepared. It is not a registered company yet and is not open to members. The company&rsquo;s name,
        address and contact will be here before it opens. This policy covers the ForKhatri account and its four parts: Matrimony, Work, Community and
        Advice.
      </p>
    ) : (
      <p>
        ForKhatri is run by {OPERATOR.legalName}, {OPERATOR.address}. Write to us at {contactEmail}. This policy covers your ForKhatri account and its four parts: Matrimony, Work, Community and Advice.
      </p>
    ),
  },
  {
    id: "what",
    title: "What we keep, and why",
    body: (
      <>
        <p>You choose which apps to use. Each app keeps only what you give it there.</p>
        <dl>
          <dt>Your ForKhatri account</dt>
          <dd>
            Your name, mobile number or email, language, and a photo if you add one. If you set a password we keep only a scrambled form of it. We use
            these to sign you in and to show your name in the apps.
          </dd>
          <dt>Matrimony</dt>
          <dd>
            The matrimonial profile: date of birth, family, education, work, income range, community and gotra, food and lifestyle, photos, and what
            you are looking for. Time and place of birth are used only for horoscopes. We use these to suggest matches and to show your profile the way
            you choose. A parent or relative can make a profile for you, and you can take it over.
          </dd>
          <dt>Work</dt>
          <dd>
            Your work profile, listings, applications, messages, reviews, files you attach, and a business number such as GST or PAN if you ask to be
            verified. We use these to connect people who need work done with people who do it, and to check businesses.
          </dd>
          <dt>Community</dt>
          <dd>
            Your interests, area, circles, events, posts, photos and chats. Your exact location is used only if you allow it on your phone, to show what
            is near you.
          </dd>
          <dt>Advice</dt>
          <dd>
            Your bookings, messages, shared files, reviews and payment records. If you give consultations: your experience and the bank or UPI details
            we pay you on. A call is recorded only when the people in it have agreed.
          </dd>
          <dt>Technical details</dt>
          <dd>
            The type of browser you sign in with, and records that keep the service safe and working, which can include your internet address (IP).
          </dd>
        </dl>
        <p>We do not sell your details, show advertisements or use tracking cookies.</p>
      </>
    ),
  },
  {
    id: "consent",
    title: "Your agreement",
    body: (
      <p>
        We use your details because you agreed when you joined and because you chose to add them in an app. You can take that agreement back at any time
        by removing the details, deleting your data in one app, or deleting your account. What was done before that stays lawful, and an app cannot work
        for you without the details it needs.
      </p>
    ),
  },
  {
    id: "see",
    title: "Who can see your details",
    body: (
      <ul>
        <li>
          <strong>Other members</strong> see your name and what you publish in each app. Your account&rsquo;s number and email are not shown to them.
        </li>
        <li>
          <strong>In Matrimony</strong> your number or email is shared with one person only when you accept their request or choose to share it.
        </li>
        <li>
          <strong>In Work</strong> a contact number you add to your work profile is shown the way you set it. When you apply for work and are
          shortlisted, the person hiring can call or message that number, unless you turned this off.
        </li>
        <li>
          <strong>A file you attach in Work</strong> opens for anyone who has its private link. Attach only what the other person needs.
        </li>
        <li>
          <strong>In Community</strong> public pages show only the area of an event, not the exact address.
        </li>
        <li>
          <strong>Our team</strong> can see your details only for its work, such as handling a complaint. Looking at a member&rsquo;s contact details is
          recorded.
        </li>
        <li>
          <strong>Community totals</strong>, such as how many members live in a city, are shown without names.
        </li>
        <li>
          <strong>Government or courts</strong>, when the law requires it.
        </li>
      </ul>
    ),
  },
  {
    id: "companies",
    title: "Companies that help us",
    body: (
      <>
        <p>These companies handle some details for us, only to run ForKhatri:</p>
        <ul>
          <li>Vercel runs the website. Supabase keeps the database and photos. Both use servers in Dublin, Ireland, so your details are kept outside India.</li>
          <li>OpenStreetMap shows maps and finds places you type.</li>
          <li>Google helps start video calls, provides a face model for photo moods that runs on your phone, and plays YouTube videos in the guides. Your camera picture is not sent to Google for photo moods.</li>
        </ul>
        <p>Before we use a company for messages, email or payments, we will add its name here.</p>
      </>
    ),
  },
  {
    id: "keep",
    title: "How long we keep it",
    body: (
      <>
        <p>
          We keep your details while you have an account. A sign-in lasts up to 30 days. When you delete your account, your details, photos and messages
          are removed from all four apps, starting at once.
        </p>
        <p>A few records stay, without your name, number or email, where the law or other people&rsquo;s safety needs them:</p>
        <ul>
          <li>payments, for tax</li>
          <li>security records, with your name replaced by a code</li>
          <li>that a safety report or ban existed</li>
          <li>that you agreed to this policy, and that your deletion was completed</li>
          <li>consultations and star ratings that are also part of the other person&rsquo;s history</li>
        </ul>
      </>
    ),
  },
  {
    id: "safe",
    title: "How we protect it",
    body: (
      <p>
        Everything travels over an encrypted connection. Passwords are stored scrambled, so nobody can read them. Bank details, private consultation
        files and business numbers are encrypted before they are saved. Each app has its own separate access to the database. No system is perfectly safe:
        if your details are ever exposed, we will tell you and the Data Protection Board of India without delay, and say what to do.
      </p>
    ),
  },
  {
    id: "rights",
    title: "What you can do",
    body: (
      <ul>
        <li>
          <strong>See and correct</strong> your details in each app and in <Link href="/account">your account</Link>.
        </li>
        <li>
          <strong>Ask for a copy</strong> of what we keep, and who we shared it with.
        </li>
        <li>
          <strong>Delete</strong> your data in one app from that app, or everything from <Link href="/account">your account</Link>.
        </li>
        <li>
          <strong>Take back your agreement</strong> at any time.
        </li>
        <li>
          <strong>Name someone</strong> to use these rights for you if you die or cannot act yourself.
        </li>
        <li>
          <strong>Complain</strong> to our grievance officer, and then to the Data Protection Board of India if you are not satisfied.
        </li>
      </ul>
    ),
  },
  {
    id: "grievance",
    title: "Grievance officer",
    body: IS_PREVIEW ? (
      <p>The name and contact of the person who handles complaints will be here before ForKhatri opens to members.</p>
    ) : (
      <p>
        {OPERATOR.grievanceOfficer}, {contactEmail}. We confirm your complaint within 24 hours and aim to
        settle it within 7 days.
      </p>
    ),
  },
  {
    id: "age",
    title: "Only for adults",
    body: <p>ForKhatri is for people who are 18 or older. If you believe a child is using it, tell our grievance officer and we will remove the account.</p>,
  },
  {
    id: "changes",
    title: "Changes",
    body: <p>If we change how we use your details, we will change this page and ask you to agree again before you continue.</p>,
  },
];

export default function PrivacyPage() {
  return (
    <div className="policy">
      <header className="policy-top">
        <Link href="/">ForKhatri</Link>
      </header>
      <main id="main">
        {IS_PREVIEW && (
          <p className="policy-draft" role="note">
            <strong>ForKhatri is a preview.</strong> The people, businesses, events and photos you see are samples. Please do not add real personal
            details. This policy shows how ForKhatri will work when it opens.
          </p>
        )}
        <h1>Privacy policy</h1>
        <p className="policy-date">Last changed on {updated}</p>
        <section className="policy-short" aria-labelledby="short">
          <h2 id="short">In short</h2>
          <ul>
            <li>Your number stays private until you choose to share it.</li>
            <li>We do not sell your details or show advertisements.</li>
            <li>You can delete your account at any time, by yourself.</li>
          </ul>
        </section>
        <nav aria-label="On this page" className="policy-nav">
          {SECTIONS.map((section) => (
            <a key={section.id} href={`#${section.id}`}>
              {section.title}
            </a>
          ))}
        </nav>
        {SECTIONS.map((section) => (
          <section key={section.id} id={section.id}>
            <h2>{section.title}</h2>
            {section.body}
          </section>
        ))}
      </main>
    </div>
  );
}
