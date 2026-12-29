//! The towns of a computer opponent and how people, buildings and land are divided among them.
use crate::classes::Class;
use crate::common::News;
use crate::computer::Computer;
use crate::config::Difficulty;
use crate::game::Game;
use crate::notes::{BUSY, BaseId, NEW_BASE, NEW_OUTPOST, Role, Subrole, TRAVELS};
use crate::plans::Amounts;
use crate::regions::Region;
use serde::{Deserialize, Serialize};
use sim::commands::Command;
use sim::obstacles::Id;
use sim::work::Task;
use sim::world::Object;
use std::collections::{BTreeMap, BTreeSet};

/// People and buildings without a town belong to this one.
pub const NO_BASE: BaseId = 1;
/// Farthest source that counts for a dropsite.
const REACH: f64 = 360.0;

/// A source in reach of a dropsite.
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
pub struct Source {
    pub dropsite: Id,
    pub id: Id,
    pub square: f64,
}

/// How many gatherers were seen at work and on the way back, to find out whether another dropsite is needed.
#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize)]
pub struct Travel {
    pub next_check: u32,
    pub at_work: u32,
    pub on_the_way: u32,
}

/// How a town comes into being.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Origin {
    Center,
    Site,
    Captured,
    /// Around a dock.
    Outpost,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Base {
    pub id: BaseId,
    /// The civic centre.
    pub anchor: Option<Id>,
    pub land: Region,
    /// The civic centre has first to be built.
    pub is_site: bool,
    /// Soldiers to train as soon as the centre stands.
    pub defenders: i32,
    pub next_check: f64,
    pub travel: [Travel; 4],
    /// Sources of every resource that are close, not so close and far away from dropsites, the closest first.
    pub sources: [[Vec<Source>; 3]; 4],
    dropsites: BTreeSet<Id>,
}

impl Base {
    fn new(id: BaseId, land: Region, defenders: i32) -> Self {
        Self { id, anchor: None, land, is_site: false, defenders, next_check: 0.0, travel: Default::default(), sources: Default::default(), dropsites: BTreeSet::new() }
    }

    /// What is left at the sources, up to a number of distances.
    pub fn resource_level(&self, g: &Game, resource: usize, distances: usize) -> f64 {
        self.sources_within(g, resource, distances).iter().map(|o| g.amount_at(o)).sum()
    }

    /// Food that can really be gathered. Nobody may do that on the land of an enemy; 0 A.D. counts it all the same, waits
    /// for berries beside an enemy town and forgets to make fields.
    pub fn food_level(&self, g: &Game, distances: usize) -> f64 {
        let sources = self.sources_within(g, 0, distances);
        sources.iter().filter(|o| g.at(o).is_none_or(|place| g.is_friendly_land(place))).map(|o| g.amount_at(o)).sum()
    }

    fn sources_within<'a>(&self, g: &Game<'a>, resource: usize, distances: usize) -> Vec<&'a Object> {
        let mut ids: Vec<Id> = self.sources[resource][..distances].iter().flatten().map(|s| s.id).collect();
        // A source can be in reach of several dropsites.
        ids.sort_unstable();
        ids.dedup();
        ids.iter().filter_map(|id| g.object(*id)).collect()
    }
}

#[derive(Default, Serialize, Deserialize)]
pub struct Bases {
    /// The first one is for everybody without a town. They are never removed, so that the number follows from the place.
    pub list: Vec<Base>,
    current: usize,
    /// Town of every tile, 0 for none.
    pub tiles: Vec<BaseId>,
    /// Gatherers that were sent to a source since the last time.
    pub sent: BTreeMap<Id, i32>,
    /// The same for every resource.
    sent_for: [f64; 4],
    rates: Option<Amounts>,
}

impl Bases {
    pub fn get(&self, id: BaseId) -> Option<&Base> {
        self.list.get(usize::try_from(id).ok()?.checked_sub(1)?)
    }

    pub fn get_mut(&mut self, id: BaseId) -> Option<&mut Base> {
        self.list.get_mut(usize::try_from(id).ok()?.checked_sub(1)?)
    }

    /// All real towns.
    pub fn towns(&self) -> impl Iterator<Item = &Base> {
        self.list.iter().skip(1)
    }

    /// Whether nothing of a resource is left in reach of any dropsite.
    pub fn is_exhausted(&self, resource: usize) -> bool {
        self.towns().all(|b| b.sources[resource].iter().all(Vec::is_empty))
    }

