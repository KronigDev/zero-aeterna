//! The shape of the ground and where units can walk, ships can sail and buildings can stand.
use crate::bits::Bits;
use crate::fixed::{Fixed, Vec2, sin_cos};
use crate::kind::Passability;
use rayon::prelude::*;

pub const TILE: i32 = 4;
const HEIGHT_STEPS: i32 = 92;
/// Width of the forbidden strip along the edge of the map, in cells of one game unit.
const EDGE: i32 = 3 * TILE;
/// Buildings block a little more than their outline, so that paths never touch them.
const EXTRA_CLEARANCE: Fixed = Fixed::ONE;

/// What a cell is used for.
#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum Use {
    Walk(Passability),
    BuildOnLand,
    BuildOnShore,
    /// Only the shape of the ground counts, without clearance and buildings.
    Terrain,
}

pub const USES: [Use; 7] = [
    Use::Walk(Passability::Default),
    Use::Walk(Passability::Large),
    Use::Walk(Passability::Ship),
    Use::Walk(Passability::ShipSmall),
    Use::BuildOnLand,
    Use::BuildOnShore,
    Use::Terrain,
];

impl Use {
    fn number(self) -> usize {
        match self {
            Use::Walk(p) => p as usize,
            Use::BuildOnLand => 4,
            Use::BuildOnShore => 5,
            Use::Terrain => 6,
        }
    }

    /// Distance that has to be kept from obstacles.
    pub fn clearance(self) -> Fixed {
        match self {
            Use::Walk(Passability::Default) => Fixed::fraction(4, 5),
            Use::Walk(Passability::Large | Passability::ShipSmall) => Fixed::int(3),
            Use::Walk(Passability::Ship) => Fixed::int(10),
            _ => Fixed::ZERO,
        }
    }

    fn allows(self, depth: Fixed, slope: Fixed, shore: i32) -> bool {
        match self {
            Use::Walk(Passability::Default | Passability::Large) | Use::Terrain => depth <= Fixed::int(2) && slope < Fixed::ONE,
            Use::Walk(Passability::Ship | Passability::ShipSmall) => depth >= Fixed::ONE,
            Use::BuildOnLand => depth <= Fixed::ZERO && shore >= 4 && slope < Fixed::ONE,
            Use::BuildOnShore => shore <= 8 && slope < Fixed::fraction(5, 4),
        }
    }
}

/// A turned rectangle on the ground.
#[derive(Clone, Copy, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Rect {
    pub center: Vec2,
    /// Unit vectors along the width and the depth.
    pub u: Vec2,
    pub v: Vec2,
    /// Half of the width and depth.
    pub half: Vec2,
}

impl Rect {
    pub fn new(center: Vec2, angle: Fixed, width: Fixed, depth: Fixed) -> Self {
        let (sin, cos) = sin_cos(angle);
        Self { center, u: Vec2::new(cos, -sin), v: Vec2::new(sin, cos), half: Vec2::new(width / 2, depth / 2) }
    }

    /// Square of the distance from a place to the rectangle (zero inside), with 32 binary digits after the point.
    pub fn distance_square(&self, p: Vec2) -> i64 {
        let p = p - self.center;
        let outside = |along: Fixed, half: Fixed| (along.0.abs() - half.0).max(0);
        Vec2::new(Fixed(outside(p.dot(self.u), self.half.x)), Fixed(outside(p.dot(self.v), self.half.z))).square()
    }

    pub fn distance(&self, p: Vec2) -> Fixed {
        Fixed((self.distance_square(p) as u64).isqrt() as i32)
    }

    /// The place on the outline (or inside, for places inside) closest to `p`, for a rectangle that is larger by `margin`.
    pub fn nearest(&self, p: Vec2, margin: Fixed) -> Vec2 {
        let from = p - self.center;
        let along = |unit: Vec2, half: Fixed| {
            let limit = half + margin;
            from.dot(unit).clamp(-limit, limit)
        };
        let (a, b) = (along(self.u, self.half.x), along(self.v, self.half.z));
        self.center + Vec2::new(self.u.x * a + self.v.x * b, self.u.z * a + self.v.z * b)
    }

