//! Sight, trade, gates, alarm and the end of a match.
mod common;
use common::*;
use sim::commands::{Command, Duty};
use sim::fixed::Fixed;
use sim::obstacles::Id;
use sim::players::State;
use sim::rules::{Rules, Victory};
use sim::sight::Seen;
use sim::work::Task;
use sim::world::{Event, World};

const SPEAR: &str = "units/athen/infantry_spearman_b";
const CENTER: &str = "structures/athen/civil_centre";
const CIVILIAN: &str = "units/athen/support_civilian";

fn go(ids: &[Id], duty: Duty) -> Command {
    Command::Units { ids: ids.to_vec(), duty, queued: false, front: false, formation: Some("special/formations/null".to_owned()) }
}

/// Decide by these rules from now on.
fn play(world: &mut World, rules: Rules) {
    world.rules = rules;
    world.begin();
}

#[test]
fn sight_is_a_circle_and_the_fog_remembers() {
    let mut world = flat(120, &["athen", "rome"], 0);
    let scout = add(&mut world, SPEAR, 1, 100, 240);
    let house = add(&mut world, "structures/rome/house", 2, 240, 240);
    seconds(&mut world, 1);
    let range = world.object(scout).unwrap().kind.vision.floor();
    assert!(world.sight.is_visible(1, at(100 + range - 6, 240)) && !world.sight.is_visible(1, at(100 + range + 6, 240)));
    assert!(world.sight.is_visible(1, at(100, 240 - range + 6)) && !world.sight.is_visible(1, at(100, 240 - range - 6)));
    assert_eq!(world.seen(1, house), Seen::Hidden);
    world.command(1, &go(&[scout], Duty::Walk(at(200, 240))));
    until(&mut world, 40, |w| w.sees(1, house));
    world.command(1, &go(&[scout], Duty::Walk(at(60, 240))));
    until(&mut world, 60, |w| !w.sees(1, house));
    assert_eq!(world.seen(1, house), Seen::Fogged);
    assert_eq!(world.memory(1, house).unwrap().owner, 2);
    // It is gone, but nobody knows that until they look again.
    until(&mut world, 60, |w| w.object(scout).unwrap().orders.list.is_empty());
    world.remove(house);
    seconds(&mut world, 1);
    assert!(world.memory(1, house).is_some());
    world.command(1, &go(&[scout], Duty::Walk(at(200, 240))));
    until(&mut world, 60, |w| w.memory(1, house).is_none());
    println!("explored: {} %", world.sight.share_explored(&[1]));
    // Not even the edge of the map is forgotten once it was seen.
    assert!(world.sight.is_explored(1, at(60, 240)));
}

#[test]
fn unseen_enemies_are_not_attacked() {
    let mut world = flat(120, &["athen", "rome"], 0);
    let a = add(&mut world, SPEAR, 1, 60, 240);
    let b = add(&mut world, "units/rome/infantry_swordsman_b", 2, 300, 240);
    seconds(&mut world, 1);
    world.command(1, &go(&[a], Duty::Attack { target: b, capture: false }));
    seconds(&mut world, 3);
    assert!(world.object(a).unwrap().orders.list.is_empty() || !matches!(world.object(a).unwrap().orders.list[0].task, Task::Attack { .. }));
}

#[test]
fn trade_brings_more_over_longer_ways() {
    let mut world = flat(160, &["athen"], 0);
    add(&mut world, CENTER, 1, 320, 200);
    let near = add(&mut world, "structures/athen/market", 1, 260, 260);
    let far_away = add(&mut world, "structures/athen/market", 1, 380, 260);
    let trader = add(&mut world, "units/athen/support_trader", 1, 265, 290);
    let gain = world.trade_gain(trader, near, far_away).unwrap();
    // The formula of the original for this map: side 640, distance 120.
    let part = |square: f64| square / (1.0 + 0.25 * square.sqrt() / 640.0);
    let factor = world.object(trader).unwrap().kind.arms.trader.unwrap().0.to_f32() as f64;
    let expected = (factor * (1024.0f64 / 640.0).sqrt() / part(10000.0) * part(14400.0)).round() as i32;
    println!("gain {gain:?}, factor {factor}");
    assert_eq!((gain.trader, gain.first, gain.second), (expected, 0, 0));
    world.players[1].trading_goods = [0, 0, 100, 0];
    world.command(1, &go(&[trader], Duty::Trade { target: near, source: None, route: Vec::new() }));
    world.command(1, &go(&[trader], Duty::Trade { target: far_away, source: None, route: vec![at(320, 320)] }));
    let time = until(&mut world, 120, |w| w.players[1].resources[2] > Fixed::ZERO);
    println!("first income after {time} s");
    assert_eq!(world.players[1].resources[2], Fixed::int(gain.trader));
    until(&mut world, 120, |w| w.players[1].resources[2] == Fixed::int(gain.trader * 2));
    // One market less: the trader stops.
    world.remove(near);
    until(&mut world, 60, |w| w.object(trader).unwrap().orders.list.is_empty());
}

