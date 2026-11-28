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
![Class relationships](./medias/class_relationship.svg)

![Design decision chat](./medias/chat-design-decision.png)

[Watch the design decision screencast](./medias/screencast-design-decision.webm)