//! A small town has to live: gather, deliver, build, train, with the numbers of the original game.
use sim::fixed::{Fixed, Vec2};
use sim::ground::Ground;
use sim::kinds::Kinds;
use sim::motion::Outline;
use sim::obstacles::Id;
use sim::town::Rally;
use sim::work::{Order, Task};
use sim::players::Player;
use sim::world::{Event, GAIA, World};
use std::path::Path;

const FOOD: usize = 0;
const WOOD: usize = 1;

fn at(x: i32, z: i32) -> Vec2 {
    Vec2::new(Fixed::int(x), Fixed::int(z))
}

fn world() -> World {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation");
    let ground = Ground::new(64, vec![1000; 65 * 65], Fixed::ZERO, false);
    let mut players = vec![Player::new("Gaia", "gaia"), Player::new("Player 1", "athen"), Player::new("Player 2", "rome")];
    players.iter_mut().for_each(|p| p.resources = [Fixed::int(1000).into(); 4]);
    let mut world = World::new(Kinds::new(&root).unwrap(), ground, players);
    world.begin();
    world.sight.eyes.iter_mut().for_each(|e| e.all = true);
    world
}

/// The same with land for buildings around a town centre.
fn land() -> World {
    let mut world = world();
    add(&mut world, "structures/athen/civil_centre", 1, 180, 170);
    world.step();
    world
}

fn add(world: &mut World, name: &str, owner: u8, x: i32, z: i32) -> Id {
    let id = world.add(name, owner, at(x, z), Fixed::ZERO).unwrap();
    world.update_ground();
    id
}

fn seconds(world: &mut World, count: usize) {
    (0..count * 5).for_each(|_| world.step());
}

fn gather(world: &mut World, id: Id, target: Id) {
    let order = world.gather_order(id, target, true).expect("can gather");
    world.order(id, order, false, false);
}

fn build(world: &mut World, id: Id, target: Id) {
    world.order(id, Order { task: Task::Repair { target, go_on: true }, forced: true }, false, false);
}

fn stock(world: &World, player: usize, resource: usize) -> i32 {
    world.players[player].resources[resource].floor() as i32
}

#[test]
fn wood_is_cut_and_delivered() {
    let mut world = land();
    add(&mut world, "structures/athen/storehouse", 1, 100, 100);
    let trees: Vec<Id> = (0..4).map(|i| add(&mut world, "gaia/tree/oak", GAIA, 90 + i * 6, 122)).collect();
    let worker = add(&mut world, "units/athen/support_civilian", 1, 100, 112);
    gather(&mut world, worker, trees[1]);
    seconds(&mut world, 120);
    let delivered = stock(&world, 1, WOOD) - 1000;
    // Rate 0.75 per second at most, minus the walking.
    println!("{delivered} wood in two minutes");
    assert!((40..=90).contains(&delivered));
    let left: i32 = trees.iter().map(|t| world.object(*t).unwrap().stock.as_ref().unwrap().amount.unwrap().floor()).sum();
    let carried = world.object(worker).unwrap().carrying.map_or(0, |c| c.1.floor());
    assert_eq!(800 - left, delivered + carried, "nothing may get lost");
}

#[test]
fn next_tree_is_found_when_one_is_used_up() {
    let mut world = land();
    add(&mut world, "structures/athen/storehouse", 1, 100, 100);
    let trees: Vec<Id> = (0..3).map(|i| add(&mut world, "gaia/tree/oak", GAIA, 95 + i * 6, 118)).collect();
    world.object_mut(trees[0]).unwrap().stock.as_mut().unwrap().amount = Some(Fixed::int(7));
    let worker = add(&mut world, "units/athen/support_civilian", 1, 100, 112);
    gather(&mut world, worker, trees[0]);
    seconds(&mut world, 60);
    assert!(world.object(trees[0]).is_none(), "the used up tree is gone");
    assert!(matches!(world.object(worker).unwrap().orders.list.front(), Some(Order { task: Task::Gather { target, .. }, .. }) if trees[1..].contains(target)));
    assert!(world.players[1].statistics.gathered[WOOD] > Fixed::int(10));
}

#[test]
fn house_is_built_and_gives_room() {
    let mut world = land();
    let builders: Vec<Id> = (0..5).map(|i| add(&mut world, "units/athen/support_civilian", 1, 90 + i * 3, 80)).collect();
    // One person stands in the middle of the site and has to step aside.
    let idler = add(&mut world, "units/athen/support_civilian", 1, 100, 100);
    let site = world.found("structures/athen/house", 1, at(100, 100), Fixed::ZERO).unwrap();
    assert_eq!(stock(&world, 1, WOOD), 850);
    assert_eq!(world.players[1].housing, 20);
    builders.iter().for_each(|b| build(&mut world, *b, site));
    let mut turns = 0;
    while world.object(site).unwrap().foundation.is_some() {
        world.step();
        turns += 1;
        assert!(turns < 600, "the house is never finished");
    }
    // Five people need 50 / 5^0.7 = 16.2 seconds plus the way.
    println!("house after {} s", turns as f32 / 5.0);
    assert!((85..150).contains(&turns));
    assert_eq!(world.players[1].housing, 30);
    let house = world.object(site).unwrap();
    assert_eq!(house.health, house.kind.health.as_ref().unwrap().max);
    let away = world.apart(idler, site).unwrap();
    assert!(away > Fixed::ZERO, "nobody may be walled in");
}

