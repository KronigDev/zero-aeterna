//! Measures how long the turns of a real map take: cargo run --release -p sim --example map_speed -- <folder/map> [turns]
use data::map::Map;
use sim::setup::{Settings, start};
use std::path::Path;
use std::time::Instant;

fn main() {
    let words: Vec<String> = std::env::args().skip(1).collect();
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
    let map = Map::load(&root.join("maps").join(&words[0])).expect("the map can be read");
    let settings = Settings::read(&map.settings).expect("the settings can be read");
    let mut game = start(&root.join("simulation"), &map, &settings).expect("the match can start");
    let count: usize = words.get(1).map_or(150, |w| w.parse().expect("a number of turns"));
    let mut times: Vec<f64> = (0..count).map(|_| {
        let clock = Instant::now();
        game.world.step();
        clock.elapsed().as_secs_f64() * 1000.0
    }).collect();
    let first: Vec<String> = times.iter().take(6).map(|t| format!("{t:.1}")).collect();
    times.sort_by(f64::total_cmp);
    println!("{}: {} objects, first turns {} ms, median {:.2} ms, slowest tenth {:.2} ms, worst {:.2} ms", words[0], game.world.objects.iter().flatten().count(), first.join(" "), times[count / 2], times[count * 9 / 10], times[count - 1]);
}
