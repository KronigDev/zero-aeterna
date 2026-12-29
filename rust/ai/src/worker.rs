//! What a single worker does: gather, hunt, fish and build.
use crate::base::is_fast;
use crate::bases::{NO_BASE, Source};
use crate::classes::Class;
use crate::computer::Computer;
use crate::game::{Activity, Game};
use crate::notes::{BUSY, BaseId, Subrole, TRAVELS};
use crate::place::{Place, number};
use crate::regions::Region;
use sim::obstacles::Id;
use sim::world::{GAIA, Object};

/// A worker with their town and where they are.
#[derive(Clone, Copy)]
struct Worker<'a> {
    unit: &'a Object,
    base: BaseId,
    place: Place,
    land: Region,
    /// Whether they are on the same land as their town.
    is_home: bool,
}

/// Distances of the lists of sources.
const NEARBY: usize = 0;
const MEDIUM: usize = 1;
const FAR: usize = 2;
/// How long nobody tries to reach a source again after somebody got stuck.
const UNREACHABLE: f64 = 600.0;

impl Computer {
    pub fn update_worker(&mut self, g: &Game, base: BaseId, unit: &Object) {
        let note = &self.notes[unit.id];
        let Some(place) = g.at(unit).filter(|_| !matches!(note.plan, Some(BUSY | TRAVELS))) else { return };
        if note.journey.is_some() && !self.leave_useless_journey(g, unit) {
            return;
        }
        let Some(subrole) = self.notes[unit.id].subrole else {
            // This happens after a journey, a fight or a stay in a building.
            self.notes.edit(unit.id).subrole = Some(Subrole::Idle);
            self.employ(g, base, unit);
            return self.update_worker(g, base, unit);
        };
        let land = g.land_of(unit);
        let is_home = base == NO_BASE || self.bases.get(base).is_some_and(|b| b.land == land);
        let worker = Worker { unit, base, place, land, is_home };
        let activity = g.activity(unit);
        if matches!(subrole, Subrole::Hunter | Subrole::Gatherer) && matches!(activity, Activity::Gathering(_) | Activity::ToSource(_) | Activity::ToFight(_)) {
            let prey = if let Activity::ToFight(target) = activity { g.object(target) } else { None };
            let is_useless = self.is_unreachable(g, unit, activity) || prey.is_some_and(|prey| !self.is_worth_hunting(g, unit, prey));
            if is_useless {
                if self.work_again(g, worker, subrole) {
                    return;
                }
                self.stop(unit.id);
            }
        } else if self.notes[unit.id].approaching.is_some() {
            let note = self.notes.edit(unit.id);
            (note.approaching, note.tried_again) = (None, None);
        }
        if activity.is_combat() {
            self.watch_fight(g, worker, subrole, activity);
            return;
        }
        match subrole {
            Subrole::Gatherer => self.watch_gatherer(g, worker, activity),
            Subrole::Builder => self.watch_builder(g, worker, activity),
            Subrole::Hunter => self.watch_hunter(g, worker, activity),
            Subrole::Fisher if activity == Activity::Idle || !g.is_friendly_land(place) => {
                self.start_fishing(g, worker);
            }
            _ => {}
        }
    }

    /// Somebody who waits for a ship can stay if there is nothing to do any more at the destination.
    fn leave_useless_journey(&mut self, g: &Game, unit: &Object) -> bool {
        let note = &self.notes[unit.id];
        let Some(journey) = note.journey.and_then(|id| self.naval.journey(id)).filter(|j| !j.is_sailing) else { return false };
        let is_useless = match note.subrole {
            Some(Subrole::Builder) => note.site.is_some_and(|site| g.object(site).is_none()),
            Some(Subrole::Gatherer | Subrole::Hunter) => {
                let resource = usize::from(note.gather.unwrap_or(0));
                let is_dropsite = |o: &Object| g.accepts(&o.kind, resource) && g.at(o).is_some() && g.land_of(o) == journey.to;
                !g.my_structures().chain(g.my_units()).any(is_dropsite)
            }
            _ => false,
        };
        if is_useless {
            let id = journey.id;
            self.leave_journey(g, id, unit.id);
        }
        self.notes[unit.id].journey.is_none()
    }