#[test]
fn abandoned_site_is_paid_back() {
    let mut world = land();
    let worker = add(&mut world, "units/athen/support_civilian", 1, 100, 88);
    let site = world.found("structures/athen/house", 1, at(100, 100), Fixed::ZERO).unwrap();
    build(&mut world, worker, site);
    seconds(&mut world, 27);
    let progress = world.object(site).unwrap().foundation.as_ref().unwrap().progress;
    world.remove(site);
    let expected = 850 - (-(Fixed::int(150) * (Fixed::ONE - progress))).floor();
    assert!(progress > Fixed::fraction(3, 10) && progress < Fixed::fraction(7, 10));
    assert_eq!(stock(&world, 1, WOOD), expected);
}

#[test]
fn buildings_need_room_and_money() {
    let mut world = land();
    world.found("structures/athen/house", 1, at(100, 100), Fixed::ZERO).unwrap();
    assert_eq!(world.found("structures/athen/house", 1, at(108, 100), Fixed::ZERO), Err("Something is in the way."));
    assert!(world.found("structures/athen/house", 1, at(2, 2), Fixed::ZERO).is_err(), "not over the edge of the map");
    world.players[1].resources[WOOD] = Fixed::int(149).into();
    assert_eq!(world.found("structures/athen/house", 1, at(150, 100), Fixed::ZERO), Err("Insufficient resources."));
}

#[test]
fn farmers_share_a_field() {
    let mut world = land();
    add(&mut world, "structures/athen/farmstead", 1, 100, 70);
    let field = world.found("structures/athen/field", 1, at(100, 100), Fixed::ZERO).unwrap();
    let farmers: Vec<Id> = (0..6).map(|i| add(&mut world, "units/athen/support_civilian", 1, 90 + i * 3, 84)).collect();
    farmers.iter().for_each(|f| build(&mut world, *f, field));
    let mut slowest = Fixed::ONE;
    for _ in 0..90 * 5 {
        world.step();
        // Whoever is away to deliver gives the place free for that time.
        let working = world.object(field).unwrap().stock.as_ref().unwrap().gatherers.clone();
        assert!(working.len() <= 5, "only five fit on a field");
        if working.len() == 5 {
            slowest = slowest.min(world.gather_rate(working[0], field));
        }
    }
    let on_field = farmers.iter().filter(|f| matches!(world.object(**f).unwrap().orders.list.front(), Some(Order { task: Task::Gather { target, .. }, .. }) if *target == field)).count();
    assert_eq!(on_field, 5, "the sixth one has nothing to do");
    // Half a unit per second, five people with (1 - 0.9^5) / (1 - 0.9) / 5 = 0.819 of the full speed.
    assert!((slowest - Fixed::fraction(4095, 10000)).0.abs() < 10, "{slowest:?}");
    seconds(&mut world, 60);
    assert!(stock(&world, 1, FOOD) > 1000);
}

#[test]
fn people_are_trained_and_go_to_work() {
    let mut world = world();
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    let tree = add(&mut world, "gaia/tree/oak", GAIA, 128, 185);
    assert_eq!(world.players[1].housing, 20);
    let names = world.trains(center);
    assert!(names.iter().any(|n| n == "units/athen/support_civilian"), "{names:?}");
    world.object_mut(center).unwrap().production.rally = vec![Rally::new(at(128, 185), Some(tree))];
    assert!(world.train(center, "units/athen/support_civilian", 5, false));
    assert_eq!(stock(&world, 1, FOOD), 750);
    let mut turns = 0;
    while !world.events.iter().any(|e| matches!(e, Event::Trained(_))) {
        world.step();
        turns += 1;
        assert!(turns < 1000);
    }
    // 8 s each, together 8 * 5^0.8 = 28.99 s, and the work of every second is done at its end.
    println!("five people after {} s", turns as f32 / 5.0);
    assert_eq!(turns, 145);
    assert_eq!((world.players[1].population, world.players[1].reserved), (5, 0));
    seconds(&mut world, 90);
    assert!(world.players[1].statistics.gathered[WOOD] > Fixed::int(20));
}

