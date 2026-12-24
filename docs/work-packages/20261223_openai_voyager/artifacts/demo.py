"""Independent arithmetic on published rates and a synthetic negative control."""
from math import isclose


def volumes(opening, means, seconds=600):
    supplied = seconds * sum(means)
    routed = seconds * sum((left + right) / 2
                           for left, right in zip([opening] + means, means))
    return supplied, routed


def run():
    # Rounded published rates in m3/s, before correction. No outlet input.
    first, second, dry = 0.9329552054, 0.0146785695, 0.0017852657
    means = [first] * 6 + [second] * 6 + [dry] * 132
    supplied, routed = volumes(first, means)
    residual = supplied - routed
    if not isclose(residual, 300 * (dry - first), abs_tol=1e-8):
        raise ValueError("endpoint identity failed")
    if abs(residual - (-279.350586)) >= 0.001:
        raise ValueError("published balance is inconsistent with rounded rates")
    print(f"Grand Lake day 1 predicted {residual:+.6f} m3, reported -279.350586 m3")
    # Toy example. Same interval volume in both reaches, opposite opening rates.
    local = [a-b for a, b in (volumes(2., [1.]), volumes(0., [1.]))]
    if local != [-300., 300.] or sum(local) != 0:
        raise ValueError("cancellation example failed")
    print(f"Toy reach residuals {local} m3, network residual {sum(local)} m3")
    clean = volumes(1., [1.])
    if clean[0] != clean[1]:
        raise ValueError("constant-flow control failed")
    print("Constant-flow control passed")


if __name__ == "__main__":
    run()
