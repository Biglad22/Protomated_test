# Protomated

## Classes

- Employee:
- Matter:
- TimeEntry:
- Invoice:
- InvoiceDirectory:
- MainSystem:

## Design overview

I modelled the system like a small relational database. Each entity has its own directory, like a table, and entities connect through ids, like foreign keys.

- **Employee:** id, name and role, plus a set of the matter ids they are active on.
- **Matter:** a client engagement. It owns its time entries (one matter, many entries) and holds no billing details.
- **TimeEntry:** points back to its matter and employee by id. It carries who worked, for how long, the billing type, and the rate or flat fee. It computes its own amount.
- **Invoice:** covers one matter and several of its entries. It only adds up the entries' amounts and applies the discount.

An entry is billed exactly when its `invoice_id` is set. That is the single source of truth, and the other links are derived from it, the way a foreign key decides a join.

## How the design evolved

My first version stored entries on each employee. That made invoicing awkward, because an invoice would have to dig through employees to find its entries. I then tried one flat store, and finally made matters own their entries.

Reading the full spec corrected two early choices. I had designed for one invoice per entry, but the spec says an invoice covers one matter. I had also left out zero padding in the invoice number, which the spec requires (`INV-2026-0001`).

I decided that rates and billing type belong on the time entry, not the matter, so each entry is self-describing and the invoice stays simple.

I built the work in small chunks: relationships first, then invoice links, then billing maths, then tests. Details of how I used AI along the way are in the next section.

## Gaps and Decisions

- Rounding: each entry amount is rounded half up to the cent, then summed.
- Discount applies to the subtotal.
- Billing type and rate live on the time entry, so a matter can mix hourly and flat entries.
- Invoice year is the creation year in UTC.
- Voided invoice numbers are never reused.
- An invoice is finalized when created; only ACTIVE invoices can be paid or voided.
- Paid invoices cannot be voided.

## One Thing to Do Next

- I'd improve performance, and fix rough relationships
- Security is very weak in that any one can get access to records like invoices, time entry, matter, full employee details even without the right authorization, this is a major thing I'd fix.

## How to Run the Tests

- `pipenv run pytest`

## How I used AI

I used Claude as a reviewer, a sounding board and a first-draft generator. I made the design decisions, and I can explain every line I'm submitting. The full chat is linked in my AI log.

### What I did

- Wrote the first implementation myself: the enums, the employee directory, and the time-entry and invoice classes.
- Chose composition and a "directories with relationships" design, instead of one system class reaching through nested objects.
- Decided how invoices are tracked, with separate active, paid and void stores, so a voided invoice number is never reused.
- Redesigned the model after reading the full assessment: matters own their time entries, entries point back to their matter and to their invoice, and employees keep a set of their active matter ids.
- Decided that billing type, rate and flat fee live on the time entry, and that the entry computes its own amount while the invoice only adds the amounts and applies the discount.
- Split the refactor into four small chunks for a coding agent (github copilot) and rejected prompts I thought were over-complicated.
- Ran the tests myself and read every changed line.

### What Claude did

- Reviewed my first draft and found bugs: an unreliable ID generator built on `crypt`, entries created but never stored, a method that was never defined, a lookup that raised the wrong error, and class-level state shared between instances.
- Explained `Decimal` and why money should not use floats.
- Compared storage options for entries and invoices, and drafted code that I then changed.
- After I pasted the full assessment, found that my version missed the 6-minute round-up rule, had no matter concept, left finalized entries editable, and could not create flat-fee entries through the main system.
- Drafted the chunked prompts for the coding agent.

### Where the AI was wrong

1. It told me the invoice number had no zero padding, but the spec says `INV-2026-0001`. We also designed around one invoice per entry, which the spec contradicts, because an invoice covers one matter. Neither of us had the full spec when we made those choices. I caught both after pasting it.
2. Its first coding-agent prompt put rates and rate overrides on `Matter`, and a later one added snapshots, a clock parameter and extra rules I did not need. I rejected both. It also gave me a full solution when I asked only for a recap of the current code.

### How I checked its work

- I compared its suggestions against the spec line by line.
- I tested the rounding rule by hand: 7 minutes at 250 per hour must bill 0.2 hours, which is 50.00.

