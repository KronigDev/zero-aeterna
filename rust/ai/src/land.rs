//! The own land: which town a tile belongs to, where the border is and where there is room for buildings.
use crate::classes::Class;
use crate::common::TILE_SIZE;
use crate::computer::Computer;
use crate::game::{Game, attack, has_arrows, obstruction_radius};
use crate::influence::Room;
use crate::notes::BaseId;
use crate::place::{Place, number};
use crate::regions::{Region, is_outside};
use sim::arms::Form;
use sim::kind::{Kind, Placement};
use sim::territory::TILE;
use sim::world::GAIA;

/// Marks for tiles that nobody can enter and for those less than 80 away from the edge of the map.
pub const OUTSIDE: u8 = 1;
pub const EDGE: u8 = 2;
/// Marks for own tiles less than 45 and less than 80 away from foreign land.
pub const NEAR_BORDER: u8 = 4;
pub const FAR_BORDER: u8 = 8;

/// Eight directions.
const AROUND: [(f64, f64); 8] = [(-0.7, 0.7), (0.0, 1.0), (0.7, 0.7), (1.0, 0.0), (0.7, -0.7), (0.0, -1.0), (-0.7, -0.7), (-1.0, 0.0)];

/// Middle of a tile of the territory.
pub fn middle(tile: usize, width: i32) -> Place {
    let (x, z) = (tile as i32 % width, tile as i32 / width);
    Place::new((f64::from(x) + 0.5) * TILE_SIZE, (f64::from(z) + 0.5) * TILE_SIZE)
}

/// Middle of a cell of the ground.
pub fn cell_middle((x, z): (i32, i32)) -> Place {
    Place::new(f64::from(x) + 0.5, f64::from(z) + 0.5)
}

pub fn tile_of(g: &Game, place: Place) -> usize {
    let width = g.world.territories.per_side;
    let limit = |v: f64| ((v / TILE_SIZE) as i32).clamp(0, width - 1);
    (limit(place.z) * width + limit(place.x)) as usize
}

/// Marks for the edge of the map.
pub fn mark_edge(g: &Game) -> Vec<u8> {
    let (width, ground) = (g.world.territories.per_side, &g.world.ground);
    let edge = 10;
    (0..width * width).map(|tile| {
        let (x, z) = (tile % width, tile / width);
        let is_near = if ground.is_circular() {
            let half = f64::from(width - 1) / 2.0;
            let (dx, dz) = (f64::from(x) - half, f64::from(z) - half);
            dx * dx + dz * dz >= (half - f64::from(edge)) * (half - f64::from(edge))
        } else {
            x < edge || z < edge || x >= width - edge || z >= width - edge
        };
        let is_open = || (0..TILE).any(|cx| (0..TILE).any(|cz| !is_outside(ground, x * TILE + cx, z * TILE + cz)));
        if !is_near { 0 } else if is_open() { EDGE } else { OUTSIDE }
    }).collect()
}

/// Free places for a building of a kind, inside tiles of the territory.
pub struct Sites {
    room: Room,
    width: i32,
    /// Tiles where such a building may stand with regard to the owner of the land.
    allowed: Vec<bool>,
}

