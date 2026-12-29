//! The match as one computer opponent sees it: short questions about objects, kinds and players.
use crate::classes::Class;
use crate::common::Common;
use crate::place::{Place, number};
use crate::plans::Amounts;
use crate::regions::{NOWHERE, Region};
use sim::arms::{Attack, Form};
use sim::kind::{Good, Kind, Shape, Solid};
use sim::kinds::Library;
use sim::obstacles::Id;
use sim::players::Player;
use sim::town::{Batch, Job};
use sim::work::{Stage, Task};
use sim::world::{GAIA, Object, World};
use std::cell::RefCell;
use std::sync::Arc;

/// What a unit is doing.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Activity {
    Idle,
    /// Going to or working at a source.
    ToSource(Id),
    Gathering(Id),
    /// Bringing something back, first the dropsite and then the source.
    Returning(Id, Option<Id>),
    ToFight(Id),
    Fighting { target: Id, capture: bool },
    Building(Id),
    /// Walking while ready to fight.
    Marching,
    Walking,
    Garrisoning(Id),
    Trading,
    Collecting,
    Other,
}

impl Activity {
    /// Whether the unit fights or is about to.
    pub fn is_combat(self) -> bool {
        matches!(self, Self::ToFight(_) | Self::Fighting { .. })
    }

    pub fn is_gathering(self) -> bool {
        matches!(self, Self::ToSource(_) | Self::Gathering(_) | Self::Returning(..))
    }

    pub fn target(self) -> Option<Id> {
        match self {
            Self::ToSource(id) | Self::Gathering(id) | Self::Returning(id, _) | Self::ToFight(id) | Self::Fighting { target: id, .. } | Self::Building(id) | Self::Garrisoning(id) => Some(id),
            _ => None,
        }
    }
}

pub struct Game<'a> {
    pub world: &'a World,
    pub common: &'a Common,
    library: &'a RefCell<Library>,
    /// Number of the player this is about.
    pub me: u8,
    /// Seconds since the start of the match.
    pub now: f64,
}

impl<'a> Game<'a> {
    pub fn new(world: &'a World, common: &'a Common, library: &'a RefCell<Library>, me: u8) -> Self {
        Self { world, common, library, me, now: world.time as f64 / 1e6 }
    }

    // Players

