//! Commands of the players and groups in formation.
mod common;
use common::*;
use sim::commands::{Cheat, Command, Duty, Errand, Hunt, Piece};
use sim::fixed::Fixed;
use sim::obstacles::Id;
use sim::town::Rally;
use sim::work::Task;
use sim::world::World;

const SPEAR: &str = "units/athen/infantry_spearman_b";
const SWORD: &str = "units/rome/infantry_swordsman_b";
const LINE: &str = "special/formations/line_closed";
const BOX: &str = "special/formations/box";
const NONE: &str = "special/formations/null";

fn troop(world: &mut World, name: &str, owner: u8, count: i32, x: i32, z: i32) -> Vec<Id> {
    (0..count).map(|i| add(world, name, owner, x + i % 5 * 3, z + i / 5 * 3)).collect()
}

fn units(ids: &[Id], duty: Duty, formation: &str) -> Command {
    Command::Units { ids: ids.to_vec(), duty, queued: false, front: false, formation: Some(formation.to_owned()) }
}

fn leader(world: &World, ids: &[Id]) -> Id {
    let leader = world.object(ids[0]).unwrap().leader.expect("no formation");
    assert!(ids.iter().all(|i| world.object(*i).unwrap().leader == Some(leader)), "all in the same group");
    leader
}

fn resting(world: &World, ids: &[Id]) -> bool {
    ids.iter().all(|i| world.object(*i).is_some_and(|o| o.orders.list.is_empty()))
}

#[test]
fn a_group_walks_in_order_and_stays_together() {
    let mut world = flat(100, &["athen", "rome"], 0);
    let ids = troop(&mut world, SPEAR, 1, 20, 60, 60);
    world.command(1, &units(&ids, Duty::Walk(at(220, 60)), LINE));
    let leader = leader(&world, &ids);
    seconds(&mut world, 8);
    // On the march nobody is far behind.
    let spread = ids.iter().map(|i| far(&world, *i, leader)).fold(0.0, f32::max);
    println!("greatest distance to the leader on the march: {spread}, column: {}", world.object(leader).unwrap().formation.as_ref().unwrap().columnar);
    assert!(spread < 25.0, "{spread}");
    let time = until(&mut world, 60, |w| w.object(leader).unwrap().orders.list.is_empty() && resting(w, &ids));
    println!("arrived after {} s", time + 8.0);
    let (x, z) = place(&world, leader);
    assert!((x - 220.0).abs() < 3.0 && (z - 60.0).abs() < 3.0, "{x} {z}");
    // Facing east in rows: several people with the same x, all next to each other.
    let mut depths: Vec<i32> = ids.iter().map(|i| place(&world, *i).0.round() as i32).collect();
    depths.sort_unstable();
    depths.dedup_by(|a, b| (*a - *b).abs() <= 1);
    println!("rows at {depths:?}");
    assert!((3..=6).contains(&depths.len()), "{depths:?}");
}

#[test]
fn rows_have_the_right_width() {
    let mut world = flat(100, &["athen"], 0);
    let ids = troop(&mut world, SPEAR, 1, 16, 180, 180);
    world.command(1, &Command::Formation { ids: ids.clone(), name: LINE.to_owned() });
    seconds(&mut world, 1);
    let leader = leader(&world, &ids);
    let rules = world.object(leader).unwrap().kind.formation.clone().unwrap();
    let formation = world.object(leader).unwrap().formation.as_ref().unwrap().clone();
    let depth = (16.0 / rules.ratio.to_f32()).sqrt().ceil();
    println!("ratio {:?}, {} rows, {:?}", rules.ratio, formation.rows, formation.columns);
    assert_eq!(formation.columns.iter().sum::<usize>(), 16);
    assert_eq!(formation.columns[0], (16.0 / depth + if rules.shifts { 0.5 } else { 0.0 }).ceil() as usize);
}

#[test]
fn formations_can_be_changed_and_left() {
    let mut world = flat(100, &["athen"], 0);
    let ids = troop(&mut world, SPEAR, 1, 12, 180, 180);
    world.command(1, &units(&ids, Duty::Walk(at(200, 200)), LINE));
    assert_eq!(world.formation_of(ids[3]), Some(LINE));
    world.command(1, &Command::Formation { ids: ids.clone(), name: BOX.to_owned() });
    leader(&world, &ids);
    assert_eq!(world.formation_of(ids[3]), Some(BOX));
    // A part of the group gets an own order and leaves.
    world.command(1, &units(&ids[..4], Duty::Walk(at(250, 200)), NONE));
    assert!(ids[..4].iter().all(|i| world.formation_of(*i).is_none()));
    assert_eq!(world.formation_of(ids[5]), Some(BOX));
    // Too few are left for a box.
    world.remove(ids[5]);
    (6..10).for_each(|i| world.remove(ids[i]));
    seconds(&mut world, 1);
    assert!(world.formation_of(ids[4]).is_none() || world.members(world.object(ids[4]).unwrap().leader.unwrap()).len() >= 4);
    let leaders = world.objects.iter().flatten().filter(|o| o.formation.is_some()).count();
    assert!(leaders <= 1, "{leaders} leaders");
}

