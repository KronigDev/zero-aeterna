//! The big decisions: how many workers there should be, what is built when, and in what order everything is thought through.
use crate::classes::Class;
use crate::common::News;
use crate::computer::Computer;
use crate::config::{Config, Difficulty};
use crate::facts::{bonus, can_attack, can_capture, capture_strength, strength};
use crate::game::{Activity, Game, attack, cost, has_arrows, people, target, units_in};
use crate::notes::{FREE, Role, Shelter, Subrole};
use crate::place::{Place, number};
use crate::plans::{Amounts, What, Wishes, covers, sum};
use crate::queues::QueueName;
use crate::regions::Region;
use data::modifications::Requirement;
use serde::{Deserialize, Serialize};
use sim::arms::Form;
use sim::commands::{Command, Errand};
use sim::kind::{Classes, Kind};
use sim::obstacles::Id;
use sim::rules::Victory;
use sim::town::Rally;
use sim::work::Task;
use sim::world::{GAIA, Object};
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

/// Own units that attack a building, and how well they would capture it together.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Siege {
    strength: f64,
    units: BTreeSet<Id>,
}

#[derive(Serialize, Deserialize)]
pub struct Headquarters {
    pub phase: usize,
    /// The phase that is wanted next, or 0.
    pub phasing: usize,
    /// When nothing was found of a resource.
    pub failed_gather: [Option<f64>; 4],
    pub has_first_base: bool,
    pub workers: i32,

    sentry_start: f64,
    tower_start: f64,
    fortress_start: f64,
    extra_towers: usize,
    extra_fortresses: usize,

    /// There is little wood or little room, so that everything has to be planned with care.
    pub saves_resources: bool,
    pub saves_space: bool,
    pub needs_farm: bool,
    pub needs_corral: bool,
    pub needs_fish: bool,
    pub most_fields: Option<usize>,
    pub can_expand: bool,
    pub can_build_units: bool,
    pub can_barter: bool,
    /// More houses are needed for the next phase than there is good room for.
    pub requires_houses: bool,
    /// Special buildings of the own people.
    pub advanced: Vec<String>,

    pub is_naval: bool,
    /// Regions that are worth going to.
    pub lands: BTreeSet<Region>,
    pub seas: BTreeSet<Region>,
    /// Marks for tiles close to the edge of the map and to the border.
    pub border: Vec<u8>,
    land_version: u32,

    pub decaying: BTreeSet<Id>,
    /// Own buildings that are cut off from their centre.
    was_decaying: BTreeSet<Id>,
    sieges: BTreeMap<Id, Siege>,
    sieges_checked: f64,
}

/// What matters when the best kind of unit is chosen.
#[derive(Clone, Copy)]
pub enum Trait {
    Strength(f64),
    SiegeStrength(f64),
    Speed(f64),
    /// Factor for kinds that cost this resource.
    Costs(f64, usize),
    /// Factor for kinds that can gather.
    Gathers(f64),
}

/// How urgently a resource is needed.
#[derive(Clone, Copy, Debug)]
pub struct Need {
    pub resource: usize,
    pub wanted: f64,
    pub current: f64,
}

impl Headquarters {
    pub fn new(config: &Config) -> Self {
        let level = config.difficulty.number();
        Self {
            phase: 1,
            phasing: 0,
            failed_gather: [None; 4],
            has_first_base: false,
            workers: config.workers,
            sentry_start: 180.0,
            tower_start: 0.0,
            fortress_start: 0.0,
            extra_towers: (level.min(3.0) * config.personality.defensive).round() as usize,
            extra_fortresses: ((level - 1.0).clamp(0.0, 2.0) * config.personality.defensive).round() as usize,
            saves_resources: false,
            saves_space: false,
            needs_farm: false,
            needs_corral: false,
            needs_fish: false,
            most_fields: None,
            can_expand: false,
            can_build_units: true,
            can_barter: false,
            requires_houses: false,
            advanced: Vec::new(),
            is_naval: false,
            lands: BTreeSet::new(),
            seas: BTreeSet::new(),
            border: Vec::new(),
            land_version: 0,
            decaying: BTreeSet::new(),
            was_decaying: BTreeSet::new(),
            sieges: BTreeMap::new(),
            sieges_checked: 0.0,
        }
    }
}

impl Computer {
    /// Everything that is thought through each time. Some of it is only done once in a while.
    pub fn update_headquarters(&mut self, g: &Game, news: &[&News]) {
        self.builders.update(g);
        self.update_emergency(g);
        self.cache = crate::computer::Cache::default();
        self.hq.can_barter = g.my_buildings().any(|o| g.is(&o.kind, Class::Market));
        let phase = self.phase(g);
        if self.hq.phase != phase {
            (self.hq.phase, self.hq.phasing) = (phase, 0);
        }

        self.hear_news(g, news);
        self.naval_news(g, news);
        if self.hq.phasing > 0 {
            self.build_for_next_phase(g);
        } else {
            self.plan_next_phase(g);
        }
        let turn = self.played;
        if self.has_active_base(g) {
            match turn % 4 {
                0 => self.train_workers(g),
                1 => self.build_houses(g),
                2 if !self.hq.saves_resources || self.hq.can_barter => self.build_farmstead(g),
                3 if self.hq.needs_corral => self.manage_corral(g),
                _ => {}
            }
            if turn % 5 == 1 {
                self.update_research(g);
            }
        }
        if !self.has_potential_base(g) || self.hq.can_expand && turn % 10 == 7 && phase > 1 {
            self.check_expansion(g);
        }
        if phase > 1 && turn.is_multiple_of(3) {
            if !self.hq.can_barter {
                self.build_market(g);
            }
            if !self.hq.saves_resources {
                self.build_forge(g);
                self.build_temple(g);
            }
            if turn.is_multiple_of(30) && f64::from(g.population()) > 0.9 * f64::from(g.player().most_population) {
                self.build_wonder(g, false);
            }
        }
        self.update_trade(g, news);
        self.update_garrisons(g);
        self.update_defense(g, news);
        if turn.is_multiple_of(3) {
            self.build_barracks(g);
            if self.config.difficulty > Difficulty::Sandbox {
                self.build_defenses(g);
            }
        }
        self.update_bases(g);
        self.update_naval(g);
        if self.config.difficulty > Difficulty::Sandbox && (self.has_active_base(g) || !self.hq.can_build_units) {
            self.update_attacks(g, news);
        }
        self.update_diplomacy(g, news);
        self.update_victory(g, news);
        if g.now - self.hq.sieges_checked > 3.0 {
            self.update_sieges(g);
        }
    }

