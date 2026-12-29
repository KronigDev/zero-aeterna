//! Computer opponents have to get on, and always in the same way.
mod common;
use common::{Contest, MINUTE, seat};
use sim::commands::{Command, Duty};
use sim::fixed::{Fixed, Vec2};
use sim::players::State;
use sim::work::{Order, Stage, Task};

const BAY: &str = "skirmishes/acropolis_bay_2p";

fn contest(map: &str, seats: &[&str], seed: u32) -> Contest {
    Contest::new(map, &seats.iter().map(|text| seat(text)).collect::<Vec<_>>(), seed, |_| {})
}

#[test]
fn a_town_grows() {
    let mut contest = contest(BAY, &["athen:3:balanced", "rome"], 1);
    contest.minutes(8);
    let people = &contest.milestones[1].population;
    println!("people after every minute: {people:?}");
    assert!(people[1] >= 20 && people[4] >= 30 && people[7] >= 45);
    for (building, least) in [("house", 3), ("storehouse", 1), ("farmstead", 1), ("barracks", 1)] {
        assert!(contest.count(1, building) >= least, "too few of {building}");
    }
}

#[test]
fn same_match_for_any_number_of_threads() {
    let play = |threads: usize| {
        rayon::ThreadPoolBuilder::new().num_threads(threads).build().unwrap().install(|| {
            let mut contest = contest("skirmishes/gallic_fields_3p", &["gaul:4", "brit:3", "germ:5"], 7);
            (0..4 * MINUTE).map(|_| {
                contest.turn();
                (contest.world.checksum(), format!("{:?}", contest.orders))
            }).collect::<Vec<_>>()
        })
    };
    let (alone, together) = (play(1), play(4));
    let difference = alone.iter().zip(&together).position(|(a, b)| a != b);
    assert_eq!(difference, None, "first turn that is different");
}

#[test]
fn a_restored_match_goes_on_in_the_same_way() {
    let start = || contest(BAY, &["athen:4", "rome:3"], 3);
    let mut original = start();
    original.minutes(6);
    compare_with_restored(original, start(), 2 * MINUTE);
}

/// Save a match, restore it in a fresh one and go on with both.
fn compare_with_restored(mut original: Contest, mut restored: Contest, turns: usize) {
    let (world, computers) = (original.world.save().unwrap(), original.computers.save());
    println!("{} KB for the world, {} KB for the computer opponents", world.len() / 1024, computers.len() / 1024);
    restored.world.restore(&world).unwrap();
    restored.computers.restore(&computers).unwrap();
    restored.orders = original.orders.clone();
    for turn in 0..turns {
        original.turn();
        restored.turn();
        assert_eq!(format!("{:?}", original.orders), format!("{:?}", restored.orders), "orders in turn {turn}");
        assert_eq!(original.world.checksum(), restored.world.checksum(), "world in turn {turn}");
    }
}

/// Minute in which a player first reached somebody else with an attack.
fn first_attack(contest: &Contest, player: usize) -> Option<u64> {
    contest.milestones[player].first_attack.map(|second| second / 60)
}

#[test]
fn a_passive_player_is_beaten() {
    // A civic centre alone is only attacked together with siege engines. In 0 A.D. this happens after 22 to 26 minutes.
    let mut contest = contest("random/mainland:192", &["athen", "rome:3"], 5);
    contest.minutes(30);
    println!("attack in minute {:?}, end {:?}", first_attack(&contest, 2), contest.milestones[1].ended);
    assert!(first_attack(&contest, 2).is_some_and(|minute| minute <= 27));
    assert!(contest.milestones[1].ended.is_some_and(|(_, state)| state == State::Defeated));
}

#[test]
fn berries_beside_an_enemy_are_no_reason_to_starve() {
    // These people have berries in reach that lie on the land of the enemy. They must not wait for them but sow fields.
    for seed in [21, 23] {
        let mut contest = contest("random/mainland:192", &["ptol", "iber:3:random"], seed);
        contest.minutes(19);
        println!("seed {seed}: town after {:?} seconds", contest.milestones[2].town);
        assert!(contest.milestones[2].town.is_some());
    }
}