#[test]
fn groups_fight_and_gather_again() {
    let mut world = flat(100, &["athen", "rome"], 0);
    let ours = troop(&mut world, SPEAR, 1, 15, 100, 150);
    let theirs = troop(&mut world, SWORD, 2, 5, 220, 150);
    world.command(1, &units(&ours, Duty::AttackWalk(at(280, 150), Hunt::default()), LINE));
    let leader = leader(&world, &ours);
    let time = until(&mut world, 120, |w| theirs.iter().all(|t| !alive(w, *t)));
    println!("fight over after {time} s, {} of 15 left", ours.iter().filter(|o| alive(&world, **o)).count());
    // After the fight they form up again and walk on.
    let left: Vec<Id> = ours.iter().copied().filter(|o| alive(&world, *o)).collect();
    until(&mut world, 60, |w| w.object(leader).unwrap().orders.list.is_empty() && resting(w, &left));
    assert!((place(&world, leader).0 - 280.0).abs() < 4.0);
    assert!(left.iter().all(|i| far(&world, *i, leader) < 20.0));
}

#[test]
fn groups_attack_what_they_are_told_to() {
    let mut world = flat(128, &["athen", "rome"], 0);
    let house = add(&mut world, "structures/rome/house", 2, 320, 150);
    let scout = add(&mut world, SPEAR, 1, 300, 150);
    world.step();
    world.remove(scout);
    let ours = troop(&mut world, SPEAR, 1, 10, 100, 150);
    let passer_by = add(&mut world, "units/rome/support_female_citizen", 2, 310, 175);
    world.set_stance_of(passer_by, sim::arms::Stance::None);
    ours.iter().for_each(|o| world.set_stance_of(*o, sim::arms::Stance::Defensive));
    world.step();
    assert!(!world.sees(1, house), "only remembered");
    world.command(1, &units(&ours, Duty::Attack { target: house, capture: true }, LINE));
    let leader = leader(&world, &ours);
    let captured = |w: &World| w.object(house).unwrap().fight.points[1] > Fixed::ZERO;
    until(&mut world, 60, captured);
    // Somebody else nearby does not distract anybody from an order of the player.
    seconds(&mut world, 4);
    assert!(ours.iter().all(|o| world.current_target(*o) == Some(house) && world.object(*o).unwrap().orders.list[0].forced));
    until(&mut world, 60, |w| w.object(house).unwrap().owner == 1);
    until(&mut world, 20, |w| w.object(leader).unwrap().orders.list.is_empty());
    // From now on they defend the place where they are.
    assert!(ours.iter().all(|o| (world.object(*o).unwrap().fight.held.unwrap() - at(320, 150)).length() < Fixed::int(60)));
}

#[test]
fn archers_in_formation_shoot_from_afar() {
    let mut world = flat(100, &["athen", "rome"], 0);
    let house = add(&mut world, "structures/rome/house", 2, 260, 150);
    world.sight.eyes[1].all = true;
    let archers = troop(&mut world, "units/athen/infantry_archer_b", 1, 10, 100, 150);
    world.command(1, &units(&archers, Duty::Attack { target: house, capture: false }, LINE));
    let before = health(&world, house);
    until(&mut world, 60, |w| health(w, house) < before);
    let closest = archers.iter().map(|a| far(&world, *a, house)).fold(999.0, f32::min);
    assert!(closest > 35.0, "{closest}");
}

#[test]
fn two_groups_unite_on_the_way() {
    let mut world = flat(120, &["athen"], 0);
    let mut ids = troop(&mut world, SPEAR, 1, 10, 60, 60);
    ids.extend(troop(&mut world, SPEAR, 1, 10, 60, 200));
    world.command(1, &units(&ids, Duty::Walk(at(320, 130)), LINE));
    assert_ne!(world.object(ids[0]).unwrap().leader, world.object(ids[15]).unwrap().leader);
    until(&mut world, 60, |w| w.object(ids[0]).unwrap().leader == w.object(ids[15]).unwrap().leader);
    leader(&world, &ids);
}