    /// Coordinates along the width and depth, measured from the middle.
    pub fn local(&self, p: Vec2) -> Vec2 {
        let p = p - self.center;
        Vec2::new(p.dot(self.u), p.dot(self.v))
    }

    pub fn global(&self, p: Vec2) -> Vec2 {
        self.center + Vec2::new(self.u.x * p.x + self.v.x * p.z, self.u.z * p.x + self.v.z * p.z)
    }

    /// The closest place that is not inside the rectangle enlarged by `margin`.
    pub fn nearest_outside(&self, p: Vec2, margin: Fixed) -> Vec2 {
        let (mut local, w, d) = (self.local(p), self.half.x + margin, self.half.z + margin);
        let (left_x, left_z) = (w - Fixed(local.x.0.abs()), d - Fixed(local.z.0.abs()));
        if left_x <= Fixed::ZERO || left_z <= Fixed::ZERO {
            return p;
        }
        if left_x < left_z {
            local.x = if local.x < Fixed::ZERO { -w } else { w };
        } else {
            local.z = if local.z < Fixed::ZERO { -d } else { d };
        }
        self.global(local)
    }

    /// Distance between the outlines of two rectangles, zero if they overlap.
    pub fn distance_to(&self, other: &Rect) -> Fixed {
        let corners = |r: &Rect| [(1, 1), (1, -1), (-1, 1), (-1, -1)].map(|(a, b)| r.global(Vec2::new(r.half.x * a, r.half.z * b)));
        let (a, b) = (corners(self), corners(other));
        // Two rectangles are apart exactly if they are apart along one of their four axes.
        let apart = [self.u, self.v, other.u, other.v].iter().any(|axis| {
            let range = |corners: &[Vec2; 4]| corners.iter().map(|c| c.dot(*axis)).fold((Fixed(i32::MAX), Fixed(i32::MIN)), |r, v| (r.0.min(v), r.1.max(v)));
            let (ra, rb) = (range(&a), range(&b));
            ra.1 < rb.0 || rb.1 < ra.0
        });
        if !apart {
            return Fixed::ZERO;
        }
        b.iter().map(|c| self.distance(*c)).chain(a.iter().map(|c| other.distance(*c))).min().unwrap()
    }

    /// Half the size of the upright rectangle that contains this one with a margin.
    fn bounds(&self, margin: Fixed) -> Vec2 {
        let (w, d) = (self.half.x + margin, self.half.z + margin);
        let abs = |f: Fixed| Fixed(f.0.abs());
        Vec2::new(abs(self.u.x * w) + abs(self.v.x * d), abs(self.u.z * w) + abs(self.v.z * d))
    }

    /// Cells touched by the rectangle with a margin: from x and z up to but not including x and z.
    pub fn cells(&self, margin: Fixed) -> (i32, i32, i32, i32) {
        let bounds = self.bounds(margin);
        let up = |f: Fixed| -(-f).floor();
        ((self.center.x - bounds.x).floor(), (self.center.z - bounds.z).floor(), up(self.center.x + bounds.x), up(self.center.z + bounds.z))
    }
}

/// An obstacle that stands on the map.
#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct Obstacle {
    pub rect: Rect,
    pub blocks_paths: bool,
    pub blocks_buildings: bool,
}

pub struct Ground {
    /// Tiles per side.
    tiles: i32,
    heights: Vec<u16>,
    water: Fixed,
    circular: bool,
    layers: Vec<Layer>,
}

pub struct Layer {
    /// Blocked by the ground alone.
    natural: Bits,
    /// Blocked by the ground or an obstacle.
    pub blocked: Bits,
    /// `blocked` with x and z exchanged; only for layers that are used to find paths.
    pub turned: Bits,
    pub regions: Regions,
}

