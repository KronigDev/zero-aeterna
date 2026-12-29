//! A restored match goes on exactly like the original one.
mod common;
use common::*;
use data::map::Map;
use sim::commands::{Command, Duty, Errand};
use sim::setup::{self, Settings};
use sim::world::{GAIA, World};
use std::path::Path;

/// Continue both and compare them after every turn.
fn compare(mut original: World, mut restored: World, turns: usize) {
    assert_eq!(original.checksum(), restored.checksum(), "different right after restoring");
    for turn in 0..turns {
        original.step();
        restored.step();
        assert_eq!(original.checksum(), restored.checksum(), "different after {turn} turns");
        assert_eq!(original.random.state(), restored.random.state(), "other random numbers after {turn} turns");
    }
    // Not only what the checksum covers, but everything is still the same.
    assert!(original.save().unwrap() == restored.save().unwrap(), "the states differ at the end");
}

#[test]
fn everything_goes_on() {
    let civs = ["athen", "rome"];
    let build = || flat(120, &civs, 5000);
    let mut world = build();
    let centre = add(&mut world, "structures/athen/civil_centre", 1, 120, 120);
    add(&mut world, "structures/rome/civil_centre", 2, 360, 360);
    let barracks = add(&mut world, "structures/athen/barracks", 1, 170, 120);
    let tower = add(&mut world, "structures/athen/sentry_tower", 1, 200, 200);
    let trees: Vec<_> = (0..12).map(|i| add(&mut world, "gaia/tree/oak", GAIA, 80 + i * 6, 70)).collect();
    (0..6).for_each(|i| { add(&mut world, "gaia/fauna_deer", GAIA, 60 + i * 5, 200); });
    let workers: Vec<_> = (0..10).map(|i| add(&mut world, "units/athen/support_civilian", 1, 90 + i * 4, 90)).collect();
    let phalanx: Vec<_> = (0..15).map(|i| add(&mut world, "units/athen/infantry_spearman_b", 1, 200 + i % 5 * 3, 160 + i / 5 * 3)).collect();
    let archers: Vec<_> = (0..8).map(|i| add(&mut world, "units/athen/infantry_slinger_b", 1, 190 + i * 3, 190)).collect();
    let enemies: Vec<_> = (0..20).map(|i| add(&mut world, "units/rome/infantry_swordsman_b", 2, 300 + i % 5 * 3, 300 + i / 5 * 3)).collect();
    world.step();
    world.command(1, &Command::Units { ids: workers[..5].to_vec(), duty: Duty::Gather(trees[0]), queued: false, front: false, formation: None });
    world.command(1, &Command::Construct { ids: workers[5..].to_vec(), kind: "structures/athen/house".into(), place: at(140, 60), angle: sim::fixed::Fixed::ZERO, queued: false, front: false, go_on: true, formation: None });
    world.command(1, &Command::Train { ids: vec![centre], kind: "units/athen/support_civilian".into(), count: 5, front: false });
    world.command(1, &Command::Train { ids: vec![barracks], kind: "units/athen/infantry_spearman_b".into(), count: 3, front: false });
    world.command(1, &Command::Rally { ids: vec![barracks], points: vec![sim::town::Rally { place: at(200, 180), target: None, errand: Errand::Any }], queued: false });
    world.command(1, &Command::Units { ids: archers.clone(), duty: Duty::Garrison(tower), queued: false, front: false, formation: None });
    world.command(1, &Command::Units { ids: phalanx, duty: Duty::Walk(at(280, 280)), queued: false, front: false, formation: Some("special/formations/phalanx".into()) });
    world.command(2, &Command::Units { ids: enemies, duty: Duty::Walk(at(210, 210)), queued: false, front: false, formation: Some("special/formations/box".into()) });
    // Save in quiet moments and in the middle of the battle.
    for stop in [1, 40, 60, 100, 200] {
        for _ in 0..stop {
            world.step();
        }
        let bytes = world.save().unwrap();
        println!("{} objects in {} KB, {} shots in the air", world.objects.iter().flatten().count(), bytes.len() / 1024, world.shots.len());
        let mut restored = build();
        restored.restore(&bytes).unwrap();
        let mut again = build();
        again.restore(&bytes).unwrap();
        compare(again, restored, 150);
        // The world that was saved goes on as if nothing had happened.
        let mut other = build();
        other.restore(&bytes).unwrap();
        let mut untouched = build();
        untouched.restore(&world.save().unwrap()).unwrap();
        compare(other, untouched, 5);
    }
    // Somewhere an arrow is always in the air.
    let mut waited = 0;
    while world.shots.is_empty() && waited < 400 {
        world.step();
        waited += 1;
    }
    println!("{} shots in the air after {waited} more turns", world.shots.len());
    // And the true original against a restored one.
    let mut restored = build();
    restored.restore(&world.save().unwrap()).unwrap();
    compare(world, restored, 600);
}

#[test]
fn a_real_map_goes_on() {
    let data = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
    let map = Map::load(&data.join("maps/skirmishes/gallic_fields_3p")).unwrap();
    let settings = Settings::read(&map.settings).unwrap();
    let start = || setup::start(&data.join("simulation"), &map, &settings).unwrap().world;
    let mut world = start();
    (0..100).for_each(|_| world.step());
    let bytes = world.save().unwrap();
    println!("{} objects in {} KB", world.objects.iter().flatten().count(), bytes.len() / 1024);
    let mut restored = start();
    restored.restore(&bytes).unwrap();
    compare(world, restored, 300);
    // Damaged files are refused and do not crash anything.
    assert!(start().restore(&bytes[..bytes.len() / 2]).is_err());
    assert!(start().restore(b"nonsense").is_err());
}
