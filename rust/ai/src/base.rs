//! What happens in a single town: new storehouses and fields, builders, and work for everybody without any.
use crate::bases::{NO_BASE, Travel};
use crate::classes::Class;
use crate::computer::Computer;
use crate::facts::can_attack_class;
use crate::game::{Activity, Game, half_size, obstruction_radius};
use crate::land::{Sites, cell_middle, middle};
use crate::notes::{BUSY, BaseId, Role, Subrole, TRAVELS};
use crate::place::{Place, number};
use crate::plans::Wishes;
use crate::queues::QueueName;
use sim::kind::Kind;
use sim::obstacles::Id;
use sim::world::{GAIA, Object};

/// A place for a new storehouse.
pub struct Storage {
    pub quality: f64,
    pub place: Place,
    pub name: String,
}

pub fn is_fast(g: &Game, kind: &Kind) -> bool {
    g.is(kind, Class::FastMoving)
}

impl Computer {
    /// Best place in a town for a dropsite, and how good it is.
    pub fn best_dropsite_place(&mut self, g: &Game, base: BaseId, resource: usize, kind: &Kind) -> (f64, Place) {
        let nowhere = (0.0, Place::new(0.0, 0.0));
        // Civic centres and docks are more than that.
        if g.is_any(kind, &[Class::CivCentre, Class::Dock]) {
            return nowhere;
        }
        let (Some(land), Some(dropsite)) = (self.bases.get(base).map(|b| b.land), kind.dropsite.as_ref()) else { return nowhere };
        let sites = Sites::new(g, kind, obstruction_radius(kind).1.ceil() as i32, Some(land));
        let others: Vec<Place> = g.my_structures().filter(|o| g.accepts(&o.kind, resource)).filter_map(|o| g.at(o)).collect();
        let width = g.world.territories.per_side;
        let mut best = nowhere;
        for tile in 0..self.bases.tiles.len() {
            if self.bases.tiles[tile] != base {
                continue;
            }
            // Three times for the wanted resource, and once for everything else that can be brought here.
            let around = 2.0 * g.common.riches[resource].near(tile) + (0..4).filter(|r| dropsite.accepts[*r]).map(|r| g.common.riches[r].near(tile)).sum::<f64>();
            let mut quality = 0.7 * around;
            if quality <= best.0 {
                continue;
            }
            let place = middle(tile, width);
            for other in &others {
                let distance = other.square(place);
                if distance < 3600.0 {
                    quality = 0.0;
                    break;
                } else if distance < 6400.0 {
                    quality *= (distance.sqrt() - 60.0) / 20.0;
                }
            }
            if quality <= best.0 {
                continue;
            }
            let Some(cell) = sites.in_tile(tile) else { continue };
            if !self.is_dangerous(g, place, half_size(kind)) {
                best = (quality, cell_middle(cell));
            }
        }
        best
    }

    pub fn best_storage(&mut self, g: &Game, base: BaseId, resource: usize) -> Option<Storage> {
        let mut best: Option<Storage> = None;
        for name in self.builders.find(g, |kind| g.accepts(kind, resource)) {
            let Some(kind) = g.kind(&name) else { continue };
            let (quality, place) = self.best_dropsite_place(g, base, resource, &kind);
            if best.as_ref().is_none_or(|b| quality >= b.quality) {
                best = Some(Storage { quality, place, name });
            }
        }
        best
    }

