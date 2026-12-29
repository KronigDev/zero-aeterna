//! What players can see: sight of units, explored land and memories of buildings in the fog.
use crate::bits::Bits;
use crate::fixed::{Fixed, Vec2};
use crate::kind::Kind;
use crate::obstacles::Id;
use crate::world::{GAIA, World};
use rayon::prelude::*;
use std::sync::Arc;

/// Distance between two points for which it is known whether they can be seen.
pub const TILE: i32 = 4;
/// Width of the edge of the map that is always dark.
const EDGE: i32 = 3;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Seen {
    Hidden,
    /// Remembered, but not seen at the moment.
    Fogged,
    Visible,
}

/// How a player remembers an object that is out of sight.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Memory {
    #[serde(with = "crate::save::kind")]
    pub kind: Arc<Kind>,
    pub owner: u8,
    pub place: Vec2,
    pub angle: Fixed,
    pub health: Fixed,
    /// It was still a building site.
    pub site: bool,
}

/// Knowledge of one player.
#[derive(Clone, serde::Serialize, serde::Deserialize)]
pub struct Eyes {
    pub visible: Bits,
    pub explored: Bits,
    /// Sees the whole map.
    pub all: bool,
    /// Indexed by the number of the object.
    pub memories: Vec<Option<Memory>>,
    /// Players whose sight is shared, one bit each.
    pub shares: u32,
}

pub struct Sight {
    pub per_side: i32,
    pub eyes: Vec<Eyes>,
    off_map: Bits,
    on_map: u32,
}

impl Sight {
    pub fn new(side: i32, circular: bool, players: usize) -> Self {
        let per_side = side / TILE + 1;
        let mut off_map = Bits::new(per_side);
        for z in 0..per_side {
            for x in 0..per_side {
                let outside = if circular {
                    let (dx, dz, r) = (x - per_side / 2, z - per_side / 2, per_side / 2 - EDGE + 1);
                    dx * dx + dz * dz >= r * r
                } else {
                    x < EDGE || z < EDGE || x >= per_side - EDGE || z >= per_side - EDGE
                };
                off_map.set(x, z, outside);
            }
        }
        let on_map = (per_side * per_side) as u32 - off_map.count();
        let eyes = (0..players).map(|p| Eyes { visible: Bits::new(per_side), explored: Bits::new(per_side), all: false, memories: Vec::new(), shares: 1 << p }).collect();
        Self { per_side, eyes, off_map, on_map }
    }

    fn point(&self, place: Vec2) -> (i32, i32) {
        let nearest = |v: Fixed| ((v + Fixed::int(TILE / 2)).floor() / TILE).clamp(0, self.per_side - 1);
        (nearest(place.x), nearest(place.z))
    }

    fn anyone(&self, player: u8, look: impl Fn(&Eyes) -> bool) -> bool {
        let shares = self.eyes[player as usize].shares;
        self.eyes.iter().enumerate().any(|(p, eyes)| shares >> p & 1 == 1 && look(eyes))
    }

    pub fn is_visible(&self, player: u8, place: Vec2) -> bool {
        let (x, z) = self.point(place);
        self.eyes[player as usize].all || !self.off_map.get(x, z) && self.anyone(player, |e| e.visible.get(x, z))
    }

    pub fn is_explored(&self, player: u8, place: Vec2) -> bool {
        let (x, z) = self.point(place);
        self.eyes[player as usize].all || !self.off_map.get(x, z) && self.anyone(player, |e| e.explored.get(x, z))
    }

    /// Explored share of the map in percent.
    pub fn share_explored(&self, players: &[u8]) -> u32 {
        let mut all = Bits::new(self.per_side);
        players.iter().for_each(|p| all.merge(&self.eyes[*p as usize].explored));
        all.count() * 100 / self.on_map.max(1)
    }

