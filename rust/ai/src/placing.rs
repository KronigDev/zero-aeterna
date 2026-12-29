//! Building sites: the best place for every kind of building.
use crate::builders::Obstacle;
use crate::classes::Class;
use crate::common::TILE_SIZE;
use crate::computer::Computer;
use crate::expansion::MarketPlace;
use crate::game::{Game, cost, half_size, has_arrows, obstruction_radius};
use crate::influence::Influence;
use crate::land::{EDGE, OUTSIDE, Sites, cell_middle, middle, tile_of};
use crate::notes::{BaseId, NEW_OUTPOST};
use crate::place::{Place, fixed};
use crate::plans::{Plan, Wishes, covers};
use crate::regions::{NOWHERE, Region, Sort};
use sim::fixed::{Fixed, PI};
use sim::kind::{Kind, Shape};
use sim::world::GAIA;

/// Buildings usually look to the front right.
const ANGLE: Fixed = Fixed(PI.0 / 4 * 3);

/// Where a building is going to stand.
struct Spot {
    place: Place,
    angle: Fixed,
    base: BaseId,
    /// Region of the land behind a dock.
    land: Option<Region>,
}

impl Spot {
    fn new(place: Place, base: BaseId) -> Self {
        Self { place, angle: ANGLE, base, land: None }
    }
}

/// Twelve directions.
const AROUND: [(f64, f64); 12] =
    [(1.0, 0.0), (0.87, 0.5), (0.5, 0.87), (0.0, 1.0), (-0.5, 0.87), (-0.87, 0.5), (-1.0, 0.0), (-0.87, -0.5), (-0.5, -0.87), (0.0, -1.0), (0.5, -0.87), (0.87, -0.5)];

impl Computer {
    pub fn start_building(&mut self, g: &Game, mut plan: Plan, place: Option<Place>) {
        let (Some(kind), Some(builder)) = (g.kind(&plan.name), self.builders.builder_of(g, &plan.name)) else { return };
        let Some(spot) = self.find_spot(g, &kind, &mut plan.wishes, place) else {
            self.builders.block(g, &plan.name, 90.0, Obstacle::Room);
            return;
        };
        if let Some(gain) = plan.wishes.gain && (!g.is(&kind, Class::Market) || g.have(Class::Market)) {
            // Other markets may have been built in the meantime.
            self.check_routes(g, None);
            if !self.is_new_market_worth(gain) {
                return;
            }
        }
        self.cache.has_built = true;
        let mut wishes = plan.wishes.clone();
        wishes.base = wishes.base.or(Some(spot.base));
        let near = wishes.near;
        let land = spot.land.unwrap_or_else(|| g.common.regions.land_at(spot.place));
        self.put_up(g, builder, &kind, &spot, wishes);
        self.reset_priority(&plan);
        if let Some(near) = near {
            self.create_journey_if_needed(g, near, spot.place, land);
        }
    }

    /// Order the building site. Docks can be moved a little forwards and backwards until they fit.
    fn put_up(&mut self, g: &Game, builder: sim::obstacles::Id, kind: &Kind, spot: &Spot, wishes: Wishes) {
        let is_shore = kind.placement.as_ref().is_some_and(|p| p.on_shore);
        let fits = |place: &Place| g.world.placement_problem(kind, g.me, place.exact(), spot.angle).is_none();
        let shifts = (0..=4).flat_map(|n| [-2.0 * f64::from(n), 2.0 * f64::from(n)]);
        let shifted = shifts.map(|shift| spot.place.ahead(spot.angle, shift)).find(fits).filter(|_| is_shore);
        self.put_up_site(g, builder, &kind.name, shifted.unwrap_or(spot.place), spot.angle, wishes);
    }

