
---

## 3. Buyer search behaviour (read before choosing keywords)

Two findings from the live autocomplete data should drive every metadata decision.

### 3.1 Buyers type "log book" as two words

Amazon's US autocomplete, 10 December 2026 [V]:

| Prefix typed | Suggestions returned |
|---|---|
| woodworking log book (complete phrase) | "woodworking log book", "woodworking hours log book", "woodworking project log book" |
| woodworking logbook (one word) | *(none)* |
| woodworking record book | *(none)* |
| woodworking project tracker | *(none)* |
| woodworking shop journal | *(none)* |

Google US shows the same asymmetry: "woodworking log book" returns itself; "woodworking logbook" returns only "woodwork logbook" [V].

**Consequence:** the title must contain **"Log Book" as two words**, exactly as shoppers type it.

### 3.2 "Woodturning logbook" and "lathe turning logbook" are not queries people type

| Prefix typed | Amazon US | Google US |
|---|---|---|
| woodturning logbook | *(none)* | *(none)* |
| lathe turning logbook | *(none)* | *(none)* |
| lathe turning log book | *(none)* | not tested |
| woodturning journal | *(none)* | "woodturning journal", then unrelated queries |
| woodturning notebook | *(none)* | not tested |
| woodturning project | "woodturning project kits", "woodturning projects", "woodturning projects book", "woodturning projects for beginners", "24 woodturning projects", "weekend woodturning projects, book", "woodturning spindle projects" | not tested |

**Consequence:** the turning half of the concept must ride inside a woodworking log book title and be carried by keywords and the description. A standalone "Woodturning Logbook" title would target a phrase with no measurable evidence of demand. This is the single most important strategic finding in the document.

### 3.3 The 60-character title guidance versus competitor practice

KDP's keyword page states: *"Customers are more likely to skim past long titles (over 60 characters)."* [V]

Competitor titles ignore this [V]:

| Competitor | Title length (characters) |
|---|---|
| B0BKS5Q63F | 194 |
| B0BQY232V4 | 158 |
| Arty Moon "Woodworker's Project Journal: Professional Shop Log Book and Project Planner for Woodworking, Carpentry, and DIY Furniture Projects — Includes Cut Lists, Tool Inventories, and Blueprint Sketch Sheets" | ≈ 190 |

KDP's metadata rules also say a title may not contain "repeated generic keywords" (for example "notebook", "journal", "gifts", "books") [V]. The niche leader's title contains both "Book" (twice) and "DIY Gift"; the #3 title contains "Notebook", "Journal", "Log Book", "Tracker" and "Record Book". These titles exist and sell, but that is not a guarantee they would pass review today. **Do not copy them.** The titles in §4 stay under 85 characters, use each significant word once, and avoid "notebook", "journal", "gifts" and "books".

---

## 4. KDP metadata — titles and subtitles

KDP rule [V]: the title on the product page must match the title on the cover; title plus subtitle together must be under 200 characters. The character counts below are of title alone and title + subtitle [C].

### 4.1 Primary recommendation (keyword-led)

| Field | Text | Chars |
|---|---|---|
| **Title** | **Woodworking & Lathe Turning Log Book** | 36 |
| **Subtitle** | **Project Records for Woodworkers and Woodturners** | 47 (total 83) |
| **Series** | Leave blank — low-content books cannot be in a series [V] | — |

**Why:** it contains the verified two-word query "woodworking … log book" and names the turning audience without targeting a phrase nobody types. At 36 characters it is among the shortest titles in the set, which helps thumbnail legibility in search results and is consistent with KDP's 60-character guidance. "Log Book" rather than "Logbook" matches how shoppers type (§3.1).

### 4.2 Alternatives

