/* [Owner, 2026-12-25] "Give voice for a date and place." Reads a birth date
 * and time out of what a browser heard, in the five languages: "11 February
 * 1994 6:15 in the morning", "11 ఫిబ్రవరి 1994 ఉదయం 6 గంటల 15 నిమిషాలు". Only
 * what was clearly said is returned: an hour without morning or evening is
 * another birth star, so it is asked for (`unsure`), never guessed. */

export type SpokenBirth = { date?: string; time?: string; unsure?: true };

const MONTHS = [
  "jan(?:uary)?|जनवरी|जानेवारी|జనవరి|ಜನವರಿ",
  "feb(?:ruary)?|फ़रवरी|फरवरी|फेब्रुवारी|ఫిబ్రవరి|ಫೆಬ್ರವರಿ|ಫೆಬ್ರುವರಿ",
  "mar(?:ch)?|मार्च|మార్చి|మార్చ్|ಮಾರ್ಚ್",
  "apr(?:il)?|अप्रैल|एप्रिल|ఏప్రిల్|ಏಪ್ರಿಲ್",
  "may|मई|मे|మే|ಮೇ",
  "june?|जून|జూన్|ಜೂನ್",
  "july?|जुलाई|जुलै|జూలై|జులై|ಜುಲೈ",
  "aug(?:ust)?|अगस्त|ऑगस्ट|ఆగస్టు|ఆగస్ట్|ಆಗಸ್ಟ್",
  "sept?(?:ember)?|सितंबर|सितम्बर|सप्टेंबर|సెప్టెంబర్|సెప్టెంబరు|ಸೆಪ್ಟೆಂಬರ್",
  "oct(?:ober)?|अक्टूबर|अक्तूबर|ऑक्टोबर|అక్టోబర్|అక్టోబరు|ಅಕ್ಟೋಬರ್",
  "nov(?:ember)?|नवंबर|नवम्बर|नोव्हेंबर|నవంబర్|నవంబరు|ನವೆಂಬರ್",
  "dec(?:ember)?|दिसंबर|दिसम्बर|डिसेंबर|డిసెంబర్|డిసెంబరు|ಡಿಸೆಂಬರ್",
];

// A word stands alone, or with a case ending in the Indian languages ("ఫిబ్రవరిలో").
const word = (forms: string) => new RegExp(`(?<![\\p{L}\\p{M}])(?:${forms})(?![a-z])`, "u");

// Later parts of the day are looked for first: "early morning" is still morning.
const PARTS: [string, RegExp][] = [
  ["midnight", word("midnight|आधी रात|मध्यरात्र\\p{M}*|అర్ధరాత్రి|అర్థరాత్రి|ಮಧ್ಯರಾತ್ರಿ")],
  ["night", word("night|रात|रात्री|రాత్రి|ರಾತ್ರಿ")],
  ["evening", word("evening|शाम|संध्याकाळ\\p{M}*|सायंकाळ\\p{M}*|సాయంత్రం|సాయంకాలం|ಸಂಜೆ|ಸಾಯಂಕಾಲ")],
  ["noon", word("noon|afternoon|दोपहर|दुपार\\p{M}*|మధ్యాహ్నం|ಮಧ್ಯಾಹ್ನ")],
  ["morning", word("morning|सुबह|सवेरे|तड़के|सकाळ\\p{M}*|पहाटे?|ఉదయం|పొద్దున\\p{M}*|తెల్లవారుజామున?|ಬೆಳಿಗ್ಗೆ|ಬೆಳಗ್ಗೆ|ಮುಂಜಾನೆ")],
  ["pm", /(?<![a-z])p\.?\s?m\b/],
  ["am", /(?<![a-z])a\.?\s?m\b/],
];

// Browsers write most numbers as digits, but often small ones as words.
const NUMBERS: string[][] = [
  ["one", "एक", "ఒకటి", "ఒంటి గంట", "ಒಂದು"],
  ["two", "दो", "दोन", "రెండు", "ಎರಡು"],
  ["three", "तीन", "మూడు", "ಮೂರು"],
  ["four", "चार", "నాలుగు", "ನಾಲ್ಕು"],
  ["five", "पांच", "पाँच", "पाच", "ఐదు", "ಐದು"],
  ["six", "छह", "छः", "छे", "सहा", "ఆరు", "ಆರು"],
  ["seven", "सात", "ఏడు", "ಏಳು"],
  ["eight", "आठ", "ఎనిమిది", "ಎಂಟು"],
  ["nine", "नौ", "नऊ", "తొమ్మిది", "ಒಂಬತ್ತು"],
  ["ten", "दस", "दहा", "పది", "ಹತ್ತು"],
  ["eleven", "ग्यारह", "अकरा", "పదకొండు", "ಹನ್ನೊಂದು"],
  ["twelve", "बारह", "बारा", "పన్నెండు", "ಹನ್ನೆರಡು"],
];