impl Sites {
    /// `radius` is the room in every direction. With `land` only places in this region count.
    pub fn new(g: &Game, kind: &Kind, radius: i32, land: Option<Region>) -> Self {
        let placement = kind.placement.as_ref();
        let on_shore = placement.is_some_and(|p| p.on_shore);
        let width = g.world.territories.per_side;
        let allowed: Vec<bool> = (0..(width * width) as usize).map(|tile| placement.is_none_or(|p| is_right_owner(g, p, tile))).collect();
        // Only look at the part of the map where something is allowed at all.
        let (start, size) = part_around(&allowed, width, radius);
        let mut blocked = g.common.blocked_for_building(g.world, on_shore).part(start.0, start.1, size);
        let land = land.filter(|_| !on_shore);
        let tiles = |from: i32| from / TILE..((from + size) / TILE + 1).min(width);
        for tile in tiles(start.1).flat_map(|z| tiles(start.0).map(move |x| (z * width + x) as usize)) {
            let (x, z) = (tile as i32 % width * TILE - start.0, tile as i32 / width * TILE - start.1);
            if !allowed[tile] {
                (z..z + TILE).for_each(|row| blocked.fill(row, x, x + TILE));
            } else if let Some(land) = land {
                for (cx, cz) in (0..TILE).flat_map(|cx| (0..TILE).map(move |cz| (x + cx, z + cz))).filter(|(cx, cz)| *cx < size && (0..size).contains(cz)) {
                    if g.common.regions.land[((cz + start.1) * g.common.regions.size + cx + start.0) as usize] != land {
                        blocked.set(cx, cz, true);
                    }
                }
            }
        }
        if let Some((classes, min, _)) = placement.and_then(|p| p.distance.as_ref()) && min.0 > 0 {
            let reach = 1.0 + number(*min) - obstruction_radius(kind).0;
            for place in g.my_structures().filter(|o| classes.matches(&o.kind.classes)).filter_map(|o| g.at(o)) {
                for row in (place.z - reach) as i32..(place.z + reach) as i32 + 1 {
                    let away = f64::from(row) - place.z.round();
                    if away.abs() < reach {
                        let half = (reach * reach - away * away).sqrt();
                        blocked.fill(row - start.1, (place.x - half).ceil() as i32 - start.0, (place.x + half).ceil() as i32 - start.0);
                    }
                }
            }
        }
        Self { room: Room::new(blocked, start, radius), width, allowed }
    }

    /// A free cell inside a tile.
    pub fn in_tile(&self, tile: usize) -> Option<(i32, i32)> {
        self.allowed[tile].then(|| self.room.in_tile((tile as i32 % self.width, tile as i32 / self.width), TILE)).flatten()
    }
}

/// Whether a building may stand on a tile with regard to the owner of the land.
fn is_right_owner(g: &Game, placement: &Placement, tile: usize) -> bool {
    let (owner, connected) = (g.world.territories.owners[tile], g.world.territories.connected[tile]);
    if owner == g.me {
        placement.own && (placement.neutral || connected)
    } else if owner != GAIA && g.is_mutual_ally(owner) {
        placement.ally && (placement.neutral || connected)
    } else if owner == GAIA {
        placement.neutral
    } else {
        placement.enemy
    }
}

/// First cell and size of a square with all allowed tiles and `radius` cells around them.
fn part_around(allowed: &[bool], width: i32, radius: i32) -> ((i32, i32), i32) {
    let (mut least, mut most) = ((width, width), (0, 0));
    for tile in (0..width * width).filter(|tile| allowed[*tile as usize]) {
        let (x, z) = (tile % width, tile / width);
        (least, most) = ((least.0.min(x), least.1.min(z)), (most.0.max(x + 1), most.1.max(z + 1)));
    }
    let start = (((least.0 * TILE - radius).max(0)) / 64 * 64, (least.1 * TILE - radius).max(0));
    let size = (most.0 * TILE + radius - start.0).max(most.1 * TILE + radius - start.1).max(64);
    (start, (size + 63) / 64 * 64)
}

impl Computer {
    /// Town that a tile belongs to, 0 for none.
    pub fn base_at(&self, tile: usize) -> BaseId {
        self.bases.tiles.get(tile).copied().unwrap_or(0)
    }

    /// Whether a player belongs to those whose land does not have to be guarded against.
    fn is_friend(&self, g: &Game, player: u8) -> bool {
        player == g.me || g.allied_victory() && g.is_ally(player)
    }