#[test]
fn undefended_buildings_are_attacked_early() {
    // Whoever has a building out of reach of the centre and all towers is raided much earlier.
    let attacks = [2, 3, 6].map(|seed| {
        let mut contest = contest("random/mainland:192", &["athen", "rome:3:balanced"], seed);
        let center = contest.place_of(1, "civil_centre");
        let half = Fixed::int(contest.world.ground.side() / 2);
        let inwards = Vec2::new(half, half) - center;
        contest.put("structures/athen/house", 1, center + inwards.with_length(Fixed::int(100)));
        contest.minutes(16);
        first_attack(&contest, 2)
    });
    println!("attacks in minutes {attacks:?}");
    assert!(attacks.iter().flatten().count() >= 2);
}

#[test]
fn two_computers_fight_each_other() {
    let mut contest = contest(BAY, &["athen:3:balanced", "rome:3:balanced"], 1);
    contest.minutes(21);
    let attacks = [1, 2].map(|player| first_attack(&contest, player));
    let killed = [1, 2].map(|player| contest.milestones[player].killed);
    println!("attacks in minutes {attacks:?}, people killed {killed:?}");
    assert!(attacks.iter().flatten().any(|minute| *minute <= 19), "nobody attacks: {attacks:?}");
    assert!(killed.iter().sum::<usize>() >= 30 && killed.iter().all(|count| *count >= 5), "no real fight: {killed:?}");
}

#[test]
fn people_who_bring_something_back_are_left_alone() {
    // They go back to the same source by themselves. Orders are only for those who have to do something else.
    let mut contest = contest(BAY, &["athen:3:balanced", "rome"], 1);
    contest.minutes(1);
    let (mut trips, mut disturbed) = (0, 0);
    for _ in 0..4 * MINUTE {
        let returning: Vec<_> = contest.world.objects.iter().flatten().filter(|o| o.owner == 1 && matches!(o.orders.stage, Stage::Delivering(_))).map(|o| o.id).collect();
        trips += returning.len();
        for (_, command) in &contest.orders {
            if let Command::Units { ids, duty: Duty::Gather(_), .. } = command {
                disturbed += ids.iter().filter(|id| returning.contains(id)).count();
            }
        }
        contest.turn();
    }
    println!("{disturbed} orders in {trips} turns on the way back");
    assert!(trips > 1000 && disturbed < 10);
}

#[test]
fn raids_only_prevent_buildings() {
    let mut contest = contest("random/mainland:192", &["athen:3:balanced", "rome"], 1);
    contest.minutes(4);
    // Somebody builds beside the town of the computer.
    contest.world.learn(2, "phase_town_generic");
    // Nobody else may build where they have never been.
    contest.world.players[2].is_computer = true;
    contest.world.players[2].resources = [Fixed::int(1000).into(); 4];
    let center = contest.place_of(1, "civil_centre");
    contest.world.events.clear();
    let builder = contest.world.add("units/rome/support_civilian", 2, center, Fixed::ZERO).unwrap();
    contest.world.object_mut(builder).unwrap().invulnerable = true;
    let site = (0..400).find_map(|number| {
        let place = center + Vec2::new(Fixed::int(number % 20 * 12 - 120), Fixed::int(number / 20 * 12 - 120));
        let is_beside = contest.world.territories.owner(place) == 1;
        is_beside.then(|| contest.world.found("structures/rome/army_camp", 2, place, Fixed::ZERO).ok())?
    }).expect("there is no room");
    contest.orders.extend(contest.computers.think(&contest.world));
    contest.world.order(builder, Order { task: Task::Repair { target: site, go_on: false }, forced: true }, false, false);
    let aim = format!("target Some({site})");
    let plans_raid = |contest: &Contest| contest.computers.explain().lines().any(|line| line.contains("Raid") && line.contains(&aim));
    let end = contest.world.time + 60_000_000;
    while !plans_raid(&contest) && contest.world.time < end {
        contest.turn();
    }
    assert!(plans_raid(&contest), "nobody cares");
    let building = contest.world.object_mut(site).unwrap();
    building.health = building.kind.health.as_ref().unwrap().max - Fixed::ONE;
    (0..MINUTE / 10).for_each(|_| contest.turn());
    assert!(contest.world.object(site).unwrap().foundation.is_none());
    for _ in 0..2 * MINUTE {
        assert!(!plans_raid(&contest), "{}", contest.computers.explain());
        contest.turn();
    }
}
