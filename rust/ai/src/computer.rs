//! One computer opponent: everything it knows and plans, and when it does what.
use crate::attacks::Attacks;
use crate::bases::Bases;
use crate::builders::Builders;
use crate::chat::Message;
use crate::common::{Common, News, Request};
use crate::config::{Config, Difficulty};
use crate::defense::Defense;
use crate::dice::Dice;
use crate::diplomacy::Diplomacy;
use crate::emergency::Emergency;
use crate::game::Game;
use crate::garrisons::Garrisons;
use crate::headquarters::Headquarters;
use crate::naval::Naval;
use crate::notes::Notes;
use crate::place::Place;
use crate::plans::{Amounts, Wishes};
use crate::queues::Queues;
use crate::trade::Trade;
use crate::victory::VictoryPlans;
use serde::{Deserialize, Serialize};
use sim::commands::Command;
use sim::kinds::Library;
use sim::obstacles::Id;
use sim::town::Job;
use sim::world::World;
use std::cell::RefCell;
use std::collections::BTreeMap;

/// An order to train units that a building has not finished yet.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Training {
    pub building: Id,
    /// Number of the order in the building, as soon as it is there.
    pub number: Option<u32>,
    pub kind: String,
    /// How many are still missing.
    pub count: i32,
    pub wishes: Wishes,
    since: f64,
}

/// A building site that was ordered but does not exist yet.
#[derive(Clone, Debug, Serialize, Deserialize)]
struct Site {
    kind: String,
    place: Place,
    wishes: Wishes,
    since: f64,
}

/// Seconds after which an order that had no effect is forgotten.
const PATIENCE: f64 = 10.0;

/// Values that are computed at most once each time the computer opponent thinks.
#[derive(Default)]
pub struct Cache {
    pub wanted_rates: Option<Amounts>,
    /// Only one building is started at a time.
    pub has_built: bool,
    pub population: Option<i32>,
    /// Buildings of enemies that shoot, with place and range.
    pub shooters: Option<Vec<(Place, f64)>>,
    /// Attackers of the own army around buildings.
    pub attackers_around: BTreeMap<Id, usize>,
}

#[derive(Serialize, Deserialize)]
pub struct Computer {
    pub me: u8,
    pub config: Config,
    pub dice: Dice,
    /// Names of the phases of the own people, the first is the one at the start.
    pub phases: Vec<String>,
    can_play: bool,
    turn: u32,
    /// How often it has thought.
    pub played: u32,
    /// Number of the first news that it has not heard yet.
    pub heard: u64,
    pub notes: Notes,
    pub queues: Queues,
    pub trainings: Vec<Training>,
    sites: Vec<Site>,
    pub builders: Builders,
    pub hq: Headquarters,
    pub bases: Bases,
    pub attacks: Attacks,
    pub defense: Defense,
    pub naval: Naval,
    pub garrisons: Garrisons,
    pub trade: Trade,
    pub diplomacy: Diplomacy,
    pub victory: VictoryPlans,
    pub emergency: Emergency,
    #[serde(skip)]
    pub cache: Cache,
    #[serde(skip)]
    library: Library,
    /// What it orders now, and what it asks the other computer opponents for.
    pub orders: Vec<Command>,
    pub requests: Vec<Request>,
    /// What it says now.
    #[serde(skip)]
    pub messages: Vec<Message>,
}

impl Computer {
    pub fn new(world: &World, common: &Common, me: u8, difficulty: Difficulty, behaviour: &str, seed: u64) -> Self {
        let library = RefCell::new(Library::default());
        let game = Game::new(world, common, &library, me);
        let mut dice = Dice(seed);
        let config = Config::new(&game, difficulty, behaviour, &mut dice);
        let mut computer = Self {
            me,
            queues: Queues::new(&config),
            hq: Headquarters::new(&config),
            attacks: Attacks::default(),
            defense: Defense::default(),
            diplomacy: Diplomacy::new(&mut dice),
            config,
            dice,
            phases: phases(&game),
            can_play: true,
            turn: 0,
            played: 0,
            heard: common.next(),
            notes: Notes::default(),
            trainings: Vec::new(),
            sites: Vec::new(),
            builders: Builders::default(),
            bases: Bases::default(),
            naval: Naval::default(),
            garrisons: Garrisons::default(),
            trade: Trade::default(),
            victory: VictoryPlans::default(),
            emergency: Emergency::default(),
            cache: Cache::default(),
            library: Library::default(),
            orders: Vec::new(),
            messages: Vec::new(),
            requests: Vec::new(),
        };
        computer.can_play = computer.analyse(&game);
        computer.library = library.into_inner();
        computer
    }

    /// Called every turn. It thinks only every eighth time, and not all at once.
    pub fn think(&mut self, world: &World, common: &Common) {
        if world.players[self.me as usize].state != sim::players::State::Active {
            self.heard = common.next();
            return;
        }
        let library = RefCell::new(std::mem::take(&mut self.library));
        let game = Game::new(world, common, &library, self.me);
        self.follow_trainings(&game);
        if self.played == 0 || (self.turn + u32::from(self.me)) % 8 == 5 {
            self.played += 1;
            if self.can_play {
                self.play(&game);
            }
            self.heard = common.next();
        }
        self.turn += 1;
        self.library = library.into_inner();
    }