    fn hear_news(&mut self, g: &Game, news: &[&News]) {
        let is_about_me = |item: &&News| matches!(item, News::Diplomacy { .. });
        if self.hq.land_version != g.world.territories.version || news.iter().any(is_about_me) {
            self.hq.land_version = g.world.territories.version;
            self.update_land(g);
        }
        self.bases_news(g, news);
        for item in news {
            match item {
                News::Finished(id) if g.object(*id).is_some_and(|o| g.is_mine(o) && g.is(&o.kind, Class::Market)) => self.hq.most_fields = None,
                News::Owned { id, to, .. } if *to == self.me => {
                    if let Some(object) = g.object(*id) {
                        self.take_over(g, object);
                    }
                }
                News::Trained { unit, .. } => {
                    if let Some(object) = g.object(*unit).filter(|o| g.is_mine(o)) {
                        self.welcome(g, object);
                    }
                }
                _ => {}
            }
        }
        self.set_rally_points(g);
        self.watch_decay(g);
        if self.config.difficulty >= Difficulty::Easy {
            self.destroy_lost_buildings(g, news);
        }
    }

    /// Somebody or something now belongs to the own people.
    fn take_over(&mut self, g: &Game, object: &Object) {
        let is = |class| g.is(&object.kind, class);
        if !is(Class::Unit) {
            if g.is_decaying(object) && !(object.kind.garrison.is_some() && self.protect_decaying(g, object.id, true)) {
                self.hq.decaying.insert(object.id);
            }
            return;
        }
        let sea = is(Class::Ship).then(|| g.sea_of(object));
        let note = self.notes.edit(object.id);
        (note.role, note.subrole, note.plan, note.army) = (None, None, None, None);
        if is(Class::Trader) {
            (note.role, note.route) = (Some(Role::Trader), None);
        }
        if is(Class::Worker) {
            (note.role, note.subrole) = (Some(Role::Worker), Some(Subrole::Idle));
        }
        if sea.is_some() {
            note.sea = sea;
        }
        if !is(Class::Support) && !is(Class::Ship) && !object.kind.arms.attacks.is_empty() {
            note.plan = Some(FREE);
        }
    }

    /// Somebody has been trained.
    fn welcome(&mut self, g: &Game, unit: &Object) {
        if let Some(holder) = unit.inside {
            self.register_holder(g, holder);
        } else {
            self.notes.edit(unit.id).shelter = None;
        }
        // The attack may have started without them.
        if let Some(plan) = self.notes[unit.id].plan.filter(|p| *p >= 0) && !self.attacks.is_waiting(plan) {
            self.notes.edit(unit.id).plan = Some(FREE);
        }
    }

    /// People who are meant to stay inside go in as soon as they are trained.
    fn set_rally_points(&mut self, g: &Game) {
        for facility in g.my_facilities() {
            let Some(first) = facility.production.queue.front() else { continue };
            let stays = self.training(facility.id, first.number).is_some_and(|t| t.wishes.shelter.is_some());
            let is_set = facility.production.rally.first().is_some_and(|r| r.target == Some(facility.id));
            if stays && !is_set {
                let Some(body) = g.world.body(facility.id) else { continue };
                let point = Rally { errand: Errand::Garrison, ..Rally::new(body.position, Some(facility.id)) };
                self.orders.push(Command::Rally { ids: vec![facility.id], points: vec![point], queued: false });
            } else if !stays && !facility.production.rally.is_empty() {
                self.orders.push(Command::Rally { ids: vec![facility.id], points: Vec::new(), queued: false });
            }
        }
    }

    /// Notice when own buildings start or stop to be lost because they are cut off.
    fn watch_decay(&mut self, g: &Game) {
        let decaying: BTreeSet<Id> = g.my_buildings().filter(|o| g.is_decaying(o)).map(|o| o.id).collect();
        for id in decaying.difference(&self.hq.was_decaying.clone()) {
            let is_holder = g.object(*id).is_some_and(|o| o.kind.garrison.is_some());
            if !(is_holder && self.protect_decaying(g, *id, false)) {
                self.hq.decaying.insert(*id);
            }
        }
        for id in self.hq.was_decaying.difference(&decaying) {
            self.garrisons.decaying.remove(id);
        }
        self.hq.was_decaying = decaying;
    }

