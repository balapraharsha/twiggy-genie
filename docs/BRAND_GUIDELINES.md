# Twiggy Genie · brand guide

**Good food starts with a conversation.** An intelligent food ordering experience, built around your preferences.

The mark combines a shallow bowl, three strokes of steam and a short conversation tail. The bowl beat two alternatives, a route drawn around a plate and a folded leaf, because the silhouette remained legible at favicon size.

|Asset|Use|
|---|---|
|[Full lockup](assets/brand/light.svg) · [Dark](assets/brand/dark.svg) · [Single color](assets/brand/mono.svg)|Keep the icon to the left. Leave half the bowl height clear. Never stretch or add a glow.|
|[App mark](../ui/mark.svg)|Use alone at 20 px or larger where possible. The favicon uses the same vector.|
|[Social preview](../ui/preview.png) · [Banner](assets/banner.png)|Use the 1200 × 630 composition for sharing and the wide version for repository documentation.|

## Design tokens

- Light surfaces use porcelain #F9F7F1 and warm white #FFFEFA. Ink is #202620 and secondary text #62665E. Use #B9431D for filled actions and #B53F1A for editorial emphasis. Keep #306740 for compatible results, #8A520C for caution and #A62D29 for errors.
- Dark surfaces use #1B201D and #242A26 with #FCF9EE text, #FF9D78 emphasis and #9BDB9F compatible states. Use the semantic variables in ui/style.css rather than hardcoding the light palette in a component.
- Georgia and a local serif fallback set display text. Segoe UI and Arial serve controls and prose. Use tabular figures for comparable values. No external font request is required.
- Start with a four-pixel spacing unit, 8–16 px gaps and 20–28 px panel padding. Use 11 px control radii and 16 px grouped surfaces. Keep the conversation open and use a distinct frame for each dish.
- ui/icons.js draws 24-unit symbols with 1.8-unit rounded strokes and currentColor. Decorative vectors are hidden from assistive technology. Label the button itself. The food art is illustrative, never a photograph or a claim about a specific dish.
- Movement is limited to brief transitions and active waiting. Respect reduced motion. Keep focus visible, use actual buttons and announce progress without exposing model reasoning.
- Say “No kitchens are open” when availability is zero. Say “No declared peanut ingredient” only with matching data. Never promise an allergen-free meal. Display the total before requesting approval and make simulation explicit.
