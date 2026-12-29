//! Things that a computer opponent wants to have and saves for: units, buildings and technologies.
use crate::notes::{BaseId, Role, Shelter};
use crate::place::Place;
use crate::queues::QueueName;
use crate::regions::Region;
use serde::{Deserialize, Serialize};
use sim::obstacles::Id;

/// Food, wood, stone and metal.
pub type Amounts = [f64; 4];

pub fn sum(amounts: &Amounts) -> f64 {
    amounts.iter().sum()
}

/// Whether everything in `cost` is there.
pub fn covers(have: &Amounts, cost: &Amounts) -> bool {
    have.iter().zip(cost).all(|(h, c)| h >= c)
}

pub fn plus(a: &Amounts, b: &Amounts) -> Amounts {
    std::array::from_fn(|r| a[r] + b[r])
}

pub fn minus(a: &Amounts, b: &Amounts) -> Amounts {
    std::array::from_fn(|r| a[r] - b[r])
}

pub fn times(a: &Amounts, factor: f64) -> Amounts {
    a.map(|v| v * factor)
}

/// What a new unit is meant for or where a building is meant to be.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Wishes {
    /// The town, or 0 for any.
    pub base: Option<BaseId>,
    pub sea: Option<Region>,

    pub role: Option<Role>,
    /// Number of the attack that the unit belongs to.
    pub plan: Option<i32>,
    /// Part of the attack that the unit belongs to.
    pub squad: Option<String>,
    pub is_support: bool,
    pub trainer: Option<Id>,
    /// Region of the land where the unit is needed.
    pub land: Option<Region>,
    /// The unit stays inside the building where it is trained.
    pub shelter: Option<Shelter>,

    /// Regions where a dock can stand.
    pub lands: Option<Vec<Region>>,
    pub is_overseas: bool,
    /// As close as possible to this place, because it is the first building.
    pub near: Option<Place>,
    /// The resource because of which a building is needed.
    pub resource: Option<usize>,
    /// What trading with this market should bring.
    pub gain: Option<f64>,
    pub favored_base: Option<BaseId>,
    /// In the town that is closest to the enemies.
    pub is_military: bool,
    /// Needed for the next phase.
    pub is_urgent: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub enum What {
    /// The number of units can grow up to `most` when more of the same are wanted.
    Units { most: i32 },
    /// Houses wait until there is hardly any room left for people.
    Building { place: Option<Place>, waits_for_need: bool },
    /// With `now` everything else that is made in the same building is dropped.
    Technology { now: bool },
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Plan {
    pub what: What,
    pub name: String,
    pub wishes: Wishes,
    /// For one unit.
    pub cost: Amounts,
    pub count: i32,
    /// This queue gets back its normal priority as soon as the plan is carried out or dropped.
    pub resets: Option<QueueName>,
}

impl Plan {
    pub fn total(&self) -> Amounts {
        times(&self.cost, f64::from(self.count))
    }

    pub fn resetting(mut self, queue: QueueName) -> Self {
        self.resets = Some(queue);
        self
    }

    pub fn is_technology(&self) -> bool {
        matches!(self.what, What::Technology { .. })
    }
}