    /// Find out what has become own land and what was lost, and where the border is now.
    pub fn update_land(&mut self, g: &Game) {
        let territories = &g.world.territories;
        let width = territories.per_side;
        let (small, large) = ((45.0 / TILE_SIZE).round(), (80.0 / TILE_SIZE).round());
        let owner_near = |tile: usize, reach: f64, (dx, dz): (f64, f64), border: &[u8]| {
            let (x, z) = (tile as i32 % width + (reach * dx).round() as i32, tile as i32 / width + (reach * dz).round() as i32);
            let is_inside = x >= 0 && z >= 0 && x < width && z < width;
            is_inside.then(|| (z * width + x) as usize).filter(|t| border[*t] & OUTSIDE == 0).map(|t| territories.owners[t])
        };
        let mut gained = 0;
        for tile in 0..territories.owners.len() {
            if self.hq.border[tile] & OUTSIDE != 0 {
                continue;
            }
            self.hq.border[tile] &= !(NEAR_BORDER | FAR_BORDER);
            if territories.owners[tile] != g.me {
                self.bases.tiles[tile] = 0;
                continue;
            }
            let is_foreign = |reach: f64, direction| owner_near(tile, reach, direction, &self.hq.border).is_some_and(|owner| !self.is_friend(g, owner));
            if AROUND.iter().any(|d| is_foreign(small, *d)) {
                self.hq.border[tile] |= NEAR_BORDER;
            } else if AROUND.iter().any(|d| owner_near(tile, small, *d, &self.hq.border).is_some() && is_foreign(large, *d)) {
                self.hq.border[tile] |= FAR_BORDER;
            }
            gained += i32::from(self.assign_tile(g, tile));
        }
        if gained > 0 {
            self.builders.forget_missing_room();
            if f64::from(gained) * TILE_SIZE * TILE_SIZE > 960.0 {
                self.trade.looks_for_routes = true;
            }
        }
    }

    /// Give a new tile to the closest town on the same land.
    fn assign_tile(&mut self, g: &Game, tile: usize) -> bool {
        if self.bases.tiles[tile] != 0 {
            return false;
        }
        let (width, regions) = (g.world.territories.per_side, &g.common.regions);
        let (x, z) = (tile as i32 % width * TILE, tile as i32 / width * TILE);
        let cells = (0..TILE).flat_map(|cx| (0..TILE).map(move |cz| ((z + cz) * regions.size + x + cx) as usize));
        let Some(land) = cells.map(|cell| regions.land[cell]).find(|land| self.hq.lands.contains(land)) else { return false };
        let place = middle(tile, width);
        let near = self.bases.towns().filter(|b| b.land == land).filter_map(|b| Some((b.id, g.place_of(b.anchor?)?.square(place)))).min_by(|a, b| a.1.total_cmp(&b.1));
        if let Some((base, _)) = near {
            self.bases.tiles[tile] = base;
        }
        near.is_some()
    }

    pub fn is_near_invaders(&self, place: Place) -> bool {
        self.defense.armies.iter().any(|army| army.foe_place.is_some_and(|foe| foe.square(place) < 12_000.0))
    }

    /// Whether buildings of enemies can shoot at something of this size.
    pub fn is_under_fire(&mut self, g: &Game, place: Place, radius: f64) -> bool {
        let shooters = self.cache.shooters.get_or_insert_with(|| {
            let hostile = (0..g.world.players.len() as u8).filter(|p| g.is_enemy(*p)).flat_map(|p| g.structures_of(p));
            hostile.filter(|o| o.foundation.is_none() && has_arrows(&o.kind)).filter_map(|o| Some((g.at(o)?, number(attack(&o.kind, Form::Ranged)?.max)))).collect()
        });
        shooters.iter().any(|(at, range)| at.square(place) < (radius + range) * (radius + range))
    }

    pub fn is_dangerous(&mut self, g: &Game, place: Place, radius: f64) -> bool {
        self.is_near_invaders(place) || self.is_under_fire(g, place, radius)
    }

    /// Whether many own attackers are close enough to help a building that is cut off.
    pub fn is_defendable(&mut self, g: &Game, building: sim::obstacles::Id) -> bool {
        let Some(place) = g.place_of(building) else { return false };
        let count = self.cache.attackers_around.get(&building).copied().unwrap_or_else(|| self.count_attackers_around(g, place, 130.0));
        self.cache.attackers_around.insert(building, count);
        count > 8
    }

    /// Whether it is not worth finishing a building because it would be lost to the owner of the land.
    pub fn is_not_worth_building(&self, g: &Game, site: &sim::world::Object) -> bool {
        let only_at_home = site.kind.placement.as_ref().is_some_and(|p| p.own && !p.neutral && !p.ally && !p.enemy);
        only_at_home && g.at(site).is_some_and(|place| g.owner_of_land(place) != g.me)
    }

    pub fn is_wonder_needed(&self, g: &Game, kind: &Kind) -> bool {
        g.is(kind, Class::Wonder) && g.has_victory(sim::rules::Victory::Wonder)
    }
}