impl Layer {
    /// Cells that are blocked by the ground alone.
    pub fn natural(&self) -> &Bits {
        &self.natural
    }

    pub fn from_blocked(blocked: Bits) -> Self {
        Self { natural: blocked.clone(), turned: blocked.turned(), regions: Regions::new(&blocked), blocked }
    }
}

impl Ground {
    /// What is blocked for every use, for saved matches.
    pub(crate) fn blocked(&self) -> Vec<&Bits> {
        self.layers.iter().map(|l| &l.blocked).collect()
    }

    pub(crate) fn restore_blocked(&mut self, blocked: Vec<Bits>) -> Result<(), String> {
        if blocked.len() != self.layers.len() || blocked.iter().zip(&self.layers).any(|(new, old)| new.size() != old.blocked.size()) {
            return Err("the map has another size".to_owned());
        }
        for (layer, bits) in self.layers.iter_mut().zip(blocked) {
            layer.turned = bits.turned();
            layer.regions = Regions::new(&bits);
            layer.blocked = bits;
        }
        Ok(())
    }

    pub fn new(tiles: usize, heights: Vec<u16>, water: Fixed, circular: bool) -> Self {
        assert_eq!(heights.len(), (tiles + 1) * (tiles + 1));
        let mut ground = Self { tiles: tiles as i32, heights, water, circular, layers: Vec::new() };
        ground.layers = ground.natural_layers();
        ground
    }

    /// Let the water rise or fall. Afterwards everything that stands has to be drawn again with `update`.
    pub(crate) fn set_water(&mut self, water: Fixed) {
        self.water = water;
        self.layers = self.natural_layers();
    }

    fn natural_layers(&self) -> Vec<Layer> {
        let ground = self;
        let (water, circular) = (self.water, self.circular);
        let shore = ground.shore();
        let size = ground.side();
        USES
            .par_iter()
            .map(|usage| {
                let mut natural = Bits::new(size);
                for z in 0..size {
                    for x in 0..size {
                        let center = Vec2::new(Fixed::int(x) + Fixed::ONE / 2, Fixed::int(z) + Fixed::ONE / 2);
                        let tile = (z / TILE * ground.tiles + x / TILE) as usize;
                        let outside = if circular {
                            let (dx, dz) = (x * 2 + 1 - size, z * 2 + 1 - size);
                            dx * dx + dz * dz >= (size - 2 * EDGE) * (size - 2 * EDGE)
                        } else {
                            x < EDGE || z < EDGE || x > size - EDGE || z > size - EDGE
                        };
                        // The outermost cells are always blocked, the path search relies on it.
                        let rim = x == 0 || z == 0 || x == size - 1 || z == size - 1;
                        if rim || outside || !usage.allows(water - ground.height(center), ground.slope(x / TILE, z / TILE), shore[tile] * TILE) {
                            natural.set(x, z, true);
                        }
                    }
                }
                let clearance = -(-usage.clearance()).floor();
                if clearance > 0 {
                    natural.grow(clearance);
                }
                Layer::from_blocked(natural)
            })
            .collect()
    }

    /// Side length of the map in game units and cells.
    pub fn side(&self) -> i32 {
        self.tiles * TILE
    }

    pub fn is_circular(&self) -> bool {
        self.circular
    }

    pub fn water(&self) -> Fixed {
        self.water
    }

    fn corner(&self, x: i32, z: i32) -> i32 {
        i32::from(self.heights[(z * (self.tiles + 1) + x) as usize])
    }