    /// Whether somebody hunts where it is safe and not too far away from where the meat can be brought.
    fn is_worth_hunting(&self, g: &Game, unit: &Object, prey: &Object) -> bool {
        let (Some(supply), Some(place)) = (&prey.kind.supply, g.at(prey)) else { return true };
        let owner = g.owner_of_land(place);
        if supply.good.resource != 0 || owner != GAIA && g.is_ally(owner) {
            return true;
        }
        let reach = if is_fast(g, &unit.kind) { 90_000.0 } else { 30_000.0 };
        !(owner != GAIA && g.is_enemy(owner)) && has_dropsite_near(g, &g.dropsites(0), place, g.land_of(prey), reach)
    }

    /// Workers defend themselves. They only need help if they do it in a silly way.
    fn watch_fight(&mut self, g: &Game, worker: Worker, subrole: Subrole, activity: Activity) {
        if subrole == Subrole::Fisher {
            self.start_fishing(g, worker);
        } else if self.notes[worker.unit.id].army.is_none() && let Some(target) = activity.target().and_then(|id| g.object(id)) {
            match activity {
                Activity::ToFight(_) if g.at(target).is_none() || g.land_of(target) != worker.land => {
                    if !self.work_again(g, worker, subrole) {
                        self.stop(worker.unit.id);
                    }
                }
                Activity::Fighting { capture: true, .. } if target.owner != GAIA && !g.is_ally(target.owner) => {
                    let capture = self.should_capture(g, worker.unit, target);
                    self.attack(worker.unit.id, target.id, capture);
                }
                _ => {}
            }
        }
    }

    fn watch_gatherer(&mut self, g: &Game, worker: Worker, activity: Activity) {
        let id = worker.unit.id;
        let resource = usize::from(self.notes[id].gather.unwrap_or(0));
        if activity == Activity::Idle {
            // Whatever is of no use any more is brought back first.
            let is_other = g.carries(worker.unit).is_some_and(|(carried, _)| carried != resource);
            if !is_other || !self.deliver_carried(g, worker.unit) {
                self.start_gathering(g, worker);
            }
            return;
        }
        // Those who bring something back go on with the same source afterwards.
        let (target, dropsite) = match activity {
            Activity::Gathering(target) | Activity::ToSource(target) => (target, None),
            Activity::Returning(dropsite, Some(target)) => (target, Some(dropsite)),
            _ => return,
        };
        if let Some(source) = g.object(target).filter(|o| !g.is_any(&o.kind, &[Class::Field, Class::Animal])) && self.notes[id].supply != Some(target) {
            let gatherers = g.gatherers_at(source) as i32 + self.bases.count_sent(target);
            let is_crowded = gatherers > 1 && g.amount_at(source) / f64::from(gatherers) < 30.0;
            let is_known = |distance: usize| self.sources_of(worker.base, resource, distance).iter().any(|s| s.id == target);
            let is_empty = |distance: usize| self.sources_of(worker.base, resource, distance).is_empty();
            let is_good = is_known(NEARBY) || is_empty(NEARBY) && (is_empty(MEDIUM) || is_known(MEDIUM));
            if is_crowded || !is_good {
                self.bases.note_sent(target, -1);
                self.start_gathering(g, worker);
            } else {
                self.notes.edit(id).supply = Some(target);
            }
        }
        let Some(dropsite) = dropsite.and_then(|id| g.object(id)) else { return };
        if self.played.is_multiple_of(10) && g.at(dropsite).is_some() && g.land_of(dropsite) != worker.land {
            self.deliver_carried(g, worker.unit);
        }
        // Those who only found room at a mine far away get another one as soon as they are back.
        if resource > 1 && let Some(source) = self.notes[id].supply {
            let list = [NEARBY, MEDIUM].into_iter().map(|d| self.sources_of(worker.base, resource, d)).find(|list| !list.is_empty());
            if list.is_some_and(|list| !list.iter().any(|s| s.id == source)) {
                self.notes.edit(id).supply = None;
            }
        }
    }

    fn sources_of(&self, base: BaseId, resource: usize, distance: usize) -> &[Source] {
        self.bases.get(base).map_or(&[], |b| &b.sources[resource][distance])
    }

