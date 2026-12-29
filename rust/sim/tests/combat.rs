//! Fights have to run by the numbers of the original game.
mod common;
use common::*;
use sim::arms::{Form, Stance};
use sim::behaviour::Route;
use sim::commands::{Command, Duty};
use sim::fixed::{Fixed, Vec2};
use sim::work::Task;
use sim::world::{Event, GAIA};

const SPEAR: &str = "units/athen/infantry_spearman_b";
const SWORD: &str = "units/rome/infantry_swordsman_b";
const ARCHER: &str = "units/athen/infantry_archer_b";

#[test]
fn enemies_see_each_other_and_fight() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let a = add(&mut world, SPEAR, 1, 100, 100);
    let b = add(&mut world, SWORD, 2, 130, 100);
    let time = until(&mut world, 120, |w| !alive(w, a) || !alive(w, b));
    println!("fight of {time} s, left {} {}", health(&world, a), health(&world, b));
    assert!(alive(&world, a) != alive(&world, b));
    let (winner, loser) = if alive(&world, a) { (a, 2) } else { (b, 1) };
    assert_eq!(world.players[loser].statistics.lost_units.total, 1);
    // An enemy of the lowest rank is worth exactly one promotion.
    let object = world.object(winner).unwrap();
    assert!(object.kind.name.ends_with("_a") && object.fight.experience < Fixed::ONE, "{} {:?}", object.kind.name, object.fight.experience);
}

#[test]
fn one_strike_does_exactly_the_damage() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let a = add(&mut world, SPEAR, 1, 100, 100);
    let b = add(&mut world, "units/rome/support_civilian", 2, 102, 100);
    world.set_stance_of(b, Stance::None);
    let attack = world.object(a).unwrap().kind.arms.attack(Form::Melee).unwrap().clone();
    let armour = world.object(b).unwrap().kind.arms.resistance.clone().unwrap();
    let before = health(&world, b);
    common::attack(&mut world, a, b, false);
    let time = until(&mut world, 10, |w| health(w, b) < before);
    let expected: f32 = (0..3).map(|i| attack.effect.damage[i].to_f32() * 0.9f32.powf(armour.damage[i].to_f32())).sum();
    let bonus: f32 = attack.effect.bonuses.iter().filter(|b2| b2.0.matches(&world.object(b).unwrap().kind.classes)).map(|b| b.1.to_f32()).product();
    assert!(near(before - health(&world, b), expected * bonus), "{} {}", before - health(&world, b), expected * bonus);
    assert!((time * 1000.0 - attack.prepare as f32).abs() <= 400.0, "{time} s, prepare {} ms", attack.prepare);
    let after = health(&world, b);
    let next = until(&mut world, 10, |w| health(w, b) < after);
    assert!((next * 1000.0 - attack.repeat as f32).abs() <= 200.0, "{next} s, repeat {} ms", attack.repeat);
}

#[test]
fn archers_keep_their_distance() {
    let mut world = flat(64, &["athen", "rome"], 0);
    world.sight.eyes[1].all = true;
    let a = add(&mut world, ARCHER, 1, 60, 100);
    let b = add(&mut world, SPEAR, 2, 170, 100);
    world.set_stance_of(b, Stance::None);
    common::attack(&mut world, a, b, false);
    let before = health(&world, b);
    until(&mut world, 60, |w| health(w, b) < before);
    let range = world.object(a).unwrap().kind.arms.attack(Form::Ranged).unwrap().max.to_f32();
    assert!(far(&world, a, b) > range - 6.0 && far(&world, a, b) < range + 14.0, "{} {range}", far(&world, a, b));
    seconds(&mut world, 1);
    let shot = world.shots.iter().map(|s| s.hits - s.fired).max();
    println!("flight {shot:?}, {} left", health(&world, b));
}

#[test]
fn arrows_miss_from_afar_more_often() {
    let share = |distance: i32| {
        let mut world = flat(64, &["athen", "rome"], 0);
        let target = add(&mut world, "units/rome/champion_infantry_swordsman", 2, 60 + distance, 100);
        world.set_stance_of(target, Stance::None);
        for i in 0..6 {
            let a = add(&mut world, ARCHER, 1, 60, 94 + i * 2);
            world.set_stance_of(a, Stance::Standground);
        }
        world.events.clear();
        seconds(&mut world, 12);
        let shots: Vec<bool> = world.events.iter().filter_map(|e| if let Event::Landed { struck, .. } = e { Some(*struck) } else { None }).collect();
        shots.iter().filter(|s| **s).count() as f32 / shots.len() as f32
    };
    let (close, distant) = (share(15), share(55));
    println!("hits: {close} close, {distant} far away");
    assert!(close > distant && distant > 0.05, "{close} {distant}");
}