    /// Tear down buildings that would soon belong to an enemy.
    fn destroy_lost_buildings(&mut self, g: &Game, news: &[&News]) {
        for id in self.hq.decaying.clone() {
            if let Some(object) = g.object(id).filter(|o| g.is_mine(o) && g.is_decaying(o)) {
                let points: Vec<f64> = object.fight.points.iter().map(|p| number(*p)).collect();
                let share = points.get(self.me as usize).copied().unwrap_or(0.0) / points.iter().sum::<f64>().max(1.0);
                let goes_to_gaia = points.iter().enumerate().skip(1).all(|(p, points)| *points == 0.0 || g.is_ally(p as u8));
                if points.is_empty() || share < 0.5 || goes_to_gaia {
                    continue;
                }
                let is_attacked = news.iter().any(|n| matches!(n, News::Attacked { target, .. } if *target == id));
                let limit = if is_attacked { 0.85 } else { 0.7 } + self.dice.between(0.0, 0.1);
                if share > limit {
                    continue;
                }
                self.destroy(id);
            }
            self.hq.decaying.remove(&id);
        }
    }

    pub fn handle_new_base(&mut self, g: &Game) {
        if !self.hq.has_first_base {
            self.plan_first_base(g);
            return;
        }
        // Hopefully the new town ends the shortage.
        (self.hq.saves_resources, self.hq.saves_space, self.hq.most_fields) = (false, false, None);
    }

    // Phases

    /// Classes and numbers of buildings that a phase needs.
    pub fn needs_of_phase(&self, g: &Game, phase: usize) -> Vec<(String, usize)> {
        fn collect(requirement: &Requirement, found: &mut Vec<(String, usize)>) {
            match requirement {
                Requirement::Count(class, count) => found.push((class.clone(), *count as usize)),
                Requirement::All(list) | Requirement::Any(list) => list.iter().for_each(|r| collect(r, found)),
                _ => {}
            }
        }
        let mut found = Vec::new();
        if let Some(technology) = self.phases.get(phase.wrapping_sub(1)).and_then(|name| g.world.kinds.technologies.get(name)) {
            collect(&technology.requirement, &mut found);
        }
        found
    }

    fn count_named(&self, g: &Game, class: &str) -> usize {
        let word = g.world.kinds.words.find(class);
        word.map_or(0, |word| g.my_structures().filter(|o| o.kind.is(word)).count())
    }

    /// Build what is still missing for the next phase.
    fn build_for_next_phase(&mut self, g: &Game) {
        for (class, count) in self.needs_of_phase(g, self.hq.phase + 1) {
            // Enough buildings of a village come from houses.
            if class == "Village" || class == "NotField" || self.count_named(g, &class) >= count {
                continue;
            }
            let found = if class == "Town" {
                let is_busy = !self.queues[QueueName::EconomicBuilding].is_empty() || !self.queues[QueueName::MilitaryBuilding].is_empty();
                let options = [
                    (Class::Market, "structures/{civ}/market", QueueName::EconomicBuilding),
                    (Class::Temple, "structures/{civ}/temple", QueueName::EconomicBuilding),
                    (Class::Forge, "structures/{civ}/forge", QueueName::MilitaryBuilding),
                ];
                options.into_iter().find(|(class, name, _)| !is_busy && !g.have(*class) && self.can_build(g, name)).map(|(_, name, queue)| (name.to_owned(), queue))
            } else {
                let queue = if class == "Wonder" { QueueName::Wonder } else { QueueName::EconomicBuilding };
                let word = g.world.kinds.words.find(&class);
                let options = self.builders.find(g, |kind| word.is_some_and(|w| kind.is(w)));
                options.into_iter().next().filter(|name| self.queues[queue].is_empty() && self.can_build(g, name)).map(|name| (name, queue))
            };
            if let Some((name, queue)) = found {
                let (raised, priority) = if queue == QueueName::Wonder { (QueueName::MajorTech, 400.0) } else { (queue, 1000.0) };
                self.queues.change_priority(raised, priority);
                let plan = self.building_plan(g, &name, Wishes { is_urgent: true, ..Wishes::default() }, None);
                self.queues[queue].add(plan.map(|p| p.resetting(raised)));
                return;
            }
        }
    }

    // Workers

    /// Train workers and keep a good share of civilians among them.
    fn train_workers(&mut self, g: &Game) {
        let civilian = self.best_unit(g, &[Trait::Costs(1.0, 0)], |kind| g.is_all(kind, &[Class::Support, Class::Worker]));
        let (mut workers, mut civilians, mut in_training) = (0, 0, 0);
        for unit in g.my_units().filter(|u| self.notes[u.id].role == Some(Role::Worker) && self.notes[u.id].plan.is_none()) {
            workers += 1;
            civilians += i32::from(g.is(&unit.kind, Class::Support));
        }
        for facility in g.my_facilities() {
            for (number, count) in facility.production.queue.iter().map(|b| (b.number, units_in(b).map_or(1, |(_, count)| count))) {
                in_training += count;
                if let Some(training) = self.training(facility.id, number).filter(|t| t.wishes.role == Some(Role::Worker) && t.wishes.plan.is_none()) {
                    workers += count;
                    civilians += if training.wishes.is_support { count } else { 0 };
                }
            }
        }
        // Small batches at the beginning and after heavy losses.
        let size = if workers < 12 { 1 } else { 5.min((f64::from(workers) / 10.0).ceil() as i32) };
        for queue in [QueueName::Villager, QueueName::CitizenSoldier] {
            self.queues[queue].plans.iter_mut().take(2).for_each(|p| p.count = p.count.min(size));
        }
        let (queued_civilians, queued_soldiers) = (self.queues[QueueName::Villager].count(), self.queues[QueueName::CitizenSoldier].count());
        let queued = queued_civilians + queued_soldiers;
        let total = workers + queued;
        let waits_for_phase = total >= self.config.second_phase && self.hq.phase == 1 && !self.is_researching_phase(g, 2);
        if self.hq.saves_resources && total > self.config.second_phase + 10 || total > self.hq.workers || waits_for_phase {
            return;
        }
        if queued > 50 || queued_civilians > 20 && queued_soldiers > 20 || in_training > 15 {
            return;
        }
        // Civilians are cheap, so that there are more of them at the beginning than in the end.
        let mut share = self.config.civilians;
        let mut alpha = if self.attacks.wants_rushes() { 0.7 } else { 0.85 };
        if !g.exists(&g.name("structures/{civ}/field")) {
            share = share.min(0.1);
        }
        if let Some(left) = g.ceasefire_left() {
            alpha += (1.0 - alpha) * (left - 120.0).clamp(0.0, 180.0) / 180.0;
        }
        let most = share * f64::from(self.hq.workers);
        let wanted = most * (1.0 - libm::exp(-alpha * f64::from(total) / most));
        let mut soldier = None;
        if civilian.is_none() || f64::from(civilians + queued_civilians) > wanted {
            let traits: &[Trait] = if total < 45 { &[Trait::Speed(0.5), Trait::Costs(0.5, 2), Trait::Costs(0.5, 3)] } else { &[Trait::Strength(1.0)] };
            // At least a third shoots and at least a third does not.
            let sort = *self.dice.pick(&[Class::Ranged, Class::Melee, Class::Infantry]).unwrap_or(&Class::Infantry);
            soldier = self.best_unit(g, traits, |kind| g.is_all(kind, &[Class::CitizenSoldier, Class::Infantry, sort]));
        }
        let wishes = Wishes { role: Some(Role::Worker), base: Some(0), ..Wishes::default() };
        if let Some(kind) = soldier {
            let plan = self.unit_plan(g, &kind.name, wishes, size, size);
            self.queues[QueueName::CitizenSoldier].add(plan);
        } else if let Some(kind) = civilian {
            let plan = self.unit_plan(g, &kind.name, Wishes { is_support: true, ..wishes }, size, size);
            self.queues[QueueName::Villager].add(plan);
        }
    }