#[test]
fn orders_in_a_queue_follow_each_other_like_in_the_original() {
    let mut world = world();
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    for _ in 0..3 {
        assert!(world.train(center, "units/athen/support_civilian", 1, false));
    }
    let mut trained = Vec::new();
    for turn in 1..=150 {
        world.events.clear();
        world.step();
        trained.extend(world.events.iter().filter(|e| matches!(e, Event::Trained(_))).map(|_| turn / 5));
    }
    // 8 s each, but the last second of an order counts for the next one as well.
    assert_eq!(trained, [8, 15, 22]);
}

#[test]
fn training_waits_for_houses() {
    let mut world = world();
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    for i in 0..18 {
        add(&mut world, "units/athen/support_civilian", 1, 60 + i * 3, 60);
    }
    assert!(world.train(center, "units/athen/support_civilian", 5, false));
    seconds(&mut world, 60);
    assert_eq!(world.players[1].population, 18);
    assert!(world.players[1].training_blocked);
    let number = world.object(center).unwrap().production.queue[0].number;
    world.cancel(center, number);
    assert_eq!(stock(&world, 1, FOOD), 1000, "cancelled orders are paid back");
    assert!(world.train(center, "units/athen/support_civilian", 2, false));
    seconds(&mut world, 20);
    assert_eq!(world.players[1].population, 20);
}

#[test]
fn units_never_appear_inside_something() {
    let mut world = world();
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    for i in 0..5 {
        add(&mut world, "structures/athen/house", 1, 92 + i * 16, 94);
    }
    world.players[1].resources = [Fixed::int(20000).into(); 4];
    for _ in 0..8 {
        assert!(world.train(center, "units/athen/support_civilian", 5, false));
    }
    seconds(&mut world, 300);
    let units: Vec<Id> = world.objects.iter().flatten().filter(|o| o.kind.motion.is_some()).map(|o| o.id).collect();
    assert_eq!(units.len(), 40);
    for unit in units {
        let body = world.body(unit).unwrap();
        let Outline::Round(radius) = body.outline else { panic!("units are round") };
        for standing in world.obstacles.all() {
            assert!(!standing.blocks_paths || standing.rect.distance(body.position) >= radius / 2, "unit {unit} stands in a building");
        }
    }
}

#[test]
fn same_match_for_any_number_of_threads() {
    let play = |threads: usize| {
        rayon::ThreadPoolBuilder::new().num_threads(threads).build().unwrap().install(|| {
            let mut world = world();
            let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
            let trees: Vec<Id> = (0..12).map(|i| add(&mut world, "gaia/tree/oak", GAIA, 70 + i * 6, 185)).collect();
            world.object_mut(center).unwrap().production.rally = vec![Rally::new(at(100, 185), Some(trees[5]))];
            for _ in 0..3 {
                assert!(world.train(center, "units/athen/support_civilian", 5, false));
            }
            seconds(&mut world, 240);
            world.checksum()
        })
    };
    let one = play(1);
    assert_eq!(one, play(2));
    assert_eq!(one, play(7));
}

#[test]
fn a_corral_pays_only_for_the_time_with_animals() {
    let mut world = land();
    let corral = add(&mut world, "structures/athen/corral", 1, 100, 100);
    let sheep = add(&mut world, "gaia/fauna_sheep_trainable", 1, 100, 85);
    assert!(world.garrison(sheep, corral));
    seconds(&mut world, 21);
    let earned = stock(&world, 1, FOOD) - 1000;
    assert!(earned > 0);
    assert!(world.ungarrison(sheep, false));
    seconds(&mut world, 60);
    assert!(world.garrison(sheep, corral));
    seconds(&mut world, 21);
    assert_eq!(stock(&world, 1, FOOD) - 1000, earned * 2);
}

#[test]
fn upgrades_count_for_the_limits_from_the_beginning() {
    let mut world = land();
    let soldiers: Vec<Id> = (0..10).map(|i| add(&mut world, "units/rome/infantry_spearman_e", 2, 60 + i * 4, 60)).collect();
    world.players[2].resources = [Fixed::int(5000).into(); 4];
    let centurion = "units/rome/champion_infantry_swordsman_centurion";
    let begun: Vec<bool> = soldiers.iter().map(|s| world.upgrade(*s, centurion)).collect();
    assert_eq!(begun, [true, true, true, true, true, true, true, true, false, false]);
    world.stop_rebuilding(soldiers[0]);
    assert!(world.upgrade(soldiers[8], centurion) && !world.upgrade(soldiers[9], centurion));
    seconds(&mut world, 10);
    assert_eq!(world.objects.iter().flatten().filter(|o| o.kind.name == centurion).count(), 8);
    world.remove(soldiers[1]);
    assert!(world.upgrade(soldiers[9], centurion) && !world.upgrade(soldiers[0], centurion));
}

