//! New RMS Test: A basic test of the random map generator - not playable.
use super::common::*;

pub fn generate(map: &RandomMap) {
    map.start(0, "grass1_spring");
    map.progress(50);

    map.place_bases(
        &map.place_in_any_circle(map.tiles(0.39)),
        &Base {
            class: None,
            ..Base::new(map.new_class(), map.new_class())
        },
    );

    map.place_nomads(map.new_class(), ANYWHERE);
}