#[test]
fn prices_move_and_recover() {
    let mut world = flat(100, &["athen"], 1000);
    add(&mut world, CENTER, 1, 200, 200);
    world.command(1, &Command::Barter { sell: 0, buy: 1, amount: 100 });
    assert_eq!(world.players[1].resources[0], Fixed::int(1000), "not without a market");
    add(&mut world, "structures/athen/market", 1, 200, 260);
    world.command(1, &Command::Barter { sell: 0, buy: 1, amount: 100 });
    // 90 / 110 of 100.
    assert_eq!((world.players[1].resources[0].floor(), world.players[1].resources[1].floor()), (900, 1082));
    let (buy, sell) = world.barter_prices(1);
    println!("prices {buy:?} {sell:?}");
    assert!((buy[1] - 111.64).abs() < 0.01 && (sell[0] - 88.36).abs() < 0.01);
    seconds(&mut world, 21);
    let (buy, sell) = world.barter_prices(1);
    assert!((buy[1] - 110.0).abs() < 0.01 && (sell[0] - 90.0).abs() < 0.01, "{buy:?} {sell:?}");
}

#[test]
fn treasures_are_collected_one_after_the_other() {
    let mut world = flat(100, &["athen"], 0);
    let rider = add(&mut world, "units/athen/cavalry_javelineer_b", 1, 100, 200);
    let names = world.kinds.names("gaia/treasure");
    let first = add(&mut world, &names[0], 0, 140, 200);
    let second = add(&mut world, &names[0], 0, 170, 200);
    let worth: Fixed = world.object(first).unwrap().kind.arms.treasure.as_ref().unwrap().0.iter().fold(Fixed::ZERO, |a, b| a + *b);
    world.command(1, &go(&[rider], Duty::Treasure(first)));
    let time = until(&mut world, 90, |w| w.object(first).is_none() && w.object(second).is_none());
    let sum: i64 = world.players[1].resources.iter().map(|r| r.floor()).sum();
    println!("{} worth {worth:?}, both after {time} s", names[0]);
    assert_eq!((sum, world.players[1].statistics.treasures), (i64::from(worth.floor()) * 2, 2));
}

#[test]
fn gates_open_for_friends_only() {
    let mut world = flat(100, &["athen", "rome"], 0);
    add(&mut world, CENTER, 1, 200, 280);
    // A wall across the whole map with a gate in it.
    let gate = add(&mut world, "structures/athen/wall_gate", 1, 200, 200);
    let width = match world.object(gate).unwrap().kind.footprint { Some(sim::kind::Shape::Square(w, _)) => w.floor(), _ => 30 };
    for n in 1..20 {
        for side in [-1, 1] {
            let x = 200 + side * (width / 2 + 6 + (n - 1) * 11);
            if (8..392).contains(&x) {
                let id = add(&mut world, "structures/athen/wall_short", 1, x, 200);
                world.object_mut(id).unwrap().fight.points = vec![Fixed::ZERO, Fixed::int(5000), Fixed::ZERO];
            }
        }
    }
    let friend = add(&mut world, SPEAR, 1, 200, 160);
    world.command(1, &go(&[friend], Duty::Walk(at(200, 240))));
    let time = until(&mut world, 30, |w| place(w, friend).1 > 215.0);
    println!("through the gate after {time} s");
    until(&mut world, 20, |w| !w.object(gate).unwrap().gate.open || far(w, friend, gate) > 20.0);
    seconds(&mut world, 3);
    let enemy = add(&mut world, "units/rome/support_civilian", 2, 200, 160);
    world.command(1, &go(&[friend], Duty::Walk(at(200, 330))));
    seconds(&mut world, 12);
    assert!(!world.object(gate).unwrap().gate.open);
    world.command(2, &go(&[enemy], Duty::Walk(at(200, 240))));
    seconds(&mut world, 12);
    assert!(place(&world, enemy).1 < 200.0, "{:?}", place(&world, enemy));
    // A locked gate does not even open for friends.
    world.command(1, &Command::LockGate { ids: vec![gate], lock: true });
    world.command(1, &go(&[friend], Duty::Walk(at(200, 180))));
    seconds(&mut world, 25);
    assert!(!world.object(gate).unwrap().gate.open && place(&world, friend).1 > 200.0, "{:?}", place(&world, friend));
}

