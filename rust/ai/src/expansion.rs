//! New towns, and the best places for civic centres, markets, fortresses and towers.
use crate::classes::Class;
use crate::computer::Computer;
use crate::game::{Game, half_size, obstruction_radius};
use crate::land::{EDGE, FAR_BORDER, NEAR_BORDER, Sites, cell_middle, middle};
use crate::notes::{BaseId, NEW_BASE};
use crate::place::{Place, number};
use crate::plans::Wishes;
use crate::queues::QueueName;
use crate::regions::Region;
use sim::kind::Kind;
use sim::rules::Victory;
use sim::world::{GAIA, Object};

/// Where to put a market and what trade with it brings.
pub enum MarketPlace {
    /// Anywhere, because it is the first one.
    Any,
    Best { place: Place, base: BaseId, gain: f64 },
}

impl Computer {
    /// Build new towns if there are many people or no more room.
    pub fn check_expansion(&mut self, g: &Game) {
        if !self.queues[QueueName::CivilCentre].is_empty() {
            return;
        }
        if !self.has_potential_base(g) {
            self.build_first_base(g);
            return;
        }
        if self.builders.count_missing_room(g) > 1 {
            self.build_new_base(g, None);
            return;
        }
        if self.hq.phasing > 0 {
            return;
        }
        let (bases, units) = (self.count_active_bases(g) as f64, g.my_units().count() as f64);
        let patience = 10.0 * (1.0 - self.config.personality.aggressive);
        if units > bases * (65.0 + patience + (10.0 + patience) * (bases - 1.0)) || self.hq.saves_resources && units > 50.0 {
            self.build_new_base(g, None);
        }
    }

    pub fn build_new_base(&mut self, g: &Game, resource: Option<usize>) -> bool {
        if self.has_potential_base(g) && self.hq.phase == 1 && !self.is_researching_phase(g, 2) {
            return false;
        }
        if g.have_site(Class::CivCentre) || !self.queues[QueueName::CivilCentre].is_empty() {
            return false;
        }
        let (center, colony) = ("structures/{civ}/civil_centre", "structures/{civ}/military_colony");
        // At least one real centre is needed because of what can be trained there.
        let has_center = g.my_structures().any(|o| o.kind.name == g.name(center));
        let options = if has_center { [colony, center] } else { [center, colony] };
        let Some(name) = options.into_iter().find(|name| self.can_build(g, name)) else { return false };
        let plan = self.building_plan(g, name, Wishes { base: Some(NEW_BASE), resource, ..Wishes::default() }, None);
        self.queues[QueueName::CivilCentre].add(plan);
        true
    }

    /// Make sure that there are ships to a new town on another island.
    fn plan_ships_to(&mut self, g: &Game, place: Place) {
        let regions = &g.common.regions;
        let land = regions.land[regions.cell(place)];
        let others: Vec<Region> = self.bases.towns().filter(|b| b.anchor.is_some() && b.land != land).map(|b| b.land).collect();
        for other in others {
            if let Some(sea) = regions.sea_between(other, land) {
                self.set_least_transports(sea, 1);
            }
        }
    }

