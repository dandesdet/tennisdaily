# Tennis Daily: targeted design polish

## Design read
A local tennis publication and directory for Tashkent players. Preserve the established editorial identity and improve first-use clarity, text contrast and narrow-screen fit. Use the existing native HTML/CSS implementation.

DESIGN_VARIANCE: 4. MOTION_INTENSITY: 3. VISUAL_DENSITY: 5.
Existing requested snow, reel gestures, menu behavior and submission feedback stay. Add no decorative motion.

## Audit before changes, 13 December 2026
- Brand: white paper #FFFFFF, ink #111111, ball #DCEB4C, court green #1E4D3A. Literata headings and Golos Text body. Preserve wordmark, ball and supplied photos.
- Shape system: large cards 24px, inner surfaces 12px, inputs 8px, pill actions. Coach panel radius remains concentric with its outer card.
- Information architecture: tournaments, results, news, courts, clubs and coaches. Preserve routes, section IDs, navigation labels, booking links and form fields.
- First screen: one main Telegram action is mixed with explanatory microcopy and an installation shortcut. The intro has three clauses. The installation instructions already exist in the footer.
- Coach cards: rgba(22,27,30,.6) with a 23px backdrop blur. Text contrast varies with the photograph; secondary white text is especially sensitive to bright photos.
- Narrow screens: several grids use intrinsic 1fr minimums, section headings retain fixed 40px sizing, and long labels can exceed a 320px viewport. Real horizontal video carousels should remain scrollable.
- SEO: current routes, titles, descriptions, canonical URLs, structured data and post IDs are retained. No content facts, tournament counts or source claims change.

## Three changes
1. Focus the first screen: shorter RU/UZ/EN intro, one primary action, installation instructions retained in the footer, slightly tighter vertical rhythm.
2. Make coach text readable: a consistent dark translucent surface, less blur, minimum AA contrast for secondary text, opaque fallback for reduced transparency.
3. Make mobile sizing robust: shrinkable grids and cards, fluid section headings, wrapping long prose and links, and bounded actions. Fix the cause of overflow rather than hiding the whole page horizontally.

## Scope of the taste skill
Use design-taste-frontend in preserve mode. Existing publication typography, Russian punctuation, semantic availability bars and real supplied photography take precedence over greenfield marketing defaults. No new UI framework, generated imagery, dark theme or replacement logo is needed for this bounded improvement.

## User refinement during this task
- Coach panels must have the same height. Desktop names should stay on one line with a shared font size per grid, without reserving a second line above short names.
- Profile names must never automatically hyphenate inside surnames. Natural wrapping at spaces is allowed.
