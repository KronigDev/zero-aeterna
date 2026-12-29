//! How long path searches take on real maps: cargo run --release -p sim --example path_speed
use data::map::Map;
use sim::fixed::{Fixed, Vec2};
use sim::ground::{Ground, Use};
use sim::kind::Passability;
use sim::path::{Goal, find};
use std::path::Path;
use std::time::Instant;

fn main() {
    for name in ["scenarios/sandbox_athenians", "skirmishes/corinthian_isthmus_2p", "skirmishes/gallic_fields_3p", "skirmishes/deccan_plateau_2p"] {
        let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/maps").join(name);
        let Ok(map) = Map::load(&path) else {
            println!("{name}: not found");
            continue;
        };
        let water = map.environment.get("Water/WaterBody/Height").map_or(Fixed::ZERO, |n| Fixed(n.number()));
        let circular = map.settings.contains("\"CircularMap\": true") || map.settings.contains("\"CircularMap\":true");
        let start = Instant::now();
        let ground = Ground::new(map.size, map.heights, water, circular);
        let setup = start.elapsed();
        let layer = ground.layer(Use::Walk(Passability::Default));
        let (side, mut state) = (ground.side(), 7u32);
        let mut random = || {
            state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            Fixed::int((state >> 8) as i32 % side)
        };
        let (mut times, mut corners) = (Vec::new(), 0);
        for _ in 0..1000 {
            let (from, to) = (Vec2::new(random(), random()), Vec2::new(random(), random()));
            let start = Instant::now();
            corners += find(layer, from, &Goal::Point(to)).len();
            times.push(start.elapsed().as_secs_f64() * 1e6);
        }
        times.sort_by(f64::total_cmp);
        println!("{name}: {side} units, water {:.1}, set up in {setup:.0?}; 1000 random ways: median {:.0} us, 95% below {:.0} us, worst {:.0} us, {:.1} corners", water.to_f32(), times[500], times[950], times[999], corners as f64 / 1000.0);
    }
}