    /// Prepare for the time when the sources around are used up.
    fn check_sources(&mut self, g: &Game, base: BaseId) {
        self.check_food(g, base);
        for resource in 1..4 {
            let has_storage_soon = !self.queues[QueueName::Dropsites].is_empty() || g.have_site(Class::Storehouse);
            let played = self.played;
            let Some(town) = self.bases.get_mut(base) else { return };
            if has_storage_soon {
                town.travel[resource] = Travel { next_check: played, at_work: 0, on_the_way: 0 };
                continue;
            }
            if played < town.travel[resource].next_check {
                continue;
            }
            let (mut at_work, mut on_the_way) = (town.travel[resource].at_work, town.travel[resource].on_the_way);
            for unit in self.gatherers_of(g, base, resource) {
                match g.activity(unit) {
                    Activity::Gathering(_) => at_work += 1,
                    Activity::Returning(_, Some(_)) => on_the_way += 1,
                    _ => {}
                }
            }
            let total = at_work + on_the_way;
            let mut next_check = if total == 0 { played + 10 } else { 0 };
            if total > 150 || total > 60 && resource != 1 {
                let share = f64::from(on_the_way) / f64::from(total);
                if share > 0.15 {
                    self.shorten_ways(g, base, resource, share);
                }
                (next_check, at_work, on_the_way) = (played + 20, 0, 0);
            }
            if let Some(town) = self.bases.get_mut(base) {
                town.travel[resource] = Travel { next_check, at_work, on_the_way };
            }
        }
    }

    /// Too much time is lost by walking: build another storehouse or even a new town.
    fn shorten_ways(&mut self, g: &Game, base: BaseId, resource: usize, share: f64) {
        let storage = self.best_storage(g, base, resource).filter(|s| self.can_build(g, &s.name));
        let mut wanted = storage.as_ref().is_some_and(|s| s.quality > 50.0);
        if !wanted && !g.have_site(Class::CivCentre) && self.queues[QueueName::CivilCentre].is_empty() {
            // If a new town is not possible either, a poorer place has to do.
            let has_new_base = self.hq.can_expand && self.build_new_base(g, Some(resource));
            wanted = !has_new_base && storage.as_ref().is_some_and(|s| s.quality > (50.0 * 0.15 / share).min(25.0));
        }
        if let Some(storage) = storage.filter(|_| wanted) {
            let plan = self.building_plan(g, &storage.name, Wishes { base: Some(base), resource: Some(resource), ..Wishes::default() }, Some(storage.place));
            self.queues[QueueName::Dropsites].add(plan);
        }
    }

    /// Plan fields and corrals before the berries are gone.
    fn check_food(&mut self, g: &Game, base: BaseId) {
        let (field, corral) = ("structures/{civ}/field", "structures/{civ}/corral");
        let distances = if self.hq.phase < 2 { 2 } else { 1 };
        let left = self.bases.get(base).map_or(0.0, |b| b.food_level(g, distances));
        let wishes = Wishes { favored_base: Some(base), ..Wishes::default() };
        let needs_corral = |c: &Self| !g.have(Class::Corral) && c.queues[QueueName::Corral].is_empty() && c.can_build(g, corral);
        if self.can_build(g, field) {
            let (fields, queued) = (g.count(Class::Field), self.queues[QueueName::Field].count() as usize);
            if fields + queued == 0 {
                if left < 600.0 {
                    let plan = self.building_plan(g, field, wishes, None);
                    self.queues[QueueName::Field].add(plan);
                    self.hq.needs_farm = true;
                }
            } else if self.hq.most_fields.is_none_or(|most| most == 0 || fields + queued < most) {
                let sites = g.my_sites().filter(|o| g.is(&o.kind, Class::Field)).count();
                let mut goal = self.config.spare_fields;
                if self.hq.saves_resources || self.hq.saves_space || left > 300.0 || fields > 5 {
                    goal = goal.saturating_sub(1).max(1);
                }
                if sites + queued < goal {
                    let plan = self.building_plan(g, field, wishes, None);
                    self.queues[QueueName::Field].add(plan);
                }
            } else if self.hq.needs_corral && needs_corral(self) {
                let plan = self.building_plan(g, corral, wishes, None);
                self.queues[QueueName::Corral].add(plan);
            }
        } else if left < 900.0 && needs_corral(self) {
            let plan = self.building_plan(g, corral, wishes, None);
            self.queues[QueueName::Corral].add(plan);
            self.hq.needs_corral = true;
        }
    }