    fn find_spot(&mut self, g: &Game, kind: &Kind, wishes: &mut Wishes, place: Option<Place>) -> Option<Spot> {
        if kind.placement.as_ref().is_some_and(|p| p.on_shore) {
            return self.find_shore(g, kind, wishes);
        }
        if g.is(kind, Class::Storehouse) && let Some(base) = wishes.base.filter(|b| *b > 0) {
            // Things may have changed since this was planned.
            let (quality, best) = self.best_dropsite_place(g, base, wishes.resource.unwrap_or(1), kind);
            if quality > 0.0 {
                return Some(Spot::new(best, base));
            }
        }
        if place.is_none() {
            if g.is(kind, Class::CivCentre) {
                let best = match wishes.resource {
                    Some(resource) => self.best_economic_center(g, kind, resource, wishes.near, false),
                    None => self.best_strategic_center(g, kind),
                };
                if best.is_none() {
                    self.build_overseas_dock(g);
                }
                return best.map(|place| Spot::new(place, 0));
            }
            if g.is_any(kind, &[Class::Tower, Class::Fortress, Class::ArmyCamp]) {
                if let Some((place, base)) = self.best_defense(g, kind) {
                    return Some(Spot::new(place, base));
                }
                // The first fortress can stand anywhere.
                if !g.is(kind, Class::Fortress) || g.have(Class::Fortress) {
                    return None;
                }
            } else if g.is(kind, Class::Market) && let MarketPlace::Best { place, base, gain } = self.best_market(g, kind)? {
                wishes.gain = Some(gain);
                return Some(Spot::new(place, base));
            }
        }
        self.find_place_in_town(g, kind, wishes, place)
    }

    /// The best place inside the own towns with regard to everything that stands there already.
    fn find_place_in_town(&mut self, g: &Game, kind: &Kind, wishes: &Wishes, place: Option<Place>) -> Option<Spot> {
        let is = |class| g.is(kind, class);
        let (mut values, has_houses) = match place {
            Some(place) => {
                let width = g.world.territories.per_side;
                let (tile, mut values) = (tile_of(g, place) as i32, Influence::new(width));
                values.add((tile % width, tile / width), 255.0, 255.0);
                (values, false)
            }
            None => self.rate_towns(g, kind, wishes),
        };
        self.rate_border(g, kind, wishes, &mut values);
        let radius = room_around(g, kind);
        let find = |radius: i32| {
            let sites = Sites::new(g, kind, radius, None);
            let mut best: Option<(u8, (i32, i32))> = None;
            for (tile, value) in values.values.iter().enumerate() {
                if *value > best.map_or(0, |(most, _)| most) && let Some(cell) = sites.in_tile(tile) {
                    best = Some((*value, cell));
                }
            }
            best
        };
        // The first house stands where there is room for more of them.
        let with_room = if is(Class::House) && !has_houses { find(3 * radius) } else { None };
        let (_, cell) = with_room.or_else(|| find(radius))?;
        let place = cell_middle(cell);
        Some(Spot::new(place, self.base_at(tile_of(g, place))))
    }

    /// How well every tile of the own towns suits a new building. Tells also whether there are houses already.
    fn rate_towns(&self, g: &Game, kind: &Kind, wishes: &Wishes) -> (Influence, bool) {
        let mut values = Influence::new(g.world.territories.per_side);
        for (tile, value) in values.values.iter_mut().enumerate() {
            let base = self.base_at(tile);
            if wishes.base.map_or(base != 0, |wanted| base == wanted) {
                *value = 45;
            }
        }
        let has_houses = !(self.hq.requires_houses && g.is(kind, Class::House)) && self.rate_neighbours(g, kind, &mut values);
        if g.is(kind, Class::Farmstead) {
            for tile in 0..values.values.len() {
                // Fields need much room around.
                let value = f64::from(values.values[tile]) - g.common.riches[1].near(tile) / 3.0;
                values.set(tile, if self.hq.border[tile] & (OUTSIDE | EDGE) != 0 { value / 2.0 } else { value });
            }
        }
        (values, has_houses)
    }

