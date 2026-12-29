//! How long a turn takes when everybody walks: cargo run --release -p sim --example motion_speed
use sim::fixed::{Fixed, Vec2};
use sim::ground::{Ground, Obstacle, Rect};
use sim::kind::{Motion, Passability};
use sim::motion::{Aim, Body, Mover, Outline, Request, announce, step};
use sim::obstacles::{Obstacles, Standing};
use std::time::Instant;

fn main() {
    for count in [500, 1500, 3000, 6000] {
        let (mut ground, mut obstacles) = (Ground::new(256, vec![1000; 257 * 257], Fixed::ZERO, false), Obstacles::new(1024));
        for i in 0..200 {
            let rect = Rect::new(Vec2::new(Fixed::int(100 + i % 20 * 42), Fixed::int(100 + i / 20 * 84)), Fixed::fraction(i, 30), Fixed::int(18), Fixed::int(14));
            obstacles.add(Standing { id: 1_000_000, obstacle: Obstacle { rect, blocks_paths: true, blocks_buildings: true }, blocks_movement: true });
        }
        let changed = std::mem::take(&mut obstacles.changed);
        let start = Instant::now();
        ground.update(&changed, obstacles.all());
        let update = start.elapsed();
        let motion = Motion { walk_speed: Fixed::int(9), run_multiplier: Fixed::ONE, acceleration: Fixed::int(18), instant_turn_angle: Fixed::fraction(3, 2), turn_rate: Fixed::int(8), weight: Fixed::int(10), passability: Passability::Default };
        let mut bodies: Vec<Option<Body>> = (0..count)
            .map(|i| {
                let side = i % 2;
                let place = Vec2::new(Fixed::int(if side == 0 { 200 } else { 700 } + i / 2 % 40 * 3), Fixed::int(300 + i / 80 * 3));
                let mut body = Body { away: false, fixed: false, position: place, previous: place, angle: Fixed::ZERO, previous_angle: Fixed::ZERO, outline: Outline::Round(Fixed::fraction(4, 5)), blocks: true, owner: 1, idle: true, mover: Some(Mover::new(&motion)) };
                body.go(Request { aim: Aim::Place(place + Vec2::new(Fixed::int(if side == 0 { 500 } else { -500 }), Fixed::ZERO)), min: Fixed::ZERO, max: Some(Fixed::ZERO) });
                Some(body)
            })
            .collect();
        let mut times: Vec<f64> = (0..250)
            .map(|_| {
                let start = Instant::now();
                announce(&mut bodies, &ground, &obstacles);
                step(&mut bodies, &ground, &obstacles);
                start.elapsed().as_secs_f64() * 1e3
            })
            .collect();
        let first = times[0];
        times.sort_by(f64::total_cmp);
        println!("{count} units: first turn {first:.1} ms, median {:.1} ms, 95% below {:.1} ms, worst {:.1} ms; map update {update:.0?}", times[125], times[237], times[249]);
    }
}