    fn watch_builder(&mut self, g: &Game, worker: Worker, activity: Activity) {
        let id = worker.unit.id;
        if let Activity::Building(target) = activity {
            if self.notes[id].site != Some(target) {
                // Somebody can go on with another site by themselves, but fields are only built when they are needed.
                if g.object(target).is_some_and(|o| !g.is(&o.kind, Class::Field)) {
                    self.notes.edit(id).site = Some(target);
                    return;
                }
                let note = self.notes.edit(id);
                (note.site, note.subrole) = (None, Some(Subrole::Idle));
                self.stop(id);
                if worker.base != NO_BASE {
                    self.employ(g, worker.base, worker.unit);
                    self.update_worker(g, worker.base, worker.unit);
                    return;
                }
            }
            if self.notes[id].site.is_some_and(|site| g.object(site).is_some()) {
                return;
            }
            self.stop(id);
        }
        if let Some(site) = self.notes[id].site.and_then(|site| g.object(site)).filter(|o| o.foundation.is_some() || g.needs_repair(o)) {
            let land = g.land_of(site);
            let brings_something = self.deliver_carried(g, worker.unit);
            if land == worker.land {
                self.repair(id, site.id, g.is(&site.kind, Class::House), brings_something);
            } else if let Some(place) = g.at(site) {
                self.require_transport(g, worker.unit, worker.land, land, place);
            }
            return;
        }
        let note = self.notes.edit(id);
        (note.site, note.subrole) = (None, Some(Subrole::Idle));
        if g.is(&worker.unit.kind, Class::Elephant) {
            // Elephants could be trapped between buildings.
            self.follow_gatherers(g, worker.base, worker.unit, true);
        } else if worker.base != NO_BASE {
            self.employ(g, worker.base, worker.unit);
            self.update_worker(g, worker.base, worker.unit);
        }
    }

    fn watch_hunter(&mut self, g: &Game, worker: Worker, activity: Activity) {
        let id = worker.unit.id;
        if activity == Activity::Idle && self.notes[id].last_hunt.is_none_or(|time| g.now - time > 20.0) {
            if self.start_hunting(g, worker) {
                return;
            }
            // Try the land around other towns.
            let towns: Vec<(BaseId, Region, Place)> = self.bases.towns().filter_map(|b| Some((b.id, b.land, g.place_of(b.anchor?)?))).collect();
            let Some((base, land, place)) = towns.into_iter().find(|(.., place)| self.find_prey(g, worker, *place).is_some()) else {
                self.notes.edit(id).last_hunt = Some(g.now);
                return;
            };
            self.notes.edit(id).base = Some(base);
            if land == worker.land {
                self.walk(id, place);
            } else {
                self.require_transport(g, worker.unit, worker.land, land, place);
            }
        } else if activity.is_gathering() {
            if !g.is_friendly_land(worker.place) {
                self.start_hunting(g, worker);
            } else if let Activity::Returning(dropsite, Some(_)) = activity && g.object(dropsite).is_some_and(|o| g.at(o).is_some() && g.land_of(o) != worker.land) {
                self.deliver_carried(g, worker.unit);
            }
        }
    }

    fn work_again(&mut self, g: &Game, worker: Worker, subrole: Subrole) -> bool {
        match subrole {
            Subrole::Gatherer => self.start_gathering(g, worker),
            Subrole::Hunter => self.start_hunting(g, worker),
            Subrole::Fisher => self.start_fishing(g, worker),
            Subrole::Builder => {
                let site = self.notes[worker.unit.id].site.and_then(|site| g.object(site)).filter(|o| (o.foundation.is_some() || g.needs_repair(o)) && g.land_of(o) == worker.land);
                if let Some(site) = site {
                    self.repair(worker.unit.id, site.id, g.is(&site.kind, Class::House), false);
                }
                site.is_some()
            }
            _ => false,
        }
    }

    /// Bring everything somebody carries to the closest dropsite. Returns whether there is something and a way.
    pub fn deliver_carried(&mut self, g: &Game, unit: &Object) -> bool {
        let (Some((resource, _)), Some(place)) = (g.carries(unit), g.at(unit)) else { return false };
        let land = g.land_of(unit);
        let near = g.dropsites(resource).into_iter().filter_map(|o| Some((g.at(o)?.square(place), o))).filter(|(_, o)| g.land_of(o) == land).min_by(|a, b| a.0.total_cmp(&b.0));
        if let Some((_, dropsite)) = near {
            self.deliver(unit.id, dropsite.id);
        }
        near.is_some()
    }

