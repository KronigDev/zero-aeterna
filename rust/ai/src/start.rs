//! The first look at the map and what follows from it for the whole match.
use crate::base::is_fast;
use crate::classes::Class;
use crate::computer::Computer;
use crate::config::Difficulty;
use crate::game::{Game, cost, footprint_radius};
use crate::land::mark_edge;
use crate::notes::NEW_BASE;
use crate::place::{Place, number};
use crate::plans::{Wishes, covers};
use crate::queues::QueueName;
use crate::regions::{NOWHERE, Region, Sort};
use sim::obstacles::Id;
use sim::world::Object;

/// Buildings of single peoples that are worth having in the third phase if there are enough resources.
const ADVANCED: [(&str, &[&str]); 13] = [
    ("athen", &["gymnasium", "prytaneion", "theater"]),
    ("cart", &["embassy_celtic", "embassy_iberian", "embassy_italic"]),
    ("gaul", &["assembly"]),
    ("han", &["academy"]),
    ("iber", &["monument"]),
    ("kush", &["camp_blemmye", "camp_noba", "pyramid_large", "pyramid_small", "temple_amun"]),
    ("mace", &["theater"]),
    ("maur", &["palace", "pillar_ashoka"]),
    ("pers", &["tachara"]),
    ("ptol", &["library", "theater"]),
    ("rome", &["army_camp", "temple_vesta"]),
    ("sele", &["theater"]),
    ("spart", &["syssiton", "theater"]),
];

/// Somewhere with many workers.
struct Crowd {
    place: Place,
    land: Region,
    sea: Region,
    count: usize,
}

impl Computer {
    /// Returns false if there is nothing to play with.
    pub fn analyse(&mut self, g: &Game) -> bool {
        if !self.analyse_regions(g) {
            return false;
        }
        self.start_emergency(g);
        self.builders.update(g);
        self.start_naval(g);
        self.trade.least_gain = if self.hq.is_naval { 3.0 } else { 5.0 };
        self.start_diplomacy(g);
        let civ = &g.player().civ;
        let advanced = ADVANCED.iter().find(|(own, _)| own == civ).map_or(&[] as &[&str], |(_, names)| names);
        self.hq.advanced = advanced.iter().map(|name| format!("structures/{civ}/{name}")).filter(|name| g.exists(name)).collect();
        self.hq.border = mark_edge(g);
        self.start_bases(g);
        self.update_land(g);
        self.assign_everybody(g);
        self.hq.can_expand = self.config.difficulty != Difficulty::Sandbox;
        if !g.have(Class::CivCentre) {
            let center = g.name("structures/{civ}/civil_centre");
            self.hq.can_build_units = g.exists(&center) && g.kind(&center).is_some_and(|kind| g.is_unlocked(&kind));
            if self.hq.can_build_units {
                self.build_first_base(g);
            } else {
                self.protect_ally(g);
            }
        }
        if self.has_potential_base(g) {
            self.plan_first_base(g);
        }
        true
    }

    /// Find out what land and what waters are worth going to.
    fn analyse_regions(&mut self, g: &Game) -> bool {
        let regions = &g.common.regions;
        let own: Vec<&Object> = g.my_structures().chain(g.my_units()).collect();
        let land_of = |o: &&Object| g.at(o).map(|place| regions.land_at(place)).filter(|land| *land > NOWHERE);
        let counts = |o: &&&Object| g.is(&o.kind, Class::Unit) || o.kind.trainer.is_some();
        let mut lands = own.iter().filter(|o| g.is(&o.kind, Class::CivCentre)).chain(own.iter().filter(counts));
        let home = lands.find_map(land_of);
        let home_sea = own.iter().filter(counts).find_map(|o| g.at(o).map(|place| regions.sea_at(place)).filter(|sea| *sea > NOWHERE));
        if home.is_none() && home_sea.is_none() {
            return false;
        }
        let total = f64::from(regions.size) * f64::from(regions.size);
        for region in regions.all() {
            let size = f64::from(regions.size_of(region));
            if Some(region) == home {
                self.hq.lands.insert(region);
            } else if regions.sort(region) == Sort::Land && size > 320.0 {
                let sea = match home {
                    Some(home) => regions.sea_between(home, region).filter(|sea| size > 0.1 * total || f64::from(regions.size_of(*sea)) > 0.2 * total),
                    None => home_sea.filter(|sea| regions.links_of(*sea).contains(&region)),
                };
                if let Some(sea) = sea {
                    self.hq.is_naval = true;
                    self.hq.lands.insert(region);
                    self.hq.seas.insert(sea);
                }
            } else if regions.sort(region) == Sort::Water && size > (0.2 * total).min(3600.0) {
                self.hq.is_naval |= size > 0.2 * total;
                self.hq.seas.insert(region);
            }
        }
        true
    }

