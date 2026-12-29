"""The generated WEPPpy 7778 channel profile. Never edit uploaded soils here."""


def generated_7778(count, erodibility, critical_shear, *, recharge=False):
    """Emit the same material on both sides of the required 200 mm boundary."""
    properties = "\t1.5\t0.5\t1\t0.242\t0.1145\t66.8\t7\t3\t11.3\t20\n"
    footer = "0 0 0\n" if recharge else "1 10000 0.0001\n"
    reach = (
        f"Bidart_1 MPM 2 0.02 0.75 4649000 {erodibility} {critical_shear}\n"
        f"    200.0{properties}    400{properties}{footer}"
    )
    return f"7778.0\ncomments: soil file\n{count} 1\n" + reach * count