    /// Look for a treasure that is not too far away.
    pub fn collect_treasure(&mut self, g: &Game, unit: &Object) -> bool {
        let Some(place) = g.at(unit).filter(|_| unit.kind.arms.treasure_range.is_some()) else { return false };
        let is_ship = g.is(&unit.kind, Class::Ship);
        let region = |o: &Object| if is_ship { g.sea_of(o) } else { g.land_of(o) };
        let own = region(unit);
        let mut best: Option<(f64, Id)> = None;
        for treasure in g.objects(&g.common.treasures) {
            // Somebody else may be on the way to it.
            if self.notes[treasure.id].last_collected.is_some_and(|time| g.now - time < 20.0) || region(treasure) != own {
                continue;
            }
            let Some(at) = g.at(treasure).filter(|at| g.is_friendly_land(*at)) else { continue };
            let distance = at.square(place);
            // Nobody knows about treasures that are far away.
            let reach = if g.owner_of_land(at) == g.me { 120_000.0 } else { 14_000.0 };
            if distance <= reach && best.is_none_or(|(least, _)| distance <= least) {
                best = Some((distance, treasure.id));
            }
        }
        let Some((_, treasure)) = best else { return false };
        self.notes.edit(treasure).last_collected = Some(g.now);
        self.collect(unit.id, treasure);
        self.notes.edit(unit.id).treasure = Some(treasure);
        true
    }

    // Gathering

    fn start_gathering(&mut self, g: &Game, worker: Worker) -> bool {
        if self.collect_treasure(g, worker.unit) {
            return true;
        }
        let Some(resource) = self.notes[worker.unit.id].gather.map(usize::from) else { return false };
        if resource == 0 && self.start_hunting(g, worker) {
            return true;
        }
        let own: Vec<BaseId> = if worker.is_home { vec![worker.base] } else { Vec::new() };
        let near: Vec<BaseId> = self.bases.towns().filter(|b| b.id != worker.base && b.land == worker.land).map(|b| b.id).collect();
        let overseas: Vec<BaseId> = self.bases.towns().filter(|b| b.land != worker.land).map(|b| b.id).collect();
        let is_builder = worker.unit.kind.builder.is_some();
        // The own town first, then others that can be reached on foot. A field is better than a long way.
        if self.work_around(g, worker, resource, &own) || self.work_around(g, worker, resource, &near) || is_builder && self.help_with_dropsite(g, worker, resource, true) {
            return true;
        }
        // Now with ships.
        if self.work_around(g, worker, resource, &overseas) || is_builder && self.help_with_dropsite(g, worker, resource, false) {
            return true;
        }
        // Food from far away is not worth it as long as there can be fields.
        let can_go_far = resource != 0 || !self.can_build(g, "structures/{civ}/field") && !self.can_build(g, "structures/{civ}/corral");
        if can_go_far && [own, near, overseas].iter().any(|bases| self.gather_around(g, worker, resource, FAR, bases)) {
            return true;
        }
        self.hq.failed_gather[resource] = Some(g.now);
        self.notes.edit(worker.unit.id).subrole = Some(Subrole::Idle);
        false
    }

    /// Go to a source that is close to one of these towns, to a field or to a source that is not quite so close.
    fn work_around(&mut self, g: &Game, worker: Worker, resource: usize, bases: &[BaseId]) -> bool {
        self.gather_around(g, worker, resource, NEARBY, bases) || resource == 0 && self.farm(g, worker, bases) || self.gather_around(g, worker, resource, MEDIUM, bases)
    }

    /// Go to the first good source around one of these towns.
    fn gather_around(&mut self, g: &Game, worker: Worker, resource: usize, distance: usize, bases: &[BaseId]) -> bool {
        bases.iter().any(|base| self.find_source(g, worker, *base, resource, distance).is_some_and(|source| self.go_to_source(g, worker, *base, source)))
    }

