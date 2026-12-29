//! Lessons for beginners: each waits until the player has done what it explains.
use super::Ordered;
use super::lessons::{self, Line};
use crate::commands::{Command, Duty, Hunt};
use crate::fixed::Fixed;
use crate::obstacles::Id;
use crate::save::Lasting;
use crate::world::{Event, World};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;

const PLAYER: u8 = 1;
const ENEMY: u8 = 2;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Course {
    Introduction,
    Economy,
}

impl Course {
    fn lessons(self) -> &'static [&'static [Line]] {
        match self {
            Self::Introduction => &lessons::INTRODUCTION,
            Self::Economy => &lessons::ECONOMY,
        }
    }
}

/// What a lesson remembers while it waits.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct Memory {
    trained: bool,
    first: bool,
    second: bool,
    count: i32,
    sites: BTreeSet<Id>,
    attackers: Vec<Id>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Tutorial {
    course: Course,
    /// Number of the lesson on show, and whether it has begun.
    at: usize,
    begun: bool,
    /// The player has to say that the lesson was read.
    pub asks: bool,
    warning: Option<Lasting>,
    memory: Memory,
    /// Rises with everything that is shown.
    pub version: u32,
}

enum Outcome {
    Wait,
    Done,
    Warn(&'static str),
}

use Outcome::{Done, Wait, Warn};

fn when(done: bool) -> Outcome {
    if done { Done } else { Wait }
}

const FORGOT: &str = "Do not forget to press the batch training hotkey while clicking to produce multiple units.";
const FORGOT_TOO: &str = "Do not forget to hold the hotkey while clicking to train several units.";

impl Tutorial {
    pub fn new(course: Course) -> Self {
        Self { course, at: 0, begun: false, asks: false, warning: None, memory: Memory::default(), version: 0 }
    }

    /// All texts so far, those of every lesson together.
    pub fn texts(&self) -> &'static [&'static [Line]] {
        &self.course.lessons()[..if self.begun { self.at + 1 } else { 0 }]
    }