    /// Take away what does not belong to the wanted town or is too dangerous and prefer the border or the inside.
    fn rate_border(&mut self, g: &Game, kind: &Kind, wishes: &Wishes, values: &mut Influence) {
        // The first market stands at the border, to be far away from the next one.
        let at_border = g.is(kind, Class::Market);
        let is_civil = self.hq.phase > 1 && !has_arrows(kind);
        let favored = wishes.favored_base.or_else(|| if wishes.is_military { self.best_military_base(g) } else { None });
        for tile in 0..values.values.len() {
            let base = self.base_at(tile);
            if wishes.base.map_or(base == 0, |wanted| base != wanted) {
                values.values[tile] = 0;
            }
            if values.values[tile] == 0 {
                continue;
            }
            let (border, value) = (self.hq.border[tile], f64::from(values.values[tile]));
            if at_border && border & EDGE != 0 {
                values.set(tile, value + 50.0);
            } else if is_civil && border & (OUTSIDE | EDGE) == 0 {
                values.set(tile, value + 10.0);
            }
            if self.is_near_invaders(middle(tile, g.world.territories.per_side)) {
                values.values[tile] = 0;
            } else if wishes.base.is_none() && favored == Some(base) {
                values.set(tile, f64::from(values.values[tile]) + 100.0);
            }
        }
    }

    /// Let everything that stands in the own towns attract or repel a new building. Tells whether there are houses.
    fn rate_neighbours(&self, g: &Game, kind: &Kind, values: &mut Influence) -> bool {
        let is = |class| g.is(kind, class);
        let mut has_houses = false;
        for other in g.my_structures() {
            let Some(place) = g.at(other) else { continue };
            let tile = ((place.x / TILE_SIZE).round() as i32, (place.z / TILE_SIZE).round() as i32);
            let other_is = |class| g.is(&other.kind, class);
            let mut add = |distance: f64, strength: f64| values.add(tile, distance / TILE_SIZE, strength);
            let is_obstacle = other_is(Class::Gate) || !other_is(Class::Wall);
            if g.accepts(&other.kind, 0) {
                // The area around is for fields.
                add(80.0, if is(Class::Field) || is(Class::Corral) { 50.0 } else { -20.0 });
            } else if is(Class::House) {
                if other_is(Class::House) {
                    add(60.0, 40.0);
                    has_houses = true;
                } else if is_obstacle {
                    add(60.0, -40.0);
                }
            } else if is(Class::Farmstead) && !other_is(Class::Field) && !other_is(Class::Corral) && is_obstacle {
                add(100.0, -25.0);
            } else if is(Class::GarrisonFortress) && other_is(Class::House) {
                add(120.0, -50.0);
            } else if is(Class::Military) {
                add(40.0, -40.0);
            } else if is(Class::RotaryMill) && other_is(Class::Field) {
                add(60.0, 40.0);
            }
        }
        has_houses
    }

    // Docks

