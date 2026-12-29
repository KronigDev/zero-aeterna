//! Small worlds for tests.
#![allow(dead_code)]
use sim::fixed::{Fixed, Vec2};
use sim::ground::Ground;
use sim::kinds::Kinds;
use sim::obstacles::Id;
use sim::players::Player;
use sim::work::{Order, Task};
use sim::world::World;
use std::path::Path;

pub fn at(x: i32, z: i32) -> Vec2 {
    Vec2::new(Fixed::int(x), Fixed::int(z))
}

/// A flat square map with these peoples; everybody is everybody's enemy.
pub fn flat(tiles: usize, civs: &[&str], money: i32) -> World {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation");
    let mut players = vec![Player::new("Gaia", "gaia")];
    players.extend(civs.iter().map(|c| Player::new(c, c)));
    players.iter_mut().for_each(|p| p.resources = [Fixed::int(money).into(); 4]);
    let mut world = World::new(Kinds::new(&root).unwrap(), Ground::new(tiles, vec![1000; (tiles + 1) * (tiles + 1)], Fixed::ZERO, false), players);
    world.begin();
    world
}

pub fn add(world: &mut World, name: &str, owner: u8, x: i32, z: i32) -> Id {
    let id = world.add(name, owner, at(x, z), Fixed::ZERO).unwrap();
    world.update_ground();
    id
}

pub fn seconds(world: &mut World, count: usize) {
    (0..count * 5).for_each(|_| world.step());
}

/// Go on until something has happened; returns the seconds it took.
pub fn until(world: &mut World, most: usize, done: impl Fn(&World) -> bool) -> f32 {
    for turn in 0..most * 5 {
        if done(world) {
            return turn as f32 / 5.0;
        }
        world.step();
    }
    panic!("nothing after {most} seconds");
}

pub fn order(world: &mut World, id: Id, task: Task) {
    world.order(id, Order { task, forced: true }, false, false);
}

pub fn attack(world: &mut World, id: Id, target: Id, capture: bool) {
    order(world, id, Task::Attack { target, capture, form: None, hunting: false, last: Vec2::ZERO });
}

pub fn health(world: &World, id: Id) -> f32 {
    world.object(id).map_or(0.0, |o| o.health.to_f32())
}

pub fn alive(world: &World, id: Id) -> bool {
    world.object(id).is_some_and(|o| o.health > Fixed::ZERO)
}

pub fn place(world: &World, id: Id) -> (f32, f32) {
    let p = world.body(id).unwrap().position;
    (p.x.to_f32(), p.z.to_f32())
}

pub fn far(world: &World, a: Id, b: Id) -> f32 {
    let (a, b) = (place(world, a), place(world, b));
    (a.0 - b.0).hypot(a.1 - b.1)
}

pub fn near(a: f32, b: f32) -> bool {
    (a - b).abs() < 0.002 * b.abs().max(1.0)
}