const two = (n: number) => String(n).padStart(2, "0");

function tidy(said: string): string {
  let s = said.normalize("NFC").toLowerCase();
  // Digits of any Indian script.
  s = s.replace(/[०-९౦-౯೦-೯]/g, (c) => String((c.charCodeAt(0) - 0x0966) % 0x80));
  NUMBERS.forEach((forms, i) => {
    s = s.replace(new RegExp(`(?<![\\p{L}\\p{M}])(?:${forms.join("|")})(?![\\p{L}\\p{M}])`, "gu"), String(i + 1));
  });
  return s.replace(/(\d)(?:st|nd|rd|th)\b/g, "$1").replace(/[,।]/g, " ").replace(/\s+/g, " ").trim();
}

function isoDate(y: number, m: number, d: number): string | undefined {
  const t = new Date(y, m - 1, d);
  const real = t.getFullYear() === y && t.getMonth() === m - 1 && t.getDate() === d;
  return real && y >= 1900 && t <= new Date() ? `${y}-${two(m)}-${two(d)}` : undefined;
}

export function spokenBirth(said: string): SpokenBirth {
  let s = tidy(said);
  const out: SpokenBirth = {};

  // The day: numbers in the Indian order, or a month by name.
  const plain = s.match(/(?<!\d)(\d{1,2})\s?[/.-]\s?(\d{1,2})\s?[/.-]\s?(\d{4})(?!\d)/) ?? s.match(/^(\d{1,2}) (\d{1,2}) (\d{4})(?!\d)/);
  if (plain) {
    out.date = isoDate(+plain[3], +plain[2], +plain[1]);
    s = s.replace(plain[0], " ");
  } else {
    for (let m = 0; m < 12; m += 1) {
      const at = word(MONTHS[m]).exec(s);
      if (!at) continue;
      const before = s.slice(0, at.index);
      const after = s.slice(at.index + at[0].length).replace(/^[\p{L}\p{M}]+/u, "");
      const year = /(?<!\d)(?:19|20)\d{2}(?!\d)/.exec(after) ?? /(?<!\d)(?:19|20)\d{2}(?!\d)/.exec(before);
      // "11 February", or "February 11"; Chrome may write "February 11 1994".
      const dayFirst = /(?<!\d)(\d{1,2})(?:\s+of)?\s*$/.exec(before);
      const dayAfter = /^\s*(\d{1,2})(?![\d:])/.exec(after);
      const day = dayFirst ?? dayAfter;
      if (year && day) {
        out.date = isoDate(+year[0], m + 1, +day[1]);
        const rest = `${dayFirst ? before.slice(0, dayFirst.index) : before} ${dayFirst ? after : after.slice(day[0].length)}`;
        s = rest.replace(year[0], " ");
      }
      break;
    }
  }

  // The time: "6:15", "6 15", "6 hours 15 minutes", "half past 6", "साढ़े 6".
  const part = PARTS.find(([, re]) => re.test(s))?.[0];
  const spokenHalf = /(?:half past|साढ़े|साढे|साडे)\s*(\d{1,2})/.exec(s);
  const past = /quarter past\s*(\d{1,2})|(?:सवा|सव्वा)\s*(\d{1,2})/.exec(s);
  const to = /quarter to\s*(\d{1,2})|(?:पौने|पावणे)\s*(\d{1,2})/.exec(s);
  const clock = /(?<!\d)(\d{1,2})(?:\s?[:.]\s?|\s+(?:[\p{L}\p{M}]+\s+){0,2}?)(\d{2}|\d)(?!\d)/u.exec(s);
  const alone = /(?<!\d)(\d{1,2})(?!\d)/.exec(s);
  let h: number;
  let min = 0;
  if (spokenHalf) [h, min] = [+spokenHalf[1], 30];
  else if (past) [h, min] = [+(past[1] ?? past[2]), 15];
  else if (to) [h, min] = [+(to[1] ?? to[2]) - 1 || 12, 45];
  else if (clock) [h, min] = [+clock[1], +clock[2]];
  else if (alone && (part || !out.date)) h = +alone[1];
  else if (part === "midnight") return { ...out, time: "00:00" };
  else return out;
  if (h > 23 || min > 59) return out;

  if (h <= 12 && h > 0) {
    if (!part) return { ...out, unsure: true };
    const late = part === "pm" || part === "evening" || (part === "noon" && h !== 11) || (part === "night" && h >= 6 && h < 12);
    if (h === 12) h = part === "pm" || part === "noon" || part === "evening" ? 12 : 0;
    else if (late) h += 12;
  }
  return { ...out, time: `${two(h)}:${two(min)}` };
}
