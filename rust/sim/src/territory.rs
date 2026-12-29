//! Territories: every building radiates influence, and the land belongs to whoever has the most of it there.
use crate::fixed::{Fixed, Vec2};
use crate::ground::{Ground, Use};
use crate::obstacles::Id;
use crate::world::{GAIA, World};
use rayon::prelude::*;
use std::collections::{BTreeMap, VecDeque};

/// Side length of a tile.
pub const TILE: i32 = 8;
/// Influence gets through mountains and water, but not far.
const IMPASSABLE: u8 = 4;
const NEIGHBOURS: [(i32, i32); 8] = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)];

/// Influence of a single building.
#[derive(Clone, PartialEq, serde::Serialize, serde::Deserialize)]
pub(crate) struct Center {
    owner: u8,
    weight: u32,
    radius: u32,
    root: bool,
    tile: (i32, i32),
}

/// Influence in a rectangle of tiles.
#[derive(serde::Serialize, serde::Deserialize)]
pub(crate) struct Patch {
    x: i32,
    z: i32,
    width: i32,
    values: Vec<u32>,
}

#[derive(Default)]
pub struct Territories {
    pub per_side: i32,
    costs: Vec<u8>,
    /// Owner of every tile and whether it is connected to a center of its owner.
    pub owners: Vec<u8>,
    pub connected: Vec<bool>,
    pub(crate) centers: BTreeMap<Id, (Center, Patch)>,
    pub(crate) counts: Vec<u32>,
    passable: u32,
    /// Rises with every change.
    pub version: u32,
}

impl Territories {
    pub fn new(ground: &Ground) -> Self {
        let per_side = ground.side() / TILE;
        let natural = ground.layer(Use::Terrain).natural();
        let costs: Vec<u8> = (0..per_side * per_side).map(|i| {
            let (x, z) = (i % per_side, i / per_side);
            let blocked = (0..TILE * TILE).any(|c| natural.get(x * TILE + c % TILE, z * TILE + c / TILE));
            if blocked { IMPASSABLE } else { 1 }
        }).collect();
        let (count, passable) = (costs.len(), costs.iter().filter(|c| **c == 1).count() as u32);
        Self { per_side, costs, owners: vec![GAIA; count], connected: vec![false; count], centers: BTreeMap::new(), counts: Vec::new(), passable, version: 0 }
    }

    fn tile(&self, place: Vec2) -> (i32, i32) {
        let limit = |v: Fixed| (v.floor() / TILE).clamp(0, self.per_side - 1);
        (limit(place.x), limit(place.z))
    }

    fn index(&self, place: Vec2) -> usize {
        let (x, z) = self.tile(place);
        (z * self.per_side + x) as usize
    }

    pub fn owner(&self, place: Vec2) -> u8 {
        self.owners[self.index(place)]
    }

    pub fn is_connected(&self, place: Vec2) -> bool {
        self.connected[self.index(place)]
    }

    /// Share of the land that belongs to a player in percent.
    pub fn share(&self, player: u8) -> u32 {
        self.counts.get(player as usize).copied().unwrap_or(0) * 100 / self.passable.max(1)
    }

    /// Spread the influence of a building over the land around it.
    fn spread(&self, center: &Center) -> Patch {
        let falloff = (center.weight * TILE as u32 / center.radius.max(1)).max(1);
        let reach = (center.weight / falloff) as i32 + 1;
        let (x0, z0) = ((center.tile.0 - reach).max(0), (center.tile.1 - reach).max(0));
        let (x1, z1) = ((center.tile.0 + reach).min(self.per_side - 1), (center.tile.1 + reach).min(self.per_side - 1));
        let width = x1 - x0 + 1;
        let mut values = vec![0u32; (width * (z1 - z0 + 1)) as usize];
        let at = |x: i32, z: i32| ((z - z0) * width + x - x0) as usize;
        values[at(center.tile.0, center.tile.1)] = center.weight;
        let mut queue = VecDeque::from([center.tile]);
        while let Some((x, z)) = queue.pop_front() {
            let here = values[at(x, z)];
            for (dx, dz) in NEIGHBOURS {
                let (nx, nz) = (x + dx, z + dz);
                if nx < x0 || nz < z0 || nx > x1 || nz > z1 {
                    continue;
                }
                let straight = falloff * u32::from(self.costs[(nz * self.per_side + nx) as usize]);
                let loss = if dx != 0 && dz != 0 { straight * 362 / 256 } else { straight };
                if here > values[at(nx, nz)] + loss {
                    values[at(nx, nz)] = here - loss;
                    queue.push_back((nx, nz));
                }
            }
        }
        Patch { x: x0, z: z0, width, values }
    }