    /// Place for a civic centre that reaches new sources, above all of one resource. With `near` it is the first one;
    /// `is_strategic` accepts poorer places.
    pub fn best_economic_center(&mut self, g: &Game, kind: &Kind, resource: usize, near: Option<Place>, is_strategic: bool) -> Option<Place> {
        let regions = &g.common.regions;
        let radius = obstruction_radius(kind).1;
        let centers: Vec<(Place, bool, Region)> = g.centers().filter_map(|c| Some((g.at(c)?, g.is_ally(c.owner), g.land_of(c)))).collect();
        let dropsites: Vec<(Place, Region)> = g.my_buildings().filter(|o| o.kind.dropsite.is_some() && !g.is(&o.kind, Class::CivCentre)).filter_map(|o| Some((g.at(o)?, g.land_of(o)))).collect();
        let has_ships = self.count_transports(g) > 0;
        let start_land = near.map(|place| regions.land_at(place));
        // Typical distance of the first centre; longer from ships and from small islands.
        let scale: f64 = if start_land.is_some_and(|land| land < 2 || regions.size_of(land) < 24_000) { 400.0 } else { 250.0 };
        let sites = Sites::new(g, kind, (if near.is_some() { radius + 8.0 } else { radius }).ceil() as i32, None);
        let reduction = if g.is(kind, Class::Colony) { 30.0 } else { 0.0 } + 30.0 * self.config.personality.defensive;
        let square = |v: f64| v * v;
        let least = if is_strategic || near.is_some() { 30.0 } else { 60.0 };

        let territories = &g.world.territories;
        let mut best: Option<(f64, Place)> = None;
        for tile in 0..territories.owners.len() {
            if territories.owners[tile] != GAIA {
                continue;
            }
            let mut value = 2.0 * g.common.riches[resource].far(tile) + (1..4).map(|r| g.common.riches[r].far(tile)).sum::<f64>();
            let mut factor = 0.5;
            // The resources are cheap to look up, so that most tiles can be left out early.
            if best.is_some_and(|(most, _)| (value * factor).max(least + 0.1) < most) {
                continue;
            }
            let place = middle(tile, territories.per_side);
            let cell = || sites.in_tile(tile).map(|(x, z)| ((x, z), regions.land[(z * regions.size + x) as usize]));
            let mut is_overseas = false;
            let spot;
            if let Some(near) = near {
                let Some((at, land)) = cell() else { continue };
                if !self.hq.lands.contains(&land) || !has_ships && start_land.is_some_and(|start| start != land) {
                    continue;
                }
                factor /= 1.0 + near.square(place) / square(scale);
                spot = at;
            } else {
                if centers.iter().any(|(at, is_ally, _)| at.square(place) < square(if *is_ally { 200.0 } else { 120.0 })) {
                    continue;
                }
                let Some((at, land)) = cell() else { continue };
                if !self.hq.lands.contains(&land) {
                    continue;
                }
                spot = at;
                let allies = || centers.iter().filter(|(_, is_ally, _)| *is_ally);
                let closest = allies().map(|(at, ..)| at.square(place)).fold(f64::INFINITY, f64::min);
                let is_reachable = allies().any(|(.., region)| *region == land);
                factor *= allies().filter(|(at, ..)| at.square(place) < square(250.0)).map(|_| 0.5).product::<f64>();
                if is_reachable && closest > square(410.0) {
                    continue;
                }
                if closest > square(360.0 - reduction) {
                    factor *= if !is_reachable && closest <= square(500.0) { 0.8 } else { 0.5 };
                }
                is_overseas = !is_reachable && dropsites.iter().any(|(_, region)| *region == land);
                if !is_overseas {
                    if dropsites.iter().any(|(at, _)| at.square(place) < 3600.0) {
                        continue;
                    }
                    factor *= dropsites.iter().filter(|(at, _)| at.square(place) < 6400.0).map(|_| 0.5).product::<f64>();
                }
            }
            if self.hq.border[tile] & EDGE != 0 {
                factor *= 0.5;
            }
            value *= factor;
            if is_overseas {
                value = value.max(least + 0.1);
            }
            if best.is_some_and(|(most, _)| value < most) || self.is_dangerous(g, place, half_size(kind)) {
                continue;
            }
            best = Some((value, cell_middle(spot)));
        }
        let place = best.filter(|(value, _)| *value >= least)?.1;
        self.plan_ships_to(g, place);
        Some(place)
    }

