# User Stories - Feedback Collection App

Stories are grouped by the core features in `mvp_concept.md`. Each has acceptance criteria
that will become automated tests.

**Personas:** *Respondent* (end user or tester giving feedback) · *Founder* · *UX researcher* · *Product manager*
**Priority:** **Must** = needed for the MVP launch · **Should** = include if the sprint allows

| # | Persona | Feature | Priority |
|---|---------|---------|----------|
| 1 | Respondent | Feedback form | Must |
| 2 | Respondent | Feedback form | Must |
| 3 | Respondent | Feedback form | Must |
| 4 | Respondent | Feedback form | Must |
| 5 | Founder | Create a board | Must |
| 6 | Founder | Create a board | Must |
| 7 | Product manager | Dashboard | Must |
| 8 | UX researcher | Dashboard search | Must |
| 9 | Product manager | Dashboard filters | Must |
| 10 | Founder | Summary statistics | Must |
| 11 | UX researcher | CSV export | Must |
| 12 | Respondent / Founder | 100-entry limit | Must |
| 13 | Founder | Abuse protection | Should |

---

## User Story 1
As a user, I want to submit feedback through a form so that I can share my thoughts quickly.

**Acceptance criteria**
- The form opens from the shared link without sign-up or login.
- The message field is required, between 1 and 1,000 characters; a counter shows the characters left.
- Submitting a valid form saves the entry and takes under a minute on a phone.

## User Story 2
As a respondent, I want to give a 1–5 rating and choose a category (Bug, Idea, Praise, Other) so that my feedback is easy to classify.

**Acceptance criteria**
- The rating is required and accepts only whole numbers from 1 to 5.
- The category is required and must be one of the four listed values; the server rejects anything else.

## User Story 3
As a respondent, I want to see a confirmation after submitting, or a clear message if something is wrong, so that I know my feedback was received.

**Acceptance criteria**
- A successful submission shows "Thanks, your feedback was sent" and clears the form.
- Invalid input shows an error next to the field, and the text already entered is kept.
- The server validates the same rules as the browser and returns `400` with field-level errors.

## User Story 4
As a respondent, I want to leave my email optionally so that the team can follow up only if I agree.

**Acceptance criteria**
- The email field is labelled "optional"; an empty email is accepted.
- An email that is filled in must have a valid format.
- No email is stored when the field is empty.

## User Story 5
As a founder, I want to create a feedback board by just typing a name so that I can start collecting feedback in under a minute.

**Acceptance criteria**
- The board name is required (1–80 characters); no account is needed.
- After creation the page shows two links: a **public form link** and a **private dashboard link**.
- The page warns that the dashboard link is shown only once and should be saved.

## User Story 6
As a founder, I want my dashboard to be reachable only through a secret link so that respondents cannot read other people's feedback.

**Acceptance criteria**
- The dashboard link contains a random token of at least 128 bits; only a hash of the token is stored.
- The form link does not reveal the dashboard link.
- A wrong or missing token returns `404` and gives no hint whether the board exists.
- Each link has a "Copy" button.

## User Story 7
As a product manager, I want to see all feedback for my board, newest first, so that I can follow what users are saying.

**Acceptance criteria**
- Each entry shows date and time, rating, category, message and email (if given).
- The list is sorted by submission time, newest first.
- An empty board shows "No feedback yet", with the form link to share.

## User Story 8
As a UX researcher, I want to search feedback by keyword so that I can find recurring themes quickly.

**Acceptance criteria**
- Search matches text in the message, ignoring upper/lower case.
- Results update without reloading the page.
- No match shows "No feedback matches your search".

## User Story 9
As a product manager, I want to filter feedback by category and rating so that I can focus on bugs or low ratings before a planning meeting.

**Acceptance criteria**
- Filters: category (any of the four, or all) and minimum rating (1–5).
- Filters combine with each other and with search (AND).
- A "Clear filters" button resets the view.

## User Story 10
As a founder, I want summary statistics at the top of the dashboard so that I can see overall sentiment at a glance.

**Acceptance criteria**
- The dashboard shows total entries, average rating (1 decimal), number of entries per rating (1–5) and per category.
- The statistics reflect the current search and filters.
- With no entries, the average shows "–" instead of `0` or an error.

## User Story 11
As a UX researcher, I want to export feedback as a CSV file so that I can analyse it in a spreadsheet.

**Acceptance criteria**
- The export respects the current search and filters; with none set, it exports all entries.
- Columns: `submitted_at, rating, category, message, email`; UTF-8 with a header row.
- Commas, quotes and line breaks in messages are escaped correctly.
- Values starting with `=`, `+`, `-` or `@` are prefixed with `'` so spreadsheets do not run them as formulas.
- The file opens correctly in Excel and Google Sheets, accented characters included.

## User Story 12
As a respondent, I want to be told when a board is no longer accepting feedback so that I don't waste time filling in the form.

**Acceptance criteria**
- A board accepts at most 100 entries; the 101st submission returns `409` and is not saved.
- When the board is full, the form page shows "This board is full" instead of the form.
- The dashboard shows "N / 100 entries", so the founder can see the limit coming.

## User Story 13
As a founder, I want basic protection against spam submissions so that one person cannot fill my board with junk.

**Acceptance criteria**
- More than 5 submissions per minute from the same IP to the same board returns `429`, with a "try again later" message.
- IP addresses are stored only as a salted hash, are used only for rate limiting, and are deleted after 24 hours.
- Input length limits (name 80, message 1,000, email 254 characters) are enforced on the server.