    pub fn count_sent(&self, source: Id) -> i32 {
        self.sent.get(&source).copied().unwrap_or(0)
    }

    pub fn note_sent(&mut self, source: Id, by: i32) {
        *self.sent.entry(source).or_default() += by;
    }

    pub fn note_sent_for(&mut self, resource: usize) {
        self.sent_for[resource] += 1.0;
        if let Some(rates) = &mut self.rates {
            rates[resource] += 0.5;
        }
    }
}

impl Computer {
    pub fn start_bases(&mut self, g: &Game) {
        self.bases.tiles = vec![0; g.world.territories.owners.len()];
        self.bases.list.push(Base::new(NO_BASE, 0, 0));
        for center in g.my(Class::CivCentre) {
            self.create_base(g, center, if center.foundation.is_some() { Origin::Site } else { Origin::Center });
        }
    }

    /// Finished civic centres.
    pub fn count_active_bases(&self, g: &Game) -> usize {
        self.bases.towns().filter(|b| b.anchor.and_then(|id| g.object(id)).is_some_and(|o| o.foundation.is_none())).count()
    }

    pub fn has_active_base(&self, g: &Game) -> bool {
        self.count_active_bases(g) > 0
    }

    /// Whether there is a civic centre or at least a building site for one.
    pub fn has_potential_base(&self, g: &Game) -> bool {
        self.bases.towns().any(|b| b.anchor.is_some_and(|id| g.object(id).is_some()))
    }