    /// Place at the shore for a dock: the first one close to the own people, one overseas far away for trade, and all
    /// others not too far from the own land. Sources around and much open water are good.
    fn find_shore(&mut self, g: &Game, kind: &Kind, wishes: &Wishes) -> Option<Spot> {
        let (territories, regions) = (&g.world.territories, &g.common.regions);
        let width = territories.per_side;
        let radius = obstruction_radius(kind).1.ceil() as i32;
        let sites = Sites::new(g, kind, radius, None);
        let (half, half_width, half_depth) = match kind.footprint {
            Some(Shape::Square(w, d)) => (half_size(kind), crate::place::number(w) / 2.0, crate::place::number(d) / 2.0),
            _ => (half_size(kind), half_size(kind), half_size(kind)),
        };
        let start_land = wishes.near.map(|near| regions.land_at(near)).filter(|land| *land > 0);
        let mut lands = wishes.lands.clone();
        if self.count_transports(g) == 0 && let Some(land) = start_land.filter(|land| *land > NOWHERE) {
            lands = Some(vec![land]);
        }
        let is_wanted = |land: Region| lands.as_ref().is_none_or(|lands| lands.contains(&land));
        let map_size = f64::from(width) * TILE_SIZE;
        let centers: Vec<(Place, u8)> = if wishes.is_overseas { g.centers().filter_map(|c| Some((g.at(c)?, c.owner))).collect() } else { Vec::new() };
        let docks: Vec<(Place, Region)> = if wishes.is_overseas { g.my(Class::Dock).filter_map(|d| Some((g.at(d)?, g.sea_of(d)))).collect() } else { Vec::new() };
        const MOST_RESOURCES: f64 = 10.0;
        const MOST_WATER: f64 = 16.0;

        let mut best: Option<(f64, usize, f64, Spot)> = None;
        for tile in 0..territories.owners.len() {
            let Some(cell) = sites.in_tile(tile) else { continue };
            if !is_shore(g, tile, half_depth, &is_wanted, wishes.sea) {
                continue;
            }
            let mut score = 0.0;
            if start_land.is_none() && !wishes.is_overseas {
                // Docks far away from the own land cannot be defended.
                let distance = self.distance_to_own_land(g, tile);
                if distance > 4 {
                    continue;
                }
                score = 40.0 * f64::from(distance);
            }
            let sea = regions.sea[(cell.1 * regions.size + cell.0) as usize];
            if wishes.sea.is_some_and(|wanted| wanted != sea) {
                continue;
            }
            let place = middle(tile, width);
            if let Some(near) = wishes.near {
                score = near.distance(place);
            }
            if wishes.is_overseas {
                let closest = |is_counted: &dyn Fn(u8) -> bool| centers.iter().filter(|(_, owner)| is_counted(*owner)).map(|(at, _)| at.square(place)).reduce(f64::min);
                let (own, enemy) = (closest(&|p| p == g.me), closest(&|p| g.is_enemy(p)));
                if own.zip(enemy).is_some_and(|(own, enemy)| enemy < 0.5 * own) {
                    continue;
                }
                let distance = docks.iter().filter(|(_, other)| *other == sea).map(|(at, _)| at.distance(place)).fold(0.0, f64::max);
                if distance > map_size {
                    continue;
                }
                if distance > 0.0 {
                    score += 0.2 * (map_size - distance);
                }
            }
            if self.hq.border[tile] & (OUTSIDE | EDGE) != 0 {
                score += 20.0;
            }
            // Look at the resources and at the water only where they can still make a difference.
            let is_worse = |score: f64| best.as_ref().is_some_and(|(least, ..)| score > *least);
            if is_worse(score) {
                continue;
            }
            let resources = kind.dropsite.as_ref().map_or(MOST_RESOURCES, |d| resources_around(g, &d.accepts, tile, 80.0).min(MOST_RESOURCES));
            score += 20.0 * (MOST_RESOURCES - resources);
            if is_worse(score) {
                continue;
            }
            let at = cell_middle(cell);
            let Some(angle) = dock_angle(g, at, half) else { continue };
            let Some((land, water)) = check_dock(g, at, half_depth, half_width, angle) else { continue };
            if !self.hq.lands.contains(&land) || !is_wanted(land) || is_worse(score + 5.0 * (MOST_WATER - water)) {
                continue;
            }
            if wishes.near.is_some() && regions.size_of(land) < 4000 || self.is_dangerous(g, place, half) {
                continue;
            }
            best = Some((score + MOST_WATER - water, tile, water, Spot { place: at, angle, base: 0, land: Some(land) }));
        }
        let (_, tile, water, mut spot) = best?;
        // With little water it is better to wait until there is more land to choose from.
        if wishes.near.is_none() && water < 10.0 && self.hq.phase == 1 {
            return None;
        }
        spot.base = match self.base_at(tile) {
            0 => NEW_OUTPOST,
            base => base,
        };
        Some(spot)
    }