#[test]
fn the_alarm_brings_civilians_to_safety_and_back_to_work() {
    let mut world = flat(100, &["athen"], 0);
    let center = add(&mut world, CENTER, 1, 200, 200);
    let tree = add(&mut world, "gaia/tree/oak", 0, 250, 200);
    let people: Vec<Id> = (0..5).map(|i| add(&mut world, CIVILIAN, 1, 245, 190 + i * 4)).collect();
    world.command(1, &go(&people, Duty::Gather(tree)));
    seconds(&mut world, 4);
    world.command(1, &Command::Alarm { ids: vec![center], raise: true });
    let time = until(&mut world, 40, |w| w.object(center).unwrap().garrison.len() == 5);
    println!("all inside after {time} s");
    world.command(1, &Command::Alarm { ids: vec![center], raise: false });
    assert!(world.object(center).unwrap().garrison.is_empty());
    assert!(people.iter().all(|p| matches!(world.object(*p).unwrap().orders.list.front().map(|o| &o.task), Some(Task::Gather { .. }))));
}

#[test]
fn whoever_loses_everything_important_loses_the_match() {
    let mut world = flat(100, &["athen", "rome", "gaul"], 0);
    let ids: Vec<Id> = (1..4).map(|p| add(&mut world, SPEAR, p, 60 + i32::from(p) * 90, 200)).collect();
    ids.iter().for_each(|i| world.set_stance_of(*i, sim::arms::Stance::None));
    play(&mut world, Rules { victory: vec![Victory::Conquest], ..Rules::default() });
    seconds(&mut world, 1);
    world.remove(ids[1]);
    seconds(&mut world, 1);
    assert_eq!((world.players[1].state, world.players[2].state, world.players[3].state), (State::Active, State::Defeated, State::Active));
    world.command(3, &Command::Resign);
    assert_eq!((world.players[1].state, world.players[3].state), (State::Won, State::Defeated));
    assert_eq!(world.object(ids[2]).unwrap().owner, 0);
}

#[test]
fn a_wonder_wins_after_some_time() {
    let mut world = flat(120, &["athen", "rome"], 0);
    add(&mut world, SPEAR, 1, 100, 100);
    add(&mut world, SPEAR, 2, 400, 400);
    play(&mut world, Rules { victory: vec![Victory::Wonder], wonder_seconds: 20, ..Rules::default() });
    let center = add(&mut world, CENTER, 2, 380, 300);
    let wonder = add(&mut world, "structures/rome/wonder", 2, 240, 240);
    seconds(&mut world, 10);
    // Whoever takes it has to wait again.
    world.set_owner(wonder, 1);
    world.set_owner(center, 1);
    seconds(&mut world, 15);
    assert_eq!(world.players[1].state, State::Active);
    seconds(&mut world, 7);
    assert_eq!((world.players[1].state, world.players[2].state), (State::Won, State::Defeated));
}

