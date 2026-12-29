//! What is researched when: phases, technologies that are always useful, and in the end anything.
use crate::computer::Computer;
use crate::config::ALLY_TECHNOLOGIES;
use crate::game::Game;
use crate::queues::QueueName;
use data::modifications::Technology;
use sim::research::Offer;
use std::sync::Arc;

/// Technologies below this price are researched at once.
const CHEAP: i32 = 400;
/// Two ways to change the army of which only one can be chosen.
const REFORMS: [&str; 2] = ["traditional_army_sele", "reformed_army_sele"];

impl Computer {
    /// Start to save for the next phase as soon as there are enough people.
    pub fn plan_next_phase(&mut self, g: &Game) {
        let is_busy = [QueueName::MajorTech, QueueName::CivilCentre, QueueName::Wonder].into_iter().any(|name| !self.queues[name].is_empty());
        let phase = self.phase(g);
        if is_busy || phase == 0 {
            return;
        }
        let Some(name) = self.phases.get(phase).cloned() else { return };
        let is_time = match phase {
            1 => self.accounted_population(g) >= self.config.second_phase,
            2 => self.config.third_phase.is_some_and(|workers| self.count_workers(g, true) > workers),
            _ => self.count_workers(g, true) > self.config.fourth_phase,
        };
        if is_time && has_researcher(g, &name) {
            self.hq.phasing = phase + 1;
            self.queues.change_priority(QueueName::MajorTech, self.config.priority(QueueName::MajorTech));
            let plan = self.technology_plan(g, &name, true);
            self.queues[QueueName::MajorTech].add(plan);
        }
    }

    /// Everything that can be researched now, without phases.
    fn researchable(&self, g: &Game) -> Vec<Arc<Technology>> {
        let mut names: Vec<String> = Vec::new();
        for building in g.my_buildings().filter(|o| o.kind.researcher.is_some()) {
            for offer in g.world.offers(building.id) {
                let offered = match offer {
                    Offer::Done => Vec::new(),
                    Offer::One(name) => vec![name],
                    Offer::Either(first, second) => vec![first, second],
                };
                names.extend(offered.into_iter().filter(|name| !names.contains(name)).collect::<Vec<_>>());
            }
        }
        names.iter().filter(|name| !self.phases.contains(name) && g.world.can_research(g.me, name)).filter_map(|name| g.world.kinds.technologies.get(name).cloned()).collect()
    }

    fn plan_technology(&mut self, g: &Game, name: &str) {
        let plan = self.technology_plan(g, name, false);
        self.queues[QueueName::MinorTech].add(plan);
    }

    /// Room for more people when there is none for houses.
    pub fn research_housing(&mut self, g: &Game) {
        self.research_effect(g, |t| t.modifications.first().is_some_and(|m| m.value == "Population/Bonus"));
    }

    pub fn research_trade(&mut self, g: &Game) {
        let is_for_traders = |t: &Technology| t.modifications.first().is_some_and(|m| m.affects.iter().any(|group| group == &["Trader"]) && ["UnitMotion/WalkSpeed", "Trader/GainMultiplier"].contains(&m.value.as_str()));
        self.research_effect(g, is_for_traders);
    }

    fn research_effect(&mut self, g: &Game, is_wanted: impl Fn(&Technology) -> bool) {
        if self.queues[QueueName::MinorTech].is_empty() && let Some(technology) = self.researchable(g).into_iter().find(|t| is_wanted(t)) {
            self.plan_technology(g, &technology.name);
        }
    }

