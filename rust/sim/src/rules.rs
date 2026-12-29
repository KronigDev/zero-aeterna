//! How a match is won and lost.
use crate::fixed::{Fixed, Vec2};
use crate::kind::Classes;
use crate::obstacles::Id;
use crate::players::State;
use crate::world::{Event, GAIA, World};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Victory {
    Conquest,
    ConquestUnits,
    ConquestStructures,
    ConquestCivicCenters,
    Wonder,
    Regicide,
    CaptureTheRelic,
}

/// Where a hero starts: rather at a building than on a ship, and rather there than beside other people.
const SHIP: u8 = 2;
const OTHER: u8 = 3;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Rules {
    /// Without any condition the match never ends.
    pub victory: Vec<Victory>,
    pub allied_victory: bool,
    /// Seconds a wonder or all relics have to be held.
    pub wonder_seconds: u32,
    pub relic_seconds: u32,
    pub relic_count: u32,
    pub regicide_garrison: bool,
    pub ceasefire_seconds: u32,
    pub cheats: bool,
    pub population: PopulationCap,
    pub population_cap: i32,
    /// Soldiers of a defeated player go over to an ally.
    pub survivors: bool,
}

/// Who shares the largest possible population.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum PopulationCap {
    #[default]
    Player,
    Team,
    World,
}

impl Default for Rules {
    fn default() -> Self {
        Self { victory: Vec::new(), allied_victory: true, wonder_seconds: 1200, relic_seconds: 1200, relic_count: 2, regicide_garrison: false, ceasefire_seconds: 0, cheats: false, population: PopulationCap::Player, population_cap: 300, survivors: false }
    }
}

/// A player loses with the last object of these classes.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
struct Vital {
    classes: Classes,
    sites_count: bool,
    reason: crate::save::Lasting,
    /// Who has had something of it.
    had: Vec<bool>,
}

/// A victory that is only a matter of time.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Countdown {
    /// Everybody it is good for, the owner first.
    pub players: Vec<u8>,
    /// Microseconds.
    pub ends: u64,
}

#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Race {
    vital: Vec<Vital>,
    pub heroes: Vec<Option<Id>>,
    pub relics: Vec<Id>,
    /// Everybody who will win with a wonder and when, for every wonder that is running.
    pub wonders: BTreeMap<Id, Countdown>,
    /// Owners of all wonders. Only a new owner lets the time run: those of the map stand for nothing.
    wonder_owners: BTreeMap<Id, u8>,
    pub relic_countdown: Option<Countdown>,
    pub ceasefire_ends: Option<u64>,
    stances: Vec<Vec<i8>>,
    /// The first look at who is left waits for the first turn, when everybody can hear of it.
    pub(crate) is_unchecked: bool,
}