    /// The best kind of unit that can be trained now, with regard to what it costs.
    pub fn best_unit(&self, g: &Game, traits: &[Trait], condition: impl Fn(&Kind) -> bool) -> Option<Arc<Kind>> {
        // Nobody knows how to use a siege tower, and heroes are always asked for by name.
        let units = self.trainable_units(g, |kind| !g.is(kind, Class::SiegeTower) && !g.is(kind, Class::Hero) && condition(kind));
        self.best_of(g, traits, units)
    }

    pub fn best_of(&self, g: &Game, traits: &[Trait], units: Vec<Arc<Kind>>) -> Option<Arc<Kind>> {
        let mut traits = traits.to_vec();
        // Whatever becomes rare should not be needed.
        let (left, available) = (self.resource_levels(g, 2), self.available(g));
        for r in (0..4).filter(|r| available[*r] <= 800.0 && left[*r] <= 800.0) {
            let factor: f64 = if left[r] > 400.0 { 0.6 } else { 0.2 };
            let known = traits.iter_mut().find_map(|t| if let Trait::Costs(old, resource) = t { (*resource == r).then_some(old) } else { None });
            if let Some(old) = known {
                *old = old.min(factor);
            } else {
                traits.push(Trait::Costs(factor, r));
            }
        }
        let value = |kind: &Kind| {
            let price = cost(kind);
            let mut value = 0.1;
            for t in &traits {
                match *t {
                    Trait::Strength(weight) => value += strength(g, kind, None) * weight,
                    Trait::SiegeStrength(weight) => value += strength(g, kind, Some(Class::Structure)) * weight,
                    Trait::Speed(weight) => value += kind.motion.as_ref().map_or(0.0, |m| number(m.walk_speed)) * weight,
                    Trait::Costs(factor, r) if price[r] > 0.0 => value *= factor,
                    Trait::Gathers(factor) if g.can_gather(kind, 1) => value *= factor,
                    _ => {}
                }
            }
            value / (1.0 + sum(&price))
        };
        let mut best: Option<(f64, Arc<Kind>)> = None;
        for kind in units {
            let value = value(&kind);
            if best.as_ref().is_none_or(|(most, _)| value > *most) {
                best = Some((value, kind));
            }
        }
        best.map(|(_, kind)| kind)
    }

    /// Resources in the order in which another worker is needed for them.
    pub fn needs(&mut self, g: &Game) -> Vec<Need> {
        let (wanted, current) = (self.wanted_rates(g), self.current_rates(g));
        let less_urgent = |a: &Need, b: &Need| {
            let (few_a, few_b) = (a.current < a.wanted, b.current < b.wanted);
            if few_a && few_b {
                return if a.current > 0.0 && b.current > 0.0 {
                    b.wanted / b.current - a.wanted / a.current
                } else if a.current > 0.0 {
                    1.0
                } else if b.current > 0.0 {
                    -1.0
                } else {
                    b.wanted - a.wanted
                };
            }
            if few_a || a.wanted > 0.0 && b.wanted == 0.0 {
                -1.0
            } else if few_b || b.wanted > 0.0 && a.wanted == 0.0 {
                1.0
            } else {
                a.current - a.wanted - b.current + b.wanted
            }
        };
        let mut sorted: Vec<Need> = Vec::with_capacity(4);
        for resource in 0..4 {
            let need = Need { resource, wanted: wanted[resource], current: current[resource] };
            let at = sorted.iter().rposition(|other| less_urgent(other, &need) <= 0.0).map_or(0, |at| at + 1);
            sorted.insert(at, need);
        }
        sorted
    }

    /// People alive and everybody in the queues of the buildings.
    pub fn accounted_population(&mut self, g: &Game) -> i32 {
        *self.cache.population.get_or_insert_with(|| {
            let queued = g.my_facilities().flat_map(|o| &o.production.queue).filter_map(units_in).map(|(kind, count)| people(kind) * count);
            g.population() + queued.sum::<i32>()
        })
    }