    /// What a player sees and knows: 0 unknown, 1 explored, 2 visible, for every point of the map.
    pub fn picture(&self, player: u8) -> Vec<u8> {
        let eyes = &self.eyes[player as usize];
        let (mut visible, mut explored) = (Bits::new(self.per_side), Bits::new(self.per_side));
        for (_, other) in self.eyes.iter().enumerate().filter(|(p, _)| eyes.shares >> p & 1 == 1) {
            visible.merge(&other.visible);
            explored.merge(&other.explored);
        }
        (0..self.per_side).flat_map(|z| (0..self.per_side).map(move |x| (x, z))).map(|(x, z)| {
            if self.off_map.get(x, z) { 0 } else if eyes.all || visible.get(x, z) { 2 } else { u8::from(explored.get(x, z)) }
        }).collect()
    }

    /// Everything within a circle becomes visible.
    fn look(bits: &mut Bits, place: Vec2, range: Fixed) {
        let (range, side) = (i64::from(range.0), bits.size());
        let tile = i64::from(TILE) << 16;
        let (x, z) = (i64::from(place.x.0), i64::from(place.z.0));
        let first = (-(-(z - range)).div_euclid(tile)).max(1);
        let last = (z + range).div_euclid(tile).min(i64::from(side) - 2);
        for row in first..=last {
            let away = row * tile - z;
            let half = ((range * range - away * away).max(0) as u64).isqrt() as i64;
            let from = (-(-(x - half)).div_euclid(tile)).max(1);
            let to = (x + half).div_euclid(tile).min(i64::from(side) - 2);
            bits.fill(row as i32, from as i32, to as i32 + 1);
        }
    }
}

impl World {
    /// Players who see what an object sees, one bit each.
    fn spectators(&self, id: Id) -> u32 {
        let Some(object) = self.object(id) else { return 0 };
        let guests = object.garrison.iter().filter_map(|g| self.object(*g)).map(|g| 1 << g.owner);
        let spies = object.spies.iter().map(|(player, _)| 1 << player);
        guests.chain(spies).fold(1 << object.owner, |all, bit| all | bit)
    }

    /// Look around from everything the players own.
    pub(crate) fn update_sight(&mut self) {
        let players = self.players.len();
        for player in 1..players {
            let shared = self.players[player].researched.contains("unlock_shared_los");
            self.sight.eyes[player].shares = (0..players).filter(|other| *other == player || shared && *other != 0 && self.is_mutual_ally(player as u8, *other as u8)).fold(0, |all, p| all | 1 << p);
        }
        let watchers: Vec<(u32, Vec2, Fixed)> = self.objects.par_iter().flatten().filter(|o| o.inside.is_none() && o.foundation.is_none() && o.kind.vision > Fixed::ZERO).filter_map(|o| Some((self.spectators(o.id) & !1, self.body(o.id)?.position, o.kind.vision))).filter(|w| w.0 != 0).collect();
        let mut eyes = std::mem::take(&mut self.sight.eyes);
        let off_map = &self.sight.off_map;
        eyes.par_iter_mut().enumerate().skip(1).for_each(|(player, own)| {
            own.visible.clear();
            for (mask, place, range) in watchers.iter().filter(|w| w.0 >> player & 1 == 1) {
                debug_assert!(*mask != 0);
                Sight::look(&mut own.visible, *place, *range);
            }
            own.visible.remove(off_map);
            own.explored.merge(&own.visible);
        });
        self.sight.eyes = eyes;
        self.remember();
    }

