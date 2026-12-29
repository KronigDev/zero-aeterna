//! Technologies: what can be researched where, and what they need.
use crate::fixed::{Fixed, Long};
use crate::obstacles::Id;
use crate::town::{Batch, Job};
use crate::world::{Event, GAIA, World};
use data::modifications::Requirement;

/// A place in the research panel of a building.
#[derive(Clone, Debug, PartialEq)]
pub enum Offer {
    /// Everything of this row is researched.
    Done,
    One(String),
    /// Only one of the two can be chosen.
    Either(String, String),
}

impl World {
    pub fn fulfils(&self, player: u8, requirement: &Requirement) -> bool {
        let owner = &self.players[player as usize];
        requirement.is_met(&owner.civ, &|r| match r {
            Requirement::Tech(name) => owner.researched.contains(name),
            Requirement::NotTech(name) => !owner.researched.contains(name),
            Requirement::Count(class, number) => self.kinds.words.find(class).is_some_and(|c| owner.number_of(c) >= *number),
            Requirement::Variants(class, number) => self.kinds.words.find(class).and_then(|c| owner.class_counts.get(&c)).is_some_and(|c| c.1.len() >= *number as usize),
            _ => false,
        })
    }

    pub fn can_research(&self, player: u8, name: &str) -> bool {
        let owner = &self.players[player as usize];
        let Some(technology) = self.kinds.technologies.get(name) else { return false };
        let running = |t: &String| owner.in_progress.contains(t);
        if technology.choice.as_ref().is_some_and(|(a, b)| running(a) || running(b)) || owner.in_progress.contains(name) || owner.researched.contains(name) {
            return false;
        }
        technology.pair.as_ref().is_none_or(|p| self.can_research(player, p)) && self.fulfils(player, &technology.requirement)
    }

    /// The technologies a building offers now, one for every row.
    pub fn offers(&self, id: Id) -> Vec<Offer> {
        let Some(object) = self.object(id).filter(|o| o.foundation.is_none() && o.owner != GAIA) else { return Vec::new() };
        let Some(researcher) = &object.kind.researcher else { return Vec::new() };
        let owner = &self.players[object.owner as usize];
        let all = &self.kinds.technologies;
        let names: Vec<String> = researcher.technologies.iter().map(|name| {
            let own = name.replace("{civ}", &owner.civ);
            if all.contains_key(&own) { own } else { name.replace("{civ}", "generic") }
        }).filter(|name| all.get(name).is_some_and(|t| t.requirement.is_met(&owner.civ, &|_| true)) && !owner.disabled_technologies.contains(name)).collect();
        let successor = |name: &str| names.iter().find(|n| all[*n].supersedes.as_deref() == Some(name));
        let used = |name: &String| owner.researched.contains(name) || owner.in_progress.contains(name);
        names.iter().filter(|n| all[*n].supersedes.as_ref().is_none_or(|older| !names.contains(older))).map(|first| {
            let mut current = Some(first);
            while let Some(name) = current && all[name].choice.as_ref().map_or_else(|| used(name), |(a, b)| used(a) || used(b)) {
                current = successor(name);
            }
            match current {
                None => Offer::Done,
                Some(name) => all[name].choice.clone().map_or_else(|| Offer::One(name.clone()), |(a, b)| Offer::Either(a, b)),
            }
        }).collect()
    }

    /// Price in resources and time in milliseconds at a certain building.
    pub fn research_price(&self, id: Id, name: &str) -> Option<([Fixed; 4], Long)> {
        let researcher = self.object(id)?.kind.researcher.as_ref()?;
        let technology = self.kinds.technologies.get(name)?;
        let mut price = researcher.price;
        price.iter_mut().zip(technology.cost).for_each(|(p, c)| *p = Fixed::int((*p * c).floor()));
        Some((price, Long::from(researcher.time * technology.seconds) * 1000))
    }

    /// Order a technology; false if that is not possible.
    pub fn research(&mut self, id: Id, name: &str, front: bool) -> bool {
        let offered = self.offers(id).iter().any(|o| match o {
            Offer::Done => false,
            Offer::One(a) => a == name,
            Offer::Either(a, b) => a == name || b == name,
        });
        let Some(owner) = self.object(id).map(|o| o.owner) else { return false };
        if !offered || !self.can_research(owner, name) {
            return false;
        }
        let Some((price, total)) = self.research_price(id, name) else { return false };
        if !self.enqueue(id, Batch::new(Job::Research(name.into()), price, total), front) {
            return false;
        }
        self.players[owner as usize].in_progress.insert(name.to_owned());
        true
    }

    /// A technology is known from now on.
    pub fn learn(&mut self, player: u8, name: &str) {
        let Some(technology) = self.kinds.technologies.get(name).cloned() else { return };
        let owner = &mut self.players[player as usize];
        owner.in_progress.remove(name);
        owner.researched.extend(technology.replaces.iter().cloned());
        if owner.researched.insert(name.to_owned()) {
            self.events.push(Event::Researched(player, name.into()));
            self.renew_player(player);
        }
    }

    /// Technologies that come by themselves, such as the bonuses of a people.
    pub(crate) fn learn_automatically(&mut self) {
        for player in 1..self.players.len() as u8 {
            loop {
                let owner = &self.players[player as usize];
                let next = self.automatic.iter().find(|name| {
                    let technology = &self.kinds.technologies[*name];
                    !owner.researched.contains(*name) && (technology.automatic && self.can_research(player, name) || technology.choice.as_ref().is_some_and(|(a, b)| owner.researched.contains(a) || owner.researched.contains(b)))
                });
                let Some(next) = next.cloned() else { break };
                self.learn(player, &next);
            }
        }
    }
}
