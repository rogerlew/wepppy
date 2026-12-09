# Show two palette swatches in the theme dropdown

## Progress

- [x] Record the approved background and primary color previews in the header contract.
- [x] Reuse the existing theme tokens, available choices and preference runtime.
- [x] Capture the dropdown and verify color samples, keyboard behavior and responsive placement across the header variants.

## Surprises & Discoveries

Regenerating the theme files initially omitted several existing disabled-button overrides because the converter only considered global mapping keys. The converter now carries explicit theme overrides into its output. Comparing every previous and current palette confirmed identical token values.

## Decision Log

Use a browser popover to render paired swatches beside names. The underlying native select handles theme changes and provides a usable fallback for older browsers. A separate checkmark identifies the active choice.

## Outcomes & Retrospective

The desktop and mobile previews, forced-colors capture and interaction review are retained in the package. Browser review led to improvements in the menu width, typeahead and keyboard dismissal.
