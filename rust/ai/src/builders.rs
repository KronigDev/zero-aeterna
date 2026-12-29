//! What the own people can build, and what they should not try to build again for a while.
use crate::computer::Computer;
use crate::game::Game;
use serde::{Deserialize, Serialize};
use sim::kind::Kind;
use sim::obstacles::Id;
use std::cell::RefCell;
use std::collections::BTreeMap;
use std::sync::Arc;

/// Later than any match lasts.
const NEVER: f64 = 1e9;

/// Why something cannot be built now.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Obstacle {
    /// There is no good place for it.
    Room,
    Disabled,
    Requirements,
    NoBuilder,
    Limit,
}

#[derive(Default, Serialize, Deserialize)]
pub struct Builders {
    /// Kinds that somebody can build, those of the oldest unit first.
    #[serde(skip)]
    buildable: Vec<String>,
    /// What every kind of builder can build.
    #[serde(skip)]
    known: Vec<(Arc<Kind>, Vec<String>)>,
    /// Until when something should not be tried again.
    blocked: RefCell<BTreeMap<String, (Obstacle, f64)>>,
}

impl Builders {
    pub fn update(&mut self, g: &Game) {
        let mut kinds: Vec<&Arc<Kind>> = Vec::new();
        for unit in g.my_units().filter(|u| u.kind.builder.is_some()) {
            if !kinds.iter().any(|k| Arc::ptr_eq(k, &unit.kind)) {
                kinds.push(&unit.kind);
            }
        }
        self.known.retain(|(kind, _)| kinds.iter().any(|k| Arc::ptr_eq(k, kind)));
        self.buildable.clear();
        for kind in kinds {
            let at = self.known.iter().position(|(k, _)| Arc::ptr_eq(k, kind)).unwrap_or_else(|| {
                self.known.push((kind.clone(), g.builds(kind)));
                self.known.len() - 1
            });
            for name in &self.known[at].1 {
                if !self.buildable.contains(name) {
                    self.buildable.push(name.clone());
                }
            }
        }
    }

    pub fn explain(&self) -> String {
        self.blocked.borrow().iter().map(|(name, (obstacle, until))| format!("    no {name} until second {}: {obstacle:?}\n", until.round())).collect()
    }

    pub fn is_blocked(&self, g: &Game, name: &str) -> bool {
        self.blocked.borrow().get(name).is_some_and(|(_, until)| *until > g.now)
    }

    pub fn unblock(&self, name: &str) {
        self.blocked.borrow_mut().remove(name);
    }

    pub fn block(&self, g: &Game, name: &str, seconds: f64, obstacle: Obstacle) {
        let mut blocked = self.blocked.borrow_mut();
        let entry = blocked.entry(name.to_owned()).or_insert((obstacle, 0.0));
        if entry.1 < g.now + seconds {
            *entry = (obstacle, g.now + seconds);
        }
    }

    /// Number of kinds for which there is no room.
    pub fn count_missing_room(&self, g: &Game) -> usize {
        self.blocked.borrow().values().filter(|(obstacle, until)| *obstacle == Obstacle::Room && *until > g.now).count()
    }

    /// There may be room again.
    pub fn forget_missing_room(&self) {
        self.blocked.borrow_mut().retain(|_, (obstacle, _)| *obstacle != Obstacle::Room);
    }

    pub fn has_builder(&self, name: &str) -> bool {
        self.buildable.iter().any(|b| b == name)
    }

    /// Somebody who can build this.
    pub fn builder_of(&self, g: &Game, name: &str) -> Option<Id> {
        g.my_units().find(|u| self.known.iter().any(|(kind, names)| Arc::ptr_eq(kind, &u.kind) && names.iter().any(|n| n == name))).map(|u| u.id)
    }

    /// Everything that can be built now and fulfils a condition.
    pub fn find(&self, g: &Game, condition: impl Fn(&Kind) -> bool) -> Vec<String> {
        self.buildable.iter().filter(|name| !g.is_disabled(name) && g.kind(name).is_some_and(|kind| g.is_unlocked(&kind) && condition(&kind))).cloned().collect()
    }
}

impl Computer {
    /// Whether it makes sense to plan this building; `{civ}` stands for the own people.
    pub fn can_build(&self, g: &Game, name: &str) -> bool {
        let name = &g.name(name);
        if self.builders.is_blocked(g, name) {
            return false;
        }
        let kind = g.kind(name).filter(|_| !g.is_disabled(name));
        let only_at_home = |kind: &Kind| kind.placement.as_ref().is_some_and(|p| !p.neutral && !p.ally && !p.enemy);
        let (seconds, obstacle) = match kind {
            None => (NEVER, Obstacle::Disabled),
            Some(kind) if !g.is_unlocked(&kind) => (30.0, Obstacle::Requirements),
            Some(_) if !self.builders.has_builder(name) => (120.0, Obstacle::NoBuilder),
            Some(kind) if !self.has_active_base(g) && only_at_home(&kind) => (180.0, Obstacle::Room),
            Some(kind) if g.is_limit_reached(&kind) => (90.0, Obstacle::Limit),
            Some(_) => return true,
        };
        self.builders.block(g, name, seconds, obstacle);
        false
    }
}