    pub fn height(&self, p: Vec2) -> Fixed {
        let split = |v: Fixed| {
            let tile = (v / TILE).0.max(0) >> 16;
            let tile = tile.min(self.tiles - 1);
            (tile, i64::from((v / TILE - Fixed::int(tile)).clamp(Fixed::ZERO, Fixed::ONE).0))
        };
        let ((x, xf), (z, zf)) = (split(p.x), split(p.z));
        let one = 1i64 << 16;
        let row = |z: i32| (one - xf) * i64::from(self.corner(x, z)) + xf * i64::from(self.corner(x + 1, z));
        Fixed((((one - zf) * row(z) + zf * row(z + 1)) / (one * i64::from(HEIGHT_STEPS))) as i32)
    }

    pub fn slope(&self, x: i32, z: i32) -> Fixed {
        let corners = [self.corner(x, z), self.corner(x + 1, z), self.corner(x, z + 1), self.corner(x + 1, z + 1)];
        let difference = corners.iter().max().unwrap() - corners.iter().min().unwrap();
        Fixed::int(difference / TILE) / HEIGHT_STEPS
    }

    /// Distance of every land tile to the shore in tiles; zero in the water and directly beside it.
    fn shore(&self) -> Vec<i32> {
        let n = self.tiles;
        let wet: Vec<bool> = (0..n * n).map(|i| self.water > self.height(Vec2::new(Fixed::int(i % n * TILE + TILE / 2), Fixed::int(i / n * TILE + TILE / 2)))).collect();
        let is_wet = |x: i32, z: i32| x >= 0 && z >= 0 && x < n && z < n && wet[(z * n + x) as usize];
        let far = 8000;
        let mut shore: Vec<i32> = (0..n * n)
            .map(|i| {
                let (x, z) = (i % n, i / n);
                let beside_water = (-1..=1).any(|dz| (-1..=1).any(|dx| is_wet(x + dx, z + dz)));
                if beside_water { 0 } else { far }
            })
            .collect();
        // Water separates: distances only spread over land.
        let mut sweep = |cells: &mut dyn Iterator<Item = i32>| {
            let mut least = far;
            for i in cells.filter(|&i| !wet[i as usize]) {
                least = least.min(shore[i as usize]);
                shore[i as usize] = least;
                least += 1;
            }
        };
        for line in 0..n {
            sweep(&mut (0..n).map(|x| line * n + x));
            sweep(&mut (0..n).rev().map(|x| line * n + x));
        }
        for line in 0..n {
            sweep(&mut (0..n).map(|z| z * n + line));
            sweep(&mut (0..n).rev().map(|z| z * n + line));
        }
        shore
    }

    /// Whether the ground allows a building everywhere under its outline.
    pub fn allows(&self, usage: Use, rect: &Rect) -> bool {
        let natural = &self.layer(usage).natural;
        let mut free = true;
        for_each_row(rect, EXTRA_CLEARANCE, |z, first, last| free = free && (first..last).all(|x| !natural.get(x, z)));
        free
    }

    pub fn layer(&self, usage: Use) -> &Layer {
        &self.layers[usage.number()]
    }

    /// Update everything around obstacles that were added or removed. `standing` are all obstacles that stand now.
    pub fn update<'a>(&mut self, changed: &[Rect], standing: impl Iterator<Item = &'a Obstacle> + Clone) {
        for usage in USES.iter().filter(|u| matches!(u, Use::Walk(_))) {
            let layer = &mut self.layers[usage.number()];
            let margin = usage.clearance() + EXTRA_CLEARANCE;
            let areas: Vec<_> = changed.iter().map(|rect| rect.cells(margin)).collect();
            let before = layer.blocked.clone();
            for &area in &areas {
                layer.blocked.restore(&layer.natural, area);
            }
            for obstacle in standing.clone().filter(|o| o.blocks_paths) {
                let (x0, z0, x1, z1) = obstacle.rect.cells(margin);
                if areas.iter().any(|a| x0 < a.2 && a.0 < x1 && z0 < a.3 && a.1 < z1) {
                    draw(&mut layer.blocked, &obstacle.rect, margin);
                }
            }
            if layer.blocked != before {
                for &(x0, z0, x1, z1) in &areas {
                    for z in z0.max(0)..z1.min(layer.blocked.size()) {
                        for x in x0.max(0)..x1.min(layer.blocked.size()) {
                            layer.turned.set(z, x, layer.blocked.get(x, z));
                        }
                    }
                }
                layer.regions = Regions::new(&layer.blocked);
            }
        }
    }
}

