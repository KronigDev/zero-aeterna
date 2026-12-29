//! The queues of plans and how the resources are divided among them. Every queue has an account; what comes in is
//! divided according to the priorities, and a plan is carried out as soon as the account of its queue covers the cost.
use crate::classes::Class;
use crate::computer::Computer;
use crate::config::Config;
use crate::game::Game;
use crate::notes::Role;
use crate::plans::{Amounts, Plan, What, covers, minus, plus, times};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub enum QueueName {
    Villager,
    CitizenSoldier,
    Trader,
    Healer,
    Ships,
    House,
    Dropsites,
    Field,
    Dock,
    Corral,
    EconomicBuilding,
    MilitaryBuilding,
    DefenseBuilding,
    CivilCentre,
    MajorTech,
    MinorTech,
    Wonder,
    Emergency,
    /// Units for the attack with this number, its champions, and its siege engines and heroes.
    Attack(i32),
    AttackChampions(i32),
    AttackSiege(i32),
}

impl QueueName {
    const LASTING: [Self; 18] = [
        Self::Villager, Self::CitizenSoldier, Self::Trader, Self::Healer, Self::Ships, Self::House, Self::Dropsites, Self::Field, Self::Dock, Self::Corral, Self::EconomicBuilding,
        Self::MilitaryBuilding, Self::DefenseBuilding, Self::CivilCentre, Self::MajorTech, Self::MinorTech, Self::Wonder, Self::Emergency,
    ];