    // Buildings

    fn plan_building(&mut self, g: &Game, queue: QueueName, name: &str, wishes: Wishes) {
        let plan = self.building_plan(g, name, wishes, None);
        self.queues[queue].add(plan);
    }

    /// Like `plan_building`, but the queue has a different priority until then.
    fn plan_urgent_building(&mut self, g: &Game, queue: QueueName, factor: f64, name: &str, wishes: Wishes) {
        self.queues.change_priority(queue, self.config.priority(queue) * factor);
        let plan = self.building_plan(g, name, wishes, None);
        self.queues[queue].add(plan.map(|p| p.resetting(queue)));
    }

    fn build_temple(&mut self, g: &Game) {
        if !self.queues[QueueName::EconomicBuilding].is_empty() || g.have(Class::Temple) || !g.have(Class::Market) {
            return;
        }
        // Healers are needed earlier if a hero has to survive.
        if self.hq.phase < 3 && !g.has_victory(Victory::Regicide) {
            return;
        }
        if let Some(name) = ["structures/{civ}/temple_vesta", "structures/{civ}/temple"].into_iter().find(|name| self.can_build(g, name)) {
            self.plan_building(g, QueueName::EconomicBuilding, name, Wishes::default());
        }
    }

    fn build_market(&mut self, g: &Game) {
        let queue = QueueName::EconomicBuilding;
        if g.have(Class::Market) || !self.can_build(g, "structures/{civ}/market") {
            return;
        }
        let is_market = |name: &str| g.kind(name).is_some_and(|kind| g.is(&kind, Class::Market));
        if self.queues[queue].plans.iter().any(|p| is_market(&p.name)) {
            if !self.queues[queue].is_paused {
                let price = self.queues[queue].plans[0].total();
                self.queues.collect(g, &price, queue);
            }
            return;
        }
        self.plan_urgent_building(g, queue, 3.0, "structures/{civ}/market", Wishes::default());
    }

    fn build_farmstead(&mut self, g: &Game) {
        let queue = QueueName::EconomicBuilding;
        if g.have(Class::Farmstead) || !g.have(Class::Storehouse) || !g.have(Class::House) {
            return;
        }
        let is_planned = self.queues[queue].plans.iter().any(|p| g.kind(&p.name).is_some_and(|kind| g.is(&kind, Class::DropsiteFood)));
        if !is_planned && self.can_build(g, "structures/{civ}/farmstead") {
            self.plan_building(g, queue, "structures/{civ}/farmstead", Wishes::default());
        }
    }

    /// With `force` it is needed to win.
    pub fn build_wonder(&mut self, g: &Game, force: bool) {
        let name = "structures/{civ}/wonder";
        if !self.queues[QueueName::Wonder].is_empty() || g.have(Class::Wonder) || !self.can_build(g, name) {
            return;
        }
        if !force {
            let Some(kind) = g.kind(&g.name(name)) else { return };
            let (price, have) = (cost(&kind), g.resources());
            let needed = (0..4).filter(|r| price[*r] > 0.0);
            let is_high = |r: &usize| have[*r] > 0.7 * price[*r];
            let high = needed.clone().filter(is_high).count();
            let low = needed.filter(|r| !is_high(r) && have[*r] < 0.3 * price[*r]).count();
            if high == 0 || low > 1 {
                return;
            }
        }
        self.plan_building(g, QueueName::Wonder, name, Wishes::default());
    }

    /// Build a corral and train animals there.
    fn manage_corral(&mut self, g: &Game) {
        if !self.queues[QueueName::Corral].is_empty() {
            return;
        }
        let count = g.count(Class::Corral);
        let has_no_fields = !g.exists(&g.name("structures/{civ}/field"));
        if count == 0 || has_no_fields && count < self.hq.phase && g.population() > 30 * count as i32 {
            if self.can_build(g, "structures/{civ}/corral") {
                self.plan_building(g, QueueName::Corral, "structures/{civ}/corral", Wishes::default());
                return;
            }
            if count == 0 {
                return;
            }
        }
        for corral in g.my(Class::Corral).filter(|o| o.foundation.is_none()) {
            for name in g.trains(corral).iter().filter(|name| !g.is_disabled(name)) {
                let is_game = g.kind(name).is_some_and(|kind| kind.supply.as_ref().is_some_and(|s| s.kill_first));
                let there = g.my_units().filter(|o| o.kind.name == *name).count() as i32 + corral.production.queue.iter().filter_map(units_in).map(|(_, n)| n).sum::<i32>();
                if is_game && there <= count as i32 {
                    let plan = self.unit_plan(g, name, Wishes { trainer: Some(corral.id), ..Wishes::default() }, 1, 5);
                    self.queues[QueueName::Corral].add(plan);
                    return;
                }
            }
        }
    }

