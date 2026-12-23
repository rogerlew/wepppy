# Faster station searches

The operator requested a 40× heuristic route speedup and faster closest lookup. Work on Forest at 702316f63. Preserve station choices, ranking parameters, read-only behavior and route contracts. Measure identical inputs before and after, separating the first live call, repeated live calls and fixed provider replay. No deployment. Security impact is high for the public path, filesystem and provider calls. Retain a dedicated security review. See the [tracker](tracker.md).
