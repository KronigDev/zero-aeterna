//! What every player has achieved, for the summary after the match.
use crate::fixed::{Fixed, Long};
use crate::kind::{Amounts, Kind, Word, Words};
use crate::world::{GAIA, World};
use serde::{Deserialize, Serialize};

pub const UNIT_CLASSES: [&str; 11] = ["Cavalry", "Champion", "Civilian", "Domestic", "Hero", "Infantry", "Ship", "Siege", "Trader", "Unit", "Worker"];
pub const BUILDING_CLASSES: [&str; 8] = ["Economic", "CivCentre", "Fortress", "House", "Military", "Outpost", "Structure", "Wonder"];
/// Seconds between two entries of the history.
const INTERVAL: u64 = 30;

/// Something that is counted for every class.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Tally {
    pub total: u32,
    pub by_class: Vec<u32>,
    /// What all of them have cost.
    pub value: Long,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Statistics {
    pub trained: Tally,
    pub lost_units: Tally,
    pub killed: Tally,
    pub captured_units: Tally,
    pub built: Tally,
    pub lost_buildings: Tally,
    pub destroyed: Tally,
    pub captured_buildings: Tally,
    pub gathered: [Long; 4],
    /// Fruit and grain.
    pub vegetarian: Long,
    pub used: [Long; 4],
    pub sold: [Long; 4],
    pub bought: [Long; 4],
    pub tributes_sent: Long,
    pub tributes_received: Long,
    pub trade_income: Long,
    pub treasures: u32,
    pub loot: Long,
    pub bribes: u32,
    pub failed_bribes: u32,
    /// Largest share of the land in percent, alone and together with the team.
    pub most_land: u32,
    pub most_team_land: u32,
}

/// The state of a player at a certain time.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Entry {
    pub seconds: u32,
    pub totals: Statistics,
    pub resources: [Long; 4],
    pub population: i32,
    pub explored: u32,
    pub team_explored: u32,
    pub land: u32,
    pub team_land: u32,
}

#[derive(Clone, Copy)]
pub enum Deed {
    Trained,
    Built,
    Lost,
    Killed,
    Captured,
}

/// The classes that are counted.
#[derive(Clone)]
pub struct Counted {
    units: Vec<Word>,
    buildings: Vec<Word>,
    unit: Word,
    structure: Word,
    animal: Word,
    domestic: Word,
}

impl Counted {
    pub fn new(words: &mut Words) -> Self {
        let mut list = |names: &[&str]| names.iter().map(|n| words.number(n)).collect::<Vec<_>>();
        let (units, buildings) = (list(&UNIT_CLASSES), list(&BUILDING_CLASSES));
        Self { units, buildings, unit: words.number("Unit"), structure: words.number("Structure"), animal: words.number("Animal"), domestic: words.number("Domestic") }
    }
}

impl Tally {
    fn add(&mut self, kind: &Kind, classes: &[Word]) {
        self.total += 1;
        self.count_classes(kind, classes);
        if let Some(cost) = &kind.cost {
            cost.resources.iter().for_each(|r| self.value += *r);
        }
    }

    fn count_classes(&mut self, kind: &Kind, classes: &[Word]) {
        self.by_class.resize(classes.len(), 0);
        self.by_class.iter_mut().zip(classes).for_each(|(count, class)| *count += u32::from(kind.is(*class)));
    }
}

pub(crate) fn add_all(sum: &mut [Long; 4], more: &Amounts) {
    sum.iter_mut().zip(more).for_each(|(s, m)| *s += *m);
}

impl World {
    /// Note for the summary what a player has done or suffered.
    pub(crate) fn note(&mut self, player: u8, deed: Deed, kind: &Kind) {
        if player == GAIA {
            return;
        }
        let counted = &self.counted;
        let statistics = &mut self.players[player as usize].statistics;
        if kind.is(counted.unit) {
            let tally = match deed {
                Deed::Trained if kind.is(counted.domestic) => {
                    // Animals are only counted by themselves, not as trained people.
                    statistics.trained.count_classes(kind, &counted.units);
                    return;
                }
                Deed::Trained => &mut statistics.trained,
                Deed::Lost if !kind.is(counted.domestic) => &mut statistics.lost_units,
                Deed::Killed if !kind.is(counted.animal) => &mut statistics.killed,
                Deed::Captured => &mut statistics.captured_units,
                _ => return,
            };
            tally.add(kind, &counted.units);
        } else if kind.is(counted.structure) {
            let tally = match deed {
                Deed::Built => &mut statistics.built,
                Deed::Lost => &mut statistics.lost_buildings,
                Deed::Killed => &mut statistics.destroyed,
                Deed::Captured => &mut statistics.captured_buildings,
                Deed::Trained => return,
            };
            tally.add(kind, &counted.buildings);
        }
    }


    /// Everybody whose land and discoveries count together with those of a player.
    fn team_of(&self, player: u8) -> Vec<u8> {
        let own = &self.players[player as usize];
        if own.team.is_none() || !own.team_locked {
            return vec![player];
        }
        (1..self.players.len() as u8).filter(|p| self.players[*p as usize].team == own.team).collect()
    }

    pub fn entry(&self, player: u8) -> Entry {
        let team = self.team_of(player);
        let own = &self.players[player as usize];
        Entry {
            seconds: (self.time / 1_000_000) as u32,
            totals: own.statistics.clone(),
            resources: own.resources,
            population: own.population,
            explored: self.sight.share_explored(&[player]),
            team_explored: self.sight.share_explored(&team),
            land: self.territories.share(player),
            team_land: team.iter().map(|p| self.territories.share(*p)).sum(),
        }
    }

    pub(crate) fn write_history(&mut self) {
        let turn = u64::from(crate::TURN_MS) * 1000;
        if !self.time.is_multiple_of(1_000_000) || self.time < turn {
            return;
        }
        for player in 1..self.players.len() as u8 {
            let land = self.territories.share(player);
            let team_land = self.team_of(player).iter().map(|p| self.territories.share(*p)).sum();
            let statistics = &mut self.players[player as usize].statistics;
            statistics.most_land = statistics.most_land.max(land);
            statistics.most_team_land = statistics.most_team_land.max(team_land);
            if self.time.is_multiple_of(INTERVAL * 1_000_000) {
                let entry = self.entry(player);
                self.players[player as usize].history.push(entry);
            }
        }
    }

    pub(crate) fn note_gathered(&mut self, player: u8, good: crate::kind::Good, amount: Fixed) {
        let vegetarian = matches!(self.kinds.words.text(good.detail), "fruit" | "grain");
        let statistics = &mut self.players[player as usize].statistics;
        statistics.gathered[good.resource as usize] += amount;
        if vegetarian {
            statistics.vegetarian += amount;
        }
    }
}