    /// Build enough houses, but not too many.
    fn build_houses(&mut self, g: &Game) {
        let big = "structures/{civ}/apartment";
        let name = if g.exists(&g.name(big)) && self.can_build(g, big) { big } else { "structures/{civ}/house" };
        let full_name = g.name(name);
        let Some(house) = g.kind(&full_name).filter(|_| !g.is_disabled(&full_name)) else { return };
        if g.player().most_population <= g.player().population_limit() {
            return;
        }
        let planned = self.queues[QueueName::House].plans.len();
        if planned < 3 || planned < 5 && g.population() > 80 {
            let mut plan = self.building_plan(g, name, Wishes::default(), None);
            if let Some(plan) = &mut plan {
                plan.what = What::Building { place: None, waits_for_need: true };
            }
            self.queues[QueueName::House].add(plan);
        }
        let needs = if self.hq.phasing > 0 { self.needs_of_phase(g, self.hq.phasing) } else { Vec::new() };
        let counts = |class: &str| g.world.kinds.words.find(class).is_some_and(|word| house.is(word));
        let missing: Vec<i32> = needs.iter().filter(|(class, _)| counts(class)).map(|(class, count)| *count as i32 - self.count_named(g, class) as i32).collect();
        if planned > 0 && !needs.is_empty() {
            if missing.iter().any(|m| *m > 0) && self.builders.is_blocked(g, &full_name) {
                // Better a house in a bad place than none.
                self.builders.unblock(&full_name);
                self.hq.requires_houses = true;
            }
            let mut left = missing.iter().copied().max().unwrap_or(0).max(0);
            for at in 0..planned {
                let is_go = self.is_go(g, &self.queues[QueueName::House].plans[at]);
                if !is_go && left > 0 {
                    self.queues[QueueName::House].plans[at].what = What::Building { place: None, waits_for_need: false };
                }
                left -= i32::from(is_go || left > 0);
            }
        }
        if missing.iter().all(|m| *m <= 0) {
            self.hq.requires_houses = false;
        }
        // Without room for houses a technology has to help.
        let started = g.my_sites().filter(|o| g.is(&o.kind, Class::House)).count() as i32;
        let free = g.player().population_limit() + started * house.population_bonus - self.accounted_population(g);
        let normal = self.config.priority(QueueName::House);
        if free >= 5 {
            self.queues.change_priority(QueueName::House, normal);
        } else if self.builders.is_blocked(g, &full_name) {
            self.research_housing(g);
        } else {
            self.queues.change_priority(QueueName::House, 2.0 * normal);
        }
    }

    /// Fortresses and towers along the border.
    fn build_defenses(&mut self, g: &Game) {
        let queue = QueueName::DefenseBuilding;
        let saves = self.hq.saves_resources;
        if saves && !self.hq.can_barter || !self.queues[queue].is_empty() {
            return;
        }
        let bases = self.count_active_bases(g);
        let normal = self.config.priority(queue);
        if !saves && (self.hq.phase > 2 || self.is_researching_phase(g, 3)) && self.can_build(g, "structures/{civ}/fortress") {
            let count = g.count(Class::Fortress);
            let is_time = count == 0 || g.now > (1.0 + 0.1 * count as f64) * self.config.fortress_pause + self.hq.fortress_start;
            let sites = g.my_sites().filter(|o| g.is(&o.kind, Class::Fortress)).count();
            if is_time && count < bases + 1 + self.hq.extra_fortresses && count < g.population() as usize / 25 && sites < 2 {
                self.hq.fortress_start = g.now;
                if count == 0 {
                    self.queues.change_priority(queue, 2.0 * normal);
                }
                let plan = self.building_plan(g, "structures/{civ}/fortress", Wishes::default(), None);
                self.queues[queue].add(plan.map(|p| p.resetting(queue)));
                return;
            }
        }
        if self.config.sentry_towers > 0 && self.hq.phase < 2 && self.can_build(g, "structures/{civ}/sentry_tower") {
            let count = g.count(Class::Tower) + g.count(Class::WallTower);
            let pause = if saves { (1.0 + 0.5 * count as f64) * self.config.tower_pause } else { self.config.tower_pause };
            if count < self.config.sentry_towers && g.now > pause + self.hq.sentry_start {
                self.hq.sentry_start = g.now;
                self.plan_building(g, queue, "structures/{civ}/sentry_tower", Wishes::default());
            }
            return;
        }
        if self.hq.phase < 2 || !self.can_build(g, "structures/{civ}/defense_tower") {
            return;
        }
        let count = g.count(Class::StoneTower);
        let pause = if saves { (1.0 + count as f64) * self.config.tower_pause } else { self.config.tower_pause };
        let is_time = count == 0 || g.now > (1.0 + 0.1 * count as f64) * pause + self.hq.tower_start;
        let sites = g.my_sites().filter(|o| g.is(&o.kind, Class::Tower)).count();
        if is_time && count < 2 * bases + 3 + self.hq.extra_towers && count < g.population() as usize / 8 && sites < 3 {
            self.hq.tower_start = g.now;
            if count > 2 * bases + 3 {
                self.queues.change_priority(queue, (0.7 * normal).round());
            }
            let plan = self.building_plan(g, "structures/{civ}/defense_tower", Wishes::default(), None);
            self.queues[queue].add(plan.map(|p| p.resetting(queue)));
        }
    }

    fn build_forge(&mut self, g: &Game) {
        let is_early = self.accounted_population(g) < self.config.forge;
        if is_early || !self.queues[QueueName::MilitaryBuilding].is_empty() || g.have(Class::Forge) || !g.have(Class::Market) {
            return;
        }
        if self.can_build(g, "structures/{civ}/forge") {
            self.plan_building(g, QueueName::MilitaryBuilding, "structures/{civ}/forge", Wishes::default());
        }
    }