    /// Give everybody and everything to a town.
    fn assign_everybody(&mut self, g: &Game) {
        let regions = &g.common.regions;
        let mut own: Vec<&Object> = g.my_structures().chain(g.my_units()).collect();
        own.sort_by_key(|o| o.id);
        for object in own {
            // Merchant ships may first be needed to carry people.
            if g.is(&object.kind, Class::Trader) && !g.is(&object.kind, Class::Ship) {
                self.make_trader(object.id);
            }
            let Some(place) = g.at(object) else { continue };
            // Regions with own units are always important, no matter how small they are.
            let cell = regions.cell(place);
            if regions.land[cell] > NOWHERE {
                self.hq.lands.insert(regions.land[cell]);
            }
            if regions.sea[cell] > NOWHERE {
                self.hq.seas.insert(regions.sea[cell]);
            }
            if !g.is(&object.kind, Class::Ship) {
                object.garrison.iter().for_each(|guest| self.unload(object.id, *guest));
            }
            self.assign_at_start(g, object);
        }
    }

    /// Build the first civic centre or, if there is not enough for it, a dock.
    pub fn build_first_base(&mut self, g: &Game) {
        let (center, dock) = ("structures/{civ}/civil_centre", "structures/{civ}/dock");
        let Some(kind) = g.kind(&g.name(center)).filter(|kind| !g.is_disabled(&kind.name)) else { return };
        if !self.queues[QueueName::CivilCentre].is_empty() {
            return;
        }
        let mut needs_dock = false;
        if !covers(&g.resources(), &cost(&kind)) {
            if self.expects_enough(g, &cost(&kind)) {
                return;
            }
            if !g.have(Class::Dock) {
                let is_possible = |kind: &sim::kind::Kind| !g.is_disabled(&kind.name) && covers(&g.resources(), &cost(kind));
                if !self.queues[QueueName::Dock].is_empty() || !g.kind(&g.name(dock)).is_some_and(|kind| is_possible(&kind)) {
                    return;
                }
                needs_dock = true;
            }
        }
        let name = if needs_dock { dock } else { center };
        let Some(crowd) = self.largest_crowd(g).filter(|_| self.can_build(g, name)) else { return };
        let near = Some(crowd.place);
        let (queue, wishes) = if needs_dock {
            (QueueName::Dock, Wishes { sea: Some(crowd.sea).filter(|sea| *sea > NOWHERE), near, ..Wishes::default() })
        } else {
            (QueueName::CivilCentre, Wishes { base: Some(NEW_BASE), resource: Some(1), near, ..Wishes::default() })
        };
        let plan = self.building_plan(g, name, wishes, None);
        self.queues[queue].add(plan);
    }

    /// Collect the treasures around and tell whether they are enough for something.
    fn expects_enough(&mut self, g: &Game, price: &crate::plans::Amounts) -> bool {
        let mut expected = g.resources();
        for unit in g.my_units().filter(|u| g.at(u).is_some()) {
            if g.is_idle(unit) {
                self.collect_treasure(g, unit);
            }
            let treasure = self.notes[unit.id].treasure.and_then(|id| g.object(id)).and_then(|o| o.kind.arms.treasure.as_ref());
            if let Some((amounts, _)) = treasure {
                (0..4).for_each(|r| expected[r] += number(amounts[r]));
                if covers(&expected, price) {
                    return true;
                }
            }
        }
        false
    }

    /// Where most of the workers are.
    fn largest_crowd(&self, g: &Game) -> Option<Crowd> {
        let regions = &g.common.regions;
        let mut crowds: Vec<Crowd> = Vec::new();
        for unit in g.my_units().filter(|u| g.is(&u.kind, Class::Worker) && !is_fast(g, &u.kind)) {
            let Some(place) = g.whereabouts(unit) else { continue };
            let cell = regions.cell(place);
            let (land, sea) = (regions.land[cell], regions.sea[cell]);
            if let Some(crowd) = crowds.iter_mut().find(|c| c.land == land && c.sea == sea && c.place.square(place) <= 2500.0) {
                crowd.count += 1;
            } else {
                crowds.push(Crowd { place, land, sea, count: 1 });
            }
        }
        crowds.into_iter().reduce(|a, b| if b.count > a.count { b } else { a })
    }