    /// Place for a civic centre that connects the own land with that of allies.
    pub fn best_strategic_center(&mut self, g: &Game, kind: &Kind) -> Option<Place> {
        let centers: Vec<(Place, bool)> = g.centers().filter_map(|c| Some((g.at(c)?, g.is_ally(c.owner)))).collect();
        if centers.iter().filter(|(_, is_ally)| *is_ally).count() < 2 {
            return self.best_economic_center(g, kind, 1, None, true);
        }
        let (territories, regions) = (&g.world.territories, &g.common.regions);
        let sites = Sites::new(g, kind, obstruction_radius(kind).1.ceil() as i32, None);
        let favored = if g.is(kind, Class::Colony) { 220.0 } else { 280.0 } - 40.0 * self.config.personality.defensive;
        let mut best: Option<(f64, Place)> = None;
        for tile in (0..territories.owners.len()).filter(|t| territories.owners[*t] == GAIA) {
            let place = middle(tile, territories.per_side);
            if centers.iter().any(|(at, is_ally)| at.square(place) < if *is_ally { 62_000.0 } else { 14_000.0 }) {
                continue;
            }
            let Some((x, z)) = sites.in_tile(tile) else { continue };
            if !self.hq.lands.contains(&regions.land[(z * regions.size + x) as usize]) {
                continue;
            }
            let mut distances: Vec<f64> = centers.iter().filter(|(_, is_ally)| *is_ally).map(|(at, _)| at.square(place)).collect();
            distances.sort_by(f64::total_cmp);
            if distances[0] > 170_000.0 && !self.hq.is_naval {
                continue;
            }
            // The three closest should all be about equally far away.
            let mut value: f64 = distances.iter().take(3).map(|d| (d.sqrt() - favored) * (d.sqrt() - favored)).sum();
            if self.hq.border[tile] & EDGE != 0 {
                value += 10_000.0;
            }
            if best.is_some_and(|(least, _)| value > least) || self.is_dangerous(g, place, half_size(kind)) {
                continue;
            }
            best = Some((value, cell_middle((x, z))));
        }
        let place = best?.1;
        self.plan_ships_to(g, place);
        Some(place)
    }

    /// Place for a market as far as possible from the markets of allies or, without any, from the own ones.
    pub fn best_market(&mut self, g: &Game, kind: &Kind) -> Option<MarketPlace> {
        let markets = |player: u8| g.structures_of(player).filter(|o| g.is(&o.kind, Class::Trade)).collect::<Vec<&Object>>();
        let mut others: Vec<&Object> = g.players().filter(|p| g.is_exclusive_ally(*p)).flat_map(markets).collect();
        if others.is_empty() {
            others = markets(self.me);
        }
        if others.is_empty() {
            return Some(MarketPlace::Any);
        }
        let (territories, regions) = (&g.world.territories, &g.common.regions);
        let is_naval = g.is_all(kind, &[Class::Naval, Class::Trade]);
        let places: Vec<(Place, Region)> = others.iter().filter_map(|m| Some((g.at(m)?, if is_naval { g.sea_of(m) } else { g.land_of(m) }))).collect();
        let Some(factor) = self.trade_factor(g, is_naval) else { return Some(MarketPlace::Any) };
        let sites = Sites::new(g, kind, obstruction_radius(kind).1.ceil() as i32, None);
        let mut best: Option<(f64, Place, BaseId)> = None;
        for tile in 0..territories.owners.len() {
            let base = self.base_at(tile);
            // The border itself is too dangerous.
            if base == 0 || self.hq.border[tile] & NEAR_BORDER != 0 {
                continue;
            }
            let Some((x, z)) = sites.in_tile(tile) else { continue };
            let land = regions.land[(z * regions.size + x) as usize];
            if !self.hq.lands.contains(&land) {
                continue;
            }
            let place = middle(tile, territories.per_side);
            let region = if is_naval { regions.sea_at(place) } else { land };
            let reachable = places.iter().filter(|(at, other)| *other == region && (is_naval || !g.crosses_enemy_land(*at, place)));
            let value = reachable.map(|(at, _)| at.square(place)).fold(0.0, f64::max);
            if value == 0.0 || best.is_some_and(|(most, ..)| value < most) || self.is_dangerous(g, place, half_size(kind)) {
                continue;
            }
            best = Some((value, cell_middle((x, z)), base));
        }
        let Some((distance, place, base)) = best else { return Some(MarketPlace::Any) };
        let gain = (factor * trade_gain(distance, f64::from(g.world.ground.side()))).round();
        if gain < self.trade.least_gain {
            return (g.is(kind, Class::Market) && !g.have(Class::Market)).then_some(MarketPlace::Any);
        }
        Some(MarketPlace::Best { place, base, gain })
    }

