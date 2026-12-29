//! Scripts of single maps that only do a little.
use super::troops::{Wanted, hunt};
use super::minutes;
use crate::commands::Duty;
use crate::world::{Event, GAIA, World};
use serde::{Deserialize, Serialize};

/// The island of Elephantine is full of guards.
pub(super) fn guard_elephantine(world: &mut World) {
    let soldiers = world.of_player(GAIA, "Soldier");
    world.make_defensive(&soldiers);
    let wanted = Wanted { rank: Some("Elite"), without_barracks: true, pack: None };
    let infantry = world.names_of("CitizenSoldier+Infantry", "kush", wanted);
    let others = world.names_of("Civilian Healer", "kush", wanted);
    world.fill_buildings(GAIA, "Tower", &infantry, 1.0);
    world.fill_buildings(GAIA, "Wonder Temple Pyramid", &[infantry, others].concat(), 1.0);
}

/// The invaders of Death Canyon have to win with what they have.
pub(super) fn forbid_building(world: &mut World) {
    for player in [2, 4] {
        let Some(civ) = world.players.get(player).map(|p| p.civ.clone()) else { continue };
        let names = [world.kinds.names(&format!("structures/{civ}")), world.kinds.names("structures")].concat();
        world.players[player].disabled_kinds.extend(names);
    }
}

/// Who collects more than half of the treasures wins.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Treasures {
    greeted: bool,
    found: [i32; 3],
    /// When to remind everybody that only a battle can decide.
    battle: Option<u64>,
    /// Who wins, and when it is told.
    winner: Option<(u8, u64)>,
}

const TREASURES: i32 = 36;

impl Treasures {
    /// Only those who collect hear this, nobody who watches.
    fn tell_both(world: &mut World, text: &'static str) {
        world.events.extend([1, 2].map(|player| Event::Told(player, text, 0)));
    }

    pub fn step(&mut self, world: &mut World, events: &[Event]) {
        let time = world.time;
        if !self.greeted && time >= 2_000_000 {
            self.greeted = true;
            Self::tell_both(world, "Collect the treasures before your enemy does! May the better win!");
        }
        for event in events {
            let Event::Treasure(_, player @ 1..=2) = event else { continue };
            let (player, other) = (*player, 3 - *player);
            self.found[usize::from(player)] += 1;
            let (count, goal) = (self.found[usize::from(player)], TREASURES / 2 + 1);
            let mut tell = |to: u8, text: &'static str, number: i32| world.events.push(Event::Told(to, text, number));
            if count == TREASURES / 2 && self.found[usize::from(other)] == TREASURES / 2 {
                Self::tell_both(world, "No winner yet, prepare for battle!");
                self.battle = Some(time + 10_000_000);
            } else if count >= goal {
                if self.winner.is_none() {
                    tell(other, "Your enemy's treasury is filled to the brim, you lose!", 0);
                    tell(player, "Your treasury is filled to the brim, you are victorious!", 0);
                    self.winner = Some((player, time + 5_000_000));
                }
            } else {
                if count + 3 == goal {
                    tell(other, "Hurry up! Your enemy is close to victory!", 0);
                }
                if count + 3 >= goal {
                    tell(player, "Treasures remaining to collect for victory:  %(remainingTreasures)s!", goal - count);
                } else {
                    tell(player, "You have collected a treasure!", 0);
                }
            }
        }
        if self.battle.is_some_and(|next| time >= next) {
            self.battle = Some(time + 12_000_000);
            Self::tell_both(world, "Defeat your enemy to win!");
        }
        if let Some((player, when)) = self.winner && time >= when {
            self.winner = None;
            world.let_win(player, "treasure collected");
        }
    }
}

/// Roman champions come to the Gallic fields again and again, in growing numbers.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Intruders {
    next: u64,
    /// Minutes until the next attack.
    pause: f64,
    size: f64,
}

impl Default for Intruders {
    fn default() -> Self {
        Self { next: minutes(1.0), pause: 1.0, size: 1.0 }
    }
}

impl Intruders {
    pub fn step(&mut self, world: &mut World) {
        if world.time < self.next {
            return;
        }
        let letter = if world.random.whole(0, 1) == 0 { "B" } else { "C" };
        let aims = world.scripts.points_of("A");
        for (owner, place) in world.scripts.points_of(letter) {
            let troop = world.spawn_at(place, "units/rome/champion_infantry_swordsman_02", self.size as usize, GAIA);
            if let Some((_, aim)) = aims.iter().find(|a| a.0 == owner) {
                world.send(&troop, Duty::AttackWalk(*aim, hunt("Unit Structure")), true);
            }
        }
        let growth = world.random.from_to(1.0, 3.0);
        self.pause *= growth;
        self.size = (self.size * growth).round();
        self.next = world.time + minutes(self.pause);
    }
}