| Option | Title | Subtitle | Title chars | Total chars | Trade-off [E] |
|---|---|---|---|---|---|
| B | The Woodworker's & Woodturner's Logbook | Project Records, Cut Lists, and Turning Notes | 39 | 84 | More descriptive, but uses the one-word "Logbook" that no one types and is less scannable than the primary. |
| C | Woodworking & Lathe Turning Project Logbook | A Shop Record Book for Builds and Turnings | 43 | 85 | Adds "Project", which is in two verified queries ("woodworking project log book", "woodworking project journal"); but again one-word "Logbook". |
| D | Woodworking and Lathe Turning Log Book | Plan, Build, Turn, and Record Every Project | 36 | 79 | Uses "and" instead of "&"; reads more naturally, slightly less scannable. |
| E | The Woodworking & Lathe Turning Logbook | A Workshop Companion for Recording Projects | 39 | 82 | Softer "companion" framing; better for gift buyers. |
| F | Woodworking and Lathe Turning Logbook | Build Logs for the Bench and the Lathe | 37 | 75 | Shortest total; one-word "Logbook". |
| G | Woodworking & Lathe Turning Logbook | Materials, Measurements, and Finishing Records | 35 | 81 | Emphasises what is recorded; one-word "Logbook". |
| H | Woodturner's & Woodworker's Project Logbook | Speeds, Tools, Materials, and Finishes | 43 | 81 | Leads with turners — only sensible if the book is mostly about turning. Not recommended. |
| I | The Shop Logbook for Woodworkers and Woodturners | Woodworking & Lathe Turning Records | 48 | 83 | "Shop" framing, but buries the primary keyword in the subtitle. |
| J | Woodworking & Lathe Turning Log Book | 50 Project Records for the Bench and the Lathe | 36 | 82 | States the capacity — useful if the interior has exactly 50 project spreads. |

### 4.3 Title decisions to avoid