    /// Place for a tower or a fortress: close to the border and to enemies, but not in reach of their towers.
    pub fn best_defense(&mut self, g: &Game, kind: &Kind) -> Option<(Place, BaseId)> {
        let guards = [Class::CivCentre, Class::Fortress, Class::Tower];
        let threats = |is_threat: &dyn Fn(u8) -> bool| g.players().filter(|p| is_threat(*p)).flat_map(|p| g.structures_of(p)).filter(|o| g.is_any(&o.kind, &guards)).collect::<Vec<&Object>>();
        let mut others = threats(&|p| g.is_enemy(p));
        if others.is_empty() {
            others = threats(&|p| g.is_neutral(p));
        }
        if others.is_empty() && !g.allied_victory() {
            others = threats(&|p| g.is_exclusive_ally(p));
        }
        if others.is_empty() {
            return None;
        }
        let others: Vec<(Place, bool)> = others.iter().filter(|o| o.foundation.is_none()).filter_map(|o| Some((g.at(o)?, g.is(&o.kind, Class::CivCentre)))).collect();
        let own: Vec<Place> = g.my_structures().filter(|o| g.is_any(&o.kind, &[Class::Fortress, Class::Tower])).filter_map(|o| g.at(o)).collect();
        let wonder = g.my(Class::Wonder).next().filter(|_| g.has_victory(Victory::Wonder)).and_then(|w| Some((g.at(w)?, crate::game::footprint_radius(&w.kind) + 50.0)));
        let radius = obstruction_radius(kind).1;
        let sites = Sites::new(g, kind, if g.is(kind, Class::Fortress) { (radius + 8.0).floor() } else { radius.ceil() } as i32, None);
        let territories = &g.world.territories;
        let mut best: Option<(f64, Place, BaseId)> = None;
        for tile in 0..territories.owners.len() {
            let border = self.hq.border[tile];
            let is_close = border & NEAR_BORDER != 0 || border & FAR_BORDER != 0 && !g.is(kind, Class::Tower);
            let base = self.base_at(tile);
            if base == 0 || wonder.is_none() && !is_close {
                continue;
            }
            let place = middle(tile, territories.per_side);
            let mut extra = 0.0;
            if let Some((at, reach)) = wonder {
                let distance = at.square(place);
                if distance < reach * reach {
                    continue;
                }
                // Close to the wonder is more important than anything else.
                extra = distance * 200.0;
            }
            if others.iter().any(|(at, _)| at.square(place) < 6400.0) || own.iter().any(|at| at.square(place) < 900.0) {
                continue;
            }
            let value = others.iter().filter(|(_, is_center)| *is_center).map(|(at, _)| at.square(place) + extra).fold(f64::INFINITY, f64::min);
            if value == f64::INFINITY || best.is_some_and(|(least, ..)| value > least) {
                continue;
            }
            let Some(cell) = sites.in_tile(tile) else { continue };
            if !self.is_dangerous(g, place, half_size(kind)) {
                best = Some((value, cell_middle(cell), base));
            }
        }
        best.map(|(_, place, base)| (place, base))
    }

    /// Factor on the gain from trade by land or by sea, nothing if nobody can trade like this.
    pub fn trade_factor(&self, g: &Game, is_naval: bool) -> Option<f64> {
        let name = g.name(if is_naval { "units/{civ}/ship_merchant" } else { "units/{civ}/support_trader" });
        let kind = g.kind(&name).filter(|_| !g.is_disabled(&name))?;
        let size = f64::from(g.world.ground.side());
        // On all maps the gain is the same for a distance of 100, only a little less on large ones.
        let normal = (1024.0 / size).sqrt() / trade_gain(10_000.0, size);
        Some(normal * number(kind.arms.trader?.0)).filter(|factor| *factor > 0.0)
    }
}

/// What a trip between two markets brings, from the square of their distance.
pub fn trade_gain(square: f64, map_size: f64) -> f64 {
    square / (1.0 + 0.25 * square.sqrt() / map_size)
}
