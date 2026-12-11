# Disturbed annual Palouse crop rotation

Interfaces using the US Disturbed management map can select winter wheat → spring barley → field pea under conventional tillage (223), mulch tillage (225), or no-till (227). Each selection starts with wheat and harvests one crop each year. Erin Brooks supplied the PCW managements. The three selections use Disturbed-specific cereal biomass energy ratios, the supplied field operations and the existing agriculture crops soil class. Existing map keys and the row-crop default retain their previous meaning.

The study evaluates the standard WEPP hillslope executable across the twelve Palouse climate–soil combinations. Acceptance requires native crop sequence, positive grain, autumn establishment after pea, and reported water and soil loss. Field-yield comparisons carry the limits of the available observations.

Complexity budget is three catalog rows, their derived decks and CSV mirror, and a reproducible study. Security impact is none. The inputs are existing catalog assets and the change introduces no new access or execution boundary.

[Regional report](artifacts/report.md) · [Tracker](tracker.md)