#[test]
fn soldiers_capture_buildings() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let house = add(&mut world, "structures/rome/house", 2, 100, 100);
    add(&mut world, "structures/rome/civil_centre", 2, 190, 190);
    let soldiers: Vec<_> = (0..10).map(|i| add(&mut world, SPEAR, 1, 80 + i * 3, 80)).collect();
    world.step();
    let housing = world.players[2].housing;
    for s in &soldiers {
        common::attack(&mut world, *s, house, true);
    }
    let time = until(&mut world, 120, |w| w.object(house).unwrap().owner == 1);
    println!("captured after {time} s");
    let object = world.object(house).unwrap();
    assert!(near(object.health.to_f32(), object.kind.health.as_ref().unwrap().max.to_f32()), "capturing does not damage");
    assert!(world.players[2].housing < housing && world.players[1].housing > 0);
    assert_eq!(object.kind.civ, "rome");
    let total: f32 = object.fight.points.iter().map(|p| p.to_f32()).sum();
    assert!(near(total, object.kind.capture.as_ref().unwrap().points.to_f32()), "{total} {:?} {:?}", object.kind.capture.as_ref().unwrap().points, object.fight.points);
}

#[test]
fn towers_shoot_and_archers_inside_help() {
    let arrows = |inside: i32| {
        let mut world = flat(64, &["athen", "rome"], 0);
        let tower = add(&mut world, "structures/athen/defense_tower", 1, 100, 100);
        for i in 0..inside {
            let a = add(&mut world, ARCHER, 1, 90 + i * 3, 88);
            order(&mut world, a, Task::Garrison(tower));
        }
        seconds(&mut world, 15);
        assert_eq!(world.object(tower).unwrap().garrison.len(), inside as usize);
        let enemy = add(&mut world, "units/rome/siege_ram", 2, 130, 100);
        world.set_stance_of(enemy, Stance::None);
        world.events.clear();
        seconds(&mut world, 20);
        assert_eq!(world.arrows(tower), world.object(tower).unwrap().kind.arms.arrows.as_ref().unwrap().default + inside);
        world.events.iter().filter(|e| matches!(e, Event::Struck(id, _) if *id == tower)).count()
    };
    let (alone, helped) = (arrows(0), arrows(3));
    println!("{alone} arrows alone, {helped} with three archers");
    assert_eq!((alone, helped), (24, 42), "six volleys with 4 and 7 arrows");
}

#[test]
fn animals_are_hunted_and_brought_home() {
    let mut world = flat(64, &["athen"], 0);
    add(&mut world, "structures/athen/civil_centre", 1, 60, 60);
    add(&mut world, "structures/athen/farmstead", 1, 100, 100);
    let deer = add(&mut world, "gaia/fauna_deer", GAIA, 140, 100);
    let hunter = add(&mut world, "units/athen/cavalry_javelineer_b", 1, 110, 110);
    let gather = world.gather_order(hunter, deer, true).expect("can hunt");
    world.order(hunter, gather, false, false);
    let time = until(&mut world, 90, |w| !alive(w, deer));
    assert_eq!(world.object(deer).unwrap().kind.name, "resource|gaia/fauna_deer");
    until(&mut world, 120, |w| w.players[1].resources[0] > Fixed::ZERO);
    println!("killed after {time} s, meat arrived: {:?}", world.players[1].resources[0]);
    until(&mut world, 200, |w| w.object(deer).is_none());
    seconds(&mut world, 30);
    assert_eq!(world.players[1].resources[0], Fixed::int(100), "all of the meat");
}

#[test]
fn sheep_are_slaughtered() {
    let mut world = flat(64, &["athen"], 0);
    add(&mut world, "structures/athen/civil_centre", 1, 60, 60);
    add(&mut world, "structures/athen/farmstead", 1, 100, 100);
    let sheep = add(&mut world, "gaia/fauna_sheep", GAIA, 115, 100);
    let woman = add(&mut world, "units/athen/support_female_citizen", 1, 110, 110);
    let gather = world.gather_order(woman, sheep, true).expect("can gather");
    world.order(woman, gather, false, false);
    until(&mut world, 30, |w| !alive(w, sheep));
    until(&mut world, 120, |w| w.players[1].resources[0] > Fixed::ZERO);
}

