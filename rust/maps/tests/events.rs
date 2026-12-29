//! What single maps do beyond the usual rules: floods, wolves, waves of attackers.
use data::map::Map;
use sim::commands::{Command, Duty};
use sim::fixed::Fixed;
use sim::obstacles::Id;
use sim::players::State;
use sim::scripts::Script;
use sim::setup::{Settings, start};
use sim::world::{Event, GAIA, World};
use std::path::PathBuf;
use std::time::Instant;

fn data() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../data")
}

fn begin(map: &Map, settings: &str) -> World {
    let clock = Instant::now();
    let world = start(&data().join("simulation"), map, &Settings::read(settings).unwrap()).unwrap().world;
    println!("began in {:.1?}, {} objects", clock.elapsed(), world.objects.iter().flatten().count());
    world
}

fn random(script: &str, size: usize, players: usize) -> World {
    let civs = ["athen", "rome", "brit", "pers"];
    let settings = serde_json::json!({ "PlayerData": (0..players).map(|p| serde_json::json!({ "Name": format!("P{p}"), "Civ": civs[p % 4] })).collect::<Vec<_>>(), "VictoryConditions": ["conquest"], "Seed": 5 });
    let map = maps::generate(&data(), &maps::Request { script: script.to_owned(), size, seed: 5, settings }, &|_, _| {}).unwrap();
    begin(&map, &map.settings)
}

fn fixed(name: &str) -> World {
    let map = Map::load(&data().join("maps").join(name)).unwrap();
    begin(&map, &map.settings)
}

/// Go on for some seconds and return the longest turn in milliseconds.
fn seconds(world: &mut World, count: f64) -> f64 {
    let mut longest: f64 = 0.0;
    for _ in 0..(count * 5.0) as usize {
        let clock = Instant::now();
        world.events.clear();
        world.step();
        longest = longest.max(clock.elapsed().as_secs_f64() * 1000.0);
    }
    longest
}

/// Let the clock jump to a minute, everything else stays as it is.
fn jump(world: &mut World, minute: f64) {
    let time = (minute * 300.0) as u64 * 200_000;
    assert!(time > world.time);
    world.time = time - 200_000;
    world.events.clear();
    world.step();
}

fn told(world: &World) -> Vec<&'static str> {
    world.events.iter().filter_map(|e| if let Event::Told(_, text, _) = e { Some(*text) } else { None }).collect()
}

fn count(world: &World, player: u8, class: &str) -> usize {
    world.of_player(player, class).len()
}

/// A stored match goes on exactly like the first one.
fn saves(world: &mut World) {
    let bytes = world.save().unwrap();
    seconds(world, 3.0);
    let first = world.checksum();
    world.restore(&bytes).unwrap();
    seconds(world, 3.0);
    assert_eq!(first, world.checksum());
}

#[test]
fn survival_of_the_fittest() {
    let mut world = random("survivalofthefittest", 192, 2);
    assert_eq!(world.scripts.running.len(), 1);
    assert!(world.scripts.notices[0].text.0.contains("first wave"));
    let civilian = world.of_player(1, "Civilian")[0];
    assert!(world.object(civilian).unwrap().invulnerable);
    let builder = world.of_player(1, "Soldier")[0];
    let builds = world.builds(builder);
    assert!(builds.iter().any(|b| b.ends_with("/house")) && !builds.iter().any(|b| b.ends_with("/field") || b.ends_with("/storehouse")), "{builds:?}");
    let treasures = world.objects.iter().flatten().filter(|o| o.kind.name.starts_with("gaia/treasure")).count();
    let before = count(&world, GAIA, "Unit");
    jump(&mut world, 6.0);
    assert_eq!(told(&world), ["An enemy wave is attacking!"]);
    let after = count(&world, GAIA, "Unit");
    let more = world.objects.iter().flatten().filter(|o| o.kind.name.starts_with("gaia/treasure")).count();
    println!("{} attackers, treasures {treasures} then {more}", after - before);
    assert!(after - before >= 4 && more > treasures);
    saves(&mut world);
    jump(&mut world, 35.0);
    let many = count(&world, GAIA, "Unit");
    println!("later {} attackers, turn {:.1} ms", many - after, seconds(&mut world, 5.0));
    assert!(many - after > 12);
    let centre = world.of_player(1, "CivilCentre");
    world.command(1, &Command::Delete(centre));
    seconds(&mut world, 0.4);
    assert_eq!((world.players[1].state, world.players[2].state), (State::Defeated, State::Won));
}