    /// Barracks, stables and everything else where soldiers are trained.
    fn build_barracks(&mut self, g: &Game) {
        let queue = QueueName::MilitaryBuilding;
        if self.hq.saves_resources && !self.hq.can_barter || !self.queues[queue].is_empty() {
            return;
        }
        let barracks = g.count(Class::Barracks);
        if self.hq.saves_resources && barracks != 0 {
            return;
        }
        let possible = |name: &'static str| self.can_build(g, name).then_some(name);
        let (barracks_name, range_name, stable_name) = (possible("structures/{civ}/barracks"), possible("structures/{civ}/range"), possible("structures/{civ}/stable"));
        let (halls, stables) = (barracks + g.count(Class::Range), g.count(Class::Stable));
        let population = self.accounted_population(g);
        let military = || Wishes { is_military: true, ..Wishes::default() };
        if population > self.config.first_barracks || self.hq.phasing == 2 && g.count(Class::Village) < 5 {
            if halls == 0 && let Some(name) = barracks_name.or(range_name) {
                self.plan_urgent_building(g, queue, 2.0, name, military());
                return;
            }
            let is_big = population > self.config.second_barracks;
            let second_hall = if barracks == 0 { barracks_name.or(range_name) } else { range_name.or(barracks_name) };
            let next = if stables == 0 && stable_name.is_some() {
                stable_name
            } else if halls == 1 && is_big && second_hall.is_some() {
                second_hall
            } else if stables == 1 && is_big && stable_name.is_some() {
                stable_name
            } else if halls + stables == 2 && population > self.config.second_barracks + 30 {
                barracks_name.or(stable_name).or(range_name)
            } else {
                None
            };
            if let Some(name) = next {
                self.plan_building(g, queue, name, military());
                return;
            }
        }
        if self.hq.saves_resources || self.hq.phase < 3 {
            return;
        }
        for (name, class) in [("structures/{civ}/elephant_stable", Class::ElephantStable), ("structures/{civ}/arsenal", Class::Arsenal)] {
            if self.can_build(g, name) && !g.have(class) {
                self.plan_building(g, queue, name, military());
                return;
            }
        }
        if population < 80 || self.hq.advanced.is_empty() {
            return;
        }
        let there: i32 = self.hq.advanced.iter().map(|name| self.count_with_orders(g, name)).sum();
        if there == 0 || (there as usize) < self.hq.advanced.len() && population > 110 {
            let next = self.hq.advanced.iter().find(|name| self.count_with_orders(g, name) == 0 && self.can_build(g, name)).cloned();
            if let Some((name, kind)) = next.and_then(|name| Some((name.clone(), g.kind(&name)?))) {
                let wishes = if has_arrows(&kind) || kind.trainer.is_some() { military() } else { Wishes::default() };
                self.plan_building(g, queue, &name, wishes);
            }
        }
    }

    // Emergencies and sieges

    /// Train somebody in the closest civic centre to defend a place.
    pub fn train_defender(&mut self, g: &Game, places: &[Place]) -> bool {
        if !self.queues[QueueName::Emergency].is_empty() {
            return false;
        }
        let mut near: Option<(f64, &Object)> = None;
        for place in places {
            let land = g.common.regions.land_at(*place);
            for anchor in self.bases.towns().filter_map(|b| g.object(b.anchor?)) {
                let Some(at) = g.at(anchor).filter(|_| anchor.foundation.is_none() && g.land_of(anchor) == land) else { continue };
                // Whatever has begun is finished first.
                let is_kept = |number| self.training(anchor.id, number).is_some_and(|t| t.wishes.shelter.is_some());
                let waits: f64 = anchor.production.queue.iter().filter(|b| b.started || is_kept(b.number)).map(|b| b.left.to_f64()).sum();
                if waits / 1000.0 <= 5.0 && near.is_none_or(|(best, _)| at.square(*place) <= best) {
                    near = Some((at.square(*place), anchor));
                }
            }
        }
        let Some((_, anchor)) = near.filter(|(distance, _)| *distance <= 20_000.0) else { return false };
        let mut inside = self.count_garrison(g, anchor.id);
        for batch in &anchor.production.queue {
            let training = self.training(anchor.id, batch.number);
            if training.is_some_and(|t| t.wishes.shelter.is_some()) {
                inside += units_in(batch).map_or(0.0, |(_, count)| f64::from(count));
            } else if !batch.started && training.is_none_or(|t| t.wishes.trainer.is_none()) {
                self.orders.push(Command::StopProduction { id: anchor.id, number: batch.number });
            }
        }
        let stays = anchor.kind.garrison.as_ref().is_some_and(|house| inside < number(house.max) && g.health_share(anchor) > number(house.eject_health));
        let wants_ranged = self.dice.chance(0.5) && stays;
        let resources = g.resources();
        let arrow_classes = anchor.kind.arms.arrows.as_ref().map(|a| a.soldiers.clone());
        let helps_inside = |kind: &Kind| arrow_classes.as_ref().is_none_or(|classes: &Classes| classes.matches(&kind.classes));
        let mut found: Option<Arc<Kind>> = None;
        for name in g.trains(anchor).iter().filter(|name| !g.is_disabled(name)) {
            let Some(kind) = g.kind(name) else { continue };
            if !g.is_all(&kind, &[Class::Infantry, Class::CitizenSoldier]) || !g.is_unlocked(&kind) || stays && !helps_inside(&kind) || !covers(&resources, &cost(&kind)) {
                continue;
            }
            let is_wanted = g.is(&kind, Class::Ranged) == wants_ranged;
            found = Some(kind);
            if is_wanted {
                break;
            }
        }
        let Some(kind) = found else { return false };
        // This is more important than anything that is being saved for.
        self.queues.collect(g, &cost(&kind), QueueName::Emergency);
        let wishes = Wishes { role: Some(Role::Worker), base: self.notes[anchor.id].base, plan: Some(FREE), trainer: Some(anchor.id), shelter: stays.then_some(Shelter::Protection), ..Wishes::default() };
        let plan = self.unit_plan(g, &kind.name, wishes, 1, 1);
        self.queues[QueueName::Emergency].add(plan);
        true
    }

    /// Whether somebody can attack a target in the way that makes sense now.
    pub fn can_fight(&mut self, g: &Game, attacker: &Object, target: &Object) -> bool {
        let captures = self.should_capture(g, attacker, target);
        can_attack(&attacker.kind, &target.kind, captures)
    }