    pub fn gatherers_of<'a>(&self, g: &Game<'a>, base: BaseId, resource: usize) -> Vec<&'a Object> {
        self.workers_of(g, base).filter(|u| self.notes[u.id].subrole == Some(Subrole::Gatherer) && self.notes[u.id].gather == Some(resource as u8)).collect()
    }

    /// Everybody who can work becomes a worker unless they have something else to do.
    pub fn give_role(&mut self, g: &Game, unit: &Object) {
        if g.is_any(&unit.kind, &[Class::Worker, Class::CitizenSoldier, Class::FishingBoat]) || g.is_all(&unit.kind, &[Class::Support, Class::Elephant]) {
            self.notes.edit(unit.id).role = Some(Role::Worker);
        }
    }

    /// Move somebody from a resource of which there is enough to one that is needed more.
    fn balance_gatherers(&mut self, g: &Game, base: BaseId) {
        if let Some(town) = self.bases.get_mut(base) {
            town.next_check = g.now + 8.0;
        }
        let needs = self.needs(g);
        let (wanted, current): (f64, f64) = (needs.iter().map(|n| n.wanted).sum(), needs.iter().map(|n| n.current).sum());
        let scale = if wanted > 0.0 { current / wanted } else { 1.0 };
        for i in (1..needs.len()).rev() {
            let less = needs[i];
            for more in &needs[..i] {
                if self.has_just_failed(g, more.resource) {
                    continue;
                }
                let is_less_gone = less.resource != 0 && self.bases.is_exhausted(less.resource);
                if more.resource != 0 && self.bases.is_exhausted(more.resource) {
                    if is_less_gone {
                        continue;
                    }
                    if self.switch_gatherer(g, base, more.resource, less.resource) {
                        return;
                    }
                }
                // Half a unit per second for everybody would be more than 1, and it should not change all the time.
                let difference = scale * more.wanted - more.current - scale * less.wanted + less.current;
                if (difference > 1.5 || is_less_gone) && self.switch_gatherer(g, base, less.resource, more.resource) {
                    return;
                }
            }
        }
    }

    fn has_just_failed(&self, g: &Game, resource: usize) -> bool {
        self.hq.failed_gather[resource].is_some_and(|time| g.now - time < 20.0)
    }

    /// Let one gatherer change to another resource. Civilians are better with food and soldiers with everything else.
    fn switch_gatherer(&mut self, g: &Game, base: BaseId, from: usize, to: usize) -> bool {
        let gatherers = self.gatherers_of(g, base, from);
        let has = |class| gatherers.iter().any(|u| g.is(&u.kind, class));
        let only = if from == 0 && has(Class::CitizenSoldier) {
            Some(Class::CitizenSoldier)
        } else if to == 0 && has(Class::Civilian) {
            Some(Class::Civilian)
        } else {
            None
        };
        let Some(unit) = gatherers.iter().find(|u| g.can_gather(&u.kind, to) && only.is_none_or(|class| g.is(&u.kind, class))) else { return false };
        self.stop(unit.id);
        self.notes.edit(unit.id).gather = Some(to as u8);
        self.bases.note_sent_for(to);
        true
    }

    /// Give somebody without a task the one that is needed most.
    pub fn employ(&mut self, g: &Game, base: BaseId, unit: &Object) {
        if g.at(unit).is_none() {
            return;
        }
        // Elephants for work only build.
        if g.is_all(&unit.kind, &[Class::Support, Class::Elephant]) {
            self.notes.edit(unit.id).subrole = Some(Subrole::Idle);
            return;
        }
        if g.is(&unit.kind, Class::Worker) {
            let anchor = self.bases.get(base).and_then(|b| g.object(b.anchor?)).filter(|a| g.needs_repair(a));
            if let Some(anchor) = anchor.filter(|a| unit.kind.builder.is_some() && self.count_builders(g, a.id) < 2) {
                self.repair(unit.id, anchor.id, false, false);
            } else if unit.kind.gatherer.is_some() {
                let is_possible = |c: &Self, r: usize| g.can_gather(&unit.kind, r) && !c.has_just_failed(g, r) && !(r != 0 && c.bases.is_exhausted(r));
                if let Some(need) = self.needs(g).into_iter().find(|n| is_possible(self, n.resource)) {
                    let note = self.notes.edit(unit.id);
                    (note.subrole, note.gather) = (Some(Subrole::Gatherer), Some(need.resource as u8));
                    self.bases.note_sent_for(need.resource);
                }
            }
        } else if is_fast(g, &unit.kind) && g.can_gather(&unit.kind, 0) && can_attack_class(g, &unit.kind, Class::Animal) {
            self.notes.edit(unit.id).subrole = Some(Subrole::Hunter);
        } else if g.is(&unit.kind, Class::FishingBoat) {
            self.notes.edit(unit.id).subrole = Some(Subrole::Fisher);
        }
    }

    /// How many people are meant to build or repair something.
    fn count_builders(&self, g: &Game, site: Id) -> usize {
        g.my_units().filter(|u| self.notes[u.id].site == Some(site)).count()
    }

    /// Whether somebody who does other work could build something.
    fn can_help(&self, g: &Game, unit: &Object) -> bool {
        let note = &self.notes[unit.id];
        note.subrole != Some(Subrole::Builder) && g.at(unit).is_some() && !matches!(note.plan, Some(BUSY | TRAVELS)) && note.journey.is_none()
    }

    /// Whether something is worth protecting and finishing even while enemies are around.
    fn is_vital(&self, g: &Game, building: &Object) -> bool {
        g.is_any(&building.kind, &[Class::CivCentre, Class::Wall]) || self.is_wonder_needed(g, &building.kind)
    }

    /// Send builders to building sites and damaged buildings, but not so many that nobody gathers any more.
    fn assign_builders(&mut self, g: &Game, base: BaseId) {
        let mut sites: Vec<&Object> = self.buildings_of(g, base).filter(|o| o.foundation.is_some() && !g.is(&o.kind, Class::Field)).collect();
        let damaged: Vec<&Object> = self.buildings_of(g, base).filter(|o| g.needs_repair(o)).collect();
        if sites.is_empty() && damaged.is_empty() {
            return;
        }
        let mut workers: Vec<&Object> = self.workers_of(g, base).filter(|u| u.kind.builder.is_some()).collect();
        // Nothing is more important than the centre of a new town.
        if self.bases.get(base).is_some_and(|b| b.is_site) && let Some(anchor) = sites.iter().copied().find(|o| self.notes[o.id].is_anchor) {
            sites = vec![anchor];
            for unit in &workers {
                if self.notes[unit.id].site.is_some_and(|site| site != anchor.id) {
                    self.stop(unit.id);
                    self.notes.edit(unit.id).site = Some(anchor.id);
                }
            }
        }
        if workers.len() < 3 {
            for id in self.pick_workers(g, base, 2) {
                let note = self.notes.edit(id);
                (note.base, note.subrole) = (Some(base), Some(Subrole::Builder));
                workers.extend(g.object(id));
            }
        }
        let available = self.available(g);
        let share = if available.iter().any(|a| *a < 200.0) { 0.2 } else { available.iter().map(|a| a / 1000.0).fold(1.0, f64::min) };
        let mut team = Team { busy: workers.iter().filter(|u| self.notes[u.id].subrole == Some(Subrole::Builder) && !g.is_idle(u)).count(), workers };
        for site in sites {
            let is_in_danger = g.at(site).is_none_or(|place| self.is_near_invaders(place)) && !self.is_vital(g, site);
            if !is_in_danger && !self.is_not_worth_building(g, site) {
                let (wanted, most) = self.builders_for_site(g, site, team.workers.len(), share);
                self.send_builders(g, site, wanted, most, &mut team);
            }
        }
        for building in damaged {
            // While there is an attack only the most important buildings are repaired, and only if they are about to fall.
            let is_attacked = g.at(building).is_none_or(|place| self.is_near_invaders(place));
            if is_attacked && (g.health_share(building) > 0.5 || !self.is_vital(g, building)) || g.is_decaying(building) {
                continue;
            }
            let count = |share: f64| (team.workers.len() as f64 * share).ceil() as usize;
            let (mut wanted, mut most) = (if g.is_any(&building.kind, &[Class::Fortress, Class::Wonder]) { 3 } else { 1 }, count(share));
            if self.notes[building.id].is_anchor || self.is_wonder_needed(g, &building.kind) {
                (wanted, most) = if g.health_share(building) < 0.3 { (7, count(share.max(0.6))) } else { (5, count(share.max(0.3))) };
            }
            self.send_builders(g, building, wanted, most, &mut team);
        }
    }

    /// How many people should build something, and how many of a town should build at most.
    fn builders_for_site(&self, g: &Game, site: &Object, workers: usize, share: f64) -> (usize, usize) {
        if !self.has_active_base(g) {
            return (workers, workers);
        }
        let mut most = (workers as f64 * share).ceil() as usize;
        if most < 2 && workers > 1 {
            most = 2;
        }
        let is = |classes: &[Class]| g.is_any(&site.kind, classes);
        let limit = g.player().population_limit();
        if is(&[Class::House]) && limit < g.population() + 5 && limit < g.player().most_population {
            most += 2;
        }
        if self.notes[site.id].is_anchor || self.is_wonder_needed(g, &site.kind) {
            return (15, most.max(15));
        }
        let wanted = if is(&[Class::Fortress, Class::Wonder]) || self.notes[site.id].is_urgent {
            7
        } else if is(&[Class::Barracks, Class::Range, Class::Stable, Class::Tower, Class::Market]) {
            4
        } else if is(&[Class::House, Class::DropsiteWood]) {
            3
        } else {
            2
        };
        (wanted, most)
    }

    /// First builders without a task, then others, those who are close first.
    fn send_builders(&mut self, g: &Game, target: &Object, wanted: usize, most: usize, team: &mut Team) {
        let (Some(place), mut assigned) = (g.at(target), self.count_builders(g, target.id)) else { return };
        for unit in &team.workers {
            let note = &self.notes[unit.id];
            let is_free = note.subrole == Some(Subrole::Builder) && note.site.is_none() && g.is_idle(unit);
            if assigned < wanted && is_free && g.at(unit).is_some_and(|at| at.square(place) <= 40_000.0) {
                assigned += 1;
                team.busy += 1;
                self.notes.edit(unit.id).site = Some(target.id);
            }
        }
        if assigned >= wanted || team.busy >= most {
            return;
        }
        let seconds = target.kind.cost.as_ref().map_or(1.0, |c| number(c.seconds)).max(1.0);
        let mut others: Vec<(f64, Id)> = team.workers.iter().filter(|u| self.can_help(g, u)).filter_map(|unit| {
            let mut distance = g.at(unit)?.square(place);
            if target.foundation.is_some() {
                if g.is(&unit.kind, Class::Elephant) {
                    // Elephants are slow, so that from far away they only help with long work.
                    distance *= 0.5 * (1.0 + distance.sqrt() / 5.0 / seconds);
                } else if self.notes[unit.id].gather == Some(0) {
                    distance *= 3.0;
                }
            }
            Some((distance, unit.id))
        }).collect();
        others.sort_by(|a, b| a.0.total_cmp(&b.0));
        for (_, id) in others {
            if assigned >= wanted || target.foundation.is_some() && team.busy >= most {
                break;
            }
            assigned += 1;
            team.busy += 1;
            self.stop(id);
            let note = self.notes.edit(id);
            (note.subrole, note.site) = (Some(Subrole::Builder), Some(target.id));
        }
    }

    /// People, buildings and animals that belong to no town.
    pub fn update_homeless(&mut self, g: &Game) {
        if self.has_active_base(g) {
            let everybody: Vec<&Object> = self.units_in_base(g, NO_BASE).chain(self.buildings_of(g, NO_BASE)).collect();
            for object in everybody {
                if let Some(base) = self.best_base(g, object, None).filter(|b| *b != NO_BASE) {
                    self.change_base(g, base, object);
                }
            }
        } else if self.hq.can_build_units {
            self.assign_builders(g, NO_BASE);
            self.occupy_people(g, NO_BASE, true);
        }
    }

    /// Returns false if nobody lives here any more, so that another town can be dealt with.
    pub fn update_base(&mut self, g: &Game, id: BaseId) -> bool {
        let Some(anchor) = self.bases.get(id).and_then(|b| b.anchor) else { return self.update_leftovers(g, id) };
        self.check_sources(g, id);
        self.assign_builders(g, id);
        let Some(base) = self.bases.get_mut(id) else { return false };
        let place = g.place_of(anchor);
        if base.is_site {
            // Give up if the land belongs to an enemy who is close.
            let owner = place.map_or(GAIA, |place| g.owner_of_land(place));
            if owner != GAIA && !g.is_ally(owner) && g.centers().any(|c| c.owner == owner && g.at(c).zip(place).is_some_and(|(a, b)| a.square(b) <= 8000.0)) {
                self.destroy(anchor);
            }
        } else if base.defenders > 0 && place.is_some_and(|place| self.train_defender(g, &[place])) {
            self.bases.list[(id - 1) as usize].defenders -= 1;
        }
        self.occupy_people(g, id, self.hq.phase > 1 || self.hq.phasing == 2);
        true
    }

    /// A town without its centre is given up if there is another one on the same land.
    fn update_leftovers(&mut self, g: &Game, id: BaseId) -> bool {
        let (units, buildings): (Vec<&Object>, Vec<&Object>) = (self.units_in_base(g, id).collect(), self.buildings_of(g, id).collect());
        if buildings.is_empty() {
            for unit in units {
                if let Some(base) = self.best_base(g, unit, Some(id)) {
                    self.change_base(g, base, unit);
                }
            }
            return false;
        }
        let other = buildings.iter().find(|o| g.at(o).is_some()).and_then(|o| self.best_base(g, o, None)).filter(|b| self.bases.get(*b).is_some_and(|b| b.anchor.is_some()));
        if let Some(other) = other {
            for object in units.into_iter().chain(buildings) {
                self.change_base(g, other, object);
            }
            return false;
        }
        self.assign_builders(g, id);
        self.occupy_people(g, id, true);
        true
    }

    /// Let everybody in a town work.
    fn occupy_people(&mut self, g: &Game, id: BaseId, may_balance: bool) {
        if may_balance && self.bases.get(id).is_some_and(|b| g.now > b.next_check) {
            self.balance_gatherers(g, id);
        }
        let units: Vec<&Object> = self.units_in_base(g, id).collect();
        for unit in units.iter().filter(|u| self.notes[u.id].role.is_none()).collect::<Vec<_>>() {
            self.give_role(g, unit);
        }
        let workers: Vec<&Object> = units.iter().copied().filter(|u| self.notes[u.id].role == Some(Role::Worker)).collect();
        for unit in &workers {
            if self.notes[unit.id].subrole == Some(Subrole::Idle) {
                self.employ(g, id, unit);
            }
        }
        for unit in workers {
            self.update_worker(g, id, unit);
        }
        for unit in units.into_iter().filter(|u| u.kind.dropsite.is_some()) {
            self.follow_gatherers(g, id, unit, false);
        }
    }
}

/// Builders and those of a town who could become one.
struct Team<'a> {
    workers: Vec<&'a Object>,
    /// How many build something.
    busy: usize,
}