    fn flood(&self, start: (i32, i32), mut enter: impl FnMut(usize) -> bool) {
        let mut queue = VecDeque::from([start]);
        enter((start.1 * self.per_side + start.0) as usize);
        while let Some((x, z)) = queue.pop_front() {
            for (dx, dz) in NEIGHBOURS {
                let (nx, nz) = (x + dx, z + dz);
                if nx >= 0 && nz >= 0 && nx < self.per_side && nz < self.per_side && enter((nz * self.per_side + nx) as usize) {
                    queue.push_back((nx, nz));
                }
            }
        }
    }

    /// Take over the current buildings; does nothing if none has changed.
    fn update(&mut self, now: BTreeMap<Id, Center>, players: usize) -> bool {
        if now.len() == self.centers.len() && now.iter().zip(&self.centers).all(|((a, c), (b, (d, _)))| a == b && c == d) {
            return false;
        }
        self.centers.retain(|id, (center, _)| now.get(id) == Some(center));
        let new: Vec<(Id, Center)> = now.into_iter().filter(|(id, _)| !self.centers.contains_key(id)).collect();
        let patches: Vec<(Id, (Center, Patch))> = new.into_par_iter().map(|(id, center)| (id, (center.clone(), self.spread(&center)))).collect();
        self.centers.extend(patches);

        let count = self.owners.len();
        let sums: Vec<Vec<u32>> = (0..players as u8).into_par_iter().map(|player| {
            let mut sum = Vec::new();
            for (_, patch) in self.centers.values().filter(|(c, _)| c.owner == player) {
                sum.resize(count, 0);
                for (row, values) in patch.values.chunks(patch.width as usize).enumerate() {
                    let start = ((patch.z + row as i32) * self.per_side + patch.x) as usize;
                    sum[start..start + values.len()].iter_mut().zip(values).for_each(|(s, v)| *s += v);
                }
            }
            sum
        }).collect();
        for tile in 0..count {
            let mut best = (0, GAIA);
            for (player, sum) in sums.iter().enumerate().filter(|(_, s)| !s.is_empty()) {
                if sum[tile] > best.0 {
                    best = (sum[tile], player as u8);
                }
            }
            self.owners[tile] = best.1;
        }
        let mut connected = vec![false; count];
        self.counts = vec![0; players];
        for (center, _) in self.centers.values().filter(|(c, _)| c.root) {
            let start = (center.tile.1 * self.per_side + center.tile.0) as usize;
            if self.owners[start] == center.owner && !connected[start] {
                self.flood(center.tile, |i| self.owners[i] == center.owner && !std::mem::replace(&mut connected[i], true));
            }
        }
        for (tile, _) in connected.iter().enumerate().filter(|(_, c)| **c) {
            if self.costs[tile] < IMPASSABLE {
                self.counts[self.owners[tile] as usize] += 1;
            }
        }
        self.connected = connected;
        self.version += 1;
        true
    }

    /// Length of the border of this land with everybody else.
    pub fn neighbours(&self, place: Vec2, players: usize) -> Vec<u32> {
        let mut seen = vec![false; self.owners.len()];
        let mut found = vec![0; players];
        let own = self.owner(place);
        self.flood(self.tile(place), |i| {
            if std::mem::replace(&mut seen[i], true) {
                return false;
            }
            let owner = self.owners[i];
            if owner != own && (owner == GAIA || self.connected[i]) {
                found[owner as usize] += 1;
            }
            owner == own
        });
        found
    }
}

