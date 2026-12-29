//! How a computer opponent plays: its difficulty, its character and all numbers that follow from them.
use crate::dice::Dice;
use crate::game::Game;
use crate::queues::QueueName;
use serde::{Deserialize, Serialize};
use sim::rules::Victory;

/// From the easiest opponent to the hardest.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Difficulty {
    Sandbox,
    VeryEasy,
    Easy,
    Medium,
    Hard,
    VeryHard,
}

impl Difficulty {
    pub fn new(number: i32) -> Self {
        [Self::Sandbox, Self::VeryEasy, Self::Easy, Self::Medium, Self::Hard, Self::VeryHard][number.clamp(0, 5) as usize]
    }

    pub fn number(self) -> f64 {
        f64::from(self as u8)
    }
}

/// How strong a trait of the character has to be to change a decision.
pub const WEAK: f64 = 0.3;
pub const STRONG: f64 = 0.7;

/// Importance of the kinds of damage when units are compared: hack, pierce, crush and fire.
pub const DAMAGE_WEIGHTS: [f64; 4] = [0.075, 0.085, 0.045, 0.001];

/// Half-diameter of an army, how far somebody may get away from it, and from when on two armies become one. All squared.
pub const ARMY_COMPACT: f64 = 2000.0;
pub const ARMY_BREAKAWAY: f64 = 3500.0;
pub const ARMY_MERGE: f64 = 1400.0;

/// Share of the health below which units go into a building when it is hardly, somewhat or very much in danger.
pub const SHELTER_LOW: f64 = 0.4;
pub const SHELTER_MEDIUM: f64 = 0.55;
pub const SHELTER_HIGH: f64 = 0.7;

/// Technologies without a use for somebody who has no allies.
pub const ALLY_TECHNOLOGIES: [&str; 3] = ["Player/sharedLos", "Market/InternationalBonus", "Player/sharedDropsites"];

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
pub struct Personality {
    pub aggressive: f64,
    pub cooperative: f64,
    pub defensive: f64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Config {
    pub difficulty: Difficulty,
    pub personality: Personality,
    /// Smaller plans for matches with a small population limit.
    pub scale: f64,

    /// Seconds between two towers and two fortresses.
    pub tower_pause: f64,
    pub fortress_pause: f64,
    /// Population from which these buildings are wanted.
    pub first_barracks: i32,
    pub second_barracks: i32,
    pub forge: i32,
    pub sentry_towers: usize,

    /// Population for the second phase and workers for the ones after it; nothing means never.
    pub second_phase: i32,
    pub third_phase: Option<i32>,
    pub fourth_phase: i32,
    pub dock: i32,
    pub workers: i32,
    pub traders: i32,
    /// For each sea.
    pub fishers: i32,
    /// Share of civilians among the workers.
    pub civilians: f64,
    /// Fields that are prepared before they are needed.
    pub spare_fields: usize,

    pub defense_priority: f64,
    pub healer_priority: f64,
    /// Share of the population, the buildings and the towns below which the situation is hopeless.
    pub critical_population: f64,
    pub critical_structures: f64,
    pub critical_roots: f64,
}

impl Config {
    pub fn new(game: &Game, difficulty: Difficulty, behaviour: &str, dice: &mut Dice) -> Self {
        let personality = Self::character(game, difficulty, behaviour, dice);
        let most = f64::from(game.player().most_population);
        let least = |value: f64, low: f64, high: f64| value.floor().max(low).min(high.floor()) as i32;

        let (mut scale, mut civilians, mut spare_fields) = (1.0, 0.3, 2);
        let (mut first_barracks, mut second_phase, mut healer_priority) = (25.0, 150.0, 20.0);
        let mut sentry_towers = usize::from(personality.defensive > STRONG);
        match difficulty {
            Difficulty::Sandbox | Difficulty::VeryEasy => (scale, civilians, spare_fields) = (0.5, 0.5, 1),
            Difficulty::Easy => (scale, civilians, spare_fields) = (0.7, 0.4, 1),
            _ => {
                sentry_towers += if difficulty == Difficulty::Medium { 1 } else { 2 };
                if personality.defensive < WEAK {
                    sentry_towers -= 1;
                }
                if personality.aggressive > STRONG {
                    (first_barracks, second_phase, healer_priority) = (12.0, 50.0, 10.0);
                }
            }
        }
        let mut workers = match difficulty {
            Difficulty::Sandbox | Difficulty::VeryEasy => most.min(40.0),
            Difficulty::Easy => (most / 2.0).floor().min(60.0),
            _ => (most / 3.0).floor().min(120.0),
        }.max(1.0) as i32;
        let (mut third_phase, mut fourth_phase): (f64, f64) = (180.0, 200.0);
        if game.has_victory(Victory::Wonder) {
            (third_phase, fourth_phase) = ((0.9 * third_phase).floor(), (0.9 * fourth_phase).floor());
        }
        if most < 300.0 {
            scale *= (most / 300.0).sqrt();
        }
        let second_phase = least(second_phase * scale, 20.0, most / 2.0);
        workers = workers.max(second_phase);
        let level = difficulty as usize;
        Self {
            difficulty,
            personality,
            scale,
            tower_pause: (360.0 * (1.1 - 0.2 * personality.defensive)).round(),
            fortress_pause: (390.0 * (1.1 - 0.2 * personality.defensive)).round(),
            first_barracks: least(first_barracks * scale, 12.0, most / 5.0),
            second_barracks: least(55.0 * scale, 45.0, most * 2.0 / 3.0),
            forge: least(65.0 * scale, 30.0, most / 2.0),
            sentry_towers,
            second_phase,
            third_phase: (difficulty >= Difficulty::Easy).then(|| least(third_phase * scale, 40.0, most * 2.0 / 3.0).min(workers)),
            fourth_phase: least(fourth_phase * scale, 45.0, most * 2.0 / 3.0).min(workers),
            dock: 25,
            workers,
            traders: ((2.0 + difficulty.number()) * scale).round() as i32,
            fishers: 1,
            civilians,
            spare_fields,
            defense_priority: (70.0 * (0.9 + 0.2 * personality.defensive)).round(),
            healer_priority,
            critical_population: [0.8, 0.8, 0.7, 0.6, 0.5, 0.35][level],
            critical_structures: [0.8, 0.8, 0.7, 0.6, 0.5, 0.35][level],
            critical_roots: [0.8, 0.8, 0.67, 0.5, 0.35, 0.2][level],
        }
    }

