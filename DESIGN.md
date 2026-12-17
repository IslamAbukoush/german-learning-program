# Deutsch

Deutsch is a single-user desktop vocabulary app. The library and setup share a paper surface. Study takes the entire window in ink. Use the three approved compositions as the reference for every change.

- [Library reference](design/references/library.png)
- [Deck setup reference](design/references/setup.png)
- [Study reference](design/references/study.png)

## Typography and materials

Instrument Serif Regular sets deck names, section titles, and the word being recalled. Instrument Sans sets controls, definitions, person and tense cues, numbers, and supporting information. Both fonts live in the application and load offline. Use tabular figures for changing counts. Preserve German capitalization and diacritics. Allow long words and phrases to wrap at narrow widths.

The shared stylesheet is `app/theme.css`. Paper is `#FAFAFA`, ink is `#151515`, secondary text on paper is `#575757`, and list rules are `#BCBCBC`. On ink, use paper text and neutral gray for secondary text. Use a 1 px divider, a 4 px corner radius for controls, and a minimum 44 px target. Use the same monochrome outline speaker and navigation chevrons everywhere. Keep faces flat and matte. Omit emoji, decorative badges, gradients, promotional text, and decorative imagery.

## Composition

Keep the masthead and back control on the same baseline across screens. The desktop spread uses roughly 6% horizontal gutters, a large left-hand title and count, and a wider right-hand index or form. Below 740 px, stack the title above the list. The library lists every available deck. Each entire row is clickable. Opening **Nouns** presents a ruled collection index starting with **Top 207 frequently used nouns** followed by eleven beginner topic collections. Study setup displays the actual filtered count and the most recent range when available. Every noun collection offers four modes — **German → English**, **English → German**, **Gender**, and **Plural** — updating the available count to match singular gendered nouns or nouns with a plural form. The primary action states the number of cards it will open.

The study view has one focus point. The study word is centered, progress stays top right, and the main action stays bottom center. The translation appears immediately below the prompt. Reserve answer space so reveal keeps the prompt stable. Scale from 55 px to 190 px on desktop according to cue length. Use smaller sizing on narrow windows. When a concrete word has an associated photograph, reveal it cleanly inside a matte 1 px bordered 4 px frame below the answer without adding placeholders on abstract words. Use the shared paper dialog for sources.

## Motion and input

All motion follows `cubic-bezier(.45,0,.55,1)`. A study transition lasts 800 ms. Fade out the preceding screen for the first 28%, then reveal the incoming composition. An answer takes 480 ms to fade in and settle upward by 4 px. Advancing takes 560 ms, split evenly across outgoing and incoming text. Hover and dialog transitions use 240 ms. Keep the study canvas steady across cards. Animate opacity and transform for word changes.

After reveal, pair the outlined **Practice again** action with the filled **Got it** action. The header counts cards recalled out of the original selection. Space reveals or confirms recall. Escape goes back one screen or closes a dialog. Actions retain native keyboard semantics and visible focus. Ignore extra presses during a transition and honor reduced motion.

Place the three vocabulary voice buttons (**Original**, **Eva**, **Bernd**) side by side below the German word, each with the monochrome outline speaker icon and voice name. On a revealed **Verbs** card, show the conjugations inline below the answer in a two-column covered-tile grid (singular left, plural right) with a tense selector, three voice toggles, and a **Reveal all / Hide all** control. Cover each conjugated form until clicked, then play the revealed form in the active voice on click. Highlight the playing control and stop it when another recording starts, the dialog closes, or the card changes.

For **Pronouns**, present a two-column paper index of all seven pronoun families (**Personal**, **Reflexive**, **Possessive**, **Demonstrative**, **Relative**, **Interrogative**, **Indefinite**) leading to a full-width dark ink covered-table study view. Label rows and columns in plain English with traditional case names in secondary text. Cover every German form in matte flat tiles that dissolve open on click, row/column toggle, or random-cell Spacebar drill, and play offline pronunciation in the selected voice when a revealed cell is clicked.

## Review

Compare the library, setup and study screens with the reference images at a desktop window size. Then test a narrow window, a compound verb answer, an invalid range, the first visit without history, and reduced motion. Use a full-speed round to judge reading cadence. Illustrative numbers in the mockups must always be replaced by actual counts.