- **Do not** put "notebook", "journal", "gifts" or "books" in the title — KDP names these as repeated generic keywords that are not allowed [V].
- **Do not** repeat the same word in title and subtitle (the primary title's subtitle deliberately says "Records", not "Log Book" again).
- **Do not** use "Woodturning Logbook" alone, or "Lathe Turning Logbook" alone (§3.2).
- **Do not** add a series name. Low-content books are not eligible for series, regardless of ISBN choice [V].

---

## 5. KDP metadata — description

KDP rules [V]: maximum 4,000 characters including HTML; supported tags are `<br>`, `<p>`, `<b>`, `<em>`, `<i>`, `<u>`, `<h4>`–`<h6>`, `<ol>`/`<ul>` with `<li>` (h1–h3 are not supported); two `<br>` tags are needed for a blank line; no URLs, email addresses or phone numbers; no reviews, quotes or testimonials; no requests for reviews; no advertisements or promotions; no time-sensitive information; no price or availability; no Unicode emojis; no keyword or "book tags" phrases. See the end of §5.4 for what "keyword phrases" means in practice.

### 5.1 Primary description (ready to paste) — 1,470 characters including HTML [C]

```html
<h4>Keep every build on record, from the first sketch to the final coat.</h4>
<p>Good work comes from remembering what worked. This log book gives woodworkers and woodturners one place to record each project: the design, the materials, the tool setups, the measurements, and the finish that made it look right.</p>
<h4>One two-page spread for each project</h4>
<ul>
<li>Project name, dates, wood species and a notes area for the idea behind the build</li>
<li>Cut list and materials table with quantities, dimensions and cost</li>
<li>Tool and machine settings: blade, bit, speed and angle</li>
<li>Finishing record: product, number of coats, final sanding grit and result</li>
<li>Dot-grid sketch page for drawings, joinery details and layout plans</li>
</ul>
<h4>For the lathe as well as the bench</h4>
<p>Turning projects get the same record sheet plus space for the details that matter on the lathe: blank size and condition, speed, tools used, sanding grits and finish results. Whether you are turning a bowl or building a bookcase, every project gets the same page layout, so your records stay consistent and easy to compare.</p>
<h4>Built for the workshop</h4>
<ul>
<li>50 project spreads</li>
<li>Project index to find any build again</li>
<li>8.5 x 11 inch pages with room to draw</li>
<li>120 pages</li>
</ul>
<p>A practical record book for the home shop, the professional bench and the production turner. Keep it on the workbench and fill it in as you go.</p>
```

**Character count check [C]:** 1,470 characters including HTML tags and line breaks; 1,314 without the tags. Both are well inside the 4,000-character limit.

**Every number in this text is a commitment.** "50 project spreads", "120 pages", "8.5 x 11", "Project index" and "dot-grid" must all be true of the finished interior before this description is used. If the interior differs, edit the text — do not edit the claims to fit the text.

### 5.2 Shorter alternative (for a cover back panel or a simpler listing) — 510 characters including HTML [C]

```html
<p><b>Woodworking &amp; Lathe Turning Log Book</b></p>
<p>A record book for woodworkers and woodturners. Each two-page spread holds one project: cut list, materials and costs, tool and machine settings, finishing details, and a dot-grid page for sketches.</p>
<p>Turning projects also have space for blank size, speed, tools, sanding grits and finish results. 50 project spreads, a project index, 120 pages, 8.5 x 11 inches.</p>
<p>Built for the home shop, the professional bench and the production turner.</p>
```

### 5.3 Description with plain-text formatting (no HTML) — 1,333 characters [C]

Use this only if the HTML version fails to render as expected in the KDP preview. KDP's own guidance is to use HTML, so this is a fallback.

```text
Keep every build on record, from the first sketch to the final coat.

Good work comes from remembering what worked. This log book gives woodworkers and woodturners one place to record each project: the design, the materials, the tool setups, the measurements, and the finish that made it look right.

ONE TWO-PAGE SPREAD FOR EACH PROJECT
- Project name, dates, wood species and a notes area for the idea behind the build
- Cut list and materials table with quantities, dimensions and cost
- Tool and machine settings: blade, bit, speed and angle
- Finishing record: product, number of coats, final sanding grit and result
- Dot-grid sketch page for drawings, joinery details and layout plans

FOR THE LATHE AS WELL AS THE BENCH
Turning projects get the same record sheet plus space for the details that matter on the lathe: blank size and condition, speed, tools used, sanding grits and finish results. Whether you are turning a bowl or building a bookcase, every project gets the same page layout, so your records stay consistent and easy to compare.

BUILT FOR THE WORKSHOP
- 50 project spreads
- Project index to find any build again
- 8.5 x 11 inch pages with room to draw
- 120 pages

A practical record book for the home shop, the professional bench and the production turner. Keep it on the workbench and fill it in as you go.
```

### 5.4 What was deliberately left out, and why

- **No reviews, quotes, testimonials or star ratings** — prohibited [V], and the book has none yet anyway.
- **No "gift for men / gift for woodworkers" language** — KDP prohibits promotional material in descriptions [V], and the category's reliance on gift language is one of the weaknesses this book should avoid [E].
- **No URLs, emails, prices, dates or availability statements** — prohibited [V].
- **No emojis** — prohibited [V], and they do not suit the product.
- **No keyword list at the bottom** — KDP prohibits "any keywords or book tags phrases" in the description [V]. Search terms belong in the seven keyword fields (§6.1). The description should read as prose that happens to use the right words.
- **No "best-selling", "most popular" or rank claims** — KDP's metadata guidelines prohibit sales-rank and promotional references [V].

---

## 6. KDP metadata — keywords, categories and BISAC

### 6.1 Keyword strategy

**Rules (KDP, verified 10 December 2026) [V]:**

- Up to **seven** keywords or short phrases. (The keyword page fetched did not state the per-field character limit; KDP shows it inside the text field at setup.)
- Do not repeat information already in the title, author, or categories.
- Do not use words already in the book's categories.
- Avoid subjective claims ("best", "top"), time-sensitive words ("2026", "new"), spelling errors, and variants of spacing, punctuation, capitalisation or pluralisation.
- Avoid other authors' or books' names, brand names, Amazon programme names, quotation marks around search terms, and HTML tags.
- Keywords can be changed as often as you like.

**Where the demand is, by evidence (from §1.2):**

| Evidence tier | Phrases |
|---|---|
| Amazon **and** Google autocomplete | woodworking log book; woodworking project log book; woodworking project journal |
| Amazon autocomplete only | woodworking journal; woodworking notebook (+ drawing / graph paper / project / planning variants); woodworking planner; woodworking hours log book |
| Google autocomplete only | woodworking shop journal; woodturning journal |
| No autocomplete anywhere | woodturning logbook; lathe turning logbook; woodworking project tracker; woodworking record book |

**Keyword plan — seven fields, each a short phrase, no word repeated across fields** [E, built on V evidence]:

| # | Keyword field | Chars [C] | Why this phrase | Evidence |
|---|---|---|---|---|
| 1 | `woodturning journal planner` | 27 | The only woodturning phrase with any autocomplete signal ("woodturning journal" on Google). Carries the turning audience without targeting a dead phrase. | Google autocomplete [V] |
| 2 | `wood shop notebook organizer` | 28 | Covers "woodworking notebook" (Amazon) and "woodworking shop journal" (Google) in one field. | Amazon + Google autocomplete [V] |
| 3 | `workshop hours tracker` | 22 | Amazon's own suggestion after "woodworking log book" was "woodworking hours log book". No competitor uses this angle. | Amazon autocomplete [V] |
| 4 | `cut list materials lumber` | 25 | The feature buyers read in the description: cut lists, materials, board feet. | Competitor interiors and descriptions [V] |
| 5 | `sketch grid graph paper` | 23 | Amazon suggests "graph paper notebook woodworking" and "woodworking drawing notebook"; dot-grid pages appear in most 2026 titles. | Amazon autocomplete [V] |
| 6 | `sanding grit finish stain` | 25 | The finish log is the most repeated feature across competitors, including the woodturning title (W3) that lists "Sanding Grits, and Finish Results". | Competitor titles [V] |
| 7 | `bowl spindle pen blanks speed rpm` | 33 | Lathe-specific vocabulary that no woodworking logbook targets. "Woodturning spindle projects" appears in Amazon autocomplete. | Amazon autocomplete [V] |

**Checks run on this set [C]:** 28 words in total, **28 distinct** — no word is repeated across the seven fields. No word from the title ("woodworking", "lathe", "turning", "log", "book") or from the subtitle ("project", "records", "woodworkers", "woodturners") is reused. No quotation marks, brands, author names, years, or subjective claims. No plurals paired with their singular forms.

**Two deliberate omissions:**

- **"woodworking project tracker"** and **"woodworking record book"** (508 and 576 competing products) are left out because both contain words already in the title/subtitle ("project", "record"). Amazon indexes the title, subtitle, description and keywords together, so the book already ranks for those words through its title and description.
- **"woodturning logbook" / "lathe turning logbook"** are left out as keyword fields. They have no autocomplete evidence, and "lathe" and "turning" are already in the title. Putting them in a keyword field would add no new indexed words.

**Alternates** (swap in if a field is rejected or if the interior changes):

| Alternate | Replaces | When to use |
|---|---|---|
| `bowl gouge spindle roughing` | #7 | If the book has no speed/RPM fields. |
| `wood species janka hardness` | #4 | If the book includes a wood-species reference table. |
| `tool inventory maintenance log` | #3 | If the book includes tool-inventory pages. |
| `commission client cost budget` | #2 | If the book is aimed at professional / commission work. |
| `blank moisture green wood` | #6 | If the turning section emphasises green-wood turning. |

### 6.2 Categories — recommended

**How categories work on KDP [V]:** you may choose up to **three** categories. They are selected inside the KDP title setup, where the picker shows only categories that are available for your format and marketplace. A category may take up to 72 hours to appear on the product page. KDP may change a category that does not match the book. Amazon's store category links are the way to find which categories exist.

**Important limitation [U]:** KDP's category picker requires signing in, so I could not confirm which of the categories below are selectable for a new US paperback. The browse paths below were verified live on Amazon.com on 10 December 2026 [V]. **Confirm each one in the KDP picker at setup.** If a path is not selectable, work down the fallback list.

**Recommended three, in priority order:**

| Priority | Category (Amazon.com browse path) | Node | Why [E] | Evidence |
|---|---|---|---|---|
| 1 | Books › Crafts, Hobbies & Home › Home Improvement & Design › How-to & Home Improvements › **Woodworking › Projects** | 5195 | Where every direct competitor is filed: the niche leader, B0BKS5Q63F, Arty Moon, Inkages, Studio15 and Tachichat all show this breadcrumb. | Breadcrumbs on live product pages [V] |
| 2 | Books › Crafts, Hobbies & Home › Home Improvement & Design › How-to & Home Improvements › **Carpentry** | 5343 | Second breadcrumb on B0BKS5Q63F (#51) and Inkages (#782); P.M Son Entries is #916. | Competitor category ranks [S] |
| 3 | Books › Crafts, Hobbies & Home › Home Improvement & Design › How-to & Home Improvements › **Hand Tools** | 5369 | The niche leader is **#3 on this live list today** — the only list where a logbook is a top-three seller. Inkages is #218. | Live Best Sellers page [V]; Inkages rank [S] |

**Fallbacks, in order of preference:**

| Order | Category | Node | Note |
|---|---|---|---|
| 4 | Books › Crafts, Hobbies & Home › Home Improvement & Design › How-to & Home Improvements › **Woodworking › Tools** | 5197 | Sibling of Projects under Woodworking. |
| 5 | Books › Crafts, Hobbies & Home › Home Improvement & Design › How-to & Home Improvements › **Woodworking › Furniture & Carpentry** | 5192 | The third Woodworking subcategory. |
| 6 | Books › Crafts, Hobbies & Home › Home Improvement & Design › How-to & Home Improvements › **Do-It-Yourself** | 5361 | Broader; P.M Son Entries is #3,258 here, Leighton Crafts #7,772. |
| 7 | Books › Crafts, Hobbies & Home › Home Improvement & Design › How-to & Home Improvements › **Power Tools** | 5385 | Broad; likely a poor fit for a paper logbook. |

**Categories to avoid, and why [E]:**

| Category | Reason |
|---|---|
| **Carving Crafts** | Three competitors carry a rank here (B0BKS5Q63F #29, Quiet Fox #133, B0GX5M2KSZ #28) because the category is small and easy to rank in. But carving is a different craft from woodworking or turning, and KDP may reclassify a book that does not match its category [V]. Studio15's "#1 New Release in Carving Crafts" badge is a symptom of the same mismatch. |
| Wooden Toys, Home Furniture, Home Design & Construction | Competitors appear here (B0GX5M2KSZ #17 Wooden Toys; B0H51JGCG5 #648 Home Furniture), but they are not accurate for this book. |
| Any "Blank Books" or "Notebooks" category | Inaccurate for a structured logbook, and KDP's low-content policy is about format, not about which category you pick. |

### 6.3 BISAC codes (for your own records, distributors and library data)

KDP does not ask for BISAC codes, but Bowker, library suppliers and some distributors do. These are the current codes from the BISG 2024/2025 lists [V].

| Use | Code | Heading |
|---|---|---|
| Primary | CRA042000 | CRAFTS & HOBBIES / Woodwork |
| Secondary | CRA032000 | CRAFTS & HOBBIES / Reference |
| Secondary | HOM001000 | HOUSE & HOME / Do-It-Yourself / Carpentry |
| Only if the book is filed as a blank book | NON000000 | NON-CLASSIFIABLE — BISG: "If your title does not have subject content, i.e. a blank book, please use the Non-Classifiable term" |

**Note:** this logbook has structured, subject-specific content, so CRA042000 is the correct primary code; NON000000 is listed only because some distributors ask for it for blank books. HOM006000 is *not* Carpentry (it is Electrical) — a common mistake.

### 6.4 Other KDP fields

| Field | Setting | Reason |
|---|---|---|
| Series | **Blank** | Low-content books cannot be in a series, regardless of ISBN option [V]. |
| Edition | Blank or "First" | — |
| Language | English | — |
| Publisher | Your KDP account name (or "Independently published") | — |
| Publication date | Leave to KDP | Low-content books have no Release Date option [V]. |
| Age range / reading age | Leave blank | Not a children's book. |
| Grade level | Blank | — |
| Illustrations / photographs | "No" unless the interior contains images | — |
| ISBN | See §8.4 | — |
| Low-content checkbox | **Tick it** | KDP: "Under Categories you need to check the Low-content box. Please note that if you do not select this box, or select a different box, your book will be rejected." [V] |
| Expanded Distribution | Not available | "Expanded Distribution is not supported for low-content books, regardless of the ISBN option you select." [V] |