    /// Attack a target, or take it over if that makes sense now.
    pub fn fight(&mut self, g: &Game, attacker: &Object, target: &Object) {
        let captures = self.should_capture(g, attacker, target);
        self.attack(attacker.id, target.id, captures);
    }

    /// Whether to take a building over rather than to destroy it.
    pub fn should_capture(&mut self, g: &Game, attacker: &Object, target: &Object) -> bool {
        if !can_capture(&attacker.kind, &target.kind) {
            return false;
        }
        if target.kind.health.is_none() {
            return true;
        }
        if g.is_ally(target.owner) {
            return !g.is_decaying(target);
        }
        let Some(capture) = &target.kind.capture else { return false };
        let inside: f64 = target.garrison.iter().filter_map(|id| g.object(*id)).filter_map(|o| attack(&o.kind, Form::Capture)).map(|a| number(a.effect.capture)).sum();
        let mut against = number(capture.regeneration) + number(capture.garrison_regeneration) * inside;
        if g.is_decaying(target) {
            against -= target.kind.arms.decay.as_ref().map_or(0.0, |d| number(d.rate));
        }
        let siege = self.hq.sieges.entry(target.id).or_default();
        if siege.units.insert(attacker.id) {
            siege.strength += capture_strength(&attacker.kind, &target.kind);
        }
        let strength = siege.strength / (0.1 + 0.9 * g.health_share(target));
        let points: f64 = target.fight.points.iter().map(|p| number(*p)).sum();
        let is_armed = has_arrows(&target.kind) && target.kind.garrison.is_some();
        strength > against + points / if is_armed { 50.0 } else { 80.0 }
    }

    /// Whether own units are taking over or destroying this building.
    pub fn is_besieged(&self, building: Id) -> bool {
        self.hq.sieges.contains_key(&building)
    }

    /// Somebody who attacks a building was attacked and has to fight back. Let the closest of the others help.
    pub fn send_help_from_siege(&mut self, g: &Game, building: Id, unit: Id, attacker: &Object, attacked: &BTreeSet<Id>) {
        let (Some(siege), Some(place)) = (self.hq.sieges.get_mut(&building), g.at(attacker)) else { return };
        siege.units.remove(&unit);
        let others: Vec<Id> = siege.units.iter().copied().filter(|id| !attacked.contains(id)).collect();
        let mut near: Option<(f64, &Object)> = None;
        for other in others.iter().filter_map(|id| g.object(*id)) {
            let Some(distance) = g.at(other).map(|at| at.square(place)) else { continue };
            let is_there = g.activity(other).is_combat() && target(other) == Some(building);
            if is_there && near.is_none_or(|(least, _)| distance < least) && self.can_fight(g, other, attacker) {
                near = Some((distance, other));
            }
        }
        if let Some((_, helper)) = near {
            if let Some(siege) = self.hq.sieges.get_mut(&building) {
                siege.units.remove(&helper.id);
            }
            self.fight(g, helper, attacker);
        }
    }

    /// Let all attackers of a building do the same: take it over or destroy it.
    fn update_sieges(&mut self, g: &Game) {
        self.hq.sieges.clear();
        let attack_of = |unit: &Object| if let Some(Task::Attack { target, form, .. }) = unit.orders.list.front().map(|o| &o.task) { Some((*target, *form)) } else { None };
        for unit in g.my_units() {
            let Some(target) = attack_of(unit).filter(|_| g.activity(unit).is_combat()).and_then(|(target, _)| g.object(target)) else { continue };
            if can_capture(&unit.kind, &target.kind) {
                let siege = self.hq.sieges.entry(target.id).or_default();
                siege.units.insert(unit.id);
                siege.strength += attack(&unit.kind, Form::Capture).map_or(0.0, |a| number(a.effect.capture) * bonus(a, &target.kind));
            }
        }
        for (target, siege) in self.hq.sieges.clone() {
            let Some(building) = g.object(target) else { continue };
            let mut captures = None;
            for unit in siege.units.iter().filter_map(|id| g.object(*id)) {
                let wanted = *captures.get_or_insert_with(|| self.should_capture(g, unit, building));
                if let Activity::Fighting { capture, .. } = g.activity(unit) && capture != wanted {
                    self.attack(unit.id, target, wanted);
                }
            }
        }
        self.hq.sieges_checked = g.now;
    }

    /// Own town that is closest to the enemies, for military buildings.
    pub fn best_military_base(&self, g: &Game) -> Option<i32> {
        let centers: Vec<&Object> = g.centers().collect();
        let (mut best, mut least, mut found_enemy) = (None, f64::INFINITY, false);
        for other in centers.iter().filter(|c| !g.is_ally(c.owner)) {
            let is_enemy = g.is_enemy(other.owner) && other.owner != GAIA;
            if found_enemy && !is_enemy {
                continue;
            }
            let land = g.land_of(other);
            for own in centers.iter().filter(|c| c.owner == g.me && g.land_of(c) == land) {
                let (Some(a), Some(b)) = (g.at(own), g.at(other)) else { continue };
                let distance = a.square(b);
                if !found_enemy && is_enemy {
                    found_enemy = true;
                } else if distance > least {
                    continue;
                }
                (best, least) = (self.notes[own.id].base, distance);
            }
        }
        best
    }

    /// Resources around all towns that can still be gathered, up to a number of distances (close, medium and far).
    pub fn resource_levels(&self, g: &Game, distances: usize) -> Amounts {
        std::array::from_fn(|r| self.bases.towns().map(|b| b.resource_level(g, r, distances)).sum())
    }
}