    /// Without a place for a new town, put up a dock on an island that nobody owns.
    fn build_overseas_dock(&mut self, g: &Game) {
        let name = g.name("structures/{civ}/dock");
        let Some(kind) = g.kind(&name).filter(|kind| self.can_build(g, &name) && covers(&g.resources(), &cost(kind))) else { return };
        let regions = &g.common.regions;
        let docks: Vec<Region> = g.my(Class::Dock).map(|d| g.land_of(d)).collect();
        if docks.is_empty() {
            return;
        }
        let centers: Vec<(u8, Region)> = g.centers().map(|c| (c.owner, g.land_of(c))).collect();
        let is_free = |land: Region| {
            let is_reachable = centers.iter().any(|(owner, own)| *owner == g.me && regions.sea_between(*own, land).is_some());
            regions.size_of(land) >= 3600 && !docks.contains(&land) && is_reachable && !centers.iter().any(|(owner, other)| *other == land && (*owner == g.me || g.is_enemy(*owner)))
        };
        let lands: Vec<Region> = regions.all().filter(|land| regions.sort(*land) == Sort::Land && is_free(*land)).collect();
        if lands.is_empty() {
            return;
        }
        let mut wishes = Wishes { lands: Some(lands), is_overseas: true, ..Wishes::default() };
        if let (Some(spot), Some(builder)) = (self.find_shore(g, &kind, &wishes), self.builders.builder_of(g, &name)) {
            wishes.base = Some(spot.base);
            self.put_up(g, builder, &kind, &spot, wishes);
        }
    }

    /// 0 on the own land or that of allies, then one for every 24 away from it, 5 for more than 96.
    fn distance_to_own_land(&self, g: &Game, tile: usize) -> i32 {
        let territories = &g.world.territories;
        let is_own = |tile: usize| {
            let owner = territories.owners[tile];
            owner == g.me || g.allied_victory() && owner != GAIA && g.is_ally(owner)
        };
        if is_own(tile) {
            return 0;
        }
        let width = territories.per_side;
        let (x, z) = (tile as i32 % width, tile as i32 / width);
        let mut best = 5;
        for (dx, dz) in AROUND {
            for i in 1..best {
                let (tx, tz) = (x + (f64::from(i * 3) * dx).round() as i32, z + (f64::from(i * 3) * dz).round() as i32);
                if tx < 0 || tz < 0 || tx >= width || tz >= width {
                    continue;
                }
                let other = (tz * width + tx) as usize;
                if self.hq.border[other] & OUTSIDE == 0 && is_own(other) {
                    best = i;
                    break;
                }
            }
        }
        best
    }
}

/// Regions of land and water at a place, or nothing outside the map.
fn regions_at(g: &Game, place: Place) -> Option<(Region, Region)> {
    let regions = &g.common.regions;
    let (x, z) = (place.x.floor() as i32, place.z.floor() as i32);
    let is_inside = x >= 0 && z >= 0 && x < regions.size && z < regions.size;
    is_inside.then(|| regions.cell(place)).map(|cell| (regions.land[cell], regions.sea[cell]))
}

/// Quick check whether a dock could stand close to a tile, with land on one side and water on the other.
fn is_shore(g: &Game, tile: usize, half_depth: f64, is_wanted: &impl Fn(Region) -> bool, wanted_sea: Option<Region>) -> bool {
    let place = middle(tile, g.world.territories.per_side);
    let Some((land, sea)) = regions_at(g, place) else { return false };
    if land > NOWHERE && !is_wanted(land) || land <= NOWHERE && sea <= NOWHERE {
        return false;
    }
    let (to_land, to_sea) = (half_depth + 1.5 * TILE_SIZE, half_depth + 2.0 * TILE_SIZE);
    AROUND.iter().any(|(dx, dz)| {
        let is_land = || regions_at(g, Place::new(place.x + to_land * dx, place.z + to_land * dz)).is_some_and(|(land, _)| land > NOWHERE && is_wanted(land));
        let is_sea = || regions_at(g, Place::new(place.x - to_sea * dx, place.z - to_sea * dz)).is_some_and(|(_, sea)| wanted_sea.map_or(sea > NOWHERE, |wanted| sea == wanted));
        is_land() && is_sea()
    })
}