    /// Work on a field of one of these towns or build one.
    fn farm(&mut self, g: &Game, worker: Worker, bases: &[BaseId]) -> bool {
        bases.iter().any(|base| {
            let found = self.best_field(g, worker, *base).is_some_and(|field| self.go_to_source(g, worker, *base, field));
            found || self.closest_field_site(g, worker, *base).is_some_and(|site| self.go_to_source(g, worker, *base, site))
        })
    }

    /// Start to gather, or to build if it is a site for a field, on foot or by ship.
    fn go_to_source(&mut self, g: &Game, worker: Worker, base: BaseId, source: &Object) -> bool {
        let id = worker.unit.id;
        let land = if base == worker.base && worker.is_home { worker.land } else { self.bases.get(base).map_or(0, |b| b.land) };
        if land != worker.land {
            let Some(place) = g.at(source) else { return false };
            if !self.require_transport(g, worker.unit, worker.land, land, place) {
                return false;
            }
        } else if source.foundation.is_some() {
            self.repair(id, source.id, false, false);
        } else {
            self.gather(id, source.id);
        }
        self.notes.edit(id).base = Some(base);
        true
    }

    /// Whether another gatherer at a source would be worth it.
    fn has_room_for_gatherer(&self, g: &Game, source: &Object) -> bool {
        let Some(supply) = &source.kind.supply else { return false };
        let gatherers = g.gatherers_at(source) as i32 + self.bases.count_sent(source.id);
        let is_worth_it = g.is(&source.kind, Class::Field) || gatherers <= 0 || g.amount_at(source) / f64::from(1 + gatherers) >= 30.0;
        gatherers < supply.max_gatherers as i32 && g.gatherers_at(source) < supply.max_gatherers && is_worth_it
    }

