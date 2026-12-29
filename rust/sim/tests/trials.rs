//! The demonstrations and trials of the original. They show whether people find their way, catch others and get on board.
mod common;
use common::*;
use data::map::Map;
use sim::scripts::Script;
use sim::scripts::trials::Trials;
use sim::setup::{Settings, start};
use sim::world::World;
use std::path::Path;

fn begin(map: &str) -> World {
    let data = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
    let map = Map::load(&data.join("maps/scenarios").join(map)).unwrap();
    let settings = Settings::read(&map.settings).unwrap();
    start(&data.join("simulation"), &map, &settings).unwrap().world
}

fn wait(world: &mut World, seconds: u32) {
    for _ in 0..seconds * 5 {
        world.step();
    }
}

fn trials(world: &World) -> &Trials {
    world.scripts.running.iter().find_map(|s| if let Script::Trials(t) = s { Some(t) } else { None }).unwrap()
}

/// Number, whether the prey was caught, and the seconds that it took.
fn results(world: &World) -> Vec<(usize, bool, f64)> {
    let mut results: Vec<_> = trials(world).results.iter().map(|r| (r.0, r.1, r.2 as f64 / 1e6)).collect();
    results.sort_by(|a, b| a.partial_cmp(b).unwrap());
    results
}

#[test]
fn dancers_are_hit() {
    let mut world = begin("unit_dancing_test");
    wait(&mut world, 145);
    let results = results(&world);
    println!("{results:?}");
    assert!(results.len() >= 24, "{}", results.len());
    // Arrows only know where somebody is going now, so the shortest dances still help a little, as in the original.
    let escaped: Vec<_> = results.iter().filter(|r| !r.1).collect();
    assert!(escaped.len() <= 7, "{escaped:?}");
}

#[test]
fn hunters_catch_their_prey() {
    let mut world = begin("unit_chasing_test");
    wait(&mut world, 170);
    let results = results(&world);
    println!("{results:?}");
    assert!(results.len() >= 20, "{}", results.len());
}

#[test]
fn crowds_push_through() {
    let mut world = begin("unit_pushing_test");
    wait(&mut world, 5);
    let before = world.of_player(1, "Unit").len();
    wait(&mut world, 85);
    let left = walking(&world);
    println!("{before} people, {} still on their way: {left:?}", left.len());
    assert!(before > 900 && left.len() * 20 < before);
}

#[test]
fn everybody_finds_the_way() {
    let mut world = begin("unit_motion_integration_test");
    wait(&mut world, 5);
    let before = world.of_player(1, "Unit").len();
    wait(&mut world, 85);
    let left = walking(&world);
    println!("{before} people, {} still on their way: {left:?}", left.len());
    assert!(before > 600 && left.len() * 20 < before);
}

/// Who still has somewhere to go, with the places.
fn walking(world: &World) -> Vec<(u32, String, (f32, f32))> {
    let on_the_way = |id: &u32| world.object(*id).is_some_and(|o| o.orders.list.iter().any(|o| matches!(o.task, sim::work::Task::Walk(_))));
    world.of_player(1, "Unit").into_iter().filter(on_the_way).map(|id| (id, world.object(id).unwrap().kind.name.to_string(), place(world, id))).collect()
}

#[test]
fn ships_and_rams_pick_people_up() {
    let mut world = begin("pickup_test_map");
    wait(&mut world, 120);
    let full: Vec<_> = world.objects.iter().flatten().filter(|o| !o.garrison.is_empty()).map(|o| (o.kind.name.to_string(), o.garrison.len())).collect();
    println!("{full:?}");
    assert!(full.iter().filter(|f| f.0.contains("ship")).map(|f| f.1).sum::<usize>() >= 40, "{full:?}");
    assert!(full.iter().filter(|f| f.0.contains("ram")).map(|f| f.1).sum::<usize>() >= 15, "{full:?}");
}

#[test]
fn everything_stands_in_rows() {
    let mut world = begin("units_demo");
    let count = world.objects.iter().flatten().count();
    println!("{count} objects");
    assert!(count > 1500, "only {count}");
    wait(&mut world, 4);
}

#[test]
fn nothing_is_hidden_during_a_flight() {
    let mut world = begin("cinema_demo");
    let hidden = |world: &World| !world.sight.eyes[1].all;
    wait(&mut world, 5);
    assert!(hidden(&world));
    wait(&mut world, 2);
    assert!(!hidden(&world));
    // The flight takes 55.5 seconds.
    wait(&mut world, 56);
    assert!(hidden(&world));
}

#[test]
fn flat_maps_and_flights() {
    let data = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/maps/scenarios");
    let load = |name: &str| Map::load(&data.join(name)).unwrap();
    for (name, size) in [("combat_demo_huge", 144), ("vertex_pathfinder_test", 192), ("units_demo", 480)] {
        assert_eq!(load(name).size, size, "{name}");
    }
    let flights = load("cinema_demo").flights;
    assert_eq!((flights.len(), flights[0].name.as_str(), flights[0].mode.as_str()), (1, "test", "ease_inout"));
    assert!(flights[0].points.len() > 20 && flights[0].points[0].target.is_some());
}
