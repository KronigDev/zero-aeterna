//! What the simulation offers to computer opponents only.
mod common;
use common::*;
use sim::commands::{Command, Duty, Hunt};
use sim::fixed::Fixed;
use sim::obstacles::Id;
use sim::world::{Event, World};

const CIVILIAN: &str = "units/athen/support_civilian";
const SPEAR: &str = "units/athen/infantry_spearman_b";
const HOUSE: &str = "structures/athen/house";

/// How fast a civilian gathers what they are best at and how long a new one takes, with a difficulty for the player.
fn speed(difficulty: Option<u8>) -> (f32, f32) {
    let mut world = flat(64, &["athen"], 1000);
    world.players[1].difficulty = difficulty;
    world.begin();
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    let unit = add(&mut world, CIVILIAN, 1, 60, 60);
    let kind = world.object(unit).unwrap().kind.clone();
    let best = kind.gatherer.as_ref().unwrap().rates.iter().map(|(_, rate)| rate.to_f32()).fold(0.0, f32::max);
    (best, world.training_price(center, &kind, 1).unwrap().1.to_f64() as f32)
}

#[test]
fn weak_computer_opponents_work_slower_and_strong_ones_faster() {
    let (rate, seconds) = speed(None);
    for (difficulty, gathers, takes) in [(0, 0.42, 1.4), (1, 0.56, 1.25), (2, 0.75, 1.1), (3, 1.0, 1.0), (4, 1.25, 1.0), (5, 1.56, 1.0)] {
        let (own_rate, own_seconds) = speed(Some(difficulty));
        assert!((own_rate / rate - gathers).abs() < 0.001, "difficulty {difficulty} gathers {} times as much", own_rate / rate);
        assert!((own_seconds / seconds - takes).abs() < 0.001, "difficulty {difficulty} needs {} times as long", own_seconds / seconds);
    }
}

fn site(by: Id, kind: &str) -> Command {
    Command::Site { by, kind: kind.to_owned(), place: at(100, 100), angle: Fixed::ZERO }
}

fn sites(world: &World) -> usize {
    world.objects.iter().flatten().filter(|o| o.foundation.is_some()).count()
}

#[test]
fn a_site_is_put_up_without_sending_anybody() {
    let mut world = flat(64, &["athen"], 1000);
    add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    let unit = add(&mut world, CIVILIAN, 1, 60, 60);
    seconds(&mut world, 2);
    world.command(1, &site(unit, "structures/rome/house"));
    assert_eq!(sites(&world), 0, "nobody can build this");
    world.command(1, &site(unit, HOUSE));
    assert_eq!(sites(&world), 1);
    assert!(world.players[1].resources[1].to_f64() < 1000.0, "it has its price");
    assert!(world.object(unit).unwrap().orders.list.is_empty());
}

#[test]
fn trained_units_tell_their_order() {
    let mut world = flat(64, &["athen"], 1000);
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    assert!(world.train(center, CIVILIAN, 1, false) && world.train(center, SPEAR, 2, false));
    let mut released = Vec::new();
    for _ in 0..300 {
        world.events.clear();
        world.step();
        released.extend(world.events.iter().filter_map(|e| if let Event::Released { building, number, unit } = e { Some((*building, *number, *unit)) } else { None }));
    }
    assert_eq!(released.iter().map(|r| (r.0, r.1)).collect::<Vec<_>>(), [(center, 1), (center, 2), (center, 2)]);
    assert!(released.iter().all(|r| world.object(r.2).is_some()));
}

#[test]
fn somebody_can_be_left_to_others_on_the_way() {
    let mut world = flat(64, &["athen", "rome"], 0);
    let unit = add(&mut world, SPEAR, 1, 40, 100);
    let left = add(&mut world, "structures/rome/house", 2, 80, 100);
    let other = add(&mut world, "structures/rome/house", 2, 160, 100);
    let hunt = Hunt { veto: vec![left], ..Hunt::default() };
    world.command(1, &Command::Units { ids: vec![unit], duty: Duty::AttackWalk(at(200, 100), hunt), queued: false, front: false, formation: None });
    let before = (health(&world, left), health(&world, other));
    until(&mut world, 120, |w| health(w, other) < before.1);
    assert!(health(&world, other) < before.1 && health(&world, left) == before.0);
}