impl World {
    /// Prepare everything the victory conditions need.
    pub(crate) fn start_race(&mut self) {
        let players = self.players.len();
        for victory in self.rules.victory.clone() {
            let vital: &[(&str, bool, &'static str)] = match victory {
                Victory::Conquest => &[("ConquestCritical", false, "lost all critical units and structures")],
                Victory::ConquestUnits => &[("Unit+!Animal", true, "lost all units"), ("ConquestCritical Unit+!Animal", true, "lost all units and critical structures")],
                Victory::ConquestStructures => &[("Structure", true, "lost all structures"), ("ConquestCritical Structure", true, "lost all structures and critical units")],
                Victory::ConquestCivicCenters => &[("CivilCentre", false, "lost all civic centers"), ("ConquestCritical CivilCentre", false, "lost all civic centers and critical units and structures")],
                Victory::Regicide => {
                    self.place_heroes();
                    &[]
                }
                Victory::CaptureTheRelic => {
                    self.place_relics();
                    &[]
                }
                Victory::Wonder => {
                    self.race.wonder_owners = self.standing_wonders().into_iter().collect();
                    &[]
                }
            };
            for (classes, sites_count, reason) in vital {
                let classes = Classes::read(classes, &mut self.kinds.words);
                self.race.vital.push(Vital { classes, sites_count: *sites_count, reason: crate::save::Lasting(reason), had: vec![false; players] });
            }
        }
        if self.rules.ceasefire_seconds > 0 {
            self.race.stances = self.players.iter().map(|p| p.stances.clone()).collect();
            for player in 1..players {
                self.players[player].stances.iter_mut().skip(1).for_each(|s| *s = (*s).max(0));
            }
            self.race.ceasefire_ends = Some(self.time + u64::from(self.rules.ceasefire_seconds) * 1_000_000);
        }
    }

    /// Give everybody their part of the largest population.
    pub(crate) fn share_population(&mut self) {
        let active = self.active();
        for &player in &active {
            let own = &self.players[player as usize];
            let sharers = match self.rules.population {
                PopulationCap::Player => 1,
                PopulationCap::Team if own.team.is_none() => 1,
                PopulationCap::Team => active.iter().filter(|p| self.players[**p as usize].team == own.team).count(),
                PopulationCap::World => active.len(),
            } as i32;
            let part = own.own_population_cap.unwrap_or((self.rules.population_cap + sharers / 2) / sharers);
            if own.population_setting != part {
                self.players[player as usize].population_setting = part;
                self.renew_player(player);
            }
        }
    }

    fn is_active(&self, player: u8) -> bool {
        player != GAIA && self.players[player as usize].state == State::Active
    }

    pub(crate) fn active(&self) -> Vec<u8> {
        (1..self.players.len() as u8).filter(|p| self.is_active(*p)).collect()
    }

    /// Check at the end of a turn whether somebody has won or lost.
    pub(crate) fn update_race(&mut self) {
        if self.race.ceasefire_ends.is_some_and(|t| t <= self.time) {
            self.race.ceasefire_ends = None;
            for (player, stances) in std::mem::take(&mut self.race.stances).into_iter().enumerate() {
                self.players[player].stances = stances;
            }
            self.events.push(Event::Told(crate::scripts::ALL, "You can attack now!", 0));
        }
        if self.rules.victory.is_empty() {
            return;
        }
        if std::mem::take(&mut self.race.is_unchecked) {
            self.check_last();
        }
        let mut vital = std::mem::take(&mut self.race.vital);
        for condition in &mut vital {
            let mut has = vec![false; self.players.len()];
            for object in self.objects.iter().flatten() {
                if !has[object.owner as usize] && (condition.sites_count || object.foundation.is_none()) && condition.classes.matches(&object.kind.classes) {
                    has[object.owner as usize] = true;
                }
            }
            for player in self.active() {
                let p = player as usize;
                if condition.had[p] && !has[p] {
                    self.defeat(player, condition.reason.0);
                }
                condition.had[p] |= has[p];
            }
        }
        self.race.vital = vital;
        for player in self.active() {
            if let Some(Some(hero)) = self.race.heroes.get(player as usize).copied() && self.object(hero).is_none_or(|o| o.owner != player) {
                self.defeat(player, "lost hero");
            }
        }
        self.watch_wonders();
        self.watch_relics();
    }

    pub fn defeat(&mut self, player: u8, reason: &'static str) {
        if !self.is_active(player) {
            return;
        }
        self.players[player as usize].state = State::Defeated;
        let heir = self.heir(player);
        let soldier = self.kinds.words.find("Soldier");
        for id in self.ids() {
            let Some(object) = self.object(id).filter(|o| o.owner == player) else { continue };
            let goes_over = object.kind.motion.is_some() && soldier.is_some_and(|s| object.kind.is(s));
            self.set_owner(id, heir.filter(|_| goes_over).unwrap_or(GAIA));
        }
        // What the player had already captured of other buildings is not lost either.
        for points in self.objects.iter_mut().flatten().map(|o| &mut o.fight.points).filter(|p| !p.is_empty()) {
            let rest = std::mem::take(&mut points[player as usize]);
            points[GAIA as usize] += rest;
        }
        self.events.push(Event::Defeated(player, reason));
        self.share_population();
        self.check_last();
    }

    /// The ally who gets the soldiers of a defeated player: the one with the fewest people.
    fn heir(&self, player: u8) -> Option<u8> {
        let allies = self.active().into_iter().filter(|p| *p != player && self.is_mutual_ally(*p, player));
        allies.min_by_key(|p| (self.players[*p as usize].population, *p)).filter(|_| self.rules.survivors)
    }

    /// Whether all players left belong together.
    pub(crate) fn check_last(&mut self) {
        let left = self.active();
        let Some(&first) = left.first() else { return };
        let together = left.iter().all(|p| *p == first || self.is_mutual_ally(*p, first));
        if self.rules.victory.is_empty() || self.race.is_unchecked || !together {
            return;
        }
        if self.rules.allied_victory || left.len() == 1 {
            self.win(&left, "last player alive");
        } else {
            self.events.push(Event::Told(crate::scripts::ALL, "Last remaining player wins.", 0));
        }
    }

    /// The player has done everything that there was to learn.
    pub(crate) fn finish_tutorial(&mut self, player: u8) {
        self.let_win(player, "tutorial completed");
    }

    /// A player and all allies win.
    pub(crate) fn let_win(&mut self, player: u8, reason: &'static str) {
        if self.is_active(player) {
            let winners: Vec<u8> = self.friends(player).into_iter().filter(|p| self.is_active(*p)).collect();
            self.win(&winners, reason);
        }
    }

    fn win(&mut self, players: &[u8], reason: &'static str) {
        for &player in players {
            self.players[player as usize].state = State::Won;
            self.sight.eyes[player as usize].all = true;
        }
        self.events.push(Event::Won(players.to_vec(), reason));
        for loser in self.active() {
            self.players[loser as usize].state = State::Defeated;
            for id in self.ids() {
                if self.object(id).is_some_and(|o| o.owner == loser) {
                    self.set_owner(id, GAIA);
                }
            }
            self.events.push(Event::Defeated(loser, reason));
        }
        self.race.wonders.clear();
        self.race.relic_countdown = None;
    }

    /// A player and everybody who would win together with them, whether they are still there or not.
    fn friends(&self, player: u8) -> Vec<u8> {
        let others = (1..self.players.len() as u8).filter(|p| *p != player && self.rules.allied_victory && self.is_mutual_ally(*p, player));
        std::iter::once(player).chain(others).collect()
    }

    fn standing_wonders(&self) -> Vec<(Id, u8)> {
        let Some(class) = self.kinds.words.find("Wonder") else { return Vec::new() };
        self.objects.iter().flatten().filter(|o| o.foundation.is_none() && o.kind.is(class)).map(|o| (o.id, o.owner)).collect()
    }

    fn watch_wonders(&mut self) {
        if !self.rules.victory.contains(&Victory::Wonder) || self.players.iter().any(|p| p.state == State::Won) {
            return;
        }
        let standing = self.standing_wonders();
        let before = std::mem::replace(&mut self.race.wonder_owners, standing.iter().copied().collect());
        self.race.wonders.retain(|id, _| standing.iter().any(|(s, _)| s == id));
        for (id, owner) in standing {
            let is_new = before.get(&id) != Some(&owner);
            let players = self.friends(owner);
            // The time starts again when the owner or their alliances change.
            if is_new && owner == GAIA {
                self.race.wonders.remove(&id);
            } else if is_new || self.race.wonders.get(&id).is_some_and(|c| c.players != players) {
                let ends = self.time + u64::from(self.rules.wonder_seconds) * 1_000_000;
                self.race.wonders.insert(id, Countdown { players, ends });
            }
            if self.race.wonders.get(&id).is_some_and(|c| c.ends <= self.time) {
                self.let_win(owner, "wonder victory");
                return;
            }
        }
    }

    fn watch_relics(&mut self) {
        if !self.rules.victory.contains(&Victory::CaptureTheRelic) || self.race.relics.is_empty() {
            return;
        }
        let relics: Vec<Id> = self.race.relics.iter().copied().filter(|r| self.object(*r).is_some()).collect();
        self.race.relics = relics;
        let owners: Vec<u8> = self.race.relics.iter().map(|r| self.object(*r).unwrap().owner).collect();
        let Some(&first) = owners.first() else { return };
        let all_taken = owners.iter().all(|o| *o != GAIA);
        let players: Vec<u8> = if !all_taken {
            Vec::new()
        } else if self.rules.allied_victory {
            self.active().into_iter().filter(|p| owners.iter().all(|o| o == p || self.is_mutual_ally(*p, *o))).collect()
        } else {
            vec![first]
        };
        if players.is_empty() || owners.iter().any(|o| !players.contains(o)) {
            self.race.relic_countdown = None;
            return;
        }
        let ends = self.time + u64::from(self.rules.relic_seconds) * 1_000_000;
        if self.race.relic_countdown.as_ref().is_none_or(|c| c.players != players) {
            self.race.relic_countdown = Some(Countdown { players, ends });
        } else if self.race.relic_countdown.as_ref().is_some_and(|c| c.ends <= self.time) {
            self.win(&players, "Capture the Relic");
        }
    }

    /// Give every player a random hero of their people.
    fn place_heroes(&mut self) {
        self.race.heroes = vec![None; self.players.len()];
        for player in 1..self.players.len() as u8 {
            let civ = self.players[player as usize].civ.clone();
            let mut heroes = self.kinds.names(&format!("units/{civ}"));
            heroes.retain(|n| self.kinds.has_class(n, "Hero"));
            let [center, structure, ship] = ["CivilCentre", "Structure", "Ship"].map(|c| self.kinds.words.number(c));
            let mut places: Vec<(u8, Id)> = self.objects.iter().flatten().filter(|o| o.owner == player && o.inside.is_none()).map(|o| (if o.kind.is(center) { 0 } else if o.kind.is(structure) { 1 } else if o.kind.is(ship) { SHIP } else { OTHER }, o.id)).collect();
            places.sort_unstable();
            if let Some(&(SHIP, ship)) = places.first() && !self.rules.regicide_garrison {
                // This hero may not go on board, so the closest land has to do.
                let ship = self.body(ship).unwrap().position;
                places = self.places_on_land().into_iter().map(|id| (OTHER, id)).collect();
                places.sort_by_key(|(_, id)| ((self.body(*id).unwrap().position - ship).square(), *id));
            }
            while !heroes.is_empty() && self.race.heroes[player as usize].is_none() {
                let at = self.random.whole(0, heroes.len() as u32 - 1) as usize;
                let name = heroes.swap_remove(at);
                let name = if self.rules.regicide_garrison { name } else { format!("ungarrisonable|{name}") };
                let hero = places.iter().find_map(|&(sort, place)| if sort == SHIP { self.spawn_inside(place, &name, 1).pop() } else { self.spawn_beside(place, &name, player) });
                self.race.heroes[player as usize] = hero;
            }
        }
    }


    /// Put a unit next to an object.
    pub fn spawn_beside(&mut self, source: Id, name: &str, owner: u8) -> Option<Id> {
        let kind = self.kinds.of(name, owner, &[]).ok()?;
        let place = self.free_place_beside(source, &kind, None)?;
        self.add(name, owner, place, Fixed::ZERO).ok()
    }

    /// Things of nature on dry land, if possible outside of all territories. New units can start beside them.
    fn places_on_land(&self) -> Vec<Id> {
        let all: Vec<(Id, Vec2)> = self.objects.iter().flatten().filter(|o| o.owner == GAIA).filter_map(|o| Some((o.id, self.body(o.id)?.position))).filter(|(_, at)| self.ground.height(*at) > self.ground.water()).collect();
        let neutral: Vec<Id> = all.iter().filter(|(_, at)| self.territories.owner(*at) == GAIA).map(|a| a.0).collect();
        if neutral.is_empty() { all.into_iter().map(|a| a.0).collect() } else { neutral }
    }

    fn place_relics(&mut self) {
        let mut names: Vec<String> = self.kinds.folders("units").into_iter().flat_map(|f| self.kinds.names(&format!("units/{f}"))).collect();
        names.retain(|n| self.kinds.has_class(n, "Relic"));
        let places = self.places_on_land();
        for _ in 0..self.rules.relic_count {
            if names.is_empty() || places.is_empty() {
                return;
            }
            let at = self.random.whole(0, names.len() as u32 - 1) as usize;
            let name = names.swap_remove(at);
            for _ in 0..20 {
                let place = places[self.random.whole(0, places.len() as u32 - 1) as usize];
                if let Some(relic) = self.spawn_beside(place, &name, GAIA) {
                    self.race.relics.push(relic);
                    break;
                }
            }
        }
    }
}
