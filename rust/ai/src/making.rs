//! Plans for units and technologies: what they cost, who trains or researches them and how that is started.
use crate::classes::Class;
use crate::computer::Computer;
use crate::game::{Game, cost};
use crate::place::number;
use crate::plans::{Amounts, Plan, What, Wishes, sum};
use sim::commands::Command;
use sim::kind::Kind;
use sim::obstacles::Id;
use sim::research::Offer;
use sim::town::Job;
use sim::world::Object;
use std::sync::Arc;

impl Computer {
    pub fn unit_plan(&self, g: &Game, name: &str, wishes: Wishes, count: i32, most: i32) -> Option<Plan> {
        let name = g.name(name);
        let kind = g.kind(&name)?;
        let price = self.trainers(g, &name, &wishes).first().map_or_else(|| cost(&kind), |first| self.price_of_unit(g, *first, &kind));
        Some(Plan { what: What::Units { most }, name, wishes, cost: price, count, resets: None })
    }

    pub fn building_plan(&self, g: &Game, name: &str, wishes: Wishes, place: Option<crate::place::Place>) -> Option<Plan> {
        let name = g.name(name);
        let price = cost(&*g.kind(&name)?);
        Some(Plan { what: What::Building { place, waits_for_need: false }, name, wishes, cost: price, count: 1, resets: None })
    }

    pub fn technology_plan(&self, g: &Game, name: &str, now: bool) -> Option<Plan> {
        let technology = g.world.kinds.technologies.get(name)?;
        let price = researchers(g, name).first().and_then(|id| price_of_technology(g, *id, name)).unwrap_or(technology.cost.map(f64::from));
        Some(Plan { what: What::Technology { now }, name: name.to_owned(), wishes: Wishes::default(), cost: price, count: 1, resets: None })
    }

    fn price_of_unit(&self, g: &Game, trainer: Id, kind: &Kind) -> Amounts {
        g.world.training_price(trainer, kind, 1).map_or_else(|| cost(kind), |(price, _)| price.map(number))
    }

    /// Buildings that can train a unit for a plan at the lowest price.
    fn trainers(&self, g: &Game, name: &str, wishes: &Wishes) -> Vec<Id> {
        if let Some(trainer) = wishes.trainer.filter(|id| g.object(*id).is_some_and(|o| g.is_mine(o))) {
            return vec![trainer];
        }
        let Some(kind) = g.kind(name) else { return Vec::new() };
        let fits = |o: &&Object| {
            let base = self.notes[o.id].base.unwrap_or(0);
            wishes.sea.is_none_or(|sea| g.sea_of(o) == sea) && wishes.base.is_none_or(|b| b == 0 || b == base) && g.trains(o).iter().any(|t| t == name)
        };
        let prices: Vec<(Id, f64)> = g.my_facilities().filter(fits).map(|o| (o.id, sum(&self.price_of_unit(g, o.id, &kind)))).collect();
        cheapest(&prices)
    }

    /// Check whether a plan can be started now, with its exact cost and who can carry it out.
    pub fn prepare(&mut self, g: &Game, plan: &Plan) -> Option<(Amounts, Vec<Id>)> {
        match plan.what {
            What::Units { .. } => {
                let trainers = self.trainers(g, &plan.name, &plan.wishes);
                Some((self.price_of_unit(g, *trainers.first()?, &*g.kind(&plan.name)?), trainers))
            }
            What::Technology { .. } => {
                let all = researchers(g, &plan.name);
                let prices: Vec<(Id, f64)> = all.iter().filter_map(|id| Some((*id, sum(&price_of_technology(g, *id, &plan.name)?)))).collect();
                let best = cheapest(&prices);
                Some((price_of_technology(g, *best.first()?, &plan.name)?, best))
            }
            What::Building { .. } => {
                let is_ready = !self.cache.has_built && self.is_go(g, plan) && g.is_unlocked(&*g.kind(&plan.name)?) && self.builders.has_builder(&plan.name);
                is_ready.then(|| (plan.cost, Vec::new()))
            }
        }
    }

    pub fn carry_out(&mut self, g: &Game, plan: Plan, makers: Vec<Id>) {
        match plan.what {
            What::Units { .. } => self.start_training(g, plan, &makers),
            What::Technology { now } => self.start_research(g, &plan, &makers, now),
            What::Building { place, .. } => self.start_building(g, plan, place),
        }
    }

