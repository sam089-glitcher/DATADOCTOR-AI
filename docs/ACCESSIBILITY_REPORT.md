# Accessibility findings

The audit used the existing axe-core 4.14.1 package under MPL-2.0, recorded as a development dependency for reproducible checks. The browser runner injected axe only into the local test page and selected wcag2a, wcag2aa, wcag21a and wcag21aa tags. Each measured state ran at 1440×900 in Chromium. Width checks and screenshots ran at seven sizes. These are separate tests.

| Area | Evidence |
|---|---|
| Landing page | Four nested-interactive violations before changes. Separated video controls and destination links, removed nested CTA buttons. |
| Contrast | Sidebar headings scored 3.16 against white, inactive dark links 2.03 and selected badges 2.15. Replaced low-contrast colors and translucent badges. |
| Form labels | Named the dataset version selector, chart method selector, transformation category, method and filter. |
| Charts | Added slice names, textual missing-value and health summaries. The class chart also lists counts. Color remains supplementary. Some other visualizations still require manual equivalent-content review. |
| Focus | Browser tests open the menu by Enter at tablet and phone widths, verify focus enters the panel, close with Escape and verify trigger focus. The panel has a dialog role, a tab loop and a skip link. Native confirmation dialogs remain browser-managed. |
| Error communication | Validation is exercised with a short password and quota denial. Shared error and success messages now use alert or status semantics. |
| Motion and text | Used reduced-motion browser settings, CSS to limit motion, static chart series and larger mobile field text. Checked page width with scrollable tables left intact. |

The after run reported zero violations in the selected axe rules on 30 desktop states. This is not a WCAG conformance assessment. The [observations](audit-screenshots/after/observations.json) list tested controls. A control appearing in a snapshot does not mean all its interactions were independently verified.

## Human checks still required

Test NVDA and VoiceOver reading order, chart interpretation, announcements after asynchronous updates, all popup and recovery paths, high contrast mode, 200–400% zoom, long localized labels, mobile touch targets and form entry on physical iOS and Android devices. Repeat in Firefox and WebKit. Verify the contrast of every interactive state over live content. Desktop axe does not establish mobile or complete dark-theme accessibility.