impl World {
    pub(crate) fn update_territories(&mut self) {
        let now = self.objects.iter().flatten().filter(|o| o.owner != GAIA && o.foundation.is_none()).filter_map(|o| {
            let territory = o.kind.territory.as_ref()?;
            let center = Center { owner: o.owner, weight: territory.weight, radius: territory.radius.floor().max(0) as u32, root: territory.root, tile: self.territories.tile(self.body(o.id)?.position) };
            (center.weight > 0 && center.radius > 0).then_some((o.id, center))
        }).collect();
        let players = self.players.len();
        self.territories.update(now, players);
    }

    /// Whether land is cut off from the centers of its owner and all of their allies.
    pub fn is_cut_off(&self, place: Vec2) -> bool {
        let owner = self.territories.owner(place);
        owner != GAIA && !self.territories.is_connected(place) && !self.territories.neighbours(place, self.players.len()).iter().enumerate().any(|(p, n)| *n > 0 && p != GAIA as usize && self.is_mutual_ally(owner, p as u8))
    }

    /// Players who profit from the decay of a building; nothing if it does not decay.
    pub fn decays_to(&self, id: Id) -> Option<Vec<u32>> {
        let object = self.object(id).filter(|o| o.owner != GAIA)?;
        let decay = object.kind.arms.decay.as_ref().filter(|d| d.rate > Fixed::ZERO)?;
        let place = self.place_in_world(id)?;
        let owner = self.territories.owner(place);
        let only = |player: u8| {
            let mut list = vec![0; self.players.len()];
            list[player as usize] = 1;
            list
        };
        if owner == GAIA {
            return decay.in_neutral_land.then(|| only(GAIA));
        }
        if self.territories.is_connected(place) {
            return (!self.is_mutual_ally(object.owner, owner) && decay.in_enemy_land).then(|| only(owner));
        }
        if owner != object.owner {
            return Some(only(GAIA));
        }
        self.is_cut_off(place).then(|| self.territories.neighbours(place, self.players.len()))
    }

    /// Buildings in foreign or cut off land are slowly lost to the neighbours.
    pub(crate) fn decay(&mut self, id: Id) {
        let Some(neighbours) = self.decays_to(id) else { return };
        let object = self.object_mut(id).unwrap();
        let (owner, rate) = (object.owner as usize, object.kind.arms.decay.as_ref().unwrap().rate);
        let points = &mut object.fight.points;
        if points.is_empty() {
            return;
        }
        let lost = rate.min(points[owner]);
        points[owner] -= lost;
        let total: u32 = neighbours.iter().sum();
        let mut left = lost;
        for (player, share) in neighbours.iter().enumerate().filter(|_| total > 0) {
            let part = Fixed((i64::from(lost.0) * i64::from(*share) / i64::from(total)) as i32);
            points[player] += part;
            left -= part;
        }
        points[GAIA as usize] += left;
        self.check_owner(id);
    }

    /// Why a building does not belong on this land, if so.
    pub(crate) fn land_problem(&self, placement: &crate::kind::Placement, player: u8, place: Vec2) -> Option<&'static str> {
        let owner = self.territories.owner(place);
        let (allowed, problem) = if owner == player {
            (placement.own && (placement.neutral || !self.is_cut_off(place)), "This cannot be built in your own territory here.")
        } else if owner == GAIA {
            (placement.neutral, "This cannot be built in neutral territory.")
        } else if self.is_mutual_ally(player, owner) {
            (placement.ally && (placement.neutral || !self.is_cut_off(place)), "This cannot be built in allied territory.")
        } else {
            (placement.enemy, "This cannot be built in enemy territory.")
        };
        (!allowed).then_some(problem)
    }
}