    pub fn units_in_base<'a>(&self, g: &Game<'a>, base: BaseId) -> impl Iterator<Item = &'a Object> + Clone + use<'a, '_> {
        g.my_units().filter(move |u| self.notes[u.id].base == Some(base))
    }

    pub fn workers_of<'a>(&self, g: &Game<'a>, base: BaseId) -> impl Iterator<Item = &'a Object> + Clone + use<'a, '_> {
        self.units_in_base(g, base).filter(|u| self.notes[u.id].role == Some(Role::Worker))
    }

    pub fn buildings_of<'a>(&self, g: &Game<'a>, base: BaseId) -> impl Iterator<Item = &'a Object> + Clone + use<'a, '_> {
        g.my_structures().filter(move |o| self.notes[o.id].base == Some(base))
    }

    /// Create a town around a building or use one on the same land that has lost its centre.
    fn create_base(&mut self, g: &Game, object: &Object, origin: Origin) -> BaseId {
        let land = g.land_of(object);
        let on_land: Vec<&Base> = self.bases.towns().filter(|b| b.land == land).collect();
        let known = if origin == Origin::Outpost {
            on_land.iter().find(|b| b.anchor.is_some()).or_else(|| on_land.first())
        } else {
            on_land.iter().find(|b| b.anchor.is_none())
        };
        let known = known.map(|b| b.id);
        if let Some(base) = known.and_then(|id| self.bases.get_mut(id)) {
            (base.is_site, base.defenders) = (false, 0);
        }
        let id = known.unwrap_or_else(|| {
            let level = self.config.difficulty.number() as i32;
            let defenders = if self.config.difficulty > Difficulty::Easy && matches!(origin, Origin::Site | Origin::Captured) { 3 + 2 * (level - 3) } else { 0 };
            let id = self.bases.list.len() as BaseId + 1;
            self.bases.list.push(Base { is_site: origin == Origin::Site, ..Base::new(id, land, defenders) });
            id
        });
        if origin != Origin::Outpost && let Some(base) = self.bases.get_mut(id) {
            (base.anchor, base.land) = (Some(object.id), land);
            self.notes.edit(object.id).is_anchor = true;
        }
        self.notes.edit(object.id).base = Some(id);
        id
    }

    /// Give somebody or something to a town.
    pub fn assign_to_base(&mut self, g: &Game, id: BaseId, object: &Object) {
        self.notes.edit(object.id).base = Some(id);
        if object.foundation.is_none() && object.kind.dropsite.is_some() && !g.is(&object.kind, Class::Unit) {
            self.add_dropsite(g, id, object);
        }
    }

    /// Find all sources in reach of a dropsite. Animals and fields are looked for when they are needed.
    fn add_dropsite(&mut self, g: &Game, id: BaseId, dropsite: &Object) {
        let (Some(place), Some(accepted)) = (g.at(dropsite), dropsite.kind.dropsite.as_ref()) else { return };
        let land = if id == NO_BASE { g.land_of(dropsite) } else { self.bases.get(id).map_or(0, |b| b.land) };
        let Some(base) = self.bases.get_mut(id) else { return };
        if !base.dropsites.insert(dropsite.id) {
            return;
        }
        for resource in (0..4).filter(|r| accepted.accepts[*r]) {
            let lists = &mut base.sources[resource];
            for source in g.objects(&g.common.sources[resource]) {
                let Some(square) = g.at(source).map(|at| at.square(place)).filter(|square| *square < REACH * REACH) else { continue };
                if g.land_of(source) == land {
                    let list = if square < REACH * REACH / 16.0 { 0 } else if square < REACH * REACH / 4.0 { 1 } else { 2 };
                    lists[list].push(Source { dropsite: dropsite.id, id: source.id, square });
                }
            }
            lists.iter_mut().for_each(|list| list.sort_by(|a, b| a.square.total_cmp(&b.square)));
        }
        // Allies can use everything except the centre, where something should be left for the own people.
        let shared = base.anchor != Some(dropsite.id);
        self.orders.push(Command::ShareDropsites { ids: vec![dropsite.id], shared });
    }

    fn remove_dropsite(&mut self, id: BaseId, dropsite: Id) {
        if let Some(base) = self.bases.get_mut(id) && base.dropsites.remove(&dropsite) {
            base.sources.iter_mut().flatten().for_each(|list| list.retain(|s| s.dropsite != dropsite));
        }
    }

    /// Move somebody or something to another town.
    pub fn change_base(&mut self, g: &Game, to: BaseId, object: &Object) {
        if let Some(from) = self.notes[object.id].base {
            self.remove_dropsite(from, object.id);
        }
        self.assign_to_base(g, to, object);
    }

    fn lose_anchor(&mut self, id: BaseId) {
        if let Some(base) = self.bases.get_mut(id) {
            (base.anchor, base.defenders) = (None, 0);
        }
    }

    /// The closest town, if possible on the same land. Buildings can only belong to a town on the same land.
    pub fn best_base(&self, g: &Game, object: &Object, except: Option<BaseId>) -> Option<BaseId> {
        let is_building = g.is(&object.kind, Class::Structure);
        let nothing = (!is_building).then_some(NO_BASE);
        let Some(place) = g.whereabouts(object) else { return Some(NO_BASE) };
        let land = g.land_of(object);
        let mut best: Option<(f64, BaseId)> = None;
        for base in self.bases.towns().filter(|b| except != Some(b.id) && (!is_building || b.land == land)) {
            let anchor = base.anchor.and_then(|id| g.place_of(id));
            let Some(at) = anchor.or_else(|| self.buildings_of(g, base.id).find_map(|o| g.at(o))) else { continue };
            // Other islands and towns without a centre only if there is nothing else.
            let far = f64::from(u8::from(base.land != land) + u8::from(base.anchor.is_none())) * 5e7;
            let distance = at.square(place) + far;
            if best.is_none_or(|(least, _)| distance <= least) {
                best = Some((distance, base.id));
            }
        }
        best.map(|(_, id)| id).or(nothing)
    }

    /// The closest finished civic centre on the same land.
    pub fn nearest_town<'a>(&self, g: &Game<'a>, object: &Object) -> Option<&'a Object> {
        let (place, land) = (g.whereabouts(object)?, g.land_of(object));
        let centers = self.bases.towns().filter(|b| b.land == land).filter_map(|b| g.object(b.anchor?)).filter(|o| o.foundation.is_none());
        centers.filter_map(|o| Some((g.at(o)?.square(place), o))).min_by(|a, b| a.0.total_cmp(&b.0)).map(|(_, o)| o)
    }

    pub fn bases_news(&mut self, g: &Game, news: &[&News]) {
        let mut has_new = false;
        for item in news {
            if let News::Gone(gone) = item && gone.owner == self.me && let Some(base) = self.notes[gone.id].base {
                self.remove_dropsite(base, gone.id);
                if self.notes[gone.id].is_anchor {
                    self.lose_anchor(base);
                }
            }
        }
        for item in news {
            if let News::Promoted(id) = item && let Some(unit) = g.object(*id).filter(|o| g.is_mine(o)) && self.notes[*id].base.is_some() && self.notes[*id].role == Some(Role::Worker) {
                // They may gather differently now, or not at all.
                let note = self.notes.edit(*id);
                note.subrole = Some(Subrole::Idle);
                if unit.kind.gatherer.is_none() {
                    (note.gather, note.supply, note.role) = (None, None, None);
                    self.give_role(g, unit);
                }
            }
        }
        for item in news {
            let News::Created(id) = item else { continue };
            let Some(site) = g.object(*id).filter(|o| g.is_mine(o) && o.foundation.is_some()) else { continue };
            let (origin, count) = match self.notes[*id].base {
                Some(NEW_BASE) => (Origin::Site, 10),
                Some(NEW_OUTPOST) => (Origin::Outpost, 4),
                _ => continue,
            };
            let base = self.create_base(g, site, origin);
            for worker in self.pick_workers(g, base, count) {
                let note = self.notes.edit(worker);
                (note.base, note.subrole, note.site) = (Some(base), Some(Subrole::Builder), Some(*id));
            }
        }
        for item in news {
            let News::Finished(id) = item else { continue };
            let Some(building) = g.object(*id).filter(|o| g.is_mine(o)) else { continue };
            let Some(base) = self.notes[*id].base else { continue };
            self.assign_to_base(g, base, building);
            if self.notes[*id].is_anchor {
                if let Some(base) = self.bases.get_mut(base) {
                    base.is_site = false;
                }
                has_new = true;
            }
        }
        for item in news {
            let News::Owned { id, from, to } = item else { continue };
            if *from == self.me && let Some(base) = self.notes[*id].base {
                self.remove_dropsite(base, *id);
                if self.notes[*id].is_anchor {
                    self.lose_anchor(base);
                    self.notes.edit(*id).is_anchor = false;
                }
            }
            if *to == self.me && let Some(object) = g.object(*id) {
                has_new |= self.settle_captured(g, object);
            }
        }
        for item in news {
            if let News::Trained { unit, .. } = item && let Some(unit) = g.object(*unit).filter(|o| g.is_mine(o)) {
                self.start_working(g, unit);
            }
        }
        if has_new {
            self.handle_new_base(g);
        }
    }

    /// Find a town for something that was captured. Tells whether it is the centre of a new one.
    fn settle_captured(&mut self, g: &Game, object: &Object) -> bool {
        let is = |class| g.is(&object.kind, class);
        let mut has_new = false;
        let base = if is(Class::Unit) {
            self.best_base(g, object, None)
        } else if is(Class::CivCentre) {
            has_new = object.foundation.is_none();
            Some(self.create_base(g, object, if has_new { Origin::Captured } else { Origin::Site }))
        } else if object.foundation.is_none() && object.kind.dropsite.is_some() && !g.is_decaying(object) {
            Some(self.create_base(g, object, Origin::Outpost))
        } else {
            self.best_base(g, object, None)
        };
        self.assign_to_base(g, base.unwrap_or(NO_BASE), object);
        has_new
    }

    /// Give somebody who has just been trained something useful to do.
    fn start_working(&mut self, g: &Game, unit: &Object) {
        if self.notes[unit.id].role == Some(Role::Worker) {
            let base = self.notes[unit.id].base.or_else(|| self.best_base(g, unit, None)).unwrap_or(NO_BASE);
            self.notes.edit(unit.id).base = Some(base);
            self.employ(g, base, unit);
            self.update_worker(g, base, unit);
        } else if let (Some(supply), Some(place)) = (&unit.kind.supply, g.at(unit)) {
            // Animals from a corral go to where they are slaughtered.
            let land = g.land_of(unit);
            let own = g.my_buildings().filter(|o| g.accepts(&o.kind, supply.good.resource as usize) && g.land_of(o) == land);
            if let Some(goal) = own.filter_map(|o| g.at(o)).min_by(|a, b| a.square(place).total_cmp(&b.square(place))) {
                self.walk(unit.id, goal);
            }
        }
    }

    /// Take workers from other towns, first from those on the same land. They stop whatever they do.
    pub fn pick_workers(&mut self, g: &Game, base: BaseId, count: usize) -> Vec<Id> {
        let land = self.bases.get(base).map_or(0, |b| b.land);
        if land == 0 {
            return Vec::new();
        }
        let mut others: Vec<(bool, BaseId)> = self.bases.towns().chain(self.bases.list.first()).filter(|b| b.id != base).map(|b| (b.land != land, b.id)).collect();
        others.sort_by_key(|(is_far, _)| *is_far);
        let mut picked = Vec::new();
        for (_, other) in others {
            let mut free: Vec<(i32, Id)> = self.workers_of(g, other).filter(|u| u.inside.is_none() && u.kind.builder.is_some()).filter_map(|u| {
                let note = &self.notes[u.id];
                let is_busy = matches!(note.plan, Some(BUSY | TRAVELS)) || note.journey.is_some();
                let order = match (note.plan, note.subrole) {
                    (None, _) => -20,
                    (_, Some(Subrole::Idle)) => -50,
                    (_, Some(Subrole::Builder)) => 100,
                    _ => 0,
                };
                (!is_busy).then_some((order, u.id))
            }).collect();
            free.sort_by_key(|(order, _)| *order);
            let most = (count - picked.len()).min(free.len().saturating_sub(3));
            for (_, id) in &free[..most] {
                self.stop(*id);
                self.notes.edit(*id).subrole = Some(Subrole::Idle);
                picked.push(*id);
            }
            if picked.len() >= count {
                break;
            }
        }
        picked
    }

    /// How much of every resource comes in per second, with a guess for the time that people walk.
    pub fn current_rates(&mut self, g: &Game) -> Amounts {
        if let Some(rates) = self.bases.rates {
            return rates;
        }
        let mut rates = self.bases.sent_for.map(|count| 0.5 * count);
        for unit in g.my_units().filter(|u| u.inside.is_none()) {
            let note = &self.notes[unit.id];
            if note.role != Some(Role::Worker) || note.base.is_none_or(|b| b <= NO_BASE) || g.is_idle(unit) {
                continue;
            }
            let resource = match note.subrole {
                Some(Subrole::Gatherer) => note.gather.map(usize::from),
                Some(Subrole::Hunter | Subrole::Fisher) => Some(0),
                _ => None,
            };
            if let Some(resource) = resource {
                rates[resource] += libm::log(1.0 + g.current_rate(unit)) / 1.1;
            }
        }
        self.bases.rates = Some(rates);
        rates
    }

    /// Count those who bring something back as gatherers of their source, so that nobody takes their place.
    fn count_returning(&mut self, g: &Game) {
        self.bases.sent.clear();
        self.bases.sent_for = [0.0; 4];
        self.bases.rates = None;
        for unit in g.my_units() {
            let note = &self.notes[unit.id];
            let orders = &unit.orders.list;
            if note.role == Some(Role::Worker) && note.base.is_some_and(|b| b > NO_BASE)
                && let (Some(Task::Return(_)), Some(Task::Gather { target, .. })) = (orders.front().map(|o| &o.task), orders.get(1).map(|o| &o.task))
                && note.supply == Some(*target)
            {
                self.bases.note_sent(*target, 1);
            }
        }
    }

    /// Only one active town is dealt with each time.
    pub fn update_bases(&mut self, g: &Game) {
        self.count_returning(g);
        self.update_homeless(g);
        let count = self.bases.list.len() - 1;
        for _ in 0..count {
            self.bases.current = self.bases.current % count + 1;
            if self.update_base(g, self.bases.current as BaseId + NO_BASE) {
                break;
            }
        }
    }

    /// A town for everybody and everything at the start of the match.
    pub fn assign_at_start(&mut self, g: &Game, object: &Object) {
        let tile = g.at(object).map(|place| crate::land::tile_of(g, place));
        let own = self.notes[object.id].base.filter(|b| *b > NO_BASE);
        let town = own.or_else(|| tile.map(|tile| self.base_at(tile)).filter(|b| *b > 0));
        let is_dropsite = object.foundation.is_none() && object.kind.dropsite.is_some();
        let base = town.unwrap_or_else(|| {
            if g.is(&object.kind, Class::Structure) && is_dropsite && !g.is_decaying(object) {
                self.create_base(g, object, Origin::Outpost)
            } else {
                self.best_base(g, object, None).unwrap_or(NO_BASE)
            }
        });
        self.assign_to_base(g, base, object);
        for guest in object.garrison.iter().filter_map(|id| g.object(*id)) {
            self.assign_to_base(g, base, guest);
        }
        if g.at(object).is_some() && base != NO_BASE {
            self.give_role(g, object);
            if self.notes[object.id].role == Some(Role::Worker) {
                self.employ(g, base, object);
                self.update_worker(g, base, object);
            }
        }
    }
}