/// Direction in which a dock looks at the water, or nothing without a shore.
fn dock_angle(g: &Game, place: Place, size: f64) -> Option<Fixed> {
    const POINTS: usize = 16;
    let (_, sea) = regions_at(g, place).filter(|(_, sea)| *sea > NOWHERE)?;
    let turn = |points: f64| fixed(-(points % POINTS as f64) / POINTS as f64 * 2.0) * PI;
    for distance in 1..=4 {
        let wet: Vec<usize> = (0..POINTS).filter(|i| regions_at(g, place.ahead(turn(*i as f64), f64::from(distance) * size)).is_some_and(|(_, other)| other == sea)).collect();
        if wet.is_empty() {
            continue;
        }
        // The longest row of points in the water, starting from every one of them.
        let run = |from: usize| (0..wet.len() - 1).take_while(|n| (wet[(from + n) % wet.len()] + 1) % POINTS == wet[(from + n + 1) % wet.len()]).count();
        let (mut start, mut count) = (0, 0);
        for from in 0..wet.len() {
            if run(from) > count {
                (start, count) = (from, run(from));
            }
        }
        if count != POINTS - 1 {
            return Some(turn(wet[start] as f64 + count as f64 / 2.0));
        }
    }
    None
}

/// Land behind a dock and how much open water there is in front, or nothing if it does not fit.
fn check_dock(g: &Game, place: Place, half_depth: f64, half_width: f64, angle: Fixed) -> Option<(Region, f64)> {
    let side = |from: Place, distance: f64| from.ahead(angle + PI / 2, distance);
    let is_open = |place: Place| regions_at(g, place).is_some_and(|(land, sea)| land <= NOWHERE && sea > NOWHERE);
    let (back, front) = (place.ahead(angle, -half_depth), place.ahead(angle, half_depth));
    let (land, _) = regions_at(g, back).filter(|(land, _)| *land > NOWHERE)?;
    let edge = half_width * 3.0 / 4.0;
    let is_same = |place: Place| regions_at(g, place).is_some_and(|(other, _)| other == land);
    if !is_open(front) || !is_same(side(back, edge)) || !is_same(side(back, -edge)) {
        return None;
    }
    let is_free = |i: &i32| {
        let ahead = front.ahead(angle, 15.0 * f64::from(*i));
        let edge = edge * f64::from(*i);
        is_open(side(ahead, edge)) && is_open(ahead) && is_open(side(ahead, -edge))
    };
    Some((land, 4.0 * (1..5).take_while(is_free).count() as f64))
}

/// Average amount of wood, stone and metal around a tile, more for what is close; wood counts twice.
fn resources_around(g: &Game, accepts: &[bool; 4], tile: usize, distance: f64) -> f64 {
    let width = g.world.territories.per_side;
    let size = (distance / TILE_SIZE).floor() as i32;
    let (x, z) = (tile as i32 % width, tile as i32 / width);
    let (mut total, mut weights) = (0.0, 0.0);
    for resource in (1..4).filter(|r| accepts[*r]) {
        for dz in -size..=size {
            let most = size - dz.abs();
            for dx in -most..=most {
                let (tx, tz) = (x + dx, z + dz);
                if tx < 0 || tz < 0 || tx >= width || tz >= width {
                    continue;
                }
                let weight = if resource == 1 { 2.0 } else { 1.0 } * f64::from(most - dx.abs()) / f64::from(size);
                total += weight * g.common.riches[resource].near((tz * width + tx) as usize);
                weights += weight;
            }
        }
    }
    if weights > 0.0 { total / weights } else { 0.0 }
}

/// Free cells that a building needs in every direction. People have to be able to walk between buildings, but houses,
/// dropsites and fields can be close to others.
fn room_around(g: &Game, kind: &Kind) -> i32 {
    let radius = obstruction_radius(kind).1;
    let room = if g.is_any(kind, &[Class::Fortress, Class::Arsenal, Class::ElephantStable]) {
        (radius + 8.0).floor()
    } else if kind.dropsite.is_none() && !g.is_any(kind, &[Class::House, Class::Field, Class::Market]) {
        (radius + 4.0).ceil()
    } else {
        radius.ceil()
    };
    room as i32
}