    fn start_training(&mut self, g: &Game, plan: Plan, trainers: &[Id]) {
        let Some(kind) = g.kind(&plan.name) else { return };
        let mut wishes = plan.wishes;
        // Compare the buildings two at a time, because the numbers of workers only matter between different towns.
        let best = trainers.iter().filter_map(|id| g.object(*id)).reduce(|a, b| {
            let (mut waits_a, mut waits_b) = (self.waiting_time(g, a, &kind, &wishes), self.waiting_time(g, b, &kind, &wishes));
            if let (Some(crate::notes::Role::Worker), Some(base_a), Some(base_b)) = (wishes.role, self.notes[a.id].base, self.notes[b.id].base) && base_a != base_b {
                let (workers_a, workers_b) = (self.workers_of(g, base_a).count(), self.workers_of(g, base_b).count());
                waits_a += f64::from(u8::from(workers_a > workers_b));
                waits_b += f64::from(u8::from(workers_b > workers_a));
            }
            if waits_b < waits_a { b } else { a }
        });
        let Some(trainer) = best else { return };
        wishes.trainer = None;
        if wishes.base == Some(0) {
            wishes.base = self.notes[trainer.id].base;
        }
        self.train(g, trainer.id, plan.name, plan.count, wishes);
    }

    /// Seconds until a building has time, with something added for buildings that are not so good for this unit.
    fn waiting_time(&self, g: &Game, trainer: &Object, kind: &Arc<Kind>, wishes: &Wishes) -> f64 {
        let mut seconds = g.queue_seconds(trainer);
        let is_support = g.is(kind, Class::Support);
        if g.is(&trainer.kind, Class::Civic) && !is_support {
            seconds += 10.0;
        }
        if is_support && g.at(trainer).is_some_and(|place| self.is_near_invaders(place)) {
            seconds += 50.0;
        }
        if let Some(land) = wishes.land && self.notes[trainer.id].base.and_then(|base| self.bases.get(base)).is_none_or(|base| base.land != land) {
            seconds += 30.0;
        }
        seconds
    }

    fn start_research(&mut self, g: &Game, plan: &Plan, researchers: &[Id], now: bool) {
        let Some(best) = researchers.iter().filter_map(|id| g.object(*id)).min_by(|a, b| g.queue_seconds(a).total_cmp(&g.queue_seconds(b))) else { return };
        if now {
            for batch in g.queue(best).filter(|b| b.left.to_f64() > 0.55 * b.total.to_f64()) {
                self.orders.push(Command::StopProduction { id: best.id, number: batch.number });
            }
        }
        self.orders.push(Command::Research { id: best.id, name: plan.name.clone(), front: false });
        self.reset_priority(plan);
        if self.phases.contains(&plan.name) {
            self.hq.phasing = 0;
        }
    }

    /// Units of all kinds that the own buildings can train now and that fulfil a condition.
    pub fn trainable_units(&self, g: &Game, condition: impl Fn(&Kind) -> bool) -> Vec<Arc<Kind>> {
        let mut names: Vec<String> = Vec::new();
        for facility in g.my_facilities() {
            for name in g.trains(facility) {
                if !names.contains(&name) {
                    names.push(name);
                }
            }
        }
        let is_possible = |kind: &Kind| {
            let is_used_up = kind.match_limit.is_some_and(|most| g.player().match_counts.get(&kind.name).is_some_and(|n| *n >= most));
            g.is_unlocked(kind) && !is_used_up && !g.is_limit_reached(kind) && condition(kind)
        };
        names.iter().filter(|name| !g.is_disabled(name)).filter_map(|name| g.kind(name)).filter(|kind| is_possible(kind)).collect()
    }

    /// How many of a kind there are, counting building sites and orders.
    pub fn count_with_orders(&self, g: &Game, name: &str) -> i32 {
        let there = g.my_units().chain(g.my_structures()).filter(|o| o.kind.name == name).count() as i32;
        let ordered = g.my_facilities().flat_map(|o| &o.production.queue).filter_map(|b| if let Job::Units(kind, count) = &b.job { (kind.name == name).then_some(*count) } else { None });
        there + ordered.sum::<i32>()
    }
}

fn cheapest(prices: &[(Id, f64)]) -> Vec<Id> {
    let least = prices.iter().map(|(_, price)| *price).fold(f64::INFINITY, f64::min);
    prices.iter().filter(|(_, price)| *price == least).map(|(id, _)| *id).collect()
}

fn price_of_technology(g: &Game, id: Id, name: &str) -> Option<Amounts> {
    g.world.research_price(id, name).map(|(price, _)| price.map(number))
}

/// Own buildings that offer a technology now.
pub fn researchers(g: &Game, name: &str) -> Vec<Id> {
    if !g.world.can_research(g.me, name) {
        return Vec::new();
    }
    let offers = |o: &&Object| o.kind.researcher.is_some() && g.world.offers(o.id).iter().any(|offer| match offer {
        Offer::Done => false,
        Offer::One(a) => a == name,
        Offer::Either(a, b) => a == name || b == name,
    });
    g.my_buildings().filter(offers).map(|o| o.id).collect()
}
