# One meaning for "verified" (decision P-3, 2026-12-09)

Rule: a badge may only say what the check actually proved. Every module uses these four levels and says the *what*, never a bare "Verified".

| Level | What was checked | Who checks | Badge wording (English) |
|---|---|---|---|
| Phone confirmed | A one-time code reached this phone | ForKhatri sign-in | "Phone confirmed" |
| Identity checked | A person on the Samaj/admin team saw the member's identity proof | Admin | "Identity checked" |
| Business / credential checked | Registration, licence or qualification evidence was reviewed (Vyapar, Counsel); say which: "Registration checked", "Qualification checked" | Module admin | "Registration checked" etc. |
| Community vouched | Someone the member knows in the community stood by them (future, Samaj-run) | Samaj | "Vouched by <Samaj>" |

Not allowed: plain "Verified" or "Verified profile" without the what. "Only verified people" filters must name the level they use ("Only identity-checked people").

Status (2026-12-09): definition agreed and recorded. Existing strings in the four modules (about 40 English strings using "verified", listed by `grep -ri verified modules/*/*-web/locales/en`) are to be renamed to these words module by module, with Hindi, Telugu, Marathi and Kannada updated together; that rename is not done yet.
