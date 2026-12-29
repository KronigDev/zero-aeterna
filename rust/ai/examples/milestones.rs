//! Plays a match between computer opponents and prints how they develop.
//!
//! `cargo run --release -p ai --example milestones -- skirmishes/acropolis_bay_2p 20 athen:3 rome:3:aggressive`
//!
//! Map, minutes and then the players: people, difficulty from 0 to 5 (left out for somebody who does nothing), behaviour
//! and team. The seed of the match can be given as `seed=7`, victory conditions as `victory=regicide`; `details=30`
//! describes everybody every 30 seconds. The table shows the people after some minutes, when phases and the first attack
//! came, who was killed or lost buildings by this player, how often people went ashore and traders reached a market.
#[path = "../tests/common/mod.rs"]
mod common;

use common::{Contest, seat};
use sim::town::Job;
use sim::work::Task;
use std::collections::BTreeMap;

fn main() {
    let (options, words): (Vec<String>, Vec<String>) = std::env::args().skip(1).partition(|word| word.contains('='));
    let option = |name: &str| options.iter().find_map(|o| o.strip_prefix(name)?.strip_prefix('=').map(str::to_owned));
    let (map, minutes) = (words.first().map_or("skirmishes/acropolis_bay_2p", String::as_str), words.get(1).and_then(|m| m.parse().ok()).unwrap_or(15));
    let seats: Vec<_> = if words.len() > 2 { words[2..].iter().map(|text| seat(text)).collect() } else { vec![seat("athen:3"), seat("rome:3")] };
    let seed = option("seed").and_then(|s| s.parse().ok()).unwrap_or(1);
    let mut contest = Contest::new(map, &seats, seed, |settings| {
        if let Some(victory) = option("victory") {
            settings.victory_conditions = victory.split(',').map(str::to_owned).collect();
        }
        settings.lock_teams = option("teams").is_some();
        settings.nomad = option("nomad").is_some();
    });
    let details = option("details").and_then(|d| d.parse::<u64>().ok());
    while !contest.is_over() && contest.world.time < minutes * 60_000_000 {
        contest.turn();
        if details.is_some_and(|every| contest.world.time.is_multiple_of(every * 1_000_000)) {
            print_details(&contest);
        }
    }
    let time = |second: Option<u64>| second.map_or_else(|| "-".to_owned(), |s| format!("{}:{:02}", s / 60, s % 60));
    println!("\n{map}, seed {seed}");
    println!("{:<22}{:>5}{:>5}{:>5}{:>5}{:>5}{:>5}{:>8}{:>8}{:>8}{:>7}{:>6}{:>6}{:>6}{:>6}{:>6}  end", "player", "2", "5", "10", "15", "20", "30", "town", "city", "attack", "killed", "razed", "land", "trade", "tech", "towns");
    for (number, (seat, milestones)) in seats.iter().zip(&contest.milestones[1..]).enumerate() {
        let name = format!("{} {} {} {}", number + 1, seat.civ, seat.difficulty.map_or("idle".to_owned(), |d| d.to_string()), seat.behaviour);
        let people = |minute: usize| milestones.population.get(minute - 1).map_or_else(|| "-".to_owned(), i32::to_string);
        let end = milestones.ended.map_or_else(String::new, |(second, state)| format!("{state:?} {}", time(Some(second))));
        println!("{name:<22}{:>5}{:>5}{:>5}{:>5}{:>5}{:>5}{:>8}{:>8}{:>8}{:>7}{:>6}{:>6}{:>6}{:>6}{:>6}  {end}", people(2), people(5), people(10), people(15), people(20), people(30), time(milestones.town), time(milestones.city), time(milestones.first_attack), milestones.killed, milestones.razed, milestones.landings, milestones.trades, milestones.technologies, milestones.towns);
    }
    let slowest: Vec<String> = contest.slowest.iter().map(|t| format!("{:.1}", t.as_secs_f64() * 1000.0)).collect();
    let turns = (contest.world.time / 200_000).max(1) as f64;
    println!("thinking {:.2} ms per turn, simulation {:.2} ms per turn, slowest thought of every minute in ms: {}", contest.thinking.as_secs_f64() * 1000.0 / turns, contest.stepping.as_secs_f64() * 1000.0 / turns, slowest.join(" "));
}

fn print_details(contest: &Contest) {
    println!("--- second {}", contest.world.time / 1_000_000);
    for (number, player) in contest.world.players.iter().enumerate().skip(1) {
        let mut kinds: BTreeMap<String, (usize, usize)> = BTreeMap::new();
        let mut tasks: BTreeMap<String, usize> = BTreeMap::new();
        for object in contest.world.objects.iter().flatten().filter(|o| o.owner as usize == number && o.formation.is_none()) {
            let entry = kinds.entry(object.kind.name.rsplit('/').next().unwrap_or_default().to_owned()).or_default();
            if object.foundation.is_some() { entry.1 += 1 } else { entry.0 += 1 }
            if object.kind.motion.is_some() {
                let mut task = object.orders.list.front().map_or_else(|| "Idle".to_owned(), |o| format!("{:?}", o.task).split(|c: char| !c.is_alphanumeric()).next().unwrap_or_default().to_owned());
                if let Some(Task::Gather { good, .. }) = object.orders.list.front().map(|o| &o.task) {
                    task = ["Food", "Wood", "Stone", "Metal"][good.resource as usize].to_owned();
                }
                *tasks.entry(task).or_default() += 1;
            }
        }
        let resources: Vec<i32> = player.resources.iter().map(|r| r.to_f64() as i32).collect();
        let kinds: Vec<String> = kinds.iter().map(|(name, (done, sites))| if *sites > 0 { format!("{name} {done}+{sites}") } else { format!("{name} {done}") }).collect();
        let queues: Vec<String> = contest.world.objects.iter().flatten().filter(|o| o.owner as usize == number).flat_map(|o| &o.production.queue).map(|b| {
            let job = match &b.job {
                Job::Units(kind, count) => format!("{count} {}", kind.name),
                Job::Research(name) => name.to_string(),
            };
            format!("{job} in {}", b.left.to_f64() as i32 / 1000)
        }).collect();
        println!("{number} {} people {}/{} {resources:?} {tasks:?}\n    {}\n    makes {queues:?}", player.civ, player.population + player.reserved, player.population_limit(), kinds.join(", "));
    }
    print!("{}", contest.computers.explain());
    for (player, message) in &contest.said {
        println!("    {player} says {message:?}");
    }
}