    /// The character is mainly a number between defensive and aggressive. The player chooses only its range.
    fn character(game: &Game, difficulty: Difficulty, behaviour: &str, dice: &mut Dice) -> Personality {
        let mut personality = Personality { aggressive: 0.5, cooperative: 0.5, defensive: 0.5 };
        if difficulty > Difficulty::Sandbox {
            let (min, max) = match behaviour {
                "defensive" => (0.0, 0.27),
                "balanced" => (0.37, 0.63),
                "aggressive" => (0.73, 1.0),
                _ => (0.0, 1.0),
            };
            let tendency = dice.between(-0.5, 0.5);
            // Nearly opposites, but not quite.
            let variation = 0.15 * dice.between(-1.0, 1.0) * (0.25 - tendency * tendency).max(0.0).sqrt();
            let share = |v: f64| (v + variation).clamp(-0.5, 0.5) + 0.5;
            personality = Personality { aggressive: min + share(tendency) * (max - min), defensive: 1.0 - max + share(-tendency) * (max - min), cooperative: dice.between(0.0, 1.0) };
        }
        let trust = if game.player().team_locked { 0.3 } else if game.allied_victory() { 0.15 } else { 0.0 };
        personality.cooperative = (personality.cooperative + trust).min(1.0);
        personality
    }

    /// How important a queue is as long as nothing special happens.
    pub fn priority(&self, queue: QueueName) -> f64 {
        match queue {
            // A little less than soldiers, so that they do not get all the food.
            QueueName::Villager => 300.0,
            QueueName::CitizenSoldier => 600.0,
            QueueName::Healer => self.healer_priority,
            QueueName::House => 250.0,
            QueueName::Dropsites => 950.0,
            QueueName::Field => 480.0,
            QueueName::Dock => 90.0,
            QueueName::EconomicBuilding | QueueName::MajorTech => 700.0,
            QueueName::MilitaryBuilding => 330.0,
            QueueName::DefenseBuilding => self.defense_priority,
            QueueName::MinorTech => 250.0,
            QueueName::Emergency => 1000.0,
            QueueName::Trader | QueueName::Ships | QueueName::Corral | QueueName::CivilCentre | QueueName::Wonder => 1.0,
            QueueName::Attack(_) | QueueName::AttackChampions(_) | QueueName::AttackSiege(_) => 0.0,
        }
    }
}
