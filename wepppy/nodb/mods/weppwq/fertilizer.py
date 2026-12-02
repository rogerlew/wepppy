"""Render dated fertilizer operations for a complete Palouse crop rotation."""
from datetime import date, timedelta


def chemical_management(program: dict, start_year: int, years: int, mineral_n: dict) -> str:
    """Expand receiving-crop phases, including next season's autumn seeding."""
    phases = program["phases"]
    if not phases or years < 1:
        raise ValueError("Fertilizer preparation requires rotation phases and simulation years.")
    events = []
    for i in range(years + 1):
        for app in phases[i % len(phases)]["applications"]:
            year_index = i + app["year_offset"]
            if not 0 <= year_index < years:
                continue
            day = date(start_year + year_index, 1, 1) + timedelta(days=app["model_day"] - 1)
            product = app["product_id"]
            # Convert lb N/acre to kg product/hectare using the selected product analysis.
            mass = app["n_lb_ac"] * (0.45359237 / 0.40468564224) / mineral_n[product]
            events.append((day, f"{day.year} {day.month} {day.day} 0 3 "
                                f"{app['surface_fraction']} {product} {mass:.8f} 0 0 0 0 0 0 0"))
    header = ["WEPP-WQ chemical management", "Palouse Agriculture", program["level"],
              "Scheduled fertilizer at seeding", "Single OFE", "Number of operations",
              str(len(events)), "Dated operations", "Mass in kg product/ha", "Year month day"]
    return "\n".join(header + [record for _, record in sorted(events)]) + "\n"