#[test]
fn flood_rises_twice() {
    let mut world = random("flood", 192, 2);
    let first = world.ground.water();
    jump(&mut world, 4.2);
    assert_eq!(world.scripts.notices.len(), 1);
    jump(&mut world, 4.34);
    println!("longest turn {:.1} ms", seconds(&mut world, 6.0));
    assert_eq!(world.ground.water(), first + Fixed::ONE);
    jump(&mut world, 26.01);
    seconds(&mut world, 24.0);
    assert_eq!(world.ground.water(), first + Fixed::int(5));
    let sunken: Vec<&str> = world.objects.iter().flatten().filter(|o| o.kind.name.starts_with("sunken|")).map(|o| o.kind.name.as_str()).collect();
    println!("{} things are under water, such as {:?}", sunken.len(), sunken.first());
    assert!(!sunken.is_empty());
    for object in world.objects.iter().flatten().filter(|o| o.inside.is_none() && o.formation.is_none() && !o.kind.look.floats && o.turret.is_none() && !o.kind.name.starts_with("sunken|")) {
        let place = world.body(object.id).unwrap().position;
        assert!(world.ground.height(place) + object.kind.look.altitude + Fixed::int(2) >= world.ground.water(), "{} should be under water", object.kind.name);
    }
    saves(&mut world);
}

#[test]
fn rain_on_the_volcano() {
    let mut world = random("extinct_volcano", 192, 2);
    let guards: usize = world.of_player(GAIA, "Tower").iter().map(|t| world.object(*t).unwrap().garrison.len()).sum();
    println!("{guards} guards in the towers");
    let first = world.ground.water();
    let Script::Rain(_) = &world.scripts.running[0] else { panic!("no rain") };
    for minute in 10..40 {
        jump(&mut world, f64::from(minute));
        seconds(&mut world, 0.4);
    }
    println!("water {} then {}", first.to_f32(), world.ground.water().to_f32());
    assert!(world.ground.water() > first + Fixed::int(8));
    saves(&mut world);
}

#[test]
fn wolves_in_the_ice() {
    let mut world = random("polar_sea", 192, 2);
    let before = count(&world, GAIA, "Unit");
    jump(&mut world, 5.0);
    let after = count(&world, GAIA, "Unit");
    println!("{} wolves", after - before);
    assert!(after > before);
    let wolf = world.objects.iter().flatten().filter(|o| o.kind.name == "gaia/fauna_wolf_arctic_violent").next_back().unwrap();
    assert!(!wolf.orders.list.is_empty());
    saves(&mut world);
}

#[test]
fn elephantine_is_guarded() {
    let world = random("elephantine", 256, 2);
    let full = |class: &str| world.of_player(GAIA, class).iter().map(|t| world.object(*t).unwrap().garrison.len()).sum::<usize>();
    println!("{} in towers, {} in temples", full("Tower"), full("Temple"));
    assert!(full("Tower") + full("Temple") > 10);
}