/// Block all cells that lie completely inside the rectangle with its margin.
fn draw(blocked: &mut Bits, rect: &Rect, margin: Fixed) {
    for_each_row(rect, margin, |z, first, last| blocked.fill(z, first, last));
}

fn for_each_row(rect: &Rect, margin: Fixed, mut action: impl FnMut(i32, i32, i32)) {
    let (x0, z0, x1, z1) = rect.cells(margin);
    let limit = margin.0 as i64 * margin.0 as i64;
    let inside = |x: i32, z: i32| rect.distance_square(Vec2::new(Fixed::int(x), Fixed::int(z))) <= limit;
    for z in z0..z1 {
        let column = |x: i32| inside(x, z) && inside(x, z + 1);
        // The shape is convex, so the cells of a row are always one piece.
        let Some(first) = (x0..=x1).find(|&x| column(x)) else { continue };
        let last = (first..=x1).take_while(|&x| column(x)).last().unwrap_or(first);
        action(z, first, last);
    }
}

/// Connected areas: two free cells are connected exactly if they have the same region number.
#[derive(Debug, Default)]
pub struct Regions {
    /// Free stretches of every row as start and end, sorted; `rows[z]..rows[z + 1]` belong to row z.
    runs: Vec<(i32, i32)>,
    region: Vec<u32>,
    rows: Vec<u32>,
}

impl Regions {
    pub fn new(blocked: &Bits) -> Self {
        let size = blocked.size();
        let (mut runs, mut rows) = (Vec::new(), vec![0u32]);
        for z in 0..size {
            let mut start = 0;
            for wall in blocked.ones(z).chain([size]) {
                if wall > start {
                    runs.push((start, wall));
                }
                start = wall + 1;
            }
            rows.push(runs.len() as u32);
        }
        let mut parent: Vec<u32> = (0..runs.len() as u32).collect();
        fn root(parent: &mut [u32], mut i: u32) -> u32 {
            while parent[i as usize] != i {
                parent[i as usize] = parent[parent[i as usize] as usize];
                i = parent[i as usize];
            }
            i
        }
        for z in 1..size as usize {
            let (mut a, mut b) = (rows[z - 1], rows[z]);
            while a < rows[z] && b < rows[z + 1] {
                let (above, below) = (runs[a as usize], runs[b as usize]);
                if above.0 < below.1 && below.0 < above.1 {
                    let (ra, rb) = (root(&mut parent, a), root(&mut parent, b));
                    parent[ra.max(rb) as usize] = ra.min(rb);
                }
                if above.1 < below.1 { a += 1 } else { b += 1 }
            }
        }
        let region = (0..runs.len() as u32).map(|i| root(&mut parent, i)).collect();
        Self { runs, region, rows }
    }

    fn row(&self, z: i32) -> std::ops::Range<usize> {
        self.rows[z as usize] as usize..self.rows[z as usize + 1] as usize
    }

    /// Region of a cell, nothing for blocked cells.
    pub fn of(&self, x: i32, z: i32) -> Option<u32> {
        if z < 0 || z as usize + 1 >= self.rows.len() {
            return None;
        }
        let row = self.row(z);
        let i = row.start + self.runs[row.clone()].partition_point(|run| run.1 <= x);
        (i < row.end && self.runs[i].0 <= x).then(|| self.region[i])
    }