    fn find_source<'a>(&mut self, g: &Game<'a>, worker: Worker, base: BaseId, resource: usize, distance: usize) -> Option<&'a Object> {
        let mut list = std::mem::take(&mut self.bases.get_mut(base)?.sources[resource][distance]);
        let mut found = None;
        let mut at = 0;
        while let Some(source) = list.get(at) {
            let Some(object) = g.object(source.id) else {
                list.remove(at);
                continue;
            };
            let is_good = self.notes[object.id].unreachable_until <= g.now
                && object.kind.supply.as_ref().is_some_and(|s| g.gather_rate(&worker.unit.kind, s.good) > 0.0)
                && self.has_room_for_gatherer(g, object)
                && g.at(object).is_some_and(|place| g.is_friendly_land(place));
            if is_good {
                found = Some(object);
                break;
            }
            at += 1;
        }
        self.bases.get_mut(base)?.sources[resource][distance] = list;
        let found = found?;
        self.bases.note_sent(found.id, 1);
        self.notes.edit(worker.unit.id).supply = Some(found.id);
        Some(found)
    }

    fn best_field<'a>(&mut self, g: &Game<'a>, worker: Worker, base: BaseId) -> Option<&'a Object> {
        let mut best: Option<(f64, f64, &Object)> = None;
        for field in g.my_buildings().filter(|o| g.is(&o.kind, Class::Field) && self.notes[o.id].base == Some(base)) {
            let (Some(supply), Some(place)) = (&field.kind.supply, g.at(field)) else { continue };
            if !self.has_room_for_gatherer(g, field) || g.gather_rate(&worker.unit.kind, supply.good) <= 0.0 {
                continue;
            }
            // Everybody works a little slower when there are many on the same field.
            let gatherers = (g.gatherers_at(field) as i32 + self.bases.count_sent(field.id)).max(0);
            let rate = supply.diminishing_returns.map_or(1.0, |d| (0..gatherers).map(|_| number(d)).product());
            let distance = place.square(worker.place) + (1.0 - rate) * 160_000.0;
            if best.is_none_or(|(least, ..)| distance < least) {
                best = Some((distance, rate, field));
            }
        }
        let (_, rate, field) = best?;
        if rate < 0.7 && g.my_sites().any(|o| g.is(&o.kind, Class::Field) && self.notes[o.id].base == Some(base)) {
            return None;
        }
        self.bases.note_sent(field.id, 1);
        self.notes.edit(worker.unit.id).supply = Some(field.id);
        Some(field)
    }

    fn closest_field_site<'a>(&self, g: &Game<'a>, worker: Worker, base: BaseId) -> Option<&'a Object> {
        worker.unit.kind.builder.as_ref()?;
        let has_room = |o: &Object| o.kind.supply.as_ref().is_some_and(|s| o.builders.len() < s.max_gatherers);
        let sites = g.my_sites().filter(|o| g.is(&o.kind, Class::Field) && self.notes[o.id].base == Some(base) && has_room(o));
        sites.filter_map(|o| Some((g.at(o)?.square(worker.place), o))).filter(|(d, _)| *d <= 1e7).min_by(|a, b| a.0.total_cmp(&b.0)).map(|(_, o)| o)
    }

    /// Build a dropsite because there is none.
    fn help_with_dropsite(&mut self, g: &Game, worker: Worker, resource: usize, on_foot: bool) -> bool {
        for site in g.my_sites().filter(|o| g.accepts(&o.kind, resource) && (g.land_of(o) == worker.land) == on_foot) {
            if on_foot {
                self.repair(worker.unit.id, site.id, false, false);
            } else if !g.at(site).is_some_and(|place| self.require_transport(g, worker.unit, worker.land, g.land_of(site), place)) {
                continue;
            }
            let base = self.notes[site.id].base;
            let note = self.notes.edit(worker.unit.id);
            (note.base, note.site, note.subrole) = (base, Some(site.id), Some(Subrole::Builder));
            return true;
        }
        false
    }

    // Hunting and fishing

    fn start_hunting(&mut self, g: &Game, worker: Worker) -> bool {
        if self.collect_treasure(g, worker.unit) {
            return true;
        }
        let prey = self.find_prey(g, worker, worker.place);
        if let Some(prey) = prey {
            self.start_with(worker, prey);
        }
        prey.is_some()
    }

    fn start_with(&mut self, worker: Worker, source: Id) {
        self.bases.note_sent(source, 1);
        self.gather(worker.unit.id, source);
        let note = self.notes.edit(worker.unit.id);
        (note.supply, note.site) = (Some(source), None);
    }

    /// The closest animal that somebody could hunt from a place.
    fn find_prey(&self, g: &Game, worker: Worker, from: Place) -> Option<Id> {
        let unit = worker.unit;
        if !g.can_gather(&unit.kind, 0) || g.common.game.is_empty() {
            return None;
        }
        let (is_fast, shoots) = (is_fast(g, &unit.kind), g.is(&unit.kind, Class::Ranged));
        let mut dropsites = None;
        let mut best: Option<(f64, Id)> = None;
        for prey in g.objects(&g.common.game) {
            let (Some(place), Some(supply)) = (g.at(prey), &prey.kind.supply) else { continue };
            let distance = place.square(from);
            // Only riders go far.
            if best.is_some_and(|(least, _)| distance > least) || !is_fast && distance > 25_000.0 {
                continue;
            }
            if self.notes[prey.id].unreachable_until > g.now || g.gather_rate(&unit.kind, supply.good) <= 0.0 || !self.has_room_for_gatherer(g, prey) {
                continue;
            }
            // Only riders and those who shoot can catch animals that run away.
            let flees = !g.is(&prey.kind, Class::Domestic) && supply.kill_first;
            if flees && !is_fast && !shoots || g.land_of(prey) != worker.land {
                continue;
            }
            let owner = g.owner_of_land(place);
            let is_cattle_of_ally = owner != GAIA && owner != g.me && prey.owner == owner;
            if !g.is_friendly_land(place) || is_cattle_of_ally || !is_fast && flees && owner == GAIA {
                continue;
            }
            let reach = if is_fast { 35_000.0 } else if flees { 7000.0 } else { 12_000.0 };
            if has_dropsite_near(g, dropsites.get_or_insert_with(|| g.dropsites(0)), place, worker.land, reach) {
                best = Some((distance, prey.id));
            }
        }
        best.map(|(_, id)| id)
    }

    fn start_fishing(&mut self, g: &Game, worker: Worker) -> bool {
        let sea = g.sea_of(worker.unit);
        let docks: Vec<Place> = g.dropsites(0).into_iter().filter(|o| g.is(&o.kind, Class::Dock) && g.sea_of(o) == sea).filter_map(|o| g.at(o)).collect();
        let mut is_exhausted = true;
        let mut best: Option<(f64, Id)> = None;
        for fish in g.objects(&g.common.fish) {
            let (Some(place), Some(supply)) = (g.at(fish), &fish.kind.supply) else { continue };
            if self.sea_of_fish(g, fish.id, place) != sea {
                continue;
            }
            is_exhausted = false;
            if g.gather_rate(&worker.unit.kind, supply.good) <= 0.0 || !self.has_room_for_gatherer(g, fish) || !self.can_fish_safely(g, fish.id, place) {
                continue;
            }
            let distance = docks.iter().map(|dock| dock.square(place)).fold(1e6, f64::min);
            if best.is_none_or(|(least, _)| distance <= least) {
                best = Some((distance, fish.id));
            }
        }
        if is_exhausted {
            // The boat would only be in the way.
            self.naval.wanted_fishers.remove(&sea);
            self.destroy(worker.unit.id);
            return false;
        }
        if let Some((_, fish)) = best {
            self.start_with(worker, fish);
        } else if self.notes[worker.unit.id].subrole == Some(Subrole::Fisher) {
            self.notes.edit(worker.unit.id).subrole = Some(Subrole::Idle);
        }
        best.is_some()
    }

    // Moving

    /// Units that are dropsites themselves stay close to gatherers.
    pub fn follow_gatherers(&mut self, g: &Game, base: BaseId, unit: &Object, forced: bool) {
        let Some(place) = g.at(unit) else { return };
        let note = &self.notes[unit.id];
        if note.site.is_some() || !forced && g.now < note.next_move.max(5.0) {
            return;
        }
        let land = g.land_of(unit);
        let is_target = |o: &&Object| {
            let note = &self.notes[o.id];
            let brings_here = note.gather.is_some_and(|r| g.accepts(&unit.kind, usize::from(r)));
            note.subrole == Some(Subrole::Gatherer) && brings_here && note.journey.is_none() && !g.is_idle(o) && g.land_of(o) == land
        };
        let near = self.workers_of(g, base).filter(is_target).filter_map(|o| g.at(o)).map(|at| (at.square(place), at)).min_by(|a, b| a.0.total_cmp(&b.0));
        self.notes.edit(unit.id).next_move = g.now + if near.is_some() { 12.0 } else { 5.0 };
        if let Some((_, goal)) = near.filter(|(distance, _)| *distance > 10.0) {
            self.walk(unit.id, goal);
        }
    }

    /// Notice when somebody does not get any closer to a source, for example because it is behind a building.
    fn is_unreachable(&mut self, g: &Game, unit: &Object, activity: Activity) -> bool {
        let Some(target) = activity.target() else { return false };
        let Some(source) = g.object(target) else { return true };
        if source.kind.supply.is_none() {
            return false;
        }
        let carried = g.carries(unit).map_or(0.0, |(_, amount)| amount);
        let unreachable_until = self.notes[target].unreachable_until;
        let place = g.at(unit);
        let note = self.notes.edit(unit.id);
        if note.approaching != Some(target) {
            (note.approaching, note.approaching_since, note.approaching_from, note.carried_before) = (Some(target), None, None, carried);
            note.tried_again = note.tried_again.filter(|id| *id == target);
        }
        if note.carried_before != carried {
            (note.approaching, note.tried_again) = (None, None);
            if unreachable_until > 0.0 {
                self.notes.edit(target).unreachable_until = 0.0;
            }
            return false;
        }
        if g.now < unreachable_until {
            return true;
        }
        let since = note.approaching_since;
        if since.is_some_and(|since| g.now - since <= 3.0) {
            return false;
        }
        if note.approaching_from != place || since.is_none() {
            (note.approaching_since, note.approaching_from) = (Some(g.now), place);
            return false;
        }
        if since.is_none_or(|since| g.now - since <= 10.0) {
            return false;
        }
        if note.tried_again.is_some() {
            self.notes.edit(target).unreachable_until = g.now + UNREACHABLE;
            return true;
        }
        (note.tried_again, note.approaching) = (Some(target), None);
        self.gather(unit.id, target);
        false
    }
}

fn has_dropsite_near(g: &Game, dropsites: &[&Object], place: Place, land: Region, reach: f64) -> bool {
    dropsites.iter().any(|o| g.at(o).is_some_and(|at| at.square(place) < reach) && g.land_of(o) == land)
}