#[test]
fn without_formation_everybody_gets_room() {
    let mut world = flat(100, &["athen"], 0);
    let ids = troop(&mut world, SPEAR, 1, 12, 60, 60);
    world.command(1, &units(&ids, Duty::Walk(at(150, 60)), NONE));
    until(&mut world, 40, |w| resting(w, &ids));
    for (n, a) in ids.iter().enumerate() {
        let closest = ids[n + 1..].iter().map(|b| far(&world, *a, *b)).fold(9.0, f32::min);
        println!("{:?} {closest}", place(&world, *a));
        assert!(closest > 1.0);
    }
    let widest = ids.iter().map(|i| (place(&world, *i).0 - 150.0).hypot(place(&world, *i).1 - 60.0)).fold(0.0, f32::max);
    assert!(widest < 8.0, "{widest}");
}

#[test]
fn others_cannot_give_orders() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let unit = add(&mut world, SPEAR, 1, 100, 100);
    world.command(2, &units(&[unit], Duty::Walk(at(150, 100)), NONE));
    world.command(2, &Command::Delete(vec![unit]));
    seconds(&mut world, 1);
    assert_eq!(place(&world, unit), (100.0, 100.0));
    world.command(1, &Command::Delete(vec![unit]));
    assert!(!alive(&world, unit));
}

#[test]
fn work_goes_on_after_an_interruption() {
    let mut world = flat(64, &["athen"], 0);
    add(&mut world, "structures/athen/civil_centre", 1, 80, 80);
    let tree = add(&mut world, "gaia/tree/oak", 0, 140, 100);
    let person = add(&mut world, "units/athen/support_civilian", 1, 130, 100);
    world.command(1, &units(&[person], Duty::Gather(tree), NONE));
    seconds(&mut world, 5);
    world.command(1, &units(&[person], Duty::Walk(at(100, 140)), NONE));
    until(&mut world, 30, |w| resting(w, &[person]));
    world.command(1, &Command::BackToWork(vec![person]));
    assert!(matches!(world.object(person).unwrap().orders.list[0].task, Task::Gather { target, .. } if target == tree));
    until(&mut world, 60, |w| w.players[1].statistics.gathered[1] > Fixed::int(5));
}

#[test]
fn new_units_follow_the_rally_point() {
    let mut world = flat(80, &["athen"], 2000);
    let center = add(&mut world, "structures/athen/civil_centre", 1, 120, 120);
    let tree = add(&mut world, "gaia/tree/oak", 0, 180, 120);
    let far_tree = add(&mut world, "gaia/tree/oak", 0, 200, 120);
    let civilian = "units/athen/support_civilian".to_owned();
    world.command(1, &Command::Rally { ids: vec![center], points: vec![Rally { place: at(180, 120), target: Some(tree), errand: Errand::Gather }], queued: false });
    world.command(1, &Command::Train { ids: vec![center], kind: civilian.clone(), count: 2, front: false });
    until(&mut world, 60, |w| w.players[1].population == 2);
    let gatherers = |w: &World, tree: Id| w.objects.iter().flatten().filter(|o| matches!(o.orders.list.front().map(|o| &o.task), Some(Task::Gather { target, .. }) if *target == tree)).count();
    assert_eq!(gatherers(&world, tree), 2);
    let _ = far_tree;
    // The building itself as goal keeps them inside.
    world.command(1, &Command::Rally { ids: vec![center], points: vec![Rally { place: at(120, 120), target: Some(center), errand: Errand::Garrison }], queued: false });
    world.command(1, &Command::Train { ids: vec![center], kind: civilian, count: 3, front: false });
    until(&mut world, 90, |w| w.object(center).unwrap().garrison.len() == 3);
    world.command(1, &Command::UnloadAll(vec![center]));
    assert_eq!(world.object(center).unwrap().garrison.len(), 0);
}