# AI log

**Tools:** Claude (chat) for review and design discussion; github copilot for applying the chunked refactors.
**Full chat:** [CONFIRM: paste share link]

## 1. Prompts and where I used AI

1. Pasted my first implementation (enums, directories, TimeEntry, Invoice) and asked for a review and fixes.
2. Asked what `Decimal` does, and how to store entries (nested by employee and year, or one flat store).
3. Proposed table-style directories (employees, time entries, invoices) and asked for feedback.
4. Asked for specific edits: string enums, a separate rates enum, unique ids, and the missing methods.
5. Asked for billing types, optional rate and flat fee, invoice calculation methods, `__str__`, and a completed InvoiceDirectory.
6. Pasted the full assessment and my submission and asked for a review against the spec.
7. Redesigned the relationships (matters own entries, employees hold active matter ids, entries hold their invoice id) and asked for feedback at each step.
8. Asked for prompts for a coding agent, split into four chunks: relations, invoice relations, billing maths, tests and README.
9. Asked for a draft of the "How I used AI" README section.

I did not use AI for: the video.

## 2. Raw output for a key step

Step: Claude's review of my submission against the full spec (item 6 above).

[CONFIRM: paste Claude's reply to that message exactly, unedited]

## 3. What I kept, changed, dropped and added

| Item               | Decision                                                    | Why                                                                    |
| ------------------ | ----------------------------------------------------------- | ---------------------------------------------------------------------- |
| ID generation      | Changed: `crypt` hash became `uuid4`                        | A hashed timestamp isn't unique, and `crypt` is removed in Python 3.13 |
| Where entries live | Changed: on the employee, then on the matter                | Invoices bill per matter, so this avoids digging through employees     |
| Invoice scope      | Changed: one entry became one matter with many entries      | The spec says an invoice covers one matter                             |
| Invoice number     | Changed: `INV-2026-3` became zero-padded `INV-2026-0001`    | Matches the spec; the counter never reuses a voided number             |
| Billable time      | Added: round up to 6-minute steps                           | The spec requires it; plain minutes/60 bills 7 minutes wrongly         |
| Money              | Kept: `Decimal` with half-up rounding                       | Floats cause cent errors                                               |
| Rates on Matter    | Dropped                                                     | I decided the time entry carries rate and billing type                 |
| Directory design   | Kept                                                        | Matches my relationship-based approach                                 |
| Tests              | Added: pytest suite [CONFIRM: and a deliberate-break check] | Edge cases, rounding, void and numbering                               |

## 4. Where the AI was wrong, missed or invented

1. It said the invoice number had no zero padding. The spec says `INV-2026-0001`.
2. We designed around one invoice per entry, which the spec contradicts. Neither of us had the full spec at that point, and I caught both once I pasted it.
3. Its first coding-agent prompt put rates and overrides on `Matter`, against my design, and a later prompt added snapshots, a clock parameter and extra rules I didn't need. I rejected both and asked what problem each chunk was solving.
4. It gave me a full solution when I asked only for a recap of what we had.

**How I checked its work:** I compared each suggestion against the spec, tested the rounding by hand (7 minutes at 250 per hour must bill 0.2 hours, which is 50.00), and [CONFIRM: ran pytest and read every changed line].

## Images

### Class relationships

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 690" width="980" height="690" font-family="Helvetica, Arial, sans-serif" xmlns:c2pa="http://c2pa.org/manifest">
<rect width="980" height="690" fill="#ffffff"/>
<text x="490.0" y="30" text-anchor="middle" font-size="20" font-weight="bold" fill="#1f2937">Time and Billing: relational design</text>
<path d="M150.0,250 L150.0,145.0 L365,145.0" fill="none" stroke="#374151" stroke-width="2"/>
<text x="40" y="137.0" font-size="12" fill="#6b7280" font-style="italic">many-to-many (active_matter_ids)</text>
<path d="M150.0,378 L150.0,584 L365,584" fill="none" stroke="#374151" stroke-width="2"/>
<text x="40" y="576" font-size="12" fill="#6b7280" font-style="italic">1 : many (employee_id)</text>
<path d="M490.0,220 L490.0,320" fill="none" stroke="#374151" stroke-width="2"/>
<text x="498.0" y="274.0" font-size="12" fill="#6b7280" font-style="italic">1 : many (matter_id)</text>
<path d="M615,145.0 L825.0,145.0 L825.0,250" fill="none" stroke="#374151" stroke-width="2"/>
<text x="627" y="137.0" font-size="12" fill="#6b7280" font-style="italic">1 : many (matter_id)</text>
<path d="M825.0,444 L825.0,584 L615,584" fill="none" stroke="#374151" stroke-width="2"/>
<text x="627" y="576" font-size="12" fill="#6b7280" font-style="italic">1 : many (invoice_id)</text>
<rect x="30" y="250" width="240" height="128" rx="8" fill="#ffffff" stroke="#374151" stroke-width="2"/>
<path d="M30,280 L30,258 Q30,250 38,250 L262,250 Q270,250 270,258 L270,280 Z" fill="#dbeafe" stroke="#374151" stroke-width="2"/>
<text x="150.0" y="271" text-anchor="middle" font-size="15" font-weight="bold" fill="#1f2937">Employee</text>
<text x="42" y="302" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937" font-weight="bold">id (PK)</text>
<text x="42" y="324" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">name</text>
<text x="42" y="346" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">role</text>
<text x="42" y="368" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">active_matter_ids {set}</text>
<rect x="365" y="70" width="250" height="150" rx="8" fill="#ffffff" stroke="#374151" stroke-width="2"/>
<path d="M365,100 L365,78 Q365,70 373,70 L607,70 Q615,70 615,78 L615,100 Z" fill="#dcfce7" stroke="#374151" stroke-width="2"/>
<text x="490.0" y="91" text-anchor="middle" font-size="15" font-weight="bold" fill="#1f2937">Matter</text>
<text x="377" y="122" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937" font-weight="bold">matter_id (PK)</text>
<text x="377" y="144" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">name</text>
<text x="377" y="166" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">description</text>
<text x="377" y="188" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">entries {entry_id: TimeEntry}</text>
<text x="377" y="210" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">invoice_ids {set}</text>
<rect x="365" y="320" width="250" height="304" rx="8" fill="#ffffff" stroke="#374151" stroke-width="2"/>
<path d="M365,350 L365,328 Q365,320 373,320 L607,320 Q615,320 615,328 L615,350 Z" fill="#fef9c3" stroke="#374151" stroke-width="2"/>
<text x="490.0" y="341" text-anchor="middle" font-size="15" font-weight="bold" fill="#1f2937">TimeEntry</text>
<text x="377" y="372" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937" font-weight="bold">id (PK)</text>
<text x="377" y="394" font-size="12.5" font-family="Courier New, monospace" fill="#b45309">matter_id (FK)</text>
<text x="377" y="416" font-size="12.5" font-family="Courier New, monospace" fill="#b45309">employee_id (FK)</text>
<text x="377" y="438" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">role</text>
<text x="377" y="460" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">logger</text>
<text x="377" y="482" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">minutes</text>
<text x="377" y="504" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">description</text>
<text x="377" y="526" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">date</text>
<text x="377" y="548" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">billing_type</text>
<text x="377" y="570" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">rate | flat_fee</text>
<text x="377" y="592" font-size="12.5" font-family="Courier New, monospace" fill="#b45309">invoice_id (FK, nullable)</text>
<text x="377" y="614" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">amount (computed)</text>
<rect x="700" y="250" width="250" height="194" rx="8" fill="#ffffff" stroke="#374151" stroke-width="2"/>
<path d="M700,280 L700,258 Q700,250 708,250 L942,250 Q950,250 950,258 L950,280 Z" fill="#fce7f3" stroke="#374151" stroke-width="2"/>
<text x="825.0" y="271" text-anchor="middle" font-size="15" font-weight="bold" fill="#1f2937">Invoice</text>
<text x="712" y="302" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937" font-weight="bold">id = INV-2026-0001 (PK)</text>
<text x="712" y="324" font-size="12.5" font-family="Courier New, monospace" fill="#b45309">matter_id (FK)</text>
<text x="712" y="346" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">entry_ids</text>
<text x="712" y="368" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">status: ACTIVE | PAID | VOID</text>
<text x="712" y="390" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">discount (0-100)</text>
<text x="712" y="412" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">subtotal</text>
<text x="712" y="434" font-size="12.5" font-family="Courier New, monospace" fill="#1f2937">total</text>
<text x="30" y="656" font-size="12.5" fill="#1f2937">PK = primary key. FK = foreign key (a link by id). Orange fields are links.</text>
<text x="30" y="676" font-size="12.5" fill="#1f2937" font-weight="bold">An entry is billed exactly when its invoice_id is set. That field is the single source of truth.</text>
<metadata><c2pa:manifest>AAAWgmp1bWIAAAAeanVtZGMycGEAEQAQgAAAqgA4m3EDYzJwYQAAABZcanVtYgAAAEdqdW1kYzJtYQARABCAAACqADibcQN1cm46YzJwYTpkMjE3MjY0OC1iYzY5LTRmYjItOTBiMS1lODkxNDRiM2Q2MDQAAAADl2p1bWIAAAApanVtZGMyYXMAEQAQgAAAqgA4m3EDYzJwYS5hc3NlcnRpb25zAAAAALxqdW1iAAAARGp1bWRjYm9yABEAEIAAAKoAOJtxE2MycGEuaW5ncmVkaWVudC52MwAAAAAYYzJzaBVjQTNCQjUQWQh9HSLC1D0AAABwY2JvcqNpZGM6Zm9ybWF0bWltYWdlL3N2Zyt4bWxqaW5zdGFuY2VJRHgseG1wOmlpZDoxNmIyYWI1OS1jNjhjLTQ4YTktODMxOC1iNjA4ZjdjYTQ5NDlscmVsYXRpb25zaGlwaHBhcmVudE9mAAAB4mp1bWIAAABBanVtZGNib3IAEQAQgAAAqgA4m3ETYzJwYS5hY3Rpb25zLnYyAAAAABhjMnNosJVdVQMr/oiuSH1slUVOdwAAAZljYm9yomdhY3Rpb25zgqJmYWN0aW9ua2MycGEub3BlbmVkanBhcmFtZXRlcnOha2luZ3JlZGllbnRzgaJjdXJseC1zZWxmI2p1bWJmPWMycGEuYXNzZXJ0aW9ucy9jMnBhLmluZ3JlZGllbnQudjNkaGFzaFggKePV8teuKDZgObc55owVp5xjGi3P2aC42J+hn/AYGeCkZmFjdGlvbngdY29tLmFudGhyb3BpYy5jbGF1ZGUucHJvdmlkZWRqcGFyYW1ldGVyc6F4H2NvbS5hbnRocm9waWMub3JpZ2luLWNvbmZpZGVuY2VndW5rbm93bmtkZXNjcmlwdGlvbnhmQ2xhdWRlIHByb3ZpZGVkIHRoaXMgZmlsZSBhdCB0aGUgcmVxdWVzdCBvZiBhIHVzZXIgYW5kIG1heSBoYXZlIGNyZWF0ZWQgb3IgbW9kaWZpZWQgdGhlIGZpbGUgY29udGVudHMubXNvZnR3YXJlQWdlbnShZG5hbWVmQ2xhdWRlcmFsbEFjdGlvbnNJbmNsdWRlZPUAAADIanVtYgAAAEBqdW1kY2JvcgARABCAAACqADibcRNjMnBhLmhhc2guZGF0YQAAAAAYYzJzaEWT/O3qA9GEI9BThKxuhYEAAACAY2JvcqVjYWxnZnNoYTI1NmNwYWRMAAAAAAAAAAAAAAAAZGhhc2hYIO4wjAOupPJ8TS2AAYTzHig0Z+v3tGKIC2rIVeAZhWGzZG5hbWVuanVtYmYgbWFuaWZlc3RqZXhjbHVzaW9uc4GiZXN0YXJ0GRhWZmxlbmd0aBkeBAAAAj5qdW1iAAAAJ2p1bWRjMmNsABEAEIAAAKoAOJtxA2MycGEuY2xhaW0udjIAAAACD2Nib3KlY2FsZ2ZzaGEyNTZpc2lnbmF0dXJleE1zZWxmI2p1bWJmPS9jMnBhL3VybjpjMnBhOmQyMTcyNjQ4LWJjNjktNGZiMi05MGIxLWU4OTE0NGIzZDYwNC9jMnBhLnNpZ25hdHVyZWppbnN0YW5jZUlEeCx4bXA6aWlkOjFhZDA2MDQ5LTdiYjMtNGE5Yi05NmNkLTJhZTkwZDE1NTQzYXJjcmVhdGVkX2Fzc2VydGlvbnODomN1cmx4LXNlbGYjanVtYmY9YzJwYS5hc3NlcnRpb25zL2MycGEuaW5ncmVkaWVudC52M2RoYXNoWCAp49Xy164oNmA5tznmjBWnnGMaLc/ZoLjYn6Gf8BgZ4KJjdXJseCpzZWxmI2p1bWJmPWMycGEuYXNzZXJ0aW9ucy9jMnBhLmFjdGlvbnMudjJkaGFzaFgg0vm0NF+hxFjAcRhl3q9y9hkh0JqIS1hfqEqs3qRhIk6iY3VybHgpc2VsZiNqdW1iZj1jMnBhLmFzc2VydGlvbnMvYzJwYS5oYXNoLmRhdGFkaGFzaFggO863elljQfcBFNZwVrnhaRd3axYZtiqtqliiM+Y9JSF0Y2xhaW1fZ2VuZXJhdG9yX2luZm+jZG5hbWVvQW50aHJvcGljIEZpbGVzZ3ZlcnNpb25lMS4wLjBrc3BlY1ZlcnNpb25lMi40LjAAABA4anVtYgAAAChqdW1kYzJjcwARABCAAACqADibcQNjMnBhLnNpZ25hdHVyZQAAABAIY2JvctKEWQISogEmGCFZAgowggIGMIIBjaADAgECAhRA5aAK7sI50L64g/oGQgU9Z1UTADAKBggqhkjOPQQDAzBJMRcwFQYDVQQKEw5BbnRocm9waWMsIFBCQzEuMCwGA1UEAxMlQW50aHJvcGljIENvbnRlbnQgQ3JlZGVudGlhbHMgUm9vdCBDQTAeFw0yNjA4MDcxODQzNTZaFw0yODA4MDYxOTQzNTZaMEQxFzAVBgNVBAoTDkFudGhyb3BpYywgUEJDMSkwJwYDVQQDEyBBbnRocm9waWMgQ2xhdWRlIENvbnRlbnQgU2lnbmluZzBZMBMGByqGSM49AgEGCCqGSM49AwEHA0IABJh6CmvLUBgFFNU0vUKlOVtE6djd17L5SuwX0LemFisBM3dkd/3cyjxFA3Qo5S46fX0/ihY0VZ7mfb9KF703t5OjWDBWMA4GA1UdDwEB/wQEAwIHgDAVBgNVHSUEDjAMBgorBgEEAYPoXgIBMAwGA1UdEwEB/wQCMAAwHwYDVR0jBBgwFoAUzlHiBIFOZFsj+OPEz5o+nMHXXMIwCgYIKoZIzj0EAwMDZwAwZAIwMXMdFJ4BetLLVY7ORuE9noqbbAZOZn/aArXyTwFAZfKrPzxF2vPoJNf1+UCdg1XGAjBwX1zd9WGqYkqmL5SFqw1QySjr1zJfpJM9+1rdDwSPLMOPOjKuiXjoU/pUUeG9RwmhY3BhZFkNngAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAPZYQEh6y+gcsDAYh/2gSxct+dGsLU9zQcjzG6Tn59GuZn7nsbuhkBnVa7kqFnwXmHb1dWRw+aa7V/eiRZbStCPaoN4=</c2pa:manifest></metadata></svg>

### Design Decision Chat

![design decision chat](./medias/2026-11-28 05-43-26.png)

### Walk Through Video

![design decision chat](./medias/Screencast%20from%202026-11-28%2005-50-09.webm)
