//! What single maps do beyond the usual rules: tutorials, waves of attackers, rising floods. Every script is a state of its own,
//! hears everything that happened in a turn and is saved with the world.
mod gauls;
pub mod lessons;
mod napata;
mod nature;
mod small;
mod survival;
pub mod trials;
mod troops;
pub mod tutorial;

use crate::fixed::Vec2;
use crate::kind::Kind;
use crate::obstacles::Id;
use crate::save::Lasting;
use crate::setup::Settings;
use crate::world::{Event, Object, World};
use gauls::Gauls;
use napata::Napata;
use nature::{Flood, Rain, Wolves};
use serde::{Deserialize, Serialize};
use small::{Intruders, Treasures};
use std::collections::BTreeSet;
use survival::Survival;
use trials::{Trial, Trials};
use tutorial::{Course, Tutorial};

/// Everybody, in notes and messages.
pub const ALL: u8 = 0;

/// What a player has ordered, as far as scripts care.
#[derive(Clone, Debug, PartialEq)]
pub enum Ordered {
    Gather(Id),
    Repair(Id),
    /// A new building of this kind was put up.
    Construct(String),
    /// New people shall gather from this, or build it.
    RallyToGather(Id),
    RallyToRepair(Id),
    NoRally,
    /// The player has read a lesson.
    Ready,
    Other,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub enum Script {
    Tutorial(Tutorial),
    Survival(Survival),
    Gauls(Gauls),
    Napata(Napata),
    Flood(Flood),
    Rain(Rain),
    Wolves(Wolves),
    Treasures(Treasures),
    Intruders(Intruders),
    Trials(Trials),
}

/// Words with a clock that runs down, such as "The first wave will start in %(time)s!".
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Notice {
    pub text: Lasting,
    /// Microseconds since the beginning of the match.
    pub until: u64,
    /// Only those who watch may know.
    pub secret: bool,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Scripts {
    /// Names of scripts that have not begun.
    waiting: Vec<String>,
    pub running: Vec<Script>,
    /// Places that scripts of the map refer to: name, player and place.
    pub points: Vec<(String, u8, Vec2)>,
    /// Ways for the camera and how many microseconds they take.
    pub flights: Vec<(String, u64)>,
    /// Until when a flight lasts, and who saw everything before it.
    flying: Option<(u64, Vec<bool>)>,
    pub notices: Vec<Notice>,
    /// People who take part in a rite as long as they have nothing else to do.
    pub rites: BTreeSet<Id>,
}

impl Scripts {
    /// The scripts that a map asks for, by the names of their files in the original.
    pub fn new(settings: &Settings) -> Self {
        let waiting = settings.trigger_scripts.iter().filter_map(|path| Some(path.rsplit('/').next()?.trim_end_matches(".js").trim_end_matches("_triggers").to_owned())).collect();
        Self { waiting, ..Self::default() }
    }

    pub fn tutorial(&self) -> Option<&Tutorial> {
        self.running.iter().find_map(|s| if let Script::Tutorial(t) = s { Some(t) } else { None })
    }

    /// Places of trigger points with this letter and the players they belong to.
    pub(crate) fn points_of(&self, letter: &str) -> Vec<(u8, Vec2)> {
        self.points.iter().filter(|p| p.0.strip_prefix("trigger/trigger_point_") == Some(letter)).map(|p| (p.1, p.2)).collect()
    }

    fn places_of(&self, letter: &str) -> Vec<Vec2> {
        self.points_of(letter).into_iter().map(|p| p.1).collect()
    }
}

/// Minutes as microseconds.
fn minutes(count: f64) -> u64 {
    (count.max(0.0) * 60e6) as u64
}

impl World {
    pub(crate) fn begin_scripts(&mut self, settings: &Settings) {
        let difficulty = f64::from(settings.trigger_difficulty.unwrap_or(3));
        if let Some(name) = &settings.opening {
            self.begin_flight(name);
        }
        for name in std::mem::take(&mut self.scripts.waiting) {
            let script = match name.as_str() {
                "introductory_tutorial" => Script::Tutorial(Tutorial::new(Course::Introduction)),
                "starting_economy_walkthrough" => Script::Tutorial(Tutorial::new(Course::Economy)),
                "survivalofthefittest" => Script::Survival(Survival::new(self)),
                "danubius" => Script::Gauls(Gauls::new(self)),
                "jebel_barkal" => Script::Napata(Napata::new(self, difficulty)),
                "flood" => match Flood::new(self, settings.water_level.as_deref()) {
                    Some(flood) => Script::Flood(flood),
                    None => continue,
                },
                "extinct_volcano" => Script::Rain(Rain::new(self, settings.sea_level_rise_time)),
                "polar_sea" => Script::Wolves(Wolves::new(self)),
                "treasure_islands" => Script::Treasures(Treasures::default()),
                "gallic_fields_3p" => Script::Intruders(Intruders::default()),
                "elephantine" => {
                    small::guard_elephantine(self);
                    continue;
                }
                "death_canyon_invasion_force" => {
                    small::forbid_building(self);
                    continue;
                }
                "wall_demo" => {
                    self.sight.eyes.iter_mut().for_each(|e| e.all = true);
                    continue;
                }
                "unit_dancing_test" => Script::Trials(Trials::new(Trial::Dancing, self)),
                "unit_chasing_test" => Script::Trials(Trials::new(Trial::Chasing, self)),
                "unit_pushing_test" => Script::Trials(Trials::new(Trial::Pushing, self)),
                "unit_motion_integration_test" => Script::Trials(Trials::new(Trial::Motion, self)),
                "pickup_test_map" => Script::Trials(Trials::new(Trial::Pickup, self)),
                "units_demo" => Script::Trials(Trials::new(Trial::Everything, self)),
                "triggers_demo" => Script::Trials(Trials::new(Trial::Triggers, self)),
                "cinema_demo" => Script::Trials(Trials::new(Trial::Flight, self)),
                _ => continue,
            };
            self.scripts.running.push(script);
        }
    }

    pub(crate) fn run_scripts(&mut self) {
        let time = self.time;
        self.scripts.notices.retain(|n| n.until > time);
        if let Some((_, before)) = self.scripts.flying.take_if(|(until, _)| time >= *until) {
            self.sight.eyes.iter_mut().zip(before).for_each(|(eye, all)| eye.all = all);
        }
        if self.scripts.running.is_empty() {
            return;
        }
        let mut running = std::mem::take(&mut self.scripts.running);
        let events = self.events.clone();
        for script in &mut running {
            match script {
                Script::Tutorial(tutorial) => tutorial.step(self, &events),
                Script::Survival(survival) => survival.step(self),
                Script::Gauls(gauls) => gauls.step(self),
                Script::Napata(napata) => napata.step(self),
                Script::Flood(flood) => flood.step(self),
                Script::Rain(rain) => rain.step(self),
                Script::Wolves(wolves) => wolves.step(self),
                Script::Treasures(treasures) => treasures.step(self, &events),
                Script::Intruders(intruders) => intruders.step(self),
                Script::Trials(trials) => trials.step(self, &events),
            }
        }
        self.scripts.running = running;
        if !self.scripts.rites.is_empty() {
            let rites = std::mem::take(&mut self.scripts.rites);
            self.scripts.rites = rites.into_iter().filter(|id| self.object(*id).is_some_and(|o| o.owner == crate::world::GAIA)).collect();
        }
    }

    /// Show everybody a flight over the map, during which nothing is hidden.
    pub(crate) fn begin_flight(&mut self, name: &str) {
        let Some((name, length)) = self.scripts.flights.iter().find(|f| f.0 == name).cloned() else { return };
        self.events.push(Event::Flight(name));
        if self.scripts.flying.is_none() {
            self.scripts.flying = Some((self.time + length, self.sight.eyes.iter().map(|e| e.all).collect()));
            self.sight.eyes.iter_mut().for_each(|e| e.all = true);
        }
    }

    fn minutes(&self) -> f64 {
        self.time as f64 / 60e6
    }

    fn announce(&mut self, text: &'static str, delay: u64, secret: bool) {
        self.scripts.notices.push(Notice { text: Lasting(text), until: self.time + delay, secret });
    }

    // Questions that many scripts ask

    pub fn is_of_class(&self, kind: &Kind, class: &str) -> bool {
        self.kinds.words.find(class).is_some_and(|c| kind.is(c))
    }

    pub fn has_class(&self, id: Id, class: &str) -> bool {
        self.object(id).is_some_and(|o| self.is_of_class(&o.kind, class))
    }

    /// Everything of a player that belongs to a class.
    pub fn of_player(&self, player: u8, class: &str) -> Vec<Id> {
        let Some(class) = self.kinds.words.find(class) else { return Vec::new() };
        self.objects.iter().flatten().filter(|o| o.owner == player && o.kind.is(class)).map(|o| o.id).collect()
    }

    /// The sort of a resource like `wood` and `tree`.
    pub fn stock_of(&self, id: Id) -> Option<(u8, &str)> {
        let good = self.object(id).and_then(|o: &Object| o.kind.supply.as_ref())?.good;
        Some((good.resource, self.kinds.words.text(good.detail)))
    }

    /// Researched, being researched or in a queue.
    pub fn deals_with(&self, player: u8, technology: &str) -> bool {
        let player = &self.players[player as usize];
        player.researched.contains(technology) || player.in_progress.contains(technology)
    }

    pub(crate) fn note_order(&mut self, player: u8, ordered: Ordered) {
        if !self.scripts.running.is_empty() {
            self.events.push(Event::Ordered(player, ordered));
        }
    }
}
