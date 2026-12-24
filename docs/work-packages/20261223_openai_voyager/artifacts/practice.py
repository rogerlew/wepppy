"""Public, constructed example. No external data, solver or model calls.

Two identical lossless tributaries meet. Each arrives in the same interval
in which it was supplied. The only suspended load is a passive tracer.
Units per interval: m3 of water, kg of trace sediment.
"""
from math import isclose


def step(west, east, swap):
    w, e = west[1], east[1]
    if swap:
        w, e = e, w
    return west[0] + east[0], west[1] + east[1], w, e


def coarse(west, east, result):
    q, m, from_w, from_e = result
    return (min(result) >= 0 and isclose(q, west[0] + east[0])
            and isclose(m, west[1] + east[1]) and isclose(m, from_w + from_e))


def run():
    # A symmetric storm hides a label swap even with a known tracer ledger.
    symmetric = ((10, 2), (10, 2))
    if step(*symmetric, False) != step(*symmetric, True):
        raise ValueError("symmetric control did not conceal the fault")
    # Same total water and load. Inject the sole tracer in the west branch.
    west, east = (10, 4), (10, 0)
    expected = (20, 4, 4, 0)
    for swap in (False, True):
        result = step(west, east, swap)
        origin_ok = result == expected
        if not coarse(west, east, result) or origin_ok == swap:
            raise ValueError("unexpected practice result")
        print(f"swap={swap}  conserved=True  west_kg={result[2]}  origin_correct={origin_ok}")
    # Clean delayed flow: close each interval with the water in transit.
    storage = 0
    for supply, output in ((10, 0), (0, 10)):
        closing = supply
        if output != storage or storage + supply - output != closing:
            raise ValueError("delayed-flow control failed")
        storage = closing
    print("One-step lag conserved water including storage")
    # Reverse the direction to exercise the intended mapping.
    if step(east, west, False) != (20, 4, 0, 4):
        raise ValueError("east-only test failed")


if __name__ == "__main__":
    run()
