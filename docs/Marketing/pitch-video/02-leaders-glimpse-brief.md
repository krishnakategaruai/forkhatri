# ForKhatri glimpse for Samaj leaders: video prompt

**Status:** draft, waiting for the owner's approval (2026-12-09). Nothing is rendered until it is approved.

## The prompt

Make a 45-second video for the presidents and office bearers of our Samaj. Its only job is to make them say yes to a detailed meeting, where ForKhatri and its modules are explained and proposed to the Samaj.

**The one thing they must remember:** what an elder brother once did for the younger ones, our Samaj can now do for everyone, through one central app that the Samaj itself looks after.

**Tone:** respectful, warm, clear and confident. The brother is a comparison, not a sad story: nobody has died, nobody is blamed. Everyone is simply busy today.

**Pictures:** simple drawings of one elder brother helping younger people in a South Indian home, then real app screens. One or two clear screens for each module, held long enough to read. The name of the module and what it is for stay on screen.

**Voice:** a natural human voice, calm and unhurried, with real pauses. Not a computer voice.

**Music:** soft Indian instruments, low under the voice.

**Sizes:** vertical (1080 × 1920) for WhatsApp and horizontal (1920 × 1080) for a laptop or projector, with the same script.

**Do not include:** fast cuts, many screens, feature lists, prices, investment, legal details or technical words. Do not say the Samaj already runs or has accepted ForKhatri: that is what the meeting is for.

## What each part really is (from the module requirements)

The owner rejected version 3 because it made the modules sound like ordinary matrimony, jobs and events apps. Every line must carry the idea below.

| Part | What it is | What it is not |
|---|---|---|
| ForKhatri | One membership for the community, with separate services inside it (`modules/modules.md`) | A single-purpose app |
| Mangalya | The whole family searches together in a Home Circle; the bride or groom decides; matches are explained; it continues to the wedding arrangements | A list of biodatas |
| Vyapar | A business and professional network: customers, partners, workers, projects and jobs (MOD01 scope) | Only a jobs app |
| Counsel | Private, paid, one-to-one time with professionals whose background is checked (MOD04 BR-01, BR-08) | Free tips or a group chat |
| Milavn | Meeting in real life: circles, trips, sports, professional meets and Samaj events near you (product guardrails) | A social feed |

## Story and script, version 5: show the power (about 105 words)

The owner accepted the module lines (2026-12-09) and asked that viewers feel the app and its power. So each module shows one thing happening: someone asks, the app acts, a result appears. The voice says the line; the picture proves it. Screens move as in real use (typing, tapping, an alert arriving), zoomed in so the words can be read. The person who asks and the person who answers are both seen.

| Scene | Time | Voice | What happens on screen | Source screens |
|---|---|---|---|---|
| 1 | 0–7 s | An elder brother once found the match, opened doors for work, gave advice, and brought people together. | Four quick drawings of him helping | drawn |
| 2 | 7–11 s | Today, everyone is busy. Our Samaj can do it, through ForKhatri. | He hurries away; the ForKhatri home opens on a phone | drawn, hub |
| 3 | 11–17 s | In Mangalya, the whole family searches together, and your son or daughter decides. | Wishes are typed in plain words → the app picks out age, city and food → "Strong match" with reasons → "Wedding date fixed" | words, understood, kv_fit, wd_wedding_fixed |
| 4 | 17–22 s | Vyapar is our own business network: customers, partners, workers and jobs. | Lakshmi's need is posted → three suitable people appear → Suresh's phone gets the alert → "Shortlisted" | v-opp-new, v-m-people, v-m-alert, v-m-shortlist |
| 5 | 22–28 s | In Counsel, book private, paid time with professionals whose background is checked. | A real question is asked → an expert with the checks shown → "Confirmed", video call with the time | c-booking, c-discover |
| 6 | 28–33 s | Milavn brings us together in real life: groups, trips and Samaj events near you. | A Samaj meeting update is sent → it arrives on many phones at once → a women's temple trip with its plan | notice, sabha, circle |
| 7 | 33–39 s | And our Samaj's leaders can look after it all, from one place. | The leaders' screen: "Namaste, Ramesh. President", members, approvals, all four services | admin console; capture again with every service running |
| 8 | 39–45 s | This is only a glimpse. Give us some time, and we will show you. | The four services come together; closing card | drawn |

## Who does what

Claude writes the story and script and makes the voice and the video. The owner checks the script and gives feedback first. The voice must sound natural: send a short sample before making the whole film.

## Still needed from the owner

1. Feedback on the story.
2. Later, the name and phone number for the closing card of the WhatsApp version.

## Made so far (2026-12-09)

- Vertical film: `output/ForKhatri-for-Samaj-leaders-vertical.mp4`, 49 seconds, voice A (chosen by the owner). Source: `leaders/` (`lines.py` is the script, `voice.py` makes the voice, `render.py` the film).
- Mangalya changed twice on the owner's feedback. "Your son or daughter decides" was wrong: in Mangalya a parent may send a request and the mother, father or candidate may accept. The line is now: "In Mangalya, families find a match together. See why it fits, send a request, let both families talk, and move step by step to the wedding." The screens show that whole journey: the photo grid, why he fits, the request, connected, the families' chat, first meeting, families agreed, wedding date fixed and wedding halls nearby.
- Still to do: the owner's check of the other modules, the horizontal version, and the name and number for the WhatsApp ending.