    pub fn player(&self) -> &'a Player {
        &self.world.players[self.me as usize]
    }

    pub fn players(&self) -> std::ops::Range<u8> {
        1..self.world.players.len() as u8
    }

    /// Everybody is their own ally.
    pub fn is_ally(&self, player: u8) -> bool {
        self.world.is_ally(self.me, player)
    }

    pub fn is_mutual_ally(&self, player: u8) -> bool {
        self.world.is_mutual_ally(self.me, player)
    }

    pub fn is_enemy(&self, player: u8) -> bool {
        self.world.is_enemy(self.me, player)
    }

    pub fn is_neutral(&self, player: u8) -> bool {
        self.world.is_neutral(self.me, player)
    }

    pub fn is_exclusive_ally(&self, player: u8) -> bool {
        player != self.me && self.is_ally(player)
    }

    pub fn is_active(&self, player: u8) -> bool {
        self.world.players[player as usize].state == sim::players::State::Active
    }

    pub fn has_allies(&self) -> bool {
        self.players().any(|p| self.is_exclusive_ally(p) && self.is_active(p))
    }

    pub fn resources(&self) -> [f64; 4] {
        self.player().resources.map(|r| r.to_f64())
    }

    /// People alive and in training.
    pub fn population(&self) -> i32 {
        self.player().population + self.player().reserved
    }

    /// Seconds until the end of the ceasefire.
    pub fn ceasefire_left(&self) -> Option<f64> {
        self.world.race.ceasefire_ends.map(|end| end as f64 / 1e6 - self.now).filter(|left| *left > 0.0)
    }

    pub fn has_victory(&self, victory: sim::rules::Victory) -> bool {
        self.world.rules.victory.contains(&victory)
    }

    pub fn allied_victory(&self) -> bool {
        self.world.rules.allied_victory
    }

    // Kinds

    /// `{civ}` stands for the own people.
    pub fn name(&self, name: &str) -> String {
        name.replace("{civ}", &self.player().civ)
    }

    /// Values of a kind as they apply to the own people now.
    pub fn kind(&self, name: &str) -> Option<Arc<Kind>> {
        self.library.borrow_mut().kind(&self.world.kinds, name, self.me)
    }

    pub fn is(&self, kind: &Kind, class: Class) -> bool {
        self.common.classes.is(kind, class)
    }

    pub fn is_any(&self, kind: &Kind, classes: &[Class]) -> bool {
        classes.iter().any(|c| self.is(kind, *c))
    }

    pub fn is_all(&self, kind: &Kind, classes: &[Class]) -> bool {
        classes.iter().all(|c| self.is(kind, *c))
    }

    /// The player may not have this at all.
    pub fn is_disabled(&self, name: &str) -> bool {
        self.player().disabled_kinds.contains(name)
    }

    pub fn exists(&self, name: &str) -> bool {
        !self.is_disabled(name) && self.kind(name).is_some()
    }

    /// Whether everything that this kind needs is there.
    pub fn is_unlocked(&self, kind: &Kind) -> bool {
        self.world.fulfils(self.me, &kind.requirement)
    }

    /// Whether the limit of its sort is reached.
    pub fn is_limit_reached(&self, kind: &Kind) -> bool {
        kind.sort().is_some_and(|sort| !self.player().has_room_for(sort, 1))
    }

    /// Kinds that somebody trains or builds, with the placeholders replaced and without what does not exist.
    pub fn resolve(&self, names: &[String], native: &str) -> Vec<String> {
        let civ = &self.player().civ;
        names.iter().map(|n| n.replace("{civ}", civ).replace("{native}", native)).filter(|n| self.kind(n).is_some()).collect()
    }

    pub fn trains(&self, object: &Object) -> Vec<String> {
        if object.foundation.is_some() { Vec::new() } else { self.kind_trains(&object.kind) }
    }

    pub fn kind_trains(&self, kind: &Kind) -> Vec<String> {
        kind.trainer.as_ref().map(|t| self.resolve(&t.kinds, &kind.civ)).unwrap_or_default()
    }

    pub fn builds(&self, kind: &Kind) -> Vec<String> {
        kind.builder.as_ref().map(|(_, names)| self.resolve(names, &kind.civ)).unwrap_or_default()
    }

    // Objects

    pub fn object(&self, id: Id) -> Option<&'a Object> {
        self.world.object(id).filter(|o| o.formation.is_none())
    }

    pub fn objects(&self, ids: &'a [Id]) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        let world = self.world;
        ids.iter().filter_map(|id| world.object(*id))
    }

    pub fn units_of(&self, player: u8) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        self.objects(&self.common.units[player as usize])
    }

    /// Buildings and building sites.
    pub fn structures_of(&self, player: u8) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        self.objects(&self.common.structures[player as usize])
    }

    pub fn my_units(&self) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        self.units_of(self.me)
    }

    pub fn my_structures(&self) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        self.structures_of(self.me)
    }

    pub fn my_sites(&self) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        self.my_structures().filter(|o| o.foundation.is_some())
    }

    pub fn my_buildings(&self) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        self.my_structures().filter(|o| o.foundation.is_none())
    }

    /// Own buildings of a class, building sites included.
    pub fn my(&self, class: Class) -> impl Iterator<Item = &'a Object> + Clone + use<'a, '_> {
        self.my_structures().filter(move |o| self.is(&o.kind, class))
    }

    pub fn have(&self, class: Class) -> bool {
        self.my(class).next().is_some()
    }

    pub fn count(&self, class: Class) -> usize {
        self.my(class).count()
    }

    pub fn have_site(&self, class: Class) -> bool {
        self.my_sites().any(|o| self.is(&o.kind, class))
    }

    /// Own buildings that train or research something.
    pub fn my_facilities(&self) -> impl Iterator<Item = &'a Object> + Clone + use<'a> {
        self.my_buildings().filter(|o| o.kind.trainer.is_some())
    }

    /// Civic centres of all players.
    pub fn centers(&self) -> impl Iterator<Item = &'a Object> + use<'a, '_> {
        let mut ids: Vec<Id> = self.common.structures.iter().flatten().copied().filter(|id| self.world.object(*id).is_some_and(|o| self.is(&o.kind, Class::CivCentre))).collect();
        ids.sort_unstable();
        ids.into_iter().filter_map(|id| self.world.object(id))
    }

    pub fn is_mine(&self, object: &Object) -> bool {
        object.owner == self.me
    }

    /// Place of an object that is not inside another one.
    pub fn at(&self, object: &Object) -> Option<Place> {
        if object.inside.is_some() { None } else { self.world.body(object.id).map(|b| Place::from(b.position)) }
    }

    pub fn place_of(&self, id: Id) -> Option<Place> {
        self.object(id).and_then(|o| self.at(o))
    }

    /// Place of an object or, if it is inside, of what it is in.
    pub fn whereabouts(&self, object: &Object) -> Option<Place> {
        self.at(object).or_else(|| self.at(self.object(object.inside?)?))
    }

    pub fn health_share(&self, object: &Object) -> f64 {
        object.kind.health.as_ref().map_or(1.0, |h| number(object.health) / number(h.max).max(1.0))
    }

    pub fn is_hurt(&self, object: &Object) -> bool {
        object.kind.health.as_ref().is_some_and(|h| object.health < h.max)
    }

    pub fn needs_repair(&self, object: &Object) -> bool {
        object.foundation.is_none() && object.kind.repair_ratio.is_some() && self.is_hurt(object)
    }

    pub fn is_decaying(&self, object: &Object) -> bool {
        object.foundation.is_none() && self.world.decays_to(object.id).is_some()
    }

    pub fn is_idle(&self, object: &Object) -> bool {
        self.activity(object) == Activity::Idle
    }

    pub fn activity(&self, object: &Object) -> Activity {
        let stage = object.orders.stage;
        let Some(order) = object.orders.list.front() else { return Activity::Idle };
        match &order.task {
            Task::Gather { target, .. } => match stage {
                Stage::Delivering(dropsite) => Activity::Returning(dropsite, Some(*target)),
                Stage::Working { .. } => Activity::Gathering(*target),
                _ => Activity::ToSource(*target),
            },
            Task::Return(dropsite) => Activity::Returning(*dropsite, None),
            Task::Repair { target, .. } => Activity::Building(*target),
            Task::Attack { target, form, .. } => match stage {
                Stage::Striking { .. } => Activity::Fighting { target: *target, capture: *form == Some(Form::Capture) },
                _ => Activity::ToFight(*target),
            },
            Task::Heal(target) => match stage {
                Stage::Striking { .. } => Activity::Fighting { target: *target, capture: false },
                _ => Activity::ToFight(*target),
            },
            Task::WalkAndFight(_) | Task::Patrol(_) => Activity::Marching,
            Task::Walk(_) | Task::WalkTo(..) | Task::GatherNear { .. } => Activity::Walking,
            Task::Garrison(target) | Task::Occupy(target) => Activity::Garrisoning(*target),
            Task::Trade { .. } => Activity::Trading,
            Task::Treasure(_) | Task::TreasureNear(_) => Activity::Collecting,
            // Keeping one's place in a formation is as good as following its leader.
            Task::Form { leader, .. } => self.world.object(*leader).map_or(Activity::Idle, |l| if l.orders.list.is_empty() { Activity::Idle } else { Activity::Marching }),
            _ => Activity::Other,
        }
    }

    pub fn carries(&self, object: &Object) -> Option<(usize, f64)> {
        object.carrying.map(|(good, amount)| (good.resource as usize, number(amount)))
    }

    /// How fast somebody gathers from a source, in units per second.
    pub fn gather_rate(&self, kind: &Kind, good: Good) -> f64 {
        kind.gatherer.as_ref().and_then(|g| g.rates.iter().find(|(own, _)| *own == good)).map_or(0.0, |(_, rate)| number(*rate))
    }

    pub fn can_gather(&self, kind: &Kind, resource: usize) -> bool {
        kind.gatherer.as_ref().is_some_and(|g| g.rates.iter().any(|(good, rate)| good.resource as usize == resource && rate.0 > 0))
    }

    /// Current rate of somebody who gathers. Bringing something back is a part of that.
    pub fn current_rate(&self, object: &Object) -> f64 {
        let (Activity::ToSource(id) | Activity::Gathering(id) | Activity::Returning(_, Some(id))) = self.activity(object) else { return 0.0 };
        self.object(id).and_then(|o| o.kind.supply.as_ref()).map_or(0.0, |s| self.gather_rate(&object.kind, s.good))
    }

    /// What is left at a source.
    pub fn amount_at(&self, object: &Object) -> f64 {
        object.stock.as_ref().map_or(0.0, |s| s.amount.map_or(f64::MAX, number))
    }

    pub fn gatherers_at(&self, object: &Object) -> usize {
        object.stock.as_ref().map_or(0, |s| s.gatherers.len())
    }

    pub fn accepts(&self, kind: &Kind, resource: usize) -> bool {
        kind.dropsite.as_ref().is_some_and(|d| d.accepts[resource])
    }

    /// Finished buildings and units where the own people can deliver a resource, those of allies included if they share.
    pub fn dropsites(&self, resource: usize) -> Vec<&'a Object> {
        let shared = self.player().researched.contains("unlock_shared_dropsites");
        let mut found: Vec<&Object> = Vec::new();
        for player in self.players().filter(|p| *p == self.me || shared && self.is_mutual_ally(*p)) {
            found.extend(self.structures_of(player).chain(self.units_of(player)).filter(|o| o.foundation.is_none() && self.accepts(&o.kind, resource) && (player == self.me || o.shares)));
        }
        found
    }

    /// Everything that waits to be trained or researched in a building.
    pub fn queue(&self, object: &'a Object) -> impl Iterator<Item = &'a Batch> + use<'a> {
        object.production.queue.iter()
    }

    /// Seconds until a building has finished everything it was told to make.
    pub fn queue_seconds(&self, object: &Object) -> f64 {
        object.production.queue.iter().map(|b| b.left.to_f64()).sum::<f64>() / 1000.0
    }

    /// Room that everybody inside takes.
    pub fn occupied(&self, object: &Object) -> f64 {
        number(self.world.occupied(object.id))
    }

    // Regions

    /// Region of people and buildings. Docks sometimes stand completely in the water, but their back is on land.
    pub fn land_of(&self, object: &Object) -> Region {
        let Some(place) = self.at(object) else {
            return object.inside.and_then(|h| self.object(h)).map_or(NOWHERE, |h| self.land_of(h));
        };
        let regions = &self.common.regions;
        let region = regions.land_at(place);
        if region > NOWHERE || !object.kind.placement.as_ref().is_some_and(|p| p.on_shore) {
            return region;
        }
        let half = match object.kind.footprint {
            Some(Shape::Square(_, depth)) => number(depth) / 2.0,
            Some(Shape::Circle(radius)) => number(radius),
            None => 0.0,
        };
        self.first_region(object.id, place, -half, |p| regions.land_at(p))
    }

    /// Region of the water where a ship is or a dock stands.
    pub fn sea_of(&self, object: &Object) -> Region {
        let Some(place) = self.whereabouts(object) else { return NOWHERE };
        let regions = &self.common.regions;
        let region = regions.sea_at(place);
        if region > NOWHERE || !object.kind.placement.as_ref().is_some_and(|p| p.on_shore) {
            return region;
        }
        self.first_region(object.id, place, 15.0, |p| regions.sea_at(p))
    }

    /// Look for a region in steps of 3 in front of or behind an object.
    fn first_region(&self, id: Id, place: Place, reach: f64, at: impl Fn(Place) -> Region) -> Region {
        let Some(angle) = self.world.body(id).map(|b| b.angle) else { return NOWHERE };
        let steps = (1..).map(|n| f64::from(n) * 3.0).take_while(|d| *d < reach.abs());
        steps.map(|d| at(place.ahead(angle, d * reach.signum()))).find(|r| *r > NOWHERE).unwrap_or(NOWHERE)
    }

    pub fn owner_of_land(&self, place: Place) -> u8 {
        self.world.territories.owner(place.exact())
    }

    /// Land where the own people can work: nobody's or that of an ally.
    pub fn is_friendly_land(&self, place: Place) -> bool {
        let owner = self.owner_of_land(place);
        owner == GAIA || self.is_ally(owner)
    }

    /// Whether a straight line leads through the land of an enemy.
    pub fn crosses_enemy_land(&self, from: Place, to: Place) -> bool {
        let steps = (from.distance(to) / 70.0).floor() + 1.0;
        (1..steps as i32).map(|i| f64::from(i) / steps).any(|part| {
            let owner = self.owner_of_land(Place::new(from.x + (to.x - from.x) * part, from.z + (to.z - from.z) * part));
            owner != GAIA && self.is_enemy(owner)
        })
    }
}