#[test]
fn walls_are_built_piece_by_piece() {
    let mut world = flat(100, &["athen"], 5000);
    add(&mut world, "structures/athen/civil_centre", 1, 200, 200);
    let builders = troop(&mut world, "units/athen/support_civilian", 1, 5, 150, 130);
    world.rules.cheats = true;
    world.command(1, &Command::Cheat(Cheat::NextPhase));
    seconds(&mut world, 1);
    let (tower, medium) = ("structures/athen/wall_tower", "structures/athen/wall_medium");
    let length = world.kinds.get(medium).unwrap().obstruction.clone().map(|o| format!("{:?}", o.solid)).unwrap();
    println!("piece: {length}");
    let piece = |kind: &str, x: i32| Piece { kind: kind.to_owned(), place: at(x, 150), angle: Fixed::ZERO, is_tower: kind == tower };
    // Pieces overlap with the towers.
    let pieces = vec![piece(tower, 150), piece(medium, 162), piece(tower, 174)];
    world.command(1, &Command::Wall { ids: builders.clone(), pieces, start: None, end: None, go_on: true, queued: false });
    let sites: Vec<Id> = world.objects.iter().flatten().filter(|o| o.foundation.is_some()).map(|o| o.id).collect();
    assert_eq!(sites.len(), 3, "{:?}", world.events.iter().filter(|e| matches!(e, sim::world::Event::Message(..))).collect::<Vec<_>>());
    // Something else may not stand there.
    assert!(world.found("structures/athen/house", 1, at(162, 150), Fixed::ZERO).is_err());
    until(&mut world, 200, |w| sites.iter().all(|s| w.object(*s).is_some_and(|o| o.foundation.is_none())));
}

#[test]
fn walls_are_planned_over_any_distance() {
    let mut world = flat(100, &["athen"], 5000);
    add(&mut world, "structures/athen/civil_centre", 1, 200, 200);
    seconds(&mut world, 1);
    let set = world.wall_set("structures/athen/wallset_stone").unwrap();
    for length in [12, 20, 33, 47, 60, 85] {
        let plan = world.plan_wall(&set, 1, at(150, 140), Some(at(150 + length, 140)), Fixed::ZERO);
        let names: Vec<&str> = plan.pieces.iter().map(|p| p.kind.rsplit('_').next().unwrap()).collect();
        println!("{length}: {names:?} {:?}", plan.fits);
        assert!(plan.pieces.len() >= 2 && plan.fits.iter().all(|f| *f), "{length}");
        assert!(plan.pieces.windows(2).all(|p| p[0].place.x < p[1].place.x && p[0].is_tower != p[1].is_tower));
    }
    // A tower that is already there becomes part of the wall.
    let tower = add(&mut world, "structures/athen/wall_tower", 1, 150, 140);
    let plan = world.plan_wall(&set, 1, at(152, 141), Some(at(190, 140)), Fixed::ZERO);
    assert_eq!((plan.start, plan.pieces[0].is_tower), (Some(tower), false));
}

#[test]
fn houses_snap_to_their_neighbours() {
    let mut world = flat(100, &["athen"], 5000);
    add(&mut world, "structures/athen/civil_centre", 1, 200, 200);
    seconds(&mut world, 1);
    let house = "structures/athen/house";
    let first = add(&mut world, house, 1, 150, 150);
    let Some(sim::kind::Solid::Static(parts)) = world.object(first).unwrap().kind.obstruction.clone().map(|o| o.solid) else { panic!() };
    let width = parts[0].1.to_f32();
    let (place, angle, problem) = world.suggest(house, 1, at(150 + width as i32 + 3, 152), Fixed::fraction(1, 10), true);
    println!("width {width}: {place:?} {angle:?} {problem:?}");
    assert!(problem.is_none() && (place.x.to_f32() - 150.0 - width - 0.05).abs() < 0.02 && (place.z.to_f32() - 150.0).abs() < 0.1 && angle.0.abs() < 8);
}

#[test]
fn long_orders_take_their_time() {
    let mut world = flat(100, &["athen"], 20_000);
    let centre = add(&mut world, "structures/athen/civil_centre", 1, 200, 200);
    // Close enough to the centre to stay in its land, otherwise they would be lost.
    (0..8).for_each(|i| { add(&mut world, "structures/athen/house", 1, 115 + i * 24, 125); });
    world.step();
    let kind = world.kinds.of("units/athen/infantry_spearman_b", 1, &[]).unwrap();
    for count in [5, 20] {
        let (price, time) = world.training_price(centre, &kind, count).unwrap();
        let expected = time.to_f64() / 1000.0;
        println!("{count} spearmen: {price:?}, {expected} s");
        assert!(expected > 33.0, "more than fits into a small number of milliseconds");
        let before = world.players[1].population;
        assert!(world.train(centre, "units/athen/infantry_spearman_b", count, false));
        let took = until(&mut world, 200, |w| w.players[1].population == before + count);
        // Work is done in whole seconds, and the first of them begins with the next turn.
        assert!((0.0..1.3).contains(&(f64::from(took) - expected)), "{took} s instead of {expected}");
    }
    // Nobody gets anything for free because a price is too big to count.
    assert!(world.training_price(centre, &kind, 1000).is_none());
    assert!(!world.train(centre, "units/athen/infantry_spearman_b", 1000, false));
}