#[test]
fn only_new_owners_and_new_alliances_start_the_time_of_a_wonder() {
    let mut world = flat(160, &["athen", "rome", "gaul"], 0);
    let old = add(&mut world, "structures/rome/wonder", 2, 500, 500);
    (1..4).for_each(|p| { add(&mut world, SPEAR, p, 100 * i32::from(p), 100); });
    world.command(1, &Command::Diplomacy { to: 3, stance: 1 });
    world.command(3, &Command::Diplomacy { to: 1, stance: 1 });
    play(&mut world, Rules { victory: vec![Victory::Wonder], wonder_seconds: 20, ..Rules::default() });
    let new = add(&mut world, "structures/athen/wonder", 1, 200, 400);
    seconds(&mut world, 10);
    let left = |w: &World| (w.race.wonders[&new].ends - w.time) / 1_000_000;
    // The map has put up the other one.
    assert!(!world.race.wonders.contains_key(&old) && left(&world) == 10);
    // Whoever is beaten is still an ally.
    world.command(3, &Command::Resign);
    seconds(&mut world, 5);
    assert_eq!(left(&world), 5);
    world.command(1, &Command::Diplomacy { to: 3, stance: 0 });
    seconds(&mut world, 1);
    assert!(left(&world) >= 19);
    world.set_owner(new, 0);
    seconds(&mut world, 1);
    assert!(world.race.wonders.is_empty());
    seconds(&mut world, 20);
    assert_eq!((world.players[1].state, world.players[2].state), (State::Active, State::Active));
}

#[test]
fn heroes_of_sailors_go_ashore_or_on_board() {
    for on_board in [false, true] {
        let mut world = coast(&["athen", "rome"]);
        let ship = add(&mut world, "units/athen/ship_merchant", 1, 320, 200);
        add(&mut world, SPEAR, 1, 390, 390);
        add(&mut world, "structures/rome/civil_centre", 2, 60, 340);
        let (near, _) = (add(&mut world, "gaia/tree/oak", 0, 170, 200), add(&mut world, "gaia/tree/oak", 0, 60, 60));
        play(&mut world, Rules { victory: vec![Victory::Regicide], regicide_garrison: on_board, ..Rules::default() });
        let hero = world.race.heroes[1].unwrap();
        assert_eq!(world.object(hero).unwrap().inside, on_board.then_some(ship));
        assert!(on_board || far(&world, hero, near) < 12.0);
        seconds(&mut world, 1);
        assert_eq!(world.players[1].state, State::Active);
    }
}

#[test]
fn ships_wait_for_those_who_can_reach_them() {
    let mut world = coast(&["athen"]);
    let (ship, stranded) = (add(&mut world, "units/athen/ship_merchant", 1, 215, 200), add(&mut world, "units/athen/ship_merchant", 1, 330, 100));
    let people = [add(&mut world, SPEAR, 1, 140, 200), add(&mut world, SPEAR, 1, 140, 100)];
    for (person, goal) in people.into_iter().zip([ship, stranded]) {
        world.command(1, &go(&[person], Duty::Garrison(goal)));
    }
    seconds(&mut world, 3);
    assert_eq!(place(&world, ship), (215.0, 200.0));
    assert!(place(&world, stranded).0 < 328.0, "comes closer");
    for (person, goal) in people.into_iter().zip([ship, stranded]) {
        until(&mut world, 60, |w| w.object(person).unwrap().inside == Some(goal));
    }
    assert_eq!(place(&world, ship), (215.0, 200.0));
}

#[test]
fn nature_gets_what_the_defeated_had_captured() {
    let mut world = flat(64, &["athen", "rome", "gaul"], 0);
    let house = add(&mut world, "structures/athen/house", 1, 100, 100);
    let points = &mut world.object_mut(house).unwrap().fight.points;
    let whole = points[1];
    (points[1], points[2]) = (whole - Fixed::int(100), Fixed::int(100));
    world.defeat(2, "resigned");
    assert_eq!(world.object(house).unwrap().fight.points, [Fixed::int(100), whole - Fixed::int(100), Fixed::ZERO, Fixed::ZERO]);
    assert_eq!(world.object(house).unwrap().owner, 1);
}