#[test]
fn civilians_run_away() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let woman = add(&mut world, "units/athen/support_female_citizen", 1, 100, 100);
    let soldier = add(&mut world, SWORD, 2, 104, 100);
    world.set_stance_of(soldier, Stance::Standground);
    let start = place(&world, woman);
    let before = health(&world, woman);
    until(&mut world, 10, |w| health(w, woman) < before);
    world.step();
    assert!(world.is_fleeing(woman));
    seconds(&mut world, 10);
    let now = place(&world, woman);
    assert!((now.0 - start.0).hypot(now.1 - start.1) > 8.0);
    assert!(alive(&world, woman));
}

#[test]
fn deer_flee_and_animals_wander() {
    let mut world = flat(64, &["athen"], 0);
    let deer = add(&mut world, "gaia/fauna_deer", GAIA, 100, 100);
    let start = place(&world, deer);
    seconds(&mut world, 120);
    let later = place(&world, deer);
    assert!((later.0 - start.0).hypot(later.1 - start.1) > 2.0, "it wanders: {start:?} {later:?}");
    // Deer do not look around, but the first javelin makes them run.
    let hunter = add(&mut world, "units/athen/cavalry_javelineer_b", 1, later.0 as i32 + 10, later.1 as i32);
    world.set_stance_of(hunter, Stance::Standground);
    let mut scratch = sim::arms::Effect::default();
    scratch.damage[1] = Fixed::ONE;
    assert!(world.strike_with(deer, &scratch, sim::combat::Source { attacker: hunter, owner: 1, form: Some(Form::Ranged) }));
    until(&mut world, 2, |w| w.is_fleeing(deer));
    let before = far(&world, deer, hunter);
    until(&mut world, 20, |w| !w.is_fleeing(deer));
    assert!(far(&world, deer, hunter) > before + 20.0, "{before} {}", far(&world, deer, hunter));
}

#[test]
fn riders_strike_while_they_chase() {
    let mut world = flat(128, &["athen"], 0);
    let deer = add(&mut world, "gaia/fauna_deer", GAIA, 400, 250);
    let hunter = add(&mut world, "units/athen/cavalry_javelineer_b", 1, 435, 250);
    world.step();
    common::attack(&mut world, hunter, deer, false);
    let before = health(&world, deer);
    until(&mut world, 60, |w| health(w, deer) < before);
    world.events.clear();
    seconds(&mut world, 10);
    let strikes = world.events.iter().filter(|e| matches!(e, Event::Struck(id, _) if *id == hunter)).count();
    assert!(strikes >= 3 || world.object(deer).unwrap().kind.health.is_none(), "{strikes} strikes at a deer that runs away");
}

#[test]
fn healers_heal() {
    let mut world = flat(64, &["athen"], 0);
    let hurt = add(&mut world, SPEAR, 1, 100, 100);
    world.object_mut(hurt).unwrap().health = Fixed::int(40);
    let healer = add(&mut world, "units/athen/support_healer_b", 1, 130, 100);
    let max = world.object(hurt).unwrap().kind.health.as_ref().unwrap().max.to_f32();
    let time = until(&mut world, 120, |w| health(w, hurt) == max);
    println!("healed after {time} s, experience {}", world.object(healer).unwrap().fight.experience.to_f32());
    assert!(world.object(healer).unwrap().fight.experience > Fixed::ZERO);
}

