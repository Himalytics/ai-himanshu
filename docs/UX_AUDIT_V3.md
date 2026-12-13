# Portfolio UX review and guided exploration

Review date: December 13, 2026. This is a research-informed heuristic review and implementation record, not a visitor study or a claim that reviewers endorsed this website. The repository issue list contained implementation pull requests, not independent visitor reviews. Visitor submissions and testimonials are intentionally outside this revision, following the owner's preference.

## Audience and tasks

A recruiter should quickly understand Himanshu's work and find the résumé. A technical reviewer should be able to examine a project's approach, results, status and limitations. Both should be able to move from a project into a contextual conversation, or share the project without copying instructions for navigating the website.

The existing midnight navy/cyan/violet identity is retained. This review applies published portfolio principles to a data/AI engineering portfolio; the hiring research below studied UX portfolios, so it is a design inference rather than evidence about this site's actual recruiting conversion.

## Findings from the live-site audit

| Observation | Design response | Review task |
| --- | --- | --- |
| The main visual explains the website's infrastructure before showing a visitor why a project matters | Replace the hero architecture panel with three manually browsable featured projects; retain the architecture behind “Look under the hood” | Explore a project, its approach, and its limitations without leaving the overview |
| The project explorer presents many controls and 24 entries at once | Add focus-based curation on the overview and disclose secondary scope/status/sort controls on request | Pick a discipline, then carry that choice into the complete explorer |
| Project detail is a long text block with no shareable location | Add result-first sections, keyboard-operable tabs, reviewed-project URL routes, copy link and adjacent-project navigation | Open, share, refresh and return from an individual case study |
| Several body paragraphs and mobile labels were small | Increase body copy, labels, status text and tap areas; strengthen surface/text separation in both themes | Read project descriptions and operate controls on small screens |
| Navigation can require scrolling back through a long project catalogue | Add a keyboard-accessible back-to-top control; preserve command search and existing filters | Return to navigation without losing the current search/filter choices |

These are heuristic observations. They do not establish how often visitors experience a problem or a measured improvement in engagement.

## Research and application

1. **Nielsen Norman Group: [Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/).** Prioritize common decisions and reveal secondary functionality on demand. Applied to the architecture explanation and secondary explorer filters; résumé access, project search and AI navigation remain directly available.
2. **Nielsen Norman Group: [5 Steps to Creating a UX-Design Portfolio](https://www.nngroup.com/articles/ux-design-portfolios/).** Present a curated set of case studies, clarify contribution and constraints, and make content scannable. Applied through focus-based project selection and visible results/scope. This is an adaptation of UX-portfolio research, not a data-engineering hiring benchmark.
3. **W3C WAI: [Target Size (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html).** Pointer targets need adequate size or spacing. Most prominent controls aim for 44 px; this is a design choice above the 24 px minimum criterion, which has documented exceptions. Automated scans alone cannot certify full WCAG compliance.
4. **W3C WAI: [Animation from Interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html).** Avoid unnecessary motion and respect user preferences. The featured project story is manually advanced, with no autoplay, parallax or forced animation. Existing motion preferences and operating-system reduction remain supported.
5. **Google web.dev: [Interaction to Next Paint](https://web.dev/articles/inp).** Immediate visual feedback matters throughout a visit. Interactions update local DOM and reviewed data; this revision adds no UI framework, tracking service or external font dependency. The published good-INP threshold is a target, not a score measured for this deployment. Field Core Web Vitals and recruiter engagement remain unmeasured.

## Implemented interaction contract

- The hero presents three existing reviewed projects, with independent idea/implementation/evidence tabs and manual next/previous controls. Arrow keys, Home and End operate tab groups; focus and selected states remain distinct from decorative artwork.
- A work focus shows at most four relevant existing projects. “All … projects” opens the complete explorer with that discipline selected. It does not relabel prototypes as deployed work or add fabricated results.
- `#projects/<reviewed-project-id>` opens the case study on direct load or refresh. Unknown IDs do not render arbitrary content. The route updates the document title. Adjacent navigation replaces the current project route, while browser Back returns to the prior page. Closing a directly loaded case returns to the explorer.
- Case studies show results and scope first, with implementation in a second tab. Source/demo links remain allowlisted HTTPS URLs; missing public links remain hidden. Copy project link copies only the public URL, not chat content or private records.
- Existing bookmarks, comparisons, grid/list preference, themes, résumé expansion, skill search, source drawers, draft clearing/recovery and explicit conversation export remain supported. The private owner controls stay hidden from public visitors.
- No visitor feedback endpoint, external analytics, form service, new model call, factual source revision or résumé/PDF replacement is added.

## Validation

The browser regression script now covers the new focus, route, sharing, keyboard and disclosure behavior as well as the existing interaction groups. CI runs Chromium against a temporary local public application with intercepted chat fixtures and checks 360/390/768/1440 px layouts. Optional axe-core checks cover the main pages, project dialog and display dialog at mobile/desktop widths in both themes and both accent palettes. Screenshots and reports are uploaded as the `ui-v3-browser-review` Actions artifact, even when a later assertion fails.

Local state/asset/Markdown checks and the Wrangler dry run should be reviewed alongside the actual CI outcome; their success does not establish user satisfaction or answer accuracy. The cloud-browser desktop review verified story switching, section switching, URL updates, adjacent-project navigation and browser Back without horizontal overflow. The local Chromium launcher was unavailable in this workspace, so automated responsive checks are performed in CI rather than reported as local passes.

After deployment, a useful real-user check is to ask a recruiter or peer to find a relevant project, explain its scope, download the résumé and share a case study. Observe completion and confusion before asking for aesthetic opinions. No such participant study has been conducted in this task, and no reviews have been solicited or invented.