    fn is_attack(self) -> bool {
        matches!(self, Self::Attack(_) | Self::AttackChampions(_) | Self::AttackSiege(_))
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Queue {
    pub name: QueueName,
    pub plans: Vec<Plan>,
    pub is_paused: bool,
    /// Has already given away something since the last plan was carried out.
    gave: bool,
    pub priority: f64,
    account: Amounts,
}

impl Queue {
    fn new(name: QueueName, priority: f64) -> Self {
        Self { name, plans: Vec::new(), is_paused: false, gave: false, priority, account: [0.0; 4] }
    }

    pub fn is_empty(&self) -> bool {
        self.plans.is_empty()
    }

    pub fn add(&mut self, plan: Option<Plan>) {
        let Some(plan) = plan else { return };
        for other in self.plans.iter_mut().filter(|p| p.name == plan.name) {
            match (&other.what, &plan.what) {
                (What::Units { most }, What::Units { .. }) if other.count + plan.count <= *most => {
                    other.count += plan.count;
                    return;
                }
                (What::Technology { .. }, What::Technology { .. }) => return,
                _ => {}
            }
        }
        self.plans.push(plan);
    }

    pub fn count(&self) -> i32 {
        self.plans.iter().map(|p| p.count).sum()
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Queues {
    /// In the order in which they were created.
    list: Vec<Queue>,
    /// Numbers of the queues in the order in which they are served, the most important first.
    order: Vec<usize>,
}

impl std::ops::Index<QueueName> for Queues {
    type Output = Queue;

    fn index(&self, name: QueueName) -> &Queue {
        self.get(name).expect("this queue always exists")
    }
}

impl std::ops::IndexMut<QueueName> for Queues {
    fn index_mut(&mut self, name: QueueName) -> &mut Queue {
        self.list.iter_mut().find(|q| q.name == name).expect("this queue always exists")
    }
}

impl Queues {
    pub fn new(config: &Config) -> Self {
        let mut queues = Self { list: QueueName::LASTING.iter().map(|name| Queue::new(*name, config.priority(*name))).collect(), order: Vec::new() };
        queues.sort();
        queues
    }

    pub fn get(&self, name: QueueName) -> Option<&Queue> {
        self.list.iter().find(|q| q.name == name)
    }

    fn sort(&mut self) {
        if self.order.len() != self.list.len() {
            self.order = (0..self.list.len()).collect();
        }
        self.order.sort_by(|a, b| self.list[*b].priority.total_cmp(&self.list[*a].priority));
    }

    pub fn create(&mut self, name: QueueName, priority: f64) {
        if self.get(name).is_none() {
            self.list.push(Queue::new(name, priority));
            self.order.clear();
            self.sort();
        }
    }

    pub fn remove(&mut self, name: QueueName) {
        self.list.retain(|q| q.name != name);
        self.order.clear();
        self.sort();
    }

    pub fn change_priority(&mut self, name: QueueName, priority: f64) {
        if let Some(queue) = self.list.iter_mut().find(|q| q.name == name) {
            queue.priority = priority;
        }
        self.sort();
    }

    pub fn explain(&self) -> String {
        let describe = |queue: &Queue| {
            let plans: Vec<String> = queue.plans.iter().take(2).map(|p| format!("{} {}", p.count, p.name)).collect();
            let state = if queue.is_paused { " (paused)" } else { "" };
            format!("    {:?}{state} {} plans with {:?}: {}\n", queue.name, queue.plans.len(), queue.account.map(|v| v.round() as i32), plans.join(", "))
        };
        self.list.iter().filter(|q| !q.plans.is_empty()).map(describe).collect()
    }

    pub fn accounts(&self) -> Amounts {
        self.list.iter().fold([0.0; 4], |sum, q| plus(&sum, &q.account))
    }

    pub fn can_afford(&self, name: QueueName, cost: &Amounts) -> bool {
        self.get(name).is_some_and(|q| covers(&q.account, cost))
    }

    /// Give a queue what nobody else has yet, up to `cost`.
    pub fn reserve(&mut self, game: &Game, cost: &Amounts, name: QueueName) {
        let available = minus(&game.resources(), &self.accounts());
        let account = &mut self[name].account;
        for r in 0..4 {
            if account[r] < cost[r] {
                account[r] += available[r].min(cost[r] - account[r]);
            }
        }
    }

    /// Give a queue what it needs for `cost`, first what is free and then what other queues have saved.
    pub fn collect(&mut self, game: &Game, cost: &Amounts, name: QueueName) {
        self.reserve(game, cost, name);
        for at in 0..self.list.len() {
            if self.can_afford(name, cost) {
                return;
            }
            if self.list[at].name == name {
                continue;
            }
            for r in 0..4 {
                let missing = cost[r] - self[name].account[r];
                if missing > 0.0 {
                    let given = self.list[at].account[r].min(missing);
                    self.list[at].account[r] -= given;
                    self[name].account[r] += given;
                }
            }
        }
    }

}

impl Computer {
    /// Resources that are not saved for anything yet.
    pub fn available(&self, g: &Game) -> Amounts {
        minus(&g.resources(), &self.queues.accounts())
    }

    /// Whether the time for a plan has come.
    pub fn is_go(&self, g: &Game, plan: &Plan) -> bool {
        let What::Building { waits_for_need: true, .. } = plan.what else { return true };
        if !self.can_build(g, "structures/{civ}/house") && !self.can_build(g, "structures/{civ}/apartment") {
            return false;
        }
        let (player, limit) = (g.player(), g.player().population_limit());
        if player.most_population <= limit {
            return false;
        }
        let planned: i32 = g.my_sites().map(|o| o.kind.population_bonus).sum();
        let free = limit - g.population() + planned;
        match g.population() {
            _ if self.hq.saves_resources => free <= 10,
            56.. => free <= 21,
            31.. => free <= 15,
            _ => free <= 10,
        }
    }

    /// The most that a queue may save: for the first plan and a part of the second.
    fn wanted(&self, g: &Game, queue: &Queue, part: f64) -> Amounts {
        let mut cost = [0.0; 4];
        if let Some(first) = queue.plans.first().filter(|p| self.is_go(g, p)) {
            cost = first.total();
        }
        if let Some(second) = queue.plans.get(1).filter(|p| part > 0.0 && self.is_go(g, p)) {
            cost = plus(&cost, &times(&second.total(), part));
        }
        cost
    }

    /// What the first plans of all queues need in addition to what is there.
    pub fn current_needs(&self, g: &Game) -> Amounts {
        let first = self.queues.list.iter().filter_map(|q| q.plans.first()).filter(|p| self.is_go(g, p));
        let needed = first.fold([0.0; 4], |sum, plan| plus(&sum, &plan.total()));
        minus(&needed, &g.resources()).map(|v| v.max(0.0))
    }

    /// How fast every resource should come in to be able to carry out all plans in time.
    pub fn wanted_rates(&mut self, g: &Game) -> Amounts {
        if let Some(rates) = self.cache.wanted_rates {
            return rates;
        }
        let rates = self.compute_wanted_rates(g);
        self.cache.wanted_rates = Some(rates);
        rates
    }

    fn compute_wanted_rates(&self, g: &Game) -> Amounts {
        if self.played == 0 {
            return [10.0, 10.0, 0.0, 0.0];
        }
        // The first plan of a queue should be ready in 30 seconds, the second in 60, and plans that have to wait in 300.
        let (mut short, mut medium, mut long) = ([200.0, 200.0, 100.0, 100.0], [0.0; 4], [0.0; 4]);
        for queue in self.queues.list.iter().filter(|q| !q.is_paused) {
            for (at, plan) in queue.plans.iter().take(2).enumerate() {
                let is_go = self.is_go(g, plan);
                let total = if !is_go { &mut long } else if at == 0 { &mut short } else { &mut medium };
                *total = plus(total, &plan.total());
                if !is_go {
                    break;
                }
            }
        }
        let resources = g.resources();
        std::array::from_fn(|r| {
            let mut have = resources[r];
            let mut missing = |total: f64| {
                let used = have.max(0.0).min(total);
                have -= used;
                total - used
            };
            missing(short[r]) / 30.0 + missing(medium[r]) / 60.0 + missing(long[r]) / 300.0
        })
    }

    pub fn update_queues(&mut self, g: &Game) {
        for at in 0..self.queues.list.len() {
            while let Some(plan) = self.queues.list[at].plans.first() {
                let is_known = |name: &str| g.player().researched.contains(name) || g.player().in_progress.contains(name);
                if !(plan.is_technology() && is_known(&plan.name)) {
                    break;
                }
                let plan = self.queues.list[at].plans.remove(0);
                self.reset_priority(&plan);
            }
        }
        self.pause_queues(g);
        self.distribute(g);
        self.start_plans(g);
    }

    pub fn reset_priority(&mut self, plan: &Plan) {
        if let Some(queue) = plan.resets {
            self.queues.change_priority(queue, self.config.priority(queue));
        }
    }

    /// With few workers, for example after an attack, everything has to wait that does not bring new ones.
    fn pause_queues(&mut self, g: &Game) {
        let workers = f64::from(self.count_workers(g, true));
        let least = (24.0 * self.config.scale).max(12.0).min(f64::from(self.config.second_phase));
        let has_base = self.has_potential_base(g);
        let needs = [
            (QueueName::Field, self.hq.needs_farm && !g.have(Class::Field)),
            (QueueName::Corral, self.hq.needs_corral && !g.have(Class::Field)),
            (QueueName::Dock, self.hq.needs_fish && !g.have(Class::Dock)),
            (QueueName::Ships, self.hq.needs_fish && !g.my_units().any(|o| g.is(&o.kind, Class::FishingBoat))),
        ];
        for queue in &mut self.queues.list {
            use QueueName::{CitizenSoldier, CivilCentre, DefenseBuilding, Dock, EconomicBuilding, Emergency, Healer, MajorTech, MilitaryBuilding, MinorTech, Villager};
            let name = queue.name;
            let mut pause = if !has_base {
                !matches!(name, Dock | CivilCentre)
            } else if workers < least / 3.0 {
                !matches!(name, CitizenSoldier | Villager | Emergency)
            } else if workers < least * 2.0 / 3.0 {
                matches!(name, CivilCentre | EconomicBuilding | MilitaryBuilding | DefenseBuilding | Healer | MajorTech | MinorTech) || name.is_attack()
            } else if workers < least {
                matches!(name, CivilCentre | DefenseBuilding | MajorTech | QueueName::AttackChampions(_) | QueueName::AttackSiege(_))
            } else {
                false
            };
            if needs.contains(&(name, true)) {
                pause = false;
            }
            if pause && !queue.is_paused {
                queue.account = [0.0; 4];
            }
            queue.is_paused = pause;
            if name.is_attack() && workers < least {
                queue.plans.iter_mut().take(2).for_each(|p| p.count = 1);
            }
        }
    }

    /// Divide everything that is there among the queues.
    fn distribute(&mut self, g: &Game) {
        let resources = g.resources();
        let mut all_available = self.available(g);
        let wanted: Vec<Amounts> = self.queues.list.iter().map(|q| self.wanted(g, q, 0.6)).collect();
        for r in 0..4 {
            let available = &mut all_available[r];
            if *available < 0.0 {
                // Something that was already saved has been spent, for example at a market.
                let scale = resources[r] / (resources[r] - *available);
                *available = resources[r];
                for queue in &mut self.queues.list {
                    queue.account[r] = (scale * queue.account[r]).floor();
                    *available -= queue.account[r];
                }
            }
            if *available == 0.0 {
                self.switch(g, r);
                continue;
            }
            // Queues that need this resource now, with their priority and what they need.
            let mut needs: Vec<(usize, f64, f64)> = Vec::new();
            for (at, queue) in self.queues.list.iter_mut().enumerate() {
                let most = wanted[at][r];
                if !queue.plans.is_empty() && queue.account[r] < most && !queue.is_paused {
                    // Whoever has enough for the first plan is less important.
                    let has_enough = queue.account[r] >= queue.plans[0].total()[r];
                    needs.push((at, if has_enough { queue.priority / 2.0 } else { queue.priority }, most - queue.account[r]));
                } else if queue.account[r] > most {
                    *available += queue.account[r] - most;
                    queue.account[r] = most;
                }
            }
            let total: f64 = needs.iter().map(|(_, priority, _)| priority).sum();
            let (mut left, mut is_missing) = (*available, false);
            for (at, priority, need) in &mut needs {
                let share = (*available * *priority / total).floor();
                is_missing |= share < *need;
                let added = share.min(*need);
                self.queues.list[*at].account[r] += added;
                *need -= added;
                left -= added;
            }
            for (at, _, need) in needs.iter().filter(|_| is_missing) {
                let added = need.min(left.max(0.0));
                self.queues.list[*at].account[r] += added;
                left -= added;
            }
        }
    }

    /// With nothing left to divide, a queue may take what it needs from another that is less important.
    fn switch(&mut self, g: &Game, r: usize) {
        for to in 0..self.queues.list.len() {
            let queue = &self.queues.list[to];
            if queue.plans.is_empty() || queue.is_paused {
                continue;
            }
            let (missing, priority) = (self.wanted(g, queue, 0.0)[r] - queue.account[r], queue.priority);
            if missing <= 0.0 {
                continue;
            }
            if let Some(from) = self.queues.list.iter().position(|q| q.priority < priority && !q.gave && q.account[r] >= missing) {
                let giver = &mut self.queues.list[from];
                giver.account[r] -= missing;
                giver.gave = true;
                self.queues.list[to].account[r] += missing;
            }
        }
    }

    /// Carry out the first plan of every queue that has saved enough.
    fn start_plans(&mut self, g: &Game) {
        let names: Vec<QueueName> = self.queues.order.iter().map(|at| self.queues.list[*at].name).collect();
        for name in names {
            let queue = &mut self.queues[name];
            if queue.plans.is_empty() {
                (queue.account, queue.gave) = ([0.0; 4], false);
                continue;
            }
            if queue.is_paused || !covers(&queue.account, &queue.plans[0].total()) {
                continue;
            }
            let plan = queue.plans[0].clone();
            // The cost depends on the building, so that it can be different from what was expected.
            let Some((cost, makers)) = self.prepare(g, &plan) else { continue };
            let queue = &mut self.queues[name];
            queue.plans[0].cost = cost;
            let total = queue.plans[0].total();
            if covers(&queue.account, &total) {
                queue.account = minus(&queue.account, &total);
                queue.gave = false;
                let plan = queue.plans.remove(0);
                self.carry_out(g, plan, makers);
            }
        }
    }

    /// Workers, and with `queued` also those who are being trained.
    pub fn count_workers(&self, g: &Game, queued: bool) -> i32 {
        let own = g.my_units().filter(|o| self.notes[o.id].role == Some(Role::Worker)).count() as i32;
        own + if queued { self.trainings.iter().filter(|t| t.wishes.role == Some(Role::Worker)).map(|t| t.count).sum() } else { 0 }
    }
}