#[test]
fn temples_heal_inside_and_collapse_lets_everybody_out() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let temple = add(&mut world, "structures/athen/temple", 1, 100, 100);
    let a = add(&mut world, SPEAR, 1, 100, 75);
    world.object_mut(a).unwrap().health = Fixed::int(20);
    order(&mut world, a, Task::Garrison(temple));
    until(&mut world, 20, |w| w.object(a).unwrap().inside == Some(temple));
    let rate = world.object(temple).unwrap().kind.garrison.as_ref().unwrap().heal.to_f32();
    let before = health(&world, a);
    seconds(&mut world, 5);
    assert!(near(health(&world, a) - before, 5.0 * rate), "{}", health(&world, a) - before);
    assert!(world.near(at(100, 100), Fixed::int(60), |o| o.id == a).is_empty(), "nobody can see it");
    let source = sim::combat::Source { attacker: 0, owner: 2, form: None };
    let most = world.object(temple).unwrap().health;
    world.command(1, &Command::Rally { ids: vec![temple], points: vec![sim::town::Rally::new(at(160, 100), None)], queued: false });
    hurt(&mut world, temple, most - Fixed::int(10), source);
    assert_eq!(world.object(a).unwrap().inside, None);
    let body = world.body(a).unwrap();
    assert!(!body.away && (body.position - at(100, 100)).length() > Fixed::int(10));
    // Everybody meets at the rally point.
    assert!(matches!(world.object(a).unwrap().orders.list[0].task, Task::Walk(place) if place == at(160, 100)));
}

fn hurt(world: &mut sim::world::World, id: u32, amount: Fixed, source: sim::combat::Source) {
    let mut effect = sim::arms::Effect::default();
    effect.damage[0] = amount;
    // Resistance would take away most of it.
    let kind = world.object(id).unwrap().kind.clone();
    let mut soft = (*kind).clone();
    soft.arms.resistance = Some(Default::default());
    world.object_mut(id).unwrap().kind = std::sync::Arc::new(soft);
    assert!(world.strike_with(id, &effect, source));
}

#[test]
fn experience_leads_to_promotion() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let hero = add(&mut world, SPEAR, 1, 100, 100);
    let need = world.object(hero).unwrap().kind.arms.promotion.as_ref().unwrap().experience;
    world.object_mut(hero).unwrap().fight.experience = need - Fixed::ONE;
    world.object_mut(hero).unwrap().health = Fixed::int(50);
    let victim = add(&mut world, "units/rome/support_female_citizen", 2, 103, 100);
    common::attack(&mut world, hero, victim, false);
    until(&mut world, 60, |w| w.object(hero).unwrap().kind.name.ends_with("_a"));
    let object = world.object(hero).unwrap();
    assert!(near(object.health.to_f32() / object.kind.health.as_ref().unwrap().max.to_f32(), 0.5), "{}", object.health.to_f32());
    assert_eq!(world.current_target(hero).is_some(), alive(&world, victim), "goes on fighting");
}

#[test]
fn guards_protect() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let woman = add(&mut world, "units/athen/support_female_citizen", 1, 100, 100);
    let guard = add(&mut world, SPEAR, 1, 125, 100);
    order(&mut world, guard, Task::Guard(woman));
    seconds(&mut world, 10);
    assert!(far(&world, guard, woman) < 14.0, "{}", far(&world, guard, woman));
    order(&mut world, woman, Task::Walk(at(180, 180)));
    seconds(&mut world, 16);
    assert!(far(&world, guard, woman) < 22.0, "follows: {}", far(&world, guard, woman));
    let (x, z) = place(&world, woman);
    world.set_stance_of(guard, Stance::Defensive);
    let enemy = add(&mut world, SWORD, 2, x as i32 + 3, z as i32);
    common::attack(&mut world, enemy, woman, false);
    until(&mut world, 10, |w| w.current_target(guard) == Some(enemy));
}

#[test]
fn guards_come_back_and_look_for_whoever_hides() {
    let mut world = flat(128, &["athen", "rome"], 0);
    let woman = add(&mut world, "units/athen/support_female_citizen", 1, 100, 100);
    let guard = add(&mut world, SPEAR, 1, 105, 100);
    order(&mut world, guard, Task::Guard(woman));
    seconds(&mut world, 2);
    // The player needs the guard elsewhere for a moment.
    order(&mut world, guard, Task::Walk(at(150, 100)));
    until(&mut world, 20, |w| place(w, guard).0 > 145.0);
    until(&mut world, 20, |w| far(w, guard, woman) < 14.0);
    let enemy = add(&mut world, ARCHER, 2, 400, 100);
    world.set_stance_of(enemy, Stance::None);
    world.step();
    let source = sim::combat::Source { attacker: enemy, owner: 2, form: Some(Form::Ranged) };
    hurt(&mut world, woman, Fixed::ONE, source);
    assert!(matches!(&world.object(guard).unwrap().orders.list[0].task, Task::WalkAndFight(route) if route.place == at(400, 100)));
    hurt(&mut world, woman, Fixed::ONE, source);
    assert_eq!(world.object(guard).unwrap().orders.list.len(), 2, "one search is enough");
    until(&mut world, 60, |w| w.current_target(guard) == Some(enemy));
}