/// How much of a building site is finished in whole percent. Finished buildings have no progress.
pub fn progress(object: &Object) -> Option<f64> {
    object.foundation.as_ref().map(|site| (number(site.progress) * 100.0).floor())
}

/// Whether nobody has started to work on a building site.
pub fn is_untouched(object: &Object) -> bool {
    progress(object) == Some(0.0)
}

/// What somebody's current order is about.
pub fn target(object: &Object) -> Option<Id> {
    object.orders.list.front().and_then(|order| order.task.target())
}

/// The building that somebody takes over or is on the way to.
pub fn captures(object: &Object) -> Option<Id> {
    if let Some(Task::Attack { target, form: Some(Form::Capture), .. }) = object.orders.list.front().map(|order| &order.task) { Some(*target) } else { None }
}

pub fn flees(object: &Object) -> bool {
    matches!(object.orders.list.front().map(|order| &order.task), Some(Task::Flee { .. }))
}

/// How many people a kind counts for.
pub fn people(kind: &Kind) -> i32 {
    kind.cost.as_ref().map_or(0, |c| c.population)
}

/// What one of a kind costs, before the building where it is made changes anything.
pub fn cost(kind: &Kind) -> Amounts {
    kind.cost.as_ref().map_or([0.0; 4], |c| c.resources.map(number))
}

