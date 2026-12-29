//! Notices when the own people are close to defeat, and tells the allies.
use crate::computer::Computer;
use crate::game::Game;
use serde::{Deserialize, Serialize};

/// Numbers that tell how well a people is doing.
#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize)]
struct Strength {
    people: f64,
    structures: f64,
    /// Buildings that hold land.
    roots: f64,
}

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct Emergency {
    /// The best numbers so far, or those at the beginning of the emergency.
    reference: Strength,
    is_emergency: bool,
}

impl Strength {
    fn now(g: &Game) -> Self {
        let roots = g.my_structures().filter(|o| o.kind.territory.as_ref().is_some_and(|t| t.root)).count();
        Self { people: f64::from(g.population()), structures: g.my_structures().count() as f64, roots: roots as f64 }
    }
}

impl Computer {
    pub fn start_emergency(&mut self, g: &Game) {
        self.emergency.reference = Strength::now(g);
    }

    pub fn update_emergency(&mut self, g: &Game) {
        let (now, before) = (Strength::now(g), self.emergency.reference);
        if self.emergency.is_emergency {
            let has_grown = now.people > before.people * 1.2 && now.structures > before.structures * 1.2;
            if has_grown || now.roots > before.roots {
                self.emergency = Emergency { reference: now, is_emergency: false };
                self.announce_emergency(false);
            }
            return;
        }
        let config = &self.config;
        let is_low = |now: f64, before: f64, limit: f64| now == 0.0 || now < before * limit;
        let has_lost_people = is_low(now.people, before.people, config.critical_population) && is_low(now.structures, before.structures, config.critical_structures);
        let has_lost_land = before.roots > 0.0 && now.roots <= before.roots * config.critical_roots;
        if has_lost_people || has_lost_land {
            self.emergency = Emergency { reference: now, is_emergency: true };
            self.announce_emergency(true);
            return;
        }
        self.emergency.reference = Strength { people: now.people.max(before.people), structures: now.structures.max(before.structures), roots: now.roots.max(before.roots) };
    }
}