#[test]
fn defenders_return_to_their_place() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let guard = add(&mut world, SPEAR, 1, 100, 100);
    world.set_stance_of(guard, Stance::Defensive);
    let bait = add(&mut world, "units/rome/support_female_citizen", 2, 120, 100);
    until(&mut world, 40, |w| !alive(w, bait) || far(w, guard, bait) < 5.0);
    if alive(&world, bait) {
        until(&mut world, 60, |w| !alive(w, bait) || w.current_target(guard).is_none());
        world.remove(bait);
    }
    seconds(&mut world, 30);
    let (x, z) = place(&world, guard);
    assert!((x - 100.0).hypot(z - 100.0) < 12.0, "{x} {z}");
}

#[test]
fn marching_soldiers_attack_on_the_way() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let a = add(&mut world, "units/athen/champion_infantry", 1, 40, 100);
    let b = add(&mut world, "units/rome/support_female_citizen", 2, 110, 110);
    let c = add(&mut world, "structures/rome/house", 2, 150, 70);
    let only = |world: &mut sim::world::World| std::sync::Arc::new(sim::kind::Classes::read("Unit", &mut world.kinds.words));
    let route = Route { place: at(210, 100), capture: false, only: Some(only(&mut world)), except: None, veto: [].into() };
    order(&mut world, a, Task::WalkAndFight(route));
    until(&mut world, 90, |w| !alive(w, b));
    until(&mut world, 90, |w| w.object(a).unwrap().orders.list.is_empty());
    let (x, _) = place(&world, a);
    assert!(alive(&world, c) && x > 200.0, "arrived at {x}");
}

#[test]
fn patrols_go_back_and_forth() {
    let mut world = flat(64, &["athen"], 0);
    let a = add(&mut world, SPEAR, 1, 60, 100);
    order(&mut world, a, Task::Patrol(Route { place: at(120, 100), capture: false, only: None, except: None, veto: [].into() }));
    let x = |w: &sim::world::World| place(w, a).0;
    for _ in 0..2 {
        until(&mut world, 60, |w| x(w) > 116.0);
        until(&mut world, 60, |w| x(w) < 64.0);
    }
}

#[test]
fn catapults_unpack_before_shooting() {
    let mut world = flat(64, &["athen", "rome"], 0);
    world.sight.eyes[1].all = true;
    let catapult = add(&mut world, "units/athen/siege_lithobolos_packed", 1, 40, 100);
    let house = add(&mut world, "structures/rome/house", 2, 200, 100);
    let before = health(&world, house);
    common::attack(&mut world, catapult, house, false);
    let time = until(&mut world, 200, |w| health(w, house) < before);
    println!("first hit after {time} s");
    assert_eq!(world.object(catapult).unwrap().kind.name, "units/athen/siege_lithobolos_unpacked");
    order(&mut world, catapult, Task::Walk(at(60, 100)));
    seconds(&mut world, 3);
    assert_eq!(world.object(catapult).unwrap().kind.name, "units/athen/siege_lithobolos_unpacked", "takes its time");
    until(&mut world, 120, |w| place(w, catapult).0 < 63.0);
    assert_eq!(world.object(catapult).unwrap().kind.name, "units/athen/siege_lithobolos_packed");
}

#[test]
fn catapults_follow_their_target() {
    let mut world = flat(100, &["athen", "rome"], 0);
    world.sight.eyes[1].all = true;
    let thrower = add(&mut world, "units/athen/siege_oxybeles_packed", 1, 40, 100);
    let target = add(&mut world, "units/rome/champion_infantry_swordsman", 2, 80, 100);
    world.set_stance_of(target, Stance::None);
    common::attack(&mut world, thrower, target, false);
    let packed = |w: &sim::world::World| w.object(thrower).unwrap().kind.name.ends_with("_packed");
    until(&mut world, 30, |w| !packed(w));
    order(&mut world, target, Task::Walk(at(300, 100)));
    until(&mut world, 60, packed);
    assert_eq!(world.object(thrower).unwrap().orders.list.back().map(|o| o.task.target()), Some(Some(target)));
    seconds(&mut world, 25);
    until(&mut world, 120, |w| !packed(w));
    let before = health(&world, target);
    until(&mut world, 30, |w| health(w, target) < before);
}

