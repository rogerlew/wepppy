"""The spring fallow operation must allow the following winter wheat to grow."""

from pathlib import Path

import pytest

from wepppy.wepp.management.managements import WEPPPY_MAN_DIR, read_management


@pytest.mark.parametrize("tillage", ["nt", "mt", "ct"])
@pytest.mark.parametrize("frequency,fallow_years", [(2, {5, 10}), (3, {3, 6, 10}), (5, {2, 4, 6, 8, 10})])
def test_spring_volunteer_termination_is_confined_to_its_own_phase(tmp_path, frequency, fallow_years, tillage):
    source = Path(WEPPPY_MAN_DIR) / "Palouse" / f"grain_{frequency}_fallow_in_10_{tillage}.man"
    prepared = tmp_path / "p2.man"
    prepared.write_text(str(read_management(str(source)).build_multiple_year_man(20)))
    management = read_management(str(prepared))
    phases = {phase.name: phase.data for phase in management.years}
    years = [year[0].manindx for rotation in management.man.loops for year in rotation.years]

    for index, year in enumerate(years):
        if index % 10 + 1 not in fallow_years:
            continue
        volunteer, autumn_wheat = [phases[ref.loop_name] for ref in year]
        assert volunteer.itype.loop_name == "Bar_9949"
        assert volunteer.annualfallow.jdplt.julian == volunteer.annualfallow.jdharv.julian == 115
        assert volunteer.annualfallow.resmgt == 1
        assert volunteer.annualfallow.data.jdherb.julian == 115

        harvest_wheat = phases[years[(index + 1) % len(years)][0].loop_name]
        assert autumn_wheat.itype.loop_name == harvest_wheat.itype.loop_name == "Whe_27068"
        for field_phase in (autumn_wheat, harvest_wheat):
            assert field_phase.annualfallow.jdplt.julian == 274
            assert field_phase.annualfallow.jdharv.julian == 227
            assert field_phase.annualfallow.resmgt == 6