#[test]
fn a_match_without_opponents_is_over_at_once() {
    use sim::setup::{Settings, start};
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
    let map = data::map::Map::load(&root.join("maps/skirmishes/acropolis_bay_2p")).unwrap();
    let first_turn = |teams: [i32; 2], last_man: bool, removed: bool| {
        let mut settings = Settings::read(&map.settings).unwrap();
        settings.victory_conditions = vec!["conquest".into()];
        settings.last_man_standing = last_man;
        for (player, team) in teams.iter().enumerate() {
            settings.player_data[player + 1].get_or_insert_default().team = Some(*team);
        }
        settings.player_data[2].as_mut().unwrap().removed = removed;
        let mut world = start(&root.join("simulation"), &map, &settings).unwrap().world;
        world.step();
        let is_told = world.events.iter().any(|e| matches!(e, Event::Told(0, "Last remaining player wins.", _)));
        let has_won = world.events.iter().any(|e| matches!(e, Event::Won(..)));
        assert_eq!(world.players[1].state == State::Won, has_won);
        (has_won, is_told)
    };
    assert_eq!(first_turn([-1, -1], false, false), (false, false));
    assert_eq!(first_turn([-1, -1], false, true), (true, false));
    assert_eq!(first_turn([1, 1], false, false), (true, false));
    assert_eq!(first_turn([1, 1], true, false), (false, true));
}

#[test]
fn heroes_and_relics_decide() {
    let mut world = flat(120, &["athen", "rome"], 0);
    add(&mut world, CENTER, 1, 120, 120);
    add(&mut world, "structures/rome/civil_centre", 2, 360, 360);
    (0..10).for_each(|i| { add(&mut world, "gaia/tree/oak", 0, 60 + i * 35, 420 - i * 35); });
    play(&mut world, Rules { victory: vec![Victory::Regicide, Victory::CaptureTheRelic], relic_seconds: 10, relic_count: 2, ..Rules::default() });
    let heroes: Vec<Id> = (1..3).map(|p| world.race.heroes[p].unwrap()).collect();
    println!("heroes: {} and {}", world.object(heroes[0]).unwrap().kind.name, world.object(heroes[1]).unwrap().kind.name);
    assert!(world.object(heroes[0]).unwrap().kind.garrison_size.is_none());
    assert_eq!(world.race.relics.len(), 2);
    let relics = world.race.relics.clone();
    world.set_owner(relics[0], 1);
    seconds(&mut world, 2);
    assert!(world.race.relic_countdown.is_none());
    world.set_owner(relics[1], 1);
    seconds(&mut world, 5);
    assert_eq!(world.race.relic_countdown.as_ref().unwrap().players, [1]);
    world.set_owner(relics[1], 2);
    seconds(&mut world, 8);
    assert_eq!(world.players[1].state, State::Active);
    world.remove(heroes[1]);
    seconds(&mut world, 1);
    assert_eq!((world.players[1].state, world.players[2].state), (State::Won, State::Defeated));
}

#[test]
fn a_ceasefire_ends() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let a = add(&mut world, SPEAR, 1, 100, 100);
    let b = add(&mut world, "units/rome/infantry_swordsman_b", 2, 115, 100);
    play(&mut world, Rules { victory: vec![Victory::Conquest], ceasefire_seconds: 5, ..Rules::default() });
    seconds(&mut world, 4);
    assert!(health(&world, a) == health(&world, a) && world.is_neutral(1, 2));
    assert_eq!(world.object(b).unwrap().health, world.object(b).unwrap().kind.health.as_ref().unwrap().max);
    until(&mut world, 60, |w| !alive(w, a) || !alive(w, b));
    assert!(world.players.iter().any(|p| p.state == State::Won));
}

#[test]
fn tribute_and_history() {
    let mut world = flat(64, &["athen", "rome"], 500);
    let amounts = [Fixed::int(100), Fixed::ZERO, Fixed::int(50), Fixed::ZERO];
    world.command(1, &Command::Tribute { to: 2, amounts });
    world.command(1, &Command::Tribute { to: 2, amounts: [Fixed::int(1000); 4] });
    assert_eq!((world.players[1].resources[0].floor(), world.players[2].resources[0].floor(), world.players[2].resources[2].floor()), (400, 600, 550));
    add(&mut world, SPEAR, 1, 100, 100);
    seconds(&mut world, 61);
    let history = &world.players[1].history;
    assert_eq!(history.len(), 2);
    assert_eq!((history[1].seconds, history[1].totals.tributes_sent.floor(), history[1].population), (60, 150, 1));
}