#[test]
fn buildings_out_of_sight_can_be_attacked() {
    let mut world = flat(96, &["athen", "rome"], 0);
    let house = add(&mut world, "structures/rome/house", 2, 260, 100);
    let scout = add(&mut world, SPEAR, 1, 230, 100);
    world.step();
    world.remove(scout);
    world.step();
    let soldier = add(&mut world, SPEAR, 1, 120, 100);
    assert!(!world.sees(1, house) && !world.is_hidden(1, house));
    common::attack(&mut world, soldier, house, false);
    let before = health(&world, house);
    until(&mut world, 60, |w| health(w, house) < before);
}

#[test]
fn builders_fight_back_and_traders_do_not_care() {
    let mut world = flat(100, &["athen", "rome"], 1000);
    add(&mut world, "structures/athen/civil_centre", 1, 200, 200);
    let builder = add(&mut world, SPEAR, 1, 250, 200);
    let markets = [add(&mut world, "structures/athen/market", 1, 200, 260), add(&mut world, "structures/athen/market", 1, 200, 340)];
    let trader = add(&mut world, "units/athen/support_trader", 1, 230, 300);
    world.step();
    let site = world.found("structures/athen/house", 1, at(265, 200), Fixed::ZERO).unwrap();
    order(&mut world, builder, Task::Repair { target: site, go_on: true });
    for target in markets {
        world.command(1, &Command::Units { ids: vec![trader], duty: Duty::Trade { target, source: None, route: Vec::new() }, queued: false, front: false, formation: None });
    }
    until(&mut world, 20, |w| matches!(w.object(builder).unwrap().orders.stage, sim::work::Stage::Working { .. }));
    for victim in [builder, trader] {
        let (x, z) = place(&world, victim);
        let enemy = add(&mut world, SWORD, 2, x as i32 + 4, z as i32);
        world.set_stance_of(enemy, Stance::None);
        hurt(&mut world, victim, Fixed::ONE, sim::combat::Source { attacker: enemy, owner: 2, form: Some(Form::Melee) });
        let first = &world.object(victim).unwrap().orders.list[0].task;
        assert_eq!((first.target() == Some(enemy), matches!(first, Task::Trade { .. })), (victim == builder, victim == trader), "{first:?}");
    }
}

#[test]
fn healers_stay_away_from_enemies() {
    let mut world = flat(64, &["athen", "rome"], 0);
    world.sight.eyes[1].all = true;
    let healer = add(&mut world, "units/athen/support_healer_b", 1, 60, 100);
    let enemy = add(&mut world, SWORD, 2, 160, 100);
    world.set_stance_of(enemy, Stance::None);
    world.command(1, &Command::Units { ids: vec![healer], duty: Duty::Attack { target: enemy, capture: false }, queued: false, front: false, formation: None });
    until(&mut world, 60, |w| w.object(healer).unwrap().orders.list.is_empty());
    let range = world.object(healer).unwrap().kind.arms.healer.as_ref().unwrap().range.to_f32();
    assert!(far(&world, healer, enemy) > range - 1.0 && far(&world, healer, enemy) < range + 4.0, "{}", far(&world, healer, enemy));
}

#[test]
fn loot_of_traders_and_building_sites() {
    let mut world = flat(100, &["athen", "rome"], 1000);
    add(&mut world, "structures/athen/civil_centre", 1, 200, 200);
    world.step();
    let trader = add(&mut world, "units/athen/support_trader", 1, 100, 100);
    let soldier = add(&mut world, SWORD, 2, 103, 100);
    world.object_mut(trader).unwrap().trade.goods = Some((2, sim::trade::Gain { trader: 20, first: 0, second: 3 }));
    let loot = |w: &sim::world::World, id: u32| w.object(id).unwrap().kind.loot[2].floor();
    let source = sim::combat::Source { attacker: soldier, owner: 2, form: Some(Form::Melee) };
    let (expected, before) = (loot(&world, trader) + 23, world.players[2].resources[2]);
    hurt(&mut world, trader, Fixed::int(1000), source);
    assert_eq!(world.players[2].resources[2].floor() - before.floor(), i64::from(expected));
    let site = world.found("structures/athen/barracks", 1, at(240, 200), Fixed::ZERO).unwrap();
    assert!(world.object(site).unwrap().kind.loot.iter().any(|amount| amount.floor() > 0));
    let (rich, experience) = (world.players[2].resources, world.object(soldier).unwrap().fight.experience);
    assert!(world.strike_with(site, &sim::arms::Effect { damage: [Fixed::int(1000); 5], ..Default::default() }, source));
    assert!(world.object(site).is_none());
    assert_eq!((world.players[2].resources, world.object(soldier).unwrap().fight.experience), (rich, experience));
}

