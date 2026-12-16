use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
fn main() {
    let path = std::path::PathBuf::from(std::env::args().nth(1).unwrap());
    println!("day,hour,water_m3,sediment_kg");
    hbp::visit_hbp_days_with_event_layout(
        &std::fs::read(&path).unwrap(),
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(1),
        },
        EventLayout::HourlySurfaces,
        |record| {
            if let Event::EventPayload(e) = record {
                if e.julian_day == 4 {
                    eprintln!(
                        "day {} vol {} peak {} dur {}",
                        e.julian_day, e.runoff_volume_m3, e.peak_runoff_m3_s, e.duration_seconds
                    );
                    for h in 0..24 {
                        println!(
                            "{},{},{},{}",
                            e.julian_day,
                            h + 1,
                            e.hourly_runoff_volume_m3[h],
                            e.hourly_sediment_mass_kg[h]
                        );
                    }
                }
            }
        },
    )
    .unwrap();
}