    /// Without any chance to build, a few people help an ally to defend and all others attack.
    fn protect_ally(&mut self, g: &Game) {
        let centers: Vec<(Place, Region, f64)> = g.centers().filter(|c| g.is_exclusive_ally(c.owner)).filter_map(|c| Some((g.at(c)?, g.land_of(c), footprint_radius(&c.kind)))).collect();
        if centers.is_empty() {
            return;
        }
        let units: Vec<&Object> = g.my_units().collect();
        let mut left = (0.08 * (1.0 + self.config.personality.cooperative) * units.len() as f64).round().clamp(5.0, 20.0) as usize;
        let half = left / 2;
        let send = |c: &mut Self, unit: &Object| {
            let land = g.land_of(unit);
            let near = centers.iter().find(|(_, other, _)| *other == land && !c.notes[unit.id].protects_ally);
            if let Some((place, _, radius)) = near {
                c.notes.edit(unit.id).protects_ally = true;
                c.walk_near(g, unit.id, *place, 1.5 * radius, 1.5 * radius + 5.0);
            }
            near.is_some()
        };
        for class in [Class::Ranged, Class::Melee] {
            let mut of_class = half;
            for unit in units.iter().filter(|u| g.is_all(&u.kind, &[Class::Infantry, class])) {
                if left > 0 && of_class > 0 && send(self, unit) {
                    (left, of_class) = (left - 1, of_class - 1);
                }
            }
        }
        for unit in units {
            let is_support = g.is(&unit.kind, Class::Support);
            if (left > 0 || is_support) && send(self, unit) && !is_support {
                left -= 1;
            }
        }
    }

    /// Find out what the first town lives on, and whether there is enough for early attacks.
    pub fn plan_first_base(&mut self, g: &Game) {
        if !self.has_potential_base(g) {
            return;
        }
        self.hq.has_first_base = true;
        let regions = &g.common.regions;
        let lands: Vec<Region> = self.hq.lands.iter().copied().filter(|land| self.bases.towns().any(|b| b.anchor.is_some() && b.land == *land)).collect();
        let size: u32 = lands.iter().map(|land| regions.size_of(*land)).sum();
        if size < 25_000 {
            // On a small island there is more food in the water than on land.
            self.hq.saves_space = true;
            self.config.dock = self.config.dock.min(16);
            let fishers = self.config.fishers.max(2) as usize;
            for sea in lands.iter().flat_map(|land| regions.links_of(*land)) {
                if let Some(wanted) = self.naval.wanted_fishers.get_mut(sea) {
                    *wanted = fishers;
                }
            }
            self.hq.most_fields = Some(1);
            self.hq.needs_corral = true;
        } else {
            self.hq.most_fields = (size < 60_000).then_some(2);
        }
        let (have, around) = (g.resources(), self.resource_levels(g, 3));
        if have[0] + around[0] < 800.0 {
            if size < 25_000 {
                self.hq.needs_fish = true;
                self.config.dock = 1;
            } else {
                self.hq.needs_farm = true;
            }
        }
        let wood = have[1] + around[1];
        if wood < 6000.0 {
            // The second phase is needed earlier to be able to expand.
            self.hq.saves_resources = true;
            self.config.second_phase = (0.75 * f64::from(self.config.second_phase)) as i32;
            if wood < 2000.0 && self.hq.needs_farm {
                (self.hq.needs_corral, self.hq.needs_farm) = (true, false);
            }
        }
        if wood > 8500.0 && self.hq.can_build_units {
            let most = match g.ceasefire_left() {
                Some(left) if left > 900.0 => 0,
                Some(left) if left > 600.0 => 1,
                _ => i32::MAX,
            };
            self.plan_rushes((((wood - 8500.0) / 3000.0).ceil() as i32).min(most));
        }
        self.plan_first_buildings(g);
    }

    /// The first storehouse and, if there will be no fields, the first corral.
    fn plan_first_buildings(&mut self, g: &Game) {
        let Some(base) = self.bases.towns().next().map(|b| b.id) else { return };
        if !g.have(Class::DropsiteWood) && let Some(storage) = self.best_storage(g, base, 1).filter(|s| s.quality > 40.0 && self.can_build(g, &s.name)) {
            let workers = g.my_units().filter(|u| g.is(&u.kind, Class::Worker)).count();
            let wishes = Wishes { base: Some(base), ..Wishes::default() };
            let plan = self.building_plan(g, &storage.name, wishes, Some(storage.place));
            if let Some(plan) = plan.as_ref().filter(|_| workers > 12 && storage.quality > 60.0 || g.population() > g.player().population_limit() + 20) {
                self.queues.reserve(g, &plan.cost, QueueName::Dropsites);
            }
            self.queues[QueueName::Dropsites].add(plan);
        }
        let corral = "structures/{civ}/corral";
        if self.hq.needs_corral && !g.have(Class::Corral) && self.can_build(g, corral) {
            let plan = self.building_plan(g, corral, Wishes { base: Some(base), ..Wishes::default() }, None);
            self.queues[QueueName::Corral].add(plan);
        }
    }

    pub fn make_trader(&mut self, id: Id) {
        let note = self.notes.edit(id);
        note.role = Some(crate::notes::Role::Trader);
        note.route = None;
    }
}
