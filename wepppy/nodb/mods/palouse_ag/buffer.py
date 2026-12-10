"""Place the selected strip at the downslope end of a Palouse WEPP profile."""
import math


def segment_toe(slope, target_length, buffer_length, max_ofes, dst_fn=None):
    if not all(math.isfinite(x) and x > 0 for x in (slope.length, target_length, buffer_length)):
        raise ValueError("Palouse slope, OFE target and buffer lengths must be positive and finite.")
    if max_ofes < 1 or (buffer_length < slope.length and max_ofes < 2):
        raise ValueError("Insufficient OFEs for the Palouse field and its toe buffer.")
    boundaries = [0.0, 1.0]
    if buffer_length < slope.length:
        cropped = slope.length - buffer_length
        fields = min(max_ofes - 1, max(1, round(cropped / target_length)))
        boundaries = [i / fields * (cropped / slope.length) for i in range(fields + 1)] + [1.0]
    return slope.segmented_multiple_ofe_at_breakpoints(boundaries, dst_fn=dst_fn)