    fn play(&mut self, g: &Game) {
        let news: Vec<&News> = g.common.news.iter().skip((self.heard - g.common.first) as usize).collect();
        self.recognise(g, &news);
        self.update_headquarters(g, &news);
        self.update_queues(g);
        for item in news {
            if let News::Gone(gone) = item {
                self.notes.forget(gone.id);
            }
        }
    }

    /// Current phase, starting with 1.
    pub fn phase(&self, g: &Game) -> usize {
        self.phases.iter().rposition(|p| g.player().researched.contains(p)).map_or(0, |at| at + 1)
    }

    pub fn is_researching_phase(&self, g: &Game, phase: usize) -> bool {
        self.phases.get(phase - 1).is_some_and(|name| g.player().in_progress.contains(name))
    }

    pub fn explain(&self) -> String {
        let (resources, plans) = (|a: Amounts| a.map(|v| v.round() as i32), self.queues.explain());
        let rates = self.cache.wanted_rates.map(|r| r.map(|v| (v * 10.0).round() / 10.0));
        let saved = resources(self.queues.accounts());
        format!("{}: saved {saved:?}, wanted rates {rates:?}\n{plans}{}{}{}", self.me, self.attacks.explain(), self.defense.explain(), self.builders.explain())
    }

    // Own orders

    pub fn train(&mut self, g: &Game, building: Id, kind: String, count: i32, wishes: Wishes) {
        self.orders.push(Command::Train { ids: vec![building], kind: kind.clone(), count, front: false });
        self.trainings.push(Training { building, number: None, kind, count, wishes, since: g.now });
    }

    pub fn put_up_site(&mut self, g: &Game, by: Id, kind: &str, place: Place, angle: sim::fixed::Fixed, wishes: Wishes) {
        self.orders.push(Command::Site { by, kind: kind.to_owned(), place: place.exact(), angle });
        self.sites.push(Site { kind: kind.to_owned(), place, wishes, since: g.now });
    }

    /// What a batch of units in the queue of a building is meant for.
    pub fn training(&self, building: Id, number: u32) -> Option<&Training> {
        self.trainings.iter().find(|t| t.building == building && t.number == Some(number))
    }

    /// Find the own orders in the queues of the buildings.
    fn follow_trainings(&mut self, g: &Game) {
        if self.trainings.iter().all(|t| t.number.is_some()) {
            return;
        }
        for at in 0..self.trainings.len() {
            let training = &self.trainings[at];
            if training.number.is_some() {
                continue;
            }
            let Some(building) = g.object(training.building) else { continue };
            let is_taken = |number| self.trainings.iter().any(|t| t.building == training.building && t.number == Some(number));
            let number = building.production.queue.iter().find(|b| matches!(&b.job, Job::Units(kind, count) if kind.name == training.kind && *count == training.count) && !is_taken(b.number)).map(|b| b.number);
            self.trainings[at].number = number;
        }
        self.trainings.retain(|t| t.number.is_some() || g.now - t.since < PATIENCE);
    }

    /// Note down what new units and building sites are meant for.
    fn recognise(&mut self, g: &Game, news: &[&News]) {
        for item in news {
            match item {
                News::Created(id) => {
                    let Some(object) = g.object(*id).filter(|o| g.is_mine(o) && o.foundation.is_some()) else { continue };
                    let Some(place) = g.at(object) else { continue };
                    let Some(at) = self.sites.iter().position(|s| s.kind == object.kind.name && s.place.square(place) < 1.0) else { continue };
                    let wishes = self.sites.remove(at).wishes;
                    let note = self.notes.edit(*id);
                    (note.base, note.sea, note.is_urgent) = (wishes.base, wishes.sea, wishes.is_urgent);
                }
                News::Trained { building, number, unit } => {
                    let Some(at) = self.trainings.iter().position(|t| t.building == *building && t.number == Some(*number)) else { continue };
                    let training = &mut self.trainings[at];
                    training.count -= 1;
                    let wishes = training.wishes.clone();
                    let note = self.notes.edit(*unit);
                    (note.role, note.plan, note.shelter, note.sea, note.squad) = (wishes.role, wishes.plan, wishes.shelter, wishes.sea, wishes.squad);
                    note.base = wishes.base;
                }
                _ => {}
            }
        }
        self.sites.retain(|s| g.now - s.since < PATIENCE);
        self.trainings.retain(|t| {
            let is_waiting = |number| g.object(t.building).is_some_and(|b| b.production.queue.iter().any(|b| b.number == number));
            t.count > 0 && t.number.is_none_or(is_waiting)
        });
    }
}

/// Phases that can be reached from the civic centre of the own people, in order.
fn phases(g: &Game) -> Vec<String> {
    let all = &g.world.kinds.technologies;
    let Some(center) = g.kind(&g.name("structures/{civ}/civil_centre")) else { return Vec::new() };
    let names = center.researcher.iter().flat_map(|r| &r.technologies).map(|name| {
        let own = g.name(name);
        if all.contains_key(&own) { own } else { name.replace("{civ}", "generic") }
    });
    let mut left: Vec<String> = names.filter(|name| name.starts_with("phase") && all.get(name).is_some_and(|t| t.requirement.is_met(&g.player().civ, &|_| true))).collect();
    let mut phases = Vec::new();
    while !left.is_empty() {
        let first = left.iter().position(|name| all[name].supersedes.as_ref().is_none_or(|older| !left.contains(older))).unwrap_or(0);
        let name = left.remove(first);
        if phases.is_empty() {
            phases.extend(all[&name].supersedes.clone());
        }
        phases.push(name);
    }
    phases
}
