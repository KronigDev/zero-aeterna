//! What people ask of their computer allies has consequences.
mod common;
use common::{Contest, MINUTE, seat};
use sim::commands::Command;

#[test]
fn an_ally_pays_and_attacks_when_asked() {
    let seats: Vec<_> = ["rome:none:balanced:1", "gaul:4:balanced:1", "pers:3:defensive:2"].iter().map(|text| seat(text)).collect();
    let mut contest = Contest::new("random/mainland:192", &seats, 5, |_| {});
    contest.minutes(11);
    let before = contest.world.players[1].statistics.tributes_received;
    let resources = contest.world.players[1].resources;
    contest.said.clear();
    for resource in 0..4 {
        contest.computers.hear(1, &Command::AskTribute { from: 2, resource });
    }
    contest.computers.hear(1, &Command::AskAttack(3));
    for _ in 0..MINUTE / 2 {
        contest.turn();
    }
    println!("{:?}", contest.said);
    assert!(contest.world.players[1].resources != resources, "nothing was given");
    assert!(contest.world.players[1].statistics.tributes_received > before);
    assert!(!contest.said.is_empty(), "nobody answers");
    contest.minutes(6);
    println!("first attack at {:?} s, killed {}", contest.milestones[2].first_attack, contest.milestones[2].killed);
    assert!(contest.milestones[2].first_attack.is_some());
}