    pub fn update_research(&mut self, g: &Game) {
        if !self.queues[QueueName::MinorTech].is_empty() || !self.queues[QueueName::MajorTech].is_empty() {
            return;
        }
        let phase = self.phase(g);
        let mut technologies = self.researchable(g);
        let wanted = self.wanted_technology(g, &technologies, phase).or_else(|| if phase >= 2 { self.useful_technology(g, &technologies, phase) } else { None });
        if let Some((name, is_urgent)) = wanted {
            if is_urgent {
                self.queues.change_priority(QueueName::MinorTech, 2.0 * self.config.priority(QueueName::MinorTech));
            }
            let plan = self.technology_plan(g, &name, false);
            self.queues[QueueName::MinorTech].add(plan.map(|p| if is_urgent { p.resetting(QueueName::MinorTech) } else { p }));
            return;
        }
        if phase < 3 {
            return;
        }
        let has_allies = g.has_allies();
        technologies.retain(|t| {
            let is_only_for = |class: &str| !t.modifications.is_empty() && t.modifications.iter().all(|m| m.affects.len() == 1 && m.affects[0] == [class]);
            let is_for_allies = t.modifications.len() == 1 && ALLY_TECHNOLOGIES.contains(&t.modifications[0].value.as_str());
            !["Healer", "Outpost", "Wall"].into_iter().any(is_only_for) && (has_allies || !is_for_allies)
        });
        if let Some(technology) = self.dice.pick(&technologies).cloned() {
            self.plan_technology(g, &technology.name);
        }
    }

    /// Whether the own workers can soon gather what is missing for a technology.
    fn is_affordable(&self, g: &Game, technology: &Technology) -> bool {
        let (available, workers) = (self.available(g), self.count_workers(g, false));
        let missing = technology.cost.iter().zip(available).map(|(cost, have)| f64::from(*cost) - have).fold(0.0, f64::max);
        f64::from(10 * workers) >= missing
    }

    /// Technologies that are always wanted as early as possible, and whether they are urgent.
    fn wanted_technology(&mut self, g: &Game, technologies: &[Arc<Technology>], phase: usize) -> Option<(String, bool)> {
        for technology in technologies {
            if technology.name.starts_with("unlock_champion") {
                return Some((technology.name.clone(), true));
            }
            if REFORMS.contains(&technology.name.as_str()) {
                return self.dice.pick(&REFORMS).map(|name| ((*name).to_owned(), true));
            }
            if phase == 1 && !self.is_affordable(g, technology) {
                continue;
            }
            let is_cheap = technology.cost.iter().sum::<i32>() < CHEAP;
            for modification in &technology.modifications {
                let is_urgent = match modification.value.as_str() {
                    "ResourceGatherer/Rates/food.fish" if self.hq.is_naval => is_cheap,
                    "ResourceGatherer/Rates/food.fruit" | "ResourceGatherer/Rates/wood.tree" => is_cheap,
                    "ResourceGatherer/Rates/food.grain" | "Attack/Ranged/MaxRange" => false,
                    path if path.starts_with("ResourceGatherer/Capacities") => false,
                    _ => continue,
                };
                return Some((technology.name.clone(), is_urgent));
            }
        }
        None
    }

    /// Technologies that are wanted from the second phase on.
    fn useful_technology(&self, g: &Game, technologies: &[Arc<Technology>], phase: usize) -> Option<(String, bool)> {
        for technology in technologies.iter().filter(|t| phase != 2 || self.is_affordable(g, t)) {
            let is_cheap = technology.cost.iter().sum::<i32>() < CHEAP;
            for modification in &technology.modifications {
                let is_urgent = match modification.value.as_str() {
                    "ResourceGatherer/Rates/stone.rock" | "ResourceGatherer/Rates/metal.ore" | "BuildingAI/DefaultArrowCount" => is_cheap,
                    "Health/RegenRate" | "Health/IdleRegenRate" => false,
                    _ => continue,
                };
                return Some((technology.name.clone(), is_urgent));
            }
        }
        None
    }
}

/// Whether an own building offers a technology, no matter whether it can be researched yet.
fn has_researcher(g: &Game, name: &str) -> bool {
    let offers = |offer: Offer| match offer {
        Offer::Done => false,
        Offer::One(other) => other == name,
        Offer::Either(first, second) => first == name || second == name,
    };
    g.my_buildings().any(|o| o.kind.researcher.is_some() && g.world.offers(o.id).into_iter().any(offers))
}