    /// Keep in mind how buildings and resources look, and forget those that are seen to be gone.
    fn remember(&mut self) {
        let count = self.objects.len();
        let changes: Vec<Vec<(Id, Option<Memory>)>> = (0..self.players.len() as u8).into_par_iter().map(|player| {
            if player == GAIA {
                return Vec::new();
            }
            let memories = &self.sight.eyes[player as usize].memories;
            (1..count as Id).filter_map(|id| {
                let old = memories.get(id as usize).and_then(Option::as_ref);
                match self.object(id).filter(|o| o.kind.arms.visibility.stays_in_fog && o.inside.is_none()) {
                    None => {
                        let old = old?;
                        self.sight.is_visible(player, old.place).then_some((id, None))
                    }
                    Some(object) => {
                        let body = self.body(id)?;
                        let site = object.foundation.is_some();
                        if old.is_some_and(|m| Arc::ptr_eq(&m.kind, &object.kind) && m.owner == object.owner && m.health == object.health && m.site == site && m.place == body.position) || !self.sight.is_visible(player, body.position) && object.owner != player {
                            return None;
                        }
                        Some((id, Some(Memory { kind: object.kind.clone(), owner: object.owner, place: body.position, angle: body.angle, health: object.health, site })))
                    }
                }
            }).collect()
        }).collect();
        for (player, list) in changes.into_iter().enumerate() {
            let memories = &mut self.sight.eyes[player].memories;
            memories.resize(count, None);
            for (id, memory) in list {
                memories[id as usize] = memory;
            }
        }
    }

    pub fn seen(&self, player: u8, id: Id) -> Seen {
        let current = self.object(id).filter(|o| o.inside.is_none()).and_then(|o| Some((o, self.body(id)?)));
        if player == GAIA {
            return if current.is_some() { Seen::Visible } else { Seen::Hidden };
        }
        if let Some((object, body)) = current && (object.kind.arms.visibility.always_visible || self.sight.is_visible(player, body.position)) {
            return Seen::Visible;
        }
        if self.memory(player, id).is_some() { Seen::Fogged } else { Seen::Hidden }
    }

    /// How a player remembers something that is out of sight.
    pub fn memory(&self, player: u8, id: Id) -> Option<&Memory> {
        self.sight.eyes[player as usize].memories.get(id as usize)?.as_ref()
    }

    /// Whether a player can see an object.
    pub fn sees(&self, player: u8, id: Id) -> bool {
        self.seen(player, id) == Seen::Visible
    }

    /// Whether a player neither sees something nor remembers it; nobody can be sent after it.
    pub fn is_hidden(&self, player: u8, id: Id) -> bool {
        self.seen(player, id) == Seen::Hidden
    }

    /// Everything on the own land is known from the start.
    pub fn explore_territories(&mut self) {
        let n = self.sight.per_side;
        for z in 0..n {
            for x in 0..n {
                let place = Vec2::new(Fixed::int(x * TILE + TILE / 2), Fixed::int(z * TILE + TILE / 2));
                let owner = self.territories.owner(place);
                if owner != GAIA && !self.sight.off_map.get(x, z) {
                    self.sight.eyes[owner as usize].explored.set(x, z, true);
                }
            }
        }
        self.know_explored();
    }

    pub fn explore_all(&mut self) {
        for z in 0..self.sight.per_side {
            for eyes in &mut self.sight.eyes {
                eyes.explored.fill(z, 0, self.sight.per_side);
            }
        }
        for eyes in &mut self.sight.eyes {
            eyes.explored.remove(&self.sight.off_map);
        }
        self.know_explored();
    }

    /// Trees and mines on explored land are known without having been seen.
    fn know_explored(&mut self) {
        let count = self.objects.len();
        for player in 1..self.players.len() as u8 {
            let known: Vec<(Id, Memory)> = self.objects.iter().flatten().filter(|o| o.owner == GAIA && o.kind.arms.visibility.stays_in_fog).filter_map(|o| {
                let body = self.body(o.id)?;
                self.sight.is_explored(player, body.position).then(|| (o.id, Memory { kind: o.kind.clone(), owner: o.owner, place: body.position, angle: body.angle, health: o.health, site: false }))
            }).collect();
            let memories = &mut self.sight.eyes[player as usize].memories;
            memories.resize(count, None);
            for (id, memory) in known {
                memories[id as usize].get_or_insert(memory);
            }
        }
    }
}