    /// The free cell closest to a place, optionally only within one region.
    pub fn nearest(&self, p: Vec2, region: Option<u32>) -> Option<(i32, i32)> {
        let size = self.rows.len() as i32 - 1;
        let (px, pz) = (p.x.floor().clamp(0, size - 1), p.z.floor().clamp(0, size - 1));
        let mut best: Option<(i64, i32, i32)> = None;
        for offset in 0..size {
            if best.is_some_and(|(d, ..)| d <= i64::from(offset) * i64::from(offset)) {
                break;
            }
            for z in if offset == 0 { vec![pz] } else { vec![pz - offset, pz + offset] } {
                if z < 0 || z >= size {
                    continue;
                }
                for i in self.row(z).filter(|&i| region.is_none_or(|r| self.region[i] == r)) {
                    let x = px.clamp(self.runs[i].0, self.runs[i].1 - 1);
                    let distance = i64::from(x - px).pow(2) + i64::from(offset).pow(2);
                    if best.is_none_or(|(d, ..)| distance < d) {
                        best = Some((distance, x, z));
                    }
                }
            }
        }
        best.map(|(_, x, z)| (x, z))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn flat(tiles: usize) -> Ground {
        Ground::new(tiles, vec![1000; (tiles + 1) * (tiles + 1)], Fixed::ZERO, false)
    }

    #[test]
    fn buildings_block_and_unblock() {
        let mut ground = flat(32);
        let walk = Use::Walk(Passability::Default);
        let empty = ground.layer(walk).blocked.clone();
        let house = Obstacle { rect: Rect::new(Vec2::new(Fixed::int(64), Fixed::int(64)), Fixed::fraction(3, 4), Fixed::int(16), Fixed::int(10)), blocks_paths: true, blocks_buildings: true };
        ground.update(&[house.rect], [house].iter());
        let layer = ground.layer(walk);
        assert!(layer.blocked.get(64, 64) && !layer.blocked.get(64, 90));
        assert_eq!(layer.turned, layer.blocked.turned());
        let blocked = (0..128).map(|z| layer.blocked.ones(z).filter(|&x| !empty.get(x, z)).count()).sum::<usize>();
        assert!((200..320).contains(&blocked), "{blocked} cells"); // 16 x 10 with 1.8 on every side
        ground.update(&[house.rect], [].iter());
        assert_eq!(ground.layer(walk).blocked, empty);
    }

    #[test]
    fn water_is_for_ships() {
        // A sea on the left half, 10 deep.
        let tiles = 64;
        let heights = (0..(tiles + 1) * (tiles + 1)).map(|i| if i % (tiles + 1) < 32 { 0 } else { 92 * 20 }).collect();
        let ground = Ground::new(tiles, heights, Fixed::int(10), false);
        let blocked = |usage, x, z| ground.layer(usage).blocked.get(x, z);
        for (x, land) in [(60, false), (200, true)] {
            assert_eq!(blocked(Use::Walk(Passability::Default), x, 128), !land);
            assert_eq!(blocked(Use::BuildOnLand, x, 128), !land);
            assert_eq!(blocked(Use::Walk(Passability::Ship), x, 128), land);
        }
        assert_eq!(ground.height(Vec2::new(Fixed::int(200), Fixed::int(100))), Fixed::int(20));
    }

    #[test]
    fn regions_know_what_is_connected() {
        let mut blocked = Bits::new(100);
        blocked.fill(50, 0, 100);
        let regions = Regions::new(&blocked);
        assert_eq!(regions.of(3, 3), regions.of(90, 49));
        assert_ne!(regions.of(3, 3), regions.of(3, 51));
        assert_eq!(regions.of(3, 50), None);
        let below = regions.of(3, 3);
        assert_eq!(regions.nearest(Vec2::new(Fixed::int(20), Fixed::int(70)), below), Some((20, 49)));
        blocked.set(99, 50, false);
        let regions = Regions::new(&blocked);
        assert_eq!(regions.of(3, 3), regions.of(3, 51));
    }
}