#[test]
fn a_building_that_is_rebuilt_trains_nobody() {
    let mut world = land();
    world.players[1].resources = [Fixed::int(5000).into(); 4];
    world.players[1].civ = "germ".into();
    ["phase_town", "phase_city"].iter().for_each(|t| world.learn(1, t));
    let camp = add(&mut world, "structures/germ/encampment", 1, 80, 80);
    let (unit, larger) = (world.trains(camp)[0].clone(), "structures/germ/encampment_fortified");
    assert!(world.train(camp, &unit, 1, false) && !world.upgrade(camp, larger));
    world.cancel(camp, 1);
    assert!(world.upgrade(camp, larger) && !world.train(camp, &unit, 1, false));
    assert!(world.events.iter().any(|e| matches!(e, Event::Message(1, "Entity is being upgraded. Cannot start production."))));
}

#[test]
fn the_summary_knows_what_happened() {
    let mut world = land();
    add(&mut world, "structures/athen/market", 1, 80, 180);
    let corral = add(&mut world, "structures/athen/corral", 1, 100, 100);
    assert!(world.train(corral, "gaia/fauna_sheep_trainable", 2, false));
    let used = world.players[1].statistics.used[WOOD].floor();
    world.exchange_resources(1, WOOD as u8, FOOD as u8, 100);
    until_trained(&mut world, 2);
    let statistics = &world.players[1].statistics;
    assert_eq!((statistics.used[WOOD].floor() - used, statistics.sold[WOOD].floor()), (100, 100));
    // Animals count by themselves only.
    let domestic = sim::statistics::UNIT_CLASSES.iter().position(|c| *c == "Domestic").unwrap();
    assert_eq!((statistics.trained.by_class[domestic], statistics.trained.total), (2, 0));
    // Whoever is sent away is no loss.
    let soldier = add(&mut world, "units/athen/infantry_spearman_b", 1, 60, 60);
    world.command(1, &sim::commands::Command::Delete(vec![soldier]));
    assert!(world.object(soldier).is_none_or(|o| o.health == Fixed::ZERO));
    assert_eq!(world.players[1].statistics.lost_units.total, 0);
}

/// A barracks between large buildings, with room for a few people beside it.
fn hemmed_in() -> (World, Id, Vec<Id>) {
    let mut world = land();
    world.players[1].resources = [Fixed::int(5000).into(); 4];
    let barracks = add(&mut world, "structures/athen/barracks", 1, 80, 80);
    let blocks: Vec<Id> = [(-25, -25), (0, -25), (25, -25), (-25, 0), (30, 0), (-25, 25), (0, 25), (28, 28)].iter().map(|(x, z)| add(&mut world, "structures/athen/civil_centre", 1, 80 + x, 80 + z)).collect();
    (world, barracks, blocks)
}

#[test]
fn whoever_finds_no_room_outside_waits() {
    let text = "Can't find free space to spawn trained units.";
    for goes_on in [true, false] {
        let (mut world, barracks, blocks) = hemmed_in();
        world.object_mut(barracks).unwrap().production.repeats = goes_on;
        assert!(world.train(barracks, "units/athen/infantry_spearman_b", 10, false));
        seconds(&mut world, 90);
        let left = |w: &World| match &w.object(barracks).unwrap().production.queue[0].job { sim::town::Job::Units(_, count) => *count, _ => 0 };
        let waiting = left(&world);
        println!("{waiting} of 10 wait");
        assert!((1..10).contains(&waiting) && world.players[1].training_blocked);
        assert_eq!(world.events.iter().filter(|e| matches!(e, Event::Message(1, t) if *t == text)).count(), 1);
        if goes_on {
            // The next order is as large as the first one.
            world.remove(blocks[7]);
            until_trained(&mut world, 10);
            assert_eq!((left(&world), world.players[1].training_blocked), (10, false));
        } else {
            world.cancel(barracks, 1);
            assert_eq!(stock(&world, 1, FOOD), 5000 - 50 * (10 - waiting));
        }
    }
}

#[test]
fn a_site_gives_back_what_was_paid_for_it() {
    let mut world = land();
    world.players[1].resources = [Fixed::int(5000).into(); 4];
    let before = world.players[1].resources;
    let site = world.found("structures/athen/house", 1, at(100, 100), Fixed::ZERO).unwrap();
    world.learn(1, "civil_engineering_01");
    seconds(&mut world, 1);
    world.remove(site);
    assert_eq!(world.players[1].resources, before);
}

/// Go on until this many units have been trained since the beginning.
fn until_trained(world: &mut World, count: usize) {
    let trained = |w: &World| w.events.iter().filter(|e| matches!(e, Event::Trained(_))).count();
    for _ in 0..1000 {
        if trained(world) >= count {
            return;
        }
        world.step();
    }
    panic!("only {} units", trained(world));
}
