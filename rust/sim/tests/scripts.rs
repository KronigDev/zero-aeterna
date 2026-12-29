//! What single maps add to the rules, on small flat grounds.
use data::map::{Map, Object};
use sim::fixed::Fixed;
use sim::setup::{Settings, start};
use sim::world::{Event, GAIA, World};
use std::path::Path;

const MINUTE: u64 = 60_000_000;

/// An empty map for two players on which a script of the original runs. The places are given in tiles.
fn begin(script: &str, tiles: usize, objects: &[(&str, u8, i32, i32)]) -> World {
    let data = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
    let mut map = Map::load(&data.join("maps/skirmishes/acropolis_bay_2p")).unwrap();
    (map.size, map.heights) = (tiles, vec![4000; (tiles + 1) * (tiles + 1)]);
    let object = |(at, (name, player, x, z)): (usize, &(&str, u8, i32, i32))| {
        let [x, z] = [x, z].map(|place| Fixed::int(place * 4).0);
        Object { id: at as u32 + 1, template: (*name).to_owned(), player: *player, x, z, angle: 0, garrison: Vec::new(), groups: [0; 2] }
    };
    map.objects = objects.iter().enumerate().map(object).collect();
    let mut settings = Settings::read(&map.settings).unwrap();
    settings.trigger_scripts = vec![format!("random/{script}_triggers.js")];
    start(&data.join("simulation"), &map, &settings).unwrap().world
}

/// Let time pass without anything happening in between.
fn skip_to(world: &mut World, minute: u64) {
    world.time = minute * MINUTE;
    world.step();
}

#[test]
fn only_a_few_gallic_ships_come() {
    let mut world = begin("danubius", 128, &[("trigger/trigger_point_A", 0, 40, 40), ("trigger/trigger_point_A", 0, 90, 90), ("trigger/trigger_point_B", 0, 60, 60)]);
    let fleet = |world: &World| world.of_player(GAIA, "Warship");
    world.step();
    assert_eq!(fleet(&world).len(), 2);
    // Three are allowed now, but the two that are there are subtracted and count again.
    skip_to(&mut world, 21);
    assert_eq!(fleet(&world).len(), 2);
    let ships = fleet(&world);
    ships.into_iter().for_each(|ship| world.remove(ship));
    skip_to(&mut world, 32);
    assert_eq!(fleet(&world).len(), 3);
}

#[test]
fn nothing_is_hidden_on_the_map_of_walls() {
    let mut world = begin("wall_demo", 64, &[("units/athen/infantry_spearman_b", 1, 10, 10), ("units/rome/infantry_swordsman_b", 2, 55, 55)]);
    world.step();
    let enemy = world.of_player(2, "Unit")[0];
    assert!(world.sees(1, enemy));
}

#[test]
fn all_kinds_of_champions_attack_the_fittest() {
    let mut world = begin("survivalofthefittest", 128, &[("structures/athen/civil_centre", 1, 64, 64), ("trigger/trigger_point_A", 1, 20, 20)]);
    let mut came = std::collections::BTreeSet::new();
    for wave in 1..150 {
        skip_to(&mut world, wave * 5);
        let attackers = world.of_player(GAIA, "Unit");
        came.extend(attackers.iter().map(|id| world.object(*id).unwrap().kind.name.clone()));
        attackers.into_iter().for_each(|id| world.remove(id));
    }
    println!("{} kinds came", came.len());
    // Those who belong to nobody come as well, but nobody who can be promoted.
    assert!(["units/merc_black_cloak", "units/theb_sacred_band", "units/samnite_swordsman", "units/theb_siege_fireraiser"].iter().all(|name| came.contains(*name)));
    assert!(!came.contains("units/germ/champion_infantry_maceman"));
}

#[test]
fn patrols_of_napata_are_rounded_up() {
    let mut world = begin("jebel_barkal", 256, &[("structures/kush/barracks", 0, 60, 60), ("trigger/trigger_point_A", 0, 80, 80), ("structures/athen/civil_centre", 1, 200, 200), ("structures/rome/civil_centre", 2, 200, 100)]);
    let soldiers = |world: &World| world.of_player(GAIA, "Soldier").into_iter().filter(|id| world.object(*id).unwrap().inside.is_none()).count();
    let before = soldiers(&world);
    // Ten at the beginning and 35 more after an hour make 10.58 in each of the three groups after a minute.
    skip_to(&mut world, 1);
    println!("{before} soldiers, then {}", soldiers(&world));
    assert_eq!(soldiers(&world) - before, 33);
}

#[test]
fn only_collectors_hear_about_the_treasures() {
    let mut world = begin("treasure_islands", 64, &[("units/athen/infantry_spearman_b", 1, 10, 10), ("units/rome/infantry_swordsman_b", 2, 55, 55)]);
    let mut told = Vec::new();
    for _ in 0..15 {
        world.events.clear();
        world.step();
        told.extend(world.events.iter().filter_map(|e| if let Event::Told(player, text, _) = e { Some((*player, *text)) } else { None }));
    }
    let text = "Collect the treasures before your enemy does! May the better win!";
    assert_eq!(told, [(1, text), (2, text)]);
}
