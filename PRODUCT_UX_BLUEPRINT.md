# UltraExtractor Product UX Blueprint

## 1. Full UX Strategy
- Position UltraExtractor as an AI-native developer workspace, not just a parser.
- Promise in one line: `Paste AI chat -> ship a structured project in minutes`.
- Primary moments: first parse success, first risk warning caught, first ZIP export.
- Product pillars: speed, trust, control, and local privacy.

## 2. UI Architecture
- Marketing + app in one shell for fast onboarding and conversion.
- Workspace split: `Input`, `Results`, `Insights`, `History`, `Preview`.
- Two-level interaction model:
- Level 1: broad flow guidance (hero -> workspace -> export).
- Level 2: expert controls (filters, reorder, keyboard, inline edit).

## 3. Component Hierarchy
- App Shell
- `TopBar`, `LandingSections`, `Workspace`, `Footer`
- Workspace
- `Sidebar`, `InputPanel`, `ResultsPanel`, `InsightsPanel`, `HistoryPanel`, `PreviewPane`
- Results Panel
- `ResultsToolbar`, `BlockList`, `BlockCard`, `RiskBadges`, `CodePreview`

## 4. Screen-by-Screen Breakdown
- Landing: hero, trust chips, features, before/after, extension, FAQ, pricing teaser.
- Workspace: upload/paste, option toggles, parse action, block review, ZIP export.
- Insights: framework guess, dominant language, extraction quality, path tree.
- History: local session snapshots with instant restore.

## 5. Tailwind Design System (Target)
- Tokens:
- `bg-primary`, `bg-elev`, `text-primary`, `text-muted`, `border-soft`, `brand`, `brand-2`, `success`, `warn`, `danger`.
- Utility rhythm:
- spacing multiples of `4`, radius scale `10/12/18`, blur and elevation layers.
- Component primitives:
- `GlassCard`, `Pill`, `DataBadge`, `PrimaryButton`, `PanelHeader`.

## 6. Color Palette
- Background: `#090d14`, `#0f1522`.
- Surface glass: `rgba(17,24,39,0.65)`.
- Brand: `#6b8cff`.
- Accent: `#6af0d2`.
- Success: `#2ed49f`.
- Warning: `#f4b860`.
- Danger: `#ff758d`.

## 7. Typography Scale
- Display: `Space Grotesk 600/700`.
- Body: `Inter 400/500/600`.
- Code: `JetBrains Mono 400/500`.
- Scale:
- `12`, `14`, `16`, `20`, `24`, `32`, `46`.

## 8. Animation System
- Interaction duration: `120-220ms`.
- Loading states: shimmer + subtle spinner.
- Success: short confetti burst on ZIP export.
- Expansion: block preview accordion with smooth height transition.

## 9. Responsive Behavior
- Desktop: 3-column workspace (`sidebar`, `main`, `preview`).
- Tablet: stacked columns with sticky action row.
- Mobile: single-column flow prioritizing paste/upload -> parse -> export.

## 10. React Component Plan (Future)
- `app/layout.tsx`: shell and theme.
- `app/page.tsx`: landing + workspace routing.
- `components/workspace/BlockCard.tsx`.
- `components/workspace/BlockList.tsx`.
- `components/workspace/PreviewPane.tsx`.
- `components/onboarding/OnboardingModal.tsx`.

## 11. Folder Structure (Next.js Target)
- `app/(marketing)/page.tsx`
- `app/workspace/page.tsx`
- `components/ui/*`
- `components/workspace/*`
- `lib/api/client.ts`
- `lib/state/useExtractionStore.ts`
- `lib/utils/*`
- `styles/globals.css`

## 12. Suggested Libraries
- UI: `TailwindCSS`, `shadcn/ui`.
- Motion: `Framer Motion`.
- Editor: `Monaco`.
- Data: `TanStack Query`.
- State: `Zustand`.
- Forms: `React Hook Form` + `Zod`.

## 13. Accessibility Improvements
- Semantic regions and headings.
- Keyboard shortcuts and focus states.
- High-contrast badges for risk levels.
- `prefers-reduced-motion` mode in animation layer.

## 14. Performance Optimizations
- Virtualize large block lists.
- Debounced search and filter.
- Lazy render expanded code panes.
- Incremental parsing stream (future enhancement).

## 15. Conversion Optimization
- Hero CTA repetition across scroll depth.
- Privacy-first trust chips near first CTA.
- Sample import button for zero-friction activation.
- Persistent “Launch Workspace” in sticky topbar.

## 16. SaaS Monetization UX
- Free local tier remains intact.
- Pro prompts in history, analytics, and team templates.
- Team tier surfaces: workspace sharing, policy and audit overlays.

## 17. Extension Redesign
- Compact dashboard with platform detection chip.
- Extraction metrics: blocks, chars, readiness.
- One-tap actions: refresh, send, copy, download.
- Localhost connection health indicator.

## 18. Landing Page Redesign
- Premium hero with workflow timeline.
- Trust and privacy messaging.
- Feature cards and before/after story.
- Extension showcase, supported platforms, FAQ, pricing preview.

## 19. Mobile UX Strategy
- Minimize visual noise.
- Keep primary CTA full-width.
- Collapse advanced options behind clear toggles.
- Maintain preview readability with mono font and overflow controls.

## 20. Dashboard Redesign
- Structured tri-panel workspace.
- Actionable sidebar stats.
- Results review with inline rename and risk badges.
- Insights and session restore integrated.

## 21. Developer Experience Improvements
- Keyboard-first controls.
- Drag reorder for block prioritization.
- Session persistence in local storage.
- Insight heuristics for framework/language/quality.

## 22. Empty States
- Input empty message with sample import CTA.
- Results empty state before first parse.
- History empty state before first session snapshot.

## 23. Loading States
- Parse status messaging and disabled action buttons.
- Server check state in extension popup.
- Progressive UI update on parse completion.

## 24. Error UX
- Clear parse failure and download failure messages.
- Unsupported platform warning in extension.
- Validation messaging kept concise and non-blocking.

## 25. Premium SaaS Polish Ideas
- Team templates for common project scaffolds.
- Shareable extraction report cards.
- Visual diff mode between extraction runs.
- Signed local audit logs for compliance-focused teams.

## Implementation Status In This Repo
- Upgraded Flask UI architecture to templates/static.
- Rebuilt web UX with premium landing + workspace flow.
- Added onboarding modal, keyboard shortcuts, drag reorder, session history, risk badges, live preview, and confetti success state.
- Redesigned extension popup with metrics and modern interaction model.