/// A gentle coast with the sea in the east. The water begins at x = 200 and is five deep from x = 220 on.
fn coast(civs: &[&str]) -> World {
    use sim::{ground::Ground, kinds::Kinds, players::Player};
    let heights = (0..101 * 101).map(|i| (460 + (50 - i % 101) * 92).clamp(0, 1000) as u16).collect();
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation");
    let players = std::iter::once(&"gaia").chain(civs).map(|c| Player::new(c, c)).collect();
    let mut world = World::new(Kinds::new(&root).unwrap(), Ground::new(100, heights, Fixed::int(5), false), players);
    world.begin();
    world.sight.eyes.iter_mut().for_each(|e| e.all = true);
    world
}

#[test]
fn docks_look_at_the_water() {
    let mut world = coast(&["athen"]);
    add(&mut world, CENTER, 1, 150, 200);
    seconds(&mut world, 1);
    let mut dock = |x: i32| world.suggest("structures/athen/dock", 1, at(x, 200), Fixed::ZERO, false);
    let (_, angle, problem) = dock(204);
    let looks = ((angle.to_f32()).sin(), angle.to_f32().cos());
    println!("angle {angle:?} looks to {looks:?}, {problem:?}");
    assert!(looks.0 > 0.95 && problem.is_none());
    // Neither high on the beach nor out in the sea nor with the front to the land.
    let (beach, sea) = (dock(184).2, dock(240).2);
    let kind = world.kinds.of("structures/athen/dock", 1, &[]).unwrap();
    let turned = world.placement_problem(&kind, 1, at(204, 200), angle + sim::fixed::PI);
    assert_eq!([beach, sea, turned], [Some("This must be built on the shore."); 3]);
}

#[test]
fn walls_close_off_a_coast() {
    let mut world = coast(&["athen"]);
    let kind = world.kinds.of("structures/palisades_long", 1, &[]).unwrap();
    let problem = |x: i32| world.placement_problem(&kind, 1, at(x, 200), Fixed::ZERO);
    // From the beach into shallow water, but not where people can no longer stand.
    assert_eq!([problem(120), problem(198), problem(216), problem(240)], [None, None, Some("The ground is not suitable."), Some("The ground is not suitable.")]);
}

#[test]
fn soldiers_of_a_defeated_player_go_over_to_an_ally_if_wanted() {
    let mut world = flat(120, &["athen", "athen", "rome"], 0);
    world.command(1, &Command::Diplomacy { to: 2, stance: 1 });
    world.command(2, &Command::Diplomacy { to: 1, stance: 1 });
    let center = add(&mut world, CENTER, 1, 240, 240);
    let (outside, inside, civilian) = (add(&mut world, SPEAR, 1, 240, 160), add(&mut world, SPEAR, 1, 300, 240), add(&mut world, CIVILIAN, 1, 200, 160));
    let ally = add(&mut world, SPEAR, 2, 60, 60);
    let enemy = add(&mut world, SPEAR, 3, 440, 440);
    [outside, ally, enemy].iter().for_each(|i| world.set_stance_of(*i, sim::arms::Stance::None));
    play(&mut world, Rules { victory: vec![Victory::Conquest], survivors: true, ..Rules::default() });
    world.command(1, &go(&[inside], Duty::Garrison(center)));
    until(&mut world, 40, |w| w.object(inside).unwrap().inside.is_some());
    let before = world.players[2].population;
    world.command(1, &Command::Resign);
    seconds(&mut world, 1);
    let owner = |w: &World, id| w.object(id).map(|o| o.owner);
    assert_eq!([owner(&world, outside), owner(&world, inside), owner(&world, civilian), owner(&world, center)], [Some(2), Some(2), Some(0), Some(0)]);
    assert!(world.object(inside).unwrap().inside.is_none(), "nobody stays in a building of gaia");
    assert_eq!(world.players[2].population, before + 2);
    // They obey their new player.
    world.command(2, &go(&[outside], Duty::Walk(at(240, 100))));
    until(&mut world, 40, |w| w.object(outside).unwrap().orders.list.is_empty());
    assert!(near(place(&world, outside).1, 100.0));
    assert_eq!(world.players[3].state, State::Active);
}
