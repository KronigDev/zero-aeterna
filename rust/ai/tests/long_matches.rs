//! Complete matches. They take several minutes, so they only run on demand:
//! `cargo test --release -p ai --test long_matches -- --ignored --nocapture --test-threads=2`
mod common;

use common::{Contest, seat};
use sim::players::State;

fn play(map: &str, seats: &[&str], seed: u32, minutes: usize, victory: &str) -> Contest {
    let seats: Vec<_> = seats.iter().map(|text| seat(text)).collect();
    let mut contest = Contest::new(map, &seats, seed, |settings| settings.victory_conditions = vec![victory.to_owned()]);
    contest.minutes(minutes);
    for (player, milestones) in contest.milestones.iter().enumerate().skip(1) {
        println!("{map} {player} {}: {milestones:?}", contest.world.players[player].civ);
    }
    contest
}

/// The most people a player had at the end of a minute.
fn peak(contest: &Contest, player: usize) -> i32 {
    contest.milestones[player].population.iter().copied().max().unwrap_or(0)
}

#[test]
#[ignore = "takes minutes"]
fn every_people_gets_on() {
    let peoples = ["athen", "brit", "cart", "gaul", "germ", "han", "iber", "kush", "mace", "maur", "pers", "ptol", "rome", "sele", "spart"];
    for (round, peoples) in peoples.chunks(3).enumerate() {
        let seats: Vec<String> = peoples.iter().map(|civ| format!("{civ}:3:balanced")).collect();
        let contest = play("random/mainland:256", &seats.iter().map(String::as_str).collect::<Vec<_>>(), 40 + round as u32, 20, "conquest");
        for player in 1..=peoples.len() {
            assert!(peak(&contest, player) >= 70, "{} does not grow", peoples[player - 1]);
            assert!(contest.milestones[player].technologies >= 3, "{} does no research", peoples[player - 1]);
        }
        assert!(contest.milestones.iter().any(|m| m.first_attack.is_some()), "nobody attacks");
    }
}

#[test]
#[ignore = "takes minutes"]
fn islands_are_attacked_with_ships() {
    let contest = play("skirmishes/cycladic_archipelago_3p", &["athen:4", "cart:4", "rome:4"], 21, 35, "conquest");
    assert!(contest.milestones.iter().map(|m| m.landings).sum::<usize>() >= 20, "nobody goes ashore");
    assert!(contest.milestones.iter().any(|m| m.first_attack.is_some()), "nobody attacks");
}

#[test]
#[ignore = "takes minutes"]
fn the_stronger_player_wins() {
    let contest = play("skirmishes/acropolis_bay_2p", &["athen:5", "rome:1"], 31, 50, "conquest");
    assert!(matches!(contest.milestones[1].ended, Some((_, State::Won))));
}