    pub fn warning(&self) -> Option<&'static str> {
        self.warning.map(|w| w.0)
    }

    pub fn is_last(&self) -> bool {
        self.at + 1 == self.course.lessons().len()
    }

    pub fn step(&mut self, world: &mut World, events: &[Event]) {
        if !self.begun {
            self.begin(world);
        }
        for event in events {
            if self.is_last() {
                return;
            }
            if self.asks && matches!(event, Event::Ordered(PLAYER, Ordered::Ready)) {
                self.go_on(world);
                continue;
            }
            let outcome = match self.course {
                Course::Introduction => self.introduction(world, event),
                Course::Economy => self.economy(world, event),
            };
            match outcome {
                Wait => {}
                Done => self.go_on(world),
                Warn(text) => {
                    self.warning = Some(Lasting(text));
                    self.version += 1;
                }
            }
        }
    }

    fn go_on(&mut self, world: &mut World) {
        self.at += 1;
        self.begin(world);
    }

    fn begin(&mut self, world: &mut World) {
        self.begun = true;
        self.warning = None;
        self.version += 1;
        let memory = &mut self.memory;
        (memory.first, memory.second) = (false, false);
        let (reads_only, done) = match self.course {
            Course::Introduction => {
                if self.at == 6 {
                    memory.trained = false;
                } else if self.at == 24 {
                    memory.count = 0;
                } else if self.at == 26 {
                    world.finish_tutorial(PLAYER);
                }
                (self.at == 0, match self.at {
                    13 => world.deals_with(PLAYER, "phase_town_generic"),
                    14 => world.players[PLAYER as usize].researched.contains("phase_town_generic"),
                    22 | 23 => world.deals_with(PLAYER, "phase_city_generic"),
                    _ => false,
                })
            }
            Course::Economy => {
                match self.at {
                    14 => memory.trained = false,
                    17 => {
                        memory.sites.clear();
                        memory.count = 0;
                    }
                    24 => memory.count = 0,
                    _ => {}
                }
                (matches!(self.at, 0..=4 | 16 | 18 | 29), match self.at {
                    15 => memory.trained,
                    20 => memory.sites.is_empty(),
                    25 => world.deals_with(PLAYER, "gather_wicker_baskets") || world.deals_with(PLAYER, "gather_farming_plows"),
                    28 => world.deals_with(PLAYER, "phase_town_athen"),
                    _ => false,
                })
            }
        };
        self.asks = (reads_only || done) && !self.is_last();
    }

    /// Units of a certain kind, several at once or (with `single`) one by one. Whatever else was ordered is taken back.
    fn wants_batch(world: &mut World, event: &Event, wanted: &str, single: bool, forgot: &'static str, other: &'static str) -> Outcome {
        let Event::Queued { building, player: PLAYER, units: Some((kind, count)), .. } = event else { return Wait };
        if kind.name == wanted && (*count == 1) == single {
            return Done;
        }
        world.clear_production(*building);
        Warn(if (*count == 1) != single { forgot } else { other })
    }

    fn introduction(&mut self, world: &mut World, event: &Event) -> Outcome {
        let memory = &mut self.memory;
        let sends_builders = |world: &World, class: &str| matches!(event, Event::Ordered(PLAYER, Ordered::Repair(site)) if world.has_class(*site, class));
        let gathers = |world: &World, sort: &str| matches!(event, Event::Ordered(PLAYER, Ordered::Gather(from)) if world.stock_of(*from).is_some_and(|s| s.1 == sort));
        let rallies = |world: &World, sort: &str| matches!(event, Event::Ordered(PLAYER, Ordered::RallyToGather(from)) if world.stock_of(*from).is_some_and(|s| s.1 == sort));
        let researches = |world: &World, class: &str| matches!(event, Event::Queued { building, player: PLAYER, technology: Some(_), .. } if world.has_class(*building, class));
        let finished_training = matches!(event, Event::Trained(unit) if world.object(*unit).is_some_and(|o| o.owner == PLAYER));
        match self.at {
            1 => when(gathers(world, "fruit")),
            2 => when(gathers(world, "tree")),
            3 => Self::wants_batch(world, event, "units/spart/infantry_spearman_b", false, FORGOT, "Click on the Hoplite icon."),
            4 | 10 => when(sends_builders(world, "House")),
            5 => when(sends_builders(world, "Storehouse")),
            6 => Self::wants_batch(world, event, "units/spart/infantry_javelineer_b", false, FORGOT, "Click on the Skirmisher icon."),
            7 => {
                memory.trained |= finished_training;
                when(sends_builders(world, "Farmstead"))
            }
            8 => {
                memory.trained |= finished_training;
                when(matches!(event, Event::Finished(id) if world.has_class(*id, "Farmstead")))
            }
            9 => {
                memory.trained |= finished_training;
                memory.first |= sends_builders(world, "Field");
                when(memory.first && memory.trained)
            }
            11 | 16 => {
                let (kind, icon, sort) = if self.at == 11 { ("units/spart/infantry_spearman_b", "Click on the Hoplite icon.", "tree") } else { ("units/spart/support_civilian", "Click on the Civilian icon.", "grain") };
                memory.first |= rallies(world, sort);
                match Self::wants_batch(world, event, kind, false, FORGOT, icon) {
                    Warn(text) => return Warn(text),
                    Done => memory.second = true,
                    Wait => {}
                }
                if self.at == 11 && matches!(event, Event::Ordered(PLAYER, _)) && !rallies(world, sort) {
                    return Warn("Select the Civic Center, then hover the cursor over the tree and right-click when you see your cursor change into a wood icon.");
                }
                when(memory.first && memory.second)
            }
            12 => when(sends_builders(world, "Barracks")),
            13 | 22 => when(researches(world, "CivilCentre")),
            14 => when(matches!(event, Event::Researched(PLAYER, name) if &**name == "phase_town_generic")),
            15 => when(sends_builders(world, "Outpost")),
            17 => when(sends_builders(world, "Tower")),
            18 => when(researches(world, "Forge")),
            19 => {
                if !matches!(event, Event::Researched(PLAYER, _)) {
                    return Wait;
                }
                memory.attackers = world.of_player(ENEMY, "CitizenSoldier");
                let aim = [world.of_player(PLAYER, "Tower"), world.of_player(PLAYER, "CivilCentre")].concat().into_iter().find_map(|id| world.place_in_world(id));
                if let Some(aim) = aim {
                    let hunt = Hunt { only: Some("Unit".to_owned()), ..Hunt::default() };
                    world.command(ENEMY, &Command::Units { ids: memory.attackers.clone(), duty: Duty::AttackWalk(aim, hunt), queued: false, front: false, formation: None });
                }
                Done
            }
            20 => when(matches!(event, Event::Removed(..) | Event::Died { .. }) && !memory.attackers.iter().any(|id| world.object(*id).is_some_and(|o| o.owner == ENEMY && o.health > Fixed::ZERO))),
            21 => {
                memory.first |= sends_builders(world, "Market");
                memory.second |= sends_builders(world, "Temple");
                when(memory.first && memory.second)
            }
            23 => when(matches!(event, Event::Researched(PLAYER, name) if &**name == "phase_city_generic")),
            24 => {
                if let Event::Queued { player: PLAYER, units: Some((kind, count)), .. } = event && kind.name == "units/spart/siege_ram" {
                    memory.count += count;
                }
                if memory.count < 2 {
                    return Wait;
                }
                // Beginners should be able to win.
                for id in world.of_player(ENEMY, "Champion").into_iter().skip(6) {
                    world.die(id, None);
                }
                Done
            }
            25 => when(match event {
                Event::Died { kind, owner: ENEMY, .. } | Event::Captured { kind, from: ENEMY, .. } => world.is_of_class(kind, "CivilCentre"),
                Event::Owned { id, from: ENEMY, .. } => world.has_class(*id, "CivilCentre"),
                _ => false,
            }),
            _ => Wait,
        }
    }

    fn economy(&mut self, world: &mut World, event: &Event) -> Outcome {
        let memory = &mut self.memory;
        let gathers = |world: &World, sort: &str| matches!(event, Event::Ordered(PLAYER, Ordered::Gather(from)) if world.stock_of(*from).is_some_and(|s| s.1 == sort));
        let constructs = |kind: &str| matches!(event, Event::Ordered(PLAYER, Ordered::Construct(name)) if name.strip_prefix("structures/athen/") == Some(kind));
        let researches = |world: &World, class: &str| matches!(event, Event::Queued { building, player: PLAYER, technology: Some(_), .. } if world.has_class(*building, class));
        let ordered = matches!(event, Event::Ordered(PLAYER, _));
        let finished_training = matches!(event, Event::Trained(unit) if world.object(*unit).is_some_and(|o| o.owner == PLAYER));
        if self.at >= 17 {
            match event {
                Event::Ordered(PLAYER, Ordered::Repair(site)) if self.at == 17 && world.has_class(*site, "House") && world.object(*site).is_some_and(|o| o.foundation.is_some()) && memory.sites.insert(*site) => memory.count += 1,
                Event::Finished(id) => { memory.sites.remove(id); }
                // Destroyed before it was ready.
                Event::Removed(id, _) if memory.sites.remove(id) => memory.count -= 1,
                _ => {}
            }
        }
        match self.at {
            5 => when(gathers(world, "fruit")),
            6 => when(gathers(world, "tree")),
            7 | 22 => when(gathers(world, "meat")),
            8 if matches!(event, Event::Ordered(PLAYER, Ordered::RallyToGather(from)) if world.stock_of(*from).is_some_and(|s| s.1 == "tree")) => Done,
            8 if ordered => Warn("Select the Civic Center, then hover the cursor over a tree and right-click when you see the cursor change into a wood icon."),
            9 => Self::wants_batch(world, event, "units/athen/infantry_spearman_b", false, FORGOT_TOO, "The second icon represents the Hoplites."),
            10 => when(finished_training),
            11 => when(constructs("storehouse")),
            12 => when(matches!(event, Event::Finished(id) if world.object(*id).is_some_and(|o| o.owner == PLAYER && o.kind.dropsite.as_ref().is_some_and(|d| d.accepts[1])))),
            13 => {
                memory.trained |= finished_training;
                when(matches!(event, Event::Ordered(PLAYER, Ordered::NoRally)))
            }
            14 => Self::wants_batch(world, event, "units/athen/support_civilian", false, "Do not forget to hold the hotkey and click to train several units.", "The first icon represents the Civilians."),
            15 => when(finished_training),
            17 => when(memory.count > 1),
            19 => when(constructs("farmstead")),
            20 => when(memory.sites.is_empty()),
            21 => when(constructs("field")),
            23 => match event {
                Event::Ordered(PLAYER, Ordered::RallyToRepair(site)) if world.has_class(*site, "Field") => Done,
                Event::Ordered(PLAYER, Ordered::RallyToGather(from)) if world.stock_of(*from).is_some_and(|s| s.1 == "grain") => Done,
                Event::Ordered(PLAYER, _) => Warn("Select the Civic Center and right-click on the Field."),
                _ => Wait,
            },
            24 => match Self::wants_batch(world, event, "units/athen/support_civilian", true, "Click without holding a hotkey to train a single unit.", "Click on the Civilian icon.") {
                Done => {
                    memory.count += 1;
                    when(memory.count == 3)
                }
                other => other,
            },
            25 => when(researches(world, "Farmstead")),
            26 => when(constructs("barracks")),
            27 => when(matches!(event, Event::Finished(id) if world.has_class(*id, "Barracks"))),
            28 => when(researches(world, "CivilCentre")),
            30 => {
                if let Event::Ordered(PLAYER, Ordered::Gather(from)) = event {
                    match world.stock_of(*from) {
                        Some((2, _)) => memory.first = true,
                        Some((3, _)) => memory.second = true,
                        _ => {}
                    }
                }
                when(memory.first && memory.second && world.deals_with(PLAYER, "phase_town_athen"))
            }
            _ => Wait,
        }
    }
}