/// Kind and number of a batch of units.
pub fn units_in(batch: &Batch) -> Option<(&Arc<Kind>, i32)> {
    if let Job::Units(kind, count) = &batch.job { Some((kind, *count)) } else { None }
}

pub fn has_arrows(kind: &Kind) -> bool {
    kind.arms.arrows.is_some() && attack(kind, Form::Ranged).is_some()
}

pub fn attack(kind: &Kind, form: Form) -> Option<&Attack> {
    kind.arms.attacks.iter().find(|a| a.form == form)
}

/// Half the length of the longer side of the footprint.
pub fn half_size(kind: &Kind) -> f64 {
    match kind.footprint {
        Some(Shape::Square(width, depth)) => number(width).max(number(depth)) / 2.0,
        Some(Shape::Circle(radius)) => number(radius),
        None => 0.0,
    }
}

/// Radius of a circle around the footprint.
pub fn footprint_radius(kind: &Kind) -> f64 {
    match kind.footprint {
        Some(Shape::Square(width, depth)) => (number(width) * number(width) + number(depth) * number(depth)).sqrt() / 2.0,
        Some(Shape::Circle(radius)) => number(radius),
        None => 0.0,
    }
}

/// Radius of the circles inside and around the area where nothing else can stand.
pub fn obstruction_radius(kind: &Kind) -> (f64, f64) {
    let Some(obstruction) = &kind.obstruction else { return (0.0, 0.0) };
    match &obstruction.solid {
        Solid::Unit => {
            let clearance = kind.motion.as_ref().map_or(0.0, |m| number(sim::ground::Use::Walk(m.passability).clearance()));
            (clearance, clearance)
        }
        Solid::Static(parts) => {
            let right = parts.iter().map(|(at, width, _)| number(at.x) + number(*width) / 2.0).fold(0.0, f64::max);
            let left = parts.iter().map(|(at, width, _)| number(*width) / 2.0 - number(at.x)).fold(0.0, f64::max);
            let front = parts.iter().map(|(at, _, depth)| number(at.z) + number(*depth) / 2.0).fold(0.0, f64::max);
            let back = parts.iter().map(|(at, _, depth)| number(*depth) / 2.0 - number(at.z)).fold(0.0, f64::max);
            let (width, depth) = (right.max(left), front.max(back));
            (width.min(depth), (width * width + depth * depth).sqrt())
        }
    }
}