#[test]
fn towers_shoot_only_at_chosen_targets() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let tower = add(&mut world, "structures/athen/defense_tower", 1, 100, 100);
    let [close, distant, away] = [115, 135, 240].map(|x| add(&mut world, "units/rome/champion_infantry_swordsman", 2, x, 100));
    [close, distant, away].iter().for_each(|e| world.set_stance_of(*e, Stance::None));
    seconds(&mut world, 5);
    assert!(world.shots.iter().all(|s| s.target == close));
    let focus = |world: &mut sim::world::World, target, queued| world.command(1, &Command::FocusFire { ids: vec![tower], target, queued, front: false });
    focus(&mut world, away, false);
    assert!(world.object(tower).unwrap().fight.volley.focus.is_empty(), "out of reach");
    focus(&mut world, distant, false);
    let fired = |world: &mut sim::world::World| {
        world.shots.clear();
        let mut targets: Vec<u32> = (0..25).flat_map(|_| { world.step(); world.shots.iter().map(|s| s.target).collect::<Vec<_>>() }).collect();
        targets.sort_unstable();
        targets.dedup();
        targets
    };
    assert_eq!(fired(&mut world), [distant]);
    // When the chosen one is gone everybody else is a target again.
    world.remove(distant);
    assert_eq!(fired(&mut world), [close]);
    assert!(world.object(tower).unwrap().fight.volley.focus.is_empty());
}

#[test]
fn towers_shoot_at_what_they_remember() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let tower = add(&mut world, "structures/athen/defense_tower", 1, 100, 100);
    let house = add(&mut world, "structures/rome/house", 2, 140, 100);
    let scout = add(&mut world, SPEAR, 1, 120, 100);
    let mut blind = (*world.object(tower).unwrap().kind).clone();
    blind.vision = Fixed::ONE;
    world.object_mut(tower).unwrap().kind = blind.into();
    world.step();
    world.remove(scout);
    seconds(&mut world, 1);
    assert!(!world.sees(1, house) && !world.is_hidden(1, house));
    world.command(1, &Command::FocusFire { ids: vec![tower], target: house, queued: false, front: false });
    until(&mut world, 5, |w| w.shots.iter().any(|s| s.target == house));
}

#[test]
fn hunters_look_where_the_animal_was() {
    let mut world = flat(128, &["athen"], 0);
    let (gone, other) = (add(&mut world, "gaia/fauna_deer", GAIA, 450, 450), add(&mut world, "gaia/fauna_deer", GAIA, 225, 100));
    let hunter = add(&mut world, "units/athen/cavalry_javelineer_b", 1, 80, 100);
    world.step();
    let supply = world.object(gone).unwrap().kind.supply.as_ref().unwrap().good;
    order(&mut world, hunter, Task::Gather { target: gone, good: supply, kind: "gaia/fauna_deer".into(), start: Some(at(200, 100)), last: at(200, 100), lost: false });
    seconds(&mut world, 1);
    assert!(matches!(world.object(hunter).unwrap().orders.list[0].task, Task::Walk(place) if place == at(200, 100)));
    until(&mut world, 40, |w| w.current_target(hunter) == Some(other));
}

#[test]
fn elephants_and_rams_break_walls_but_spears_do_not() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let house = add(&mut world, "structures/rome/house", 2, 100, 100);
    let ram = add(&mut world, "units/athen/siege_ram", 1, 80, 100);
    assert!(world.can_attack(ram, house, None));
    let soldier = add(&mut world, SPEAR, 2, 60, 60);
    assert!(!world.can_attack(ram, soldier, None), "rams only break buildings");
    let hero = add(&mut world, SPEAR, 1, 120, 100);
    assert_eq!(world.best_form(hero, house, true), Some(Form::Capture));
    assert_eq!(world.best_form(hero, house, false), Some(Form::Melee));
    common::attack(&mut world, ram, house, false);
    let time = until(&mut world, 120, |w| !alive(w, house));
    println!("house destroyed after {time} s");
    assert!(world.object(house).is_none());
}

