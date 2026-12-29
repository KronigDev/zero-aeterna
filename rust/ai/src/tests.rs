//! A small world for tests of single decisions.
use crate::common::Common;
use crate::computer::Computer;
use crate::config::Difficulty;
use sim::fixed::{Fixed, Vec2};
use sim::ground::Ground;
use sim::kinds::Kinds;
use sim::obstacles::Id;
use sim::players::Player;
use sim::world::World;
use std::path::Path;

/// Flat land with a computer opponent, whose town is in the middle, and an enemy. Objects are given with their owner and
/// their distance from the middle.
pub fn town(objects: &[(&str, u8, i32)]) -> (World, Common, Computer, Vec<Id>) {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation");
    let players = ["gaia", "athen", "rome"].map(|civ| Player::new(civ, civ)).into();
    let mut world = World::new(Kinds::new(&root).unwrap(), Ground::new(128, vec![4000; 129 * 129], Fixed::ZERO, false), players);
    let mut add = |name: &str, owner: u8, away: i32| world.add(name, owner, Vec2::new(Fixed::int(256 + away), Fixed::int(256)), Fixed::ZERO).unwrap();
    add("structures/athen/civil_centre", 1, 0);
    let ids = objects.iter().map(|(name, owner, away)| add(name, *owner, *away)).collect();
    world.update_ground();
    world.begin();
    world.step();
    let mut common = Common::default();
    common.look_around(&world);
    let computer = Computer::new(&world, &common, 1, Difficulty::Medium, "balanced", 1);
    (world, common, computer, ids)
}