#[test]
fn gauls_on_the_danube() {
    let mut world = random("danubius", 256, 2);
    println!("rites of {}, gauls {}", world.scripts.rites.len(), count(&world, GAIA, "Human"));
    assert!(!world.scripts.rites.is_empty());
    seconds(&mut world, 1.0);
    let ships = count(&world, GAIA, "Ship");
    println!("{ships} ships");
    assert_eq!(ships, 2);
    // Something to attack on both banks.
    let before = count(&world, GAIA, "Human");
    for minute in [8.0, 13.0] {
        jump(&mut world, minute);
    }
    let after = count(&world, GAIA, "Human");
    let aboard: usize = world.of_player(GAIA, "Ship").iter().map(|t| world.object(*t).unwrap().garrison.len()).sum();
    println!("{} more people, {aboard} aboard", after - before);
    assert!(aboard > 10);
    let clock = Instant::now();
    let mut landed = false;
    while !landed && clock.elapsed().as_secs() < 40 {
        seconds(&mut world, 5.0);
        let now: usize = world.of_player(GAIA, "Ship").iter().map(|t| world.object(*t).unwrap().garrison.len()).sum();
        landed = now < aboard;
    }
    println!("landed: {landed} at {:.1} minutes", world.time as f64 / 60e6);
    assert!(landed);
    saves(&mut world);
}

#[test]
fn napata_attacks() {
    let mut world = random("jebel_barkal", 256, 2);
    let first = count(&world, GAIA, "Human");
    seconds(&mut world, 1.0);
    let patrols = count(&world, GAIA, "Human") - first;
    println!("{first} people, {patrols} on patrol, notices {:?}", world.scripts.notices);
    assert!(patrols >= 30 && world.scripts.notices[0].secret);
    let before = count(&world, GAIA, "Human");
    jump(&mut world, 25.0);
    assert_eq!(told(&world), ["Napata is attacking!"]);
    println!("{} attackers, longest turn {:.1} ms", count(&world, GAIA, "Human") - before, seconds(&mut world, 5.0));
    assert!(count(&world, GAIA, "Human") > before + 20);
    saves(&mut world);
}

#[test]
fn treasures_on_the_islands() {
    let mut world = fixed("scenarios/treasure_islands");
    seconds(&mut world, 1.8);
    world.events.clear();
    world.step();
    // The greeting, once for each of the two players.
    assert_eq!(told(&world).len(), 2);
    let far = |world: &World, a: Id, b: Id| (world.body(a).unwrap().position - world.body(b).unwrap().position).length();
    let units = world.of_player(1, "Unit");
    let treasures: Vec<Id> = world.objects.iter().flatten().filter(|o| o.kind.arms.treasure.is_some() && !o.kind.name.contains("shipwreck")).map(|o| o.id).collect();
    println!("{} treasures on land, {} units", treasures.len(), units.len());
    let (unit, treasure) = units.iter().flat_map(|u| treasures.iter().map(move |t| (*u, *t))).filter(|(u, _)| world.object(*u).unwrap().kind.arms.treasure_range.is_some()).min_by_key(|(u, t)| far(&world, *u, *t)).unwrap();
    world.command(1, &Command::Units { ids: vec![unit], duty: Duty::Treasure(treasure), queued: false, front: false, formation: None });
    let mut heard = Vec::new();
    for _ in 0..300 {
        world.events.clear();
        world.step();
        heard.extend(told(&world));
        if !heard.is_empty() {
            break;
        }
    }
    println!("{:?} to {:?}, still {:?} away, orders {:?}", world.object(unit).map(|o| &o.kind.name), world.object(treasure).map(|o| &o.kind.name), world.object(treasure).map(|_| far(&world, unit, treasure)), world.object(unit).map(|o| &o.orders.list));
    assert_eq!(heard, ["You have collected a treasure!"]);
}

#[test]
fn intruders_on_the_fields() {
    let mut world = fixed("skirmishes/gallic_fields_3p");
    let before = count(&world, GAIA, "Champion");
    seconds(&mut world, 61.0);
    let after = count(&world, GAIA, "Champion");
    println!("{} intruders", after - before);
    assert!(after > before);
}

#[test]
fn nobody_builds_in_death_canyon() {
    let mut world = fixed("scenarios/death_canyon_invasion_force");
    let builders = |world: &mut World, player: u8| {
        let ids = world.of_player(player, "Unit");
        ids.into_iter().map(|id| world.builds(id).len()).max().unwrap_or(0)
    };
    println!("{:?}", (1..=4).map(|p| builders(&mut world, p)).collect::<Vec<_>>());
    assert_eq!((builders(&mut world, 2), builders(&mut world, 4)), (0, 0));
}
