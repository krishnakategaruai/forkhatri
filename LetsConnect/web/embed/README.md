# LetsConnect embeddable surfaces

These are self-contained LetsConnect components that another React app can mount.

- **Needs:** an SDK instance and, optionally, a host config.
- **Contains:** no ForKhatri code.
- **Loads data:** through the SDK you pass in.
- **Languages:** English, Hindi and Telugu, from LetsConnect's own translations.

## Components

| Export | What it shows |
|---|---|
| `OpportunityDetailPanel` | The full opportunity detail, with the same view and behaviour as the `/opportunities/[id]` route but without the page frame. It covers facts, fit, the poster, similar opportunities and every member action: save, share, apply or enquire, not interested, "Why this?", and the poster's lifecycle actions. |
| `OpportunityCard` | One opportunity card. The `variant` is `"feed"`, `"sponsored"` or `"similar"`. |
| `ProfileRecommendations` | A block of recommended business or professional profiles for any loader, for example `() => sdk.listings.similar(id)`. It renders nothing when there are no profiles. |
| `ProfileRecommendationsView` | Presentational only: you pass the `cards`. |

Building blocks are exported as well:
- `OpportunityDetailView` and `useOpportunityDetailController`;
- the data hooks (`useOpportunity`, `useFeed`, `useListing`…);
- `HostProvider` and `useSdk`.

## Usage

```tsx
import {
  LetsConnectEmbedProvider,
  OpportunityDetailPanel,
  createLetsConnectSdk,
  bearerTokenAuth,
} from "letsconnect-web/embed";

const sdk = createLetsConnectSdk({
  baseUrl: "https://letsconnect-api.example.com",
  auth: bearerTokenAuth(() => session.letsconnectToken), // or cookieSessionAuth()
  language: () => currentLanguage,                   // sent as X-LetsConnect-Language
});

export function OpportunityDrawer({ id, language }: { id: string; language: "en" | "hi" | "te" }) {
  return (
    <LetsConnectEmbedProvider sdk={sdk} language={language}>
      <OpportunityDetailPanel opportunityId={id} />
    </LetsConnectEmbedProvider>
  );
}
```

### Language

When the `language` prop changes:
- every label switches live;
- the data hooks re-fetch, so text translated on the server (skill names, labels) follows the new language.

The SDK's `language` provider should return the same value.

### Host config

`host` defaults to the standalone host: neutral brand, no development tools, and LetsConnect's own URLs. To link into your own routes, pass a config with your own `routes`:

```tsx
import { standaloneHost, defaultRoutes } from "letsconnect-web/embed";

const myHost = {
  ...standaloneHost,
  routes: {
    ...defaultRoutes,
    opportunity: (id) => `/jobs/${id}`,
    listing: (id) => `/providers/${id}`,
  },
};

<LetsConnectEmbedProvider sdk={sdk} host={myHost}>…</LetsConnectEmbedProvider>
```

### Authentication

Pick the auth strategy that matches the backend's identity providers:

| Strategy | Sends | When |
|---|---|---|
| `bearerTokenAuth(token)` | `Authorization: Bearer …` | Personal access or agent tokens |
| `cookieSessionAuth()` | `credentials: "include"` | The host's session cookie |
| `devHeaderAuth()` | `X-Dev-Member-Id` | Development only |

Never put a token in `NEXT_PUBLIC_*` environment variables.

## Requirements and limits

- **React 19 and Next.js App Router.** The cards use `next/link` and view transitions, as the rest of LetsConnect does. A non-Next host needs a `next/link` / `next/navigation` shim.
- **Styles.** Import LetsConnect's `app/globals.css`, or provide the same `vy-*` classes and design tokens.
- **Every call uses your SDK.** Every block these components render, including the report sheet, the performance report, reviews and the verification panel, calls through the SDK instance you pass in.