#[test]
fn archers_on_walls() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let wall = add(&mut world, "structures/athen/wall_long", 1, 100, 100);
    let points = world.object(wall).unwrap().kind.arms.turrets.len();
    assert!(points > 0);
    let archer = add(&mut world, ARCHER, 1, 100, 88);
    world.set_stance_of(archer, Stance::Defensive);
    order(&mut world, archer, Task::Occupy(wall));
    until(&mut world, 20, |w| w.object(archer).unwrap().turret.is_some());
    assert!(world.lifted(archer) > Fixed::int(2));
    let enemy = add(&mut world, SWORD, 2, 100, 60);
    let before = health(&world, enemy);
    until(&mut world, 20, |w| health(w, enemy) < before);
    assert!(world.object(archer).unwrap().turret.is_some());
    assert_eq!(world.object(archer).unwrap().fight.stance, Stance::Standground);
    assert!(world.leave_turret(archer, false));
    assert!(world.object(archer).unwrap().turret.is_none() && world.can_move(archer));
    assert_eq!(world.object(archer).unwrap().fight.stance, Stance::Defensive, "as before");
}

#[test]
fn buildings_in_foreign_land_are_lost() {
    let mut world = flat(96, &["athen", "rome"], 0);
    add(&mut world, "structures/rome/civil_centre", 2, 190, 190);
    let house = add(&mut world, "structures/athen/house", 1, 210, 230);
    world.step();
    assert!(world.decays_to(house).is_some());
    let time = until(&mut world, 200, |w| w.object(house).unwrap().owner == 2);
    println!("lost after {time} s");
    // Its own influence belongs to the new owner from the next turn on.
    world.step();
    assert!(world.decays_to(house).is_none());
}

#[test]
fn houses_and_barracks_widen_the_land() {
    let mut world = flat(96, &["athen", "rome"], 0);
    let center = add(&mut world, "structures/athen/civil_centre", 1, 190, 190);
    world.step();
    // A little outside of the border, so that only its own influence connects it with the centre.
    let border = (190..380).find(|x| world.territories.owner(at(*x, 190)) != 1).unwrap();
    let house = add(&mut world, "structures/athen/house", 1, border + 4, 190);
    world.step();
    assert_eq!(world.territories.owner(at(border + 4, 190)), 1);
    assert!(world.decays_to(house).is_none() && world.decays_to(center).is_none());
    add(&mut world, "structures/athen/barracks", 1, border - 20, 190);
    world.step();
    assert_eq!(world.territories.owner(at(border + 12, 190)), 1);
}

#[test]
fn battles_are_the_same_for_any_number_of_threads() {
    let run = |threads: usize| {
        rayon::ThreadPoolBuilder::new().num_threads(threads).build().unwrap().install(|| {
            let mut world = flat(64, &["athen", "rome"], 0);
            for i in 0..40 {
                let kinds = [SPEAR, ARCHER, "units/athen/cavalry_javelineer_b"];
                add(&mut world, kinds[i % 3], 1, 60 + (i as i32 % 10) * 4, 70 + (i as i32 / 10) * 4);
                let kinds = [SWORD, "units/rome/infantry_javelineer_b", "units/rome/cavalry_spearman_b"];
                add(&mut world, kinds[i % 3], 2, 60 + (i as i32 % 10) * 4, 140 + (i as i32 / 10) * 4);
            }
            seconds(&mut world, 60);
            (world.checksum(), world.players[1].statistics.killed.total, world.players[2].statistics.killed.total)
        })
    };
    let (one, four) = (run(1), run(4));
    println!("{one:?}");
    assert_eq!(one, four);
    assert!(one.1 > 5 && one.2 > 5);
}

#[test]
fn nobody_shoots_at_places_without_ground() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let a = add(&mut world, ARCHER, 1, 100, 100);
    order(&mut world, a, Task::Attack { target: 9999, capture: false, form: None, hunting: false, last: Vec2::ZERO });
    seconds(&mut world, 1);
    assert!(world.object(a).unwrap().orders.list.is_empty());
}
