//! Buildings, trees and other things that do not move but are in the way.
use crate::fixed::{Fixed, Vec2};
use crate::ground::{Obstacle, Rect};

pub type Id = u32;
/// Side length of a bucket in game units.
const BUCKET: i32 = 32;

#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct Standing {
    pub id: Id,
    pub obstacle: Obstacle,
    pub blocks_movement: bool,
}

#[derive(Default, serde::Serialize, serde::Deserialize)]
pub struct Obstacles {
    slots: Vec<Option<Standing>>,
    unused: Vec<u32>,
    buckets: Vec<Vec<u32>>,
    per_side: i32,
    /// Outlines that were added or removed since the ground was last updated.
    pub changed: Vec<Rect>,
}

impl Obstacles {
    pub fn new(side: i32) -> Self {
        let per_side = side / BUCKET + 1;
        Self { per_side, buckets: vec![Vec::new(); (per_side * per_side) as usize], ..Self::default() }
    }

    fn covered(&self, (x0, z0, x1, z1): (i32, i32, i32, i32)) -> impl Iterator<Item = usize> + use<> {
        let n = self.per_side;
        let limit = move |v: i32| (v.max(0) / BUCKET).min(n - 1);
        (limit(z0)..=limit(z1)).flat_map(move |z| (limit(x0)..=limit(x1)).map(move |x| (z * n + x) as usize))
    }

    pub fn add(&mut self, standing: Standing) {
        let slot = self.unused.pop().unwrap_or_else(|| {
            self.slots.push(None);
            self.slots.len() as u32 - 1
        });
        self.slots[slot as usize] = Some(standing);
        for bucket in self.covered(standing.obstacle.rect.cells(Fixed::ZERO)) {
            self.buckets[bucket].push(slot);
        }
        self.changed.push(standing.obstacle.rect);
    }

    /// Remove everything that belongs to an object standing at `near`.
    pub fn remove(&mut self, id: Id, near: &Rect) {
        let slots: Vec<u32> = self.near(near.cells(Fixed::int(8))).filter(|(_, s)| s.id == id).map(|(slot, _)| slot).collect();
        for slot in slots {
            let Some(standing) = self.slots[slot as usize].take() else { continue };
            for bucket in self.covered(standing.obstacle.rect.cells(Fixed::ZERO)) {
                self.buckets[bucket].retain(|s| *s != slot);
            }
            self.changed.push(standing.obstacle.rect);
            self.unused.push(slot);
        }
    }

    /// Everything whose bucket touches the area; the same obstacle can appear more than once.
    fn near(&self, area: (i32, i32, i32, i32)) -> impl Iterator<Item = (u32, &Standing)> {
        self.covered(area).flat_map(|b| &self.buckets[b]).filter_map(|&slot| self.slots[slot as usize].as_ref().map(|s| (slot, s)))
    }

    pub fn around(&self, area: (i32, i32, i32, i32)) -> impl Iterator<Item = &Standing> {
        self.near(area).map(|(_, s)| s)
    }

    pub fn all(&self) -> impl Iterator<Item = &Obstacle> + Clone {
        self.slots.iter().flatten().map(|s| &s.obstacle)
    }

    /// Whether something with the given clearance would touch an obstacle on a straight line.
    pub fn block(&self, from: Vec2, to: Vec2, clearance: Fixed, ignored: Option<Id>) -> bool {
        let area = bounds(from, to, clearance);
        self.around(area).any(|s| {
            let rect = &s.obstacle.rect;
            s.blocks_movement && Some(s.id) != ignored && crosses(rect.local(from), rect.local(to), Vec2::new(rect.half.x + clearance, rect.half.z + clearance))
        })
    }
}

/// Upright area that contains a line with a margin.
pub fn bounds(from: Vec2, to: Vec2, margin: Fixed) -> (i32, i32, i32, i32) {
    ((from.x.min(to.x) - margin).floor(), (from.z.min(to.z) - margin).floor(), (from.x.max(to.x) + margin).floor() + 1, (from.z.max(to.z) + margin).floor() + 1)
}

/// Whether a line enters an upright rectangle around the origin. Lines that start inside only leave it.
pub fn crosses(a: Vec2, b: Vec2, half: Vec2) -> bool {
    let inside = |p: Vec2| p.x.0.abs() <= half.x.0 && p.z.0.abs() <= half.z.0;
    if inside(a) {
        return false;
    }
    if inside(b) {
        return true;
    }
    if a.x < -half.x && b.x < -half.x || a.x > half.x && b.x > half.x || a.z < -half.z && b.z < -half.z || a.z > half.z && b.z > half.z {
        return false;
    }
    let way = b - a;
    let side = |x: Fixed, z: Fixed| i64::from(way.x.0) * i64::from((z - a.z).0) - i64::from(way.z.0) * i64::from((x - a.x).0);
    let sides = [side(half.x, half.z), side(half.x, -half.z), side(-half.x, half.z), side(-half.x, -half.z)];
    !(sides.iter().all(|s| *s > 0) || sides.iter().all(|s| *s < 0))
}
