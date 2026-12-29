//! Placers find the tiles of an area.
use crate::constraint::Constraint;
use crate::map::{Object, RandomMap};
use crate::mask::Mask;
use crate::vector::{Number, Vec2, bounding_box, cubic, direction, distance_from_line, tiles_between, times, vec2};
use std::cell::RefCell;
use std::f64::consts::PI;

/// Finds the tiles of an area that meet a constraint; nothing if there is no room.
pub trait Placer {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>>;
}

/// Finds the tiles of an area around any place.
pub trait CenteredPlacer: Sized {
    fn place_around(&self, map: &RandomMap, center: Vec2, constraint: &Constraint) -> Option<Vec<Vec2>>;

    /// The same shape around a fixed place.
    fn at(self, center: Vec2) -> At<Self> {
        At {
            placer: self,
            center: center.round(),
        }
    }
}

/// A shape around a fixed place.
pub struct At<P> {
    placer: P,
    center: Vec2,
}

impl<P: CenteredPlacer> Placer for At<P> {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        self.placer.place_around(map, self.center, constraint)
    }
}

/// A share of tiles that may be unusable without giving up on the area.
fn too_many(failed: usize, count: f64, share: f64) -> bool {
    failed as f64 > count * share
}

/// Remembers for every tile what was found there while an area is being placed.
struct Notes<T> {
    side: usize,
    tiles: Vec<T>,
}

impl<T: Copy + Default> Notes<T> {
    fn new(map: &RandomMap) -> Self {
        Self {
            side: map.side(),
            tiles: vec![T::default(); map.side() * map.side()],
        }
    }

    fn at(&mut self, tile: Vec2) -> &mut T {
        &mut self.tiles[tile.x as usize * self.side + tile.y as usize]
    }
}

/// A roughly round patch.
pub struct Clump {
    size: f64,
    coherence: f64,
    smoothness: f64,
    failing: f64,
}

/// A patch with about `size` tiles. It is a circle with `coherence` 1 and very random with 0; `smoothness` gives it few bays with 1 and a
/// jagged border with 0. The share `failing` of it may be on unusable tiles.
pub fn clump(size: impl Number, coherence: impl Number, smoothness: impl Number, failing: impl Number) -> Clump {
    Clump {
        size: size.number(),
        coherence: coherence.number(),
        smoothness: smoothness.number(),
        failing: failing.number(),
    }
}

impl Clump {
    /// How far the border is moved out in every direction, from none to twice as much as usual.
    fn border(&self, map: &RandomMap, radius: f64, perimeter: f64) -> Vec<f32> {
        let steps = perimeter.ceil();
        let mut count = 1 + (1.0 / self.smoothness.max(1.0 / steps)).floor() as usize;
        if count as f64 > radius * 2.0 * PI {
            count = (radius * 2.0 * PI).floor() as usize + 1;
        }
        let (places, values): (Vec<f32>, Vec<f32>) = (0..count)
            .map(|i| ((i as f64 * perimeter / count as f64) as f32, map.random.float(0, 2) as f32))
            .unzip();
        let (mut now, mut last) = (0, false);
        times(steps)
            .map(|i| {
                let i = i as f64;
                if !last && f64::from(places[(now + 1) % count]) < i {
                    now = (now + 1) % count;
                    last = now == count - 1;
                }
                let from = f64::from(places[now]);
                let to = if last { perimeter } else { places[(now + 1) % count].into() };
                let value = |offset: usize| f64::from(values[(now + offset) % count]);
                cubic(1.0, (i - from) / (to - from), [value(count - 1), value(0), value(1), value(2)]) as f32
            })
            .collect()
    }
}

impl CenteredPlacer for Clump {
    fn place_around(&self, map: &RandomMap, center: Vec2, constraint: &Constraint) -> Option<Vec<Vec2>> {
        if !map.is_tile(center) || !constraint.allows(map, center) {
            return None;
        }
        let radius = (self.size / PI).sqrt();
        let perimeter = 4.0 * radius * 2.0 * PI;
        let border = self.border(map, radius, perimeter);
        let mut points = Vec::new();
        // Rays from the center meet most tiles many times: nothing if not yet, and whether it can be used.
        let mut met = Notes::<Option<bool>>::new(map);
        let (mut failed, mut count) = (0, 0.0);
        for (i, out) in border.iter().enumerate() {
            let step = vec2(0, 1).rotate(-2.0 * PI * i as f64 / perimeter);
            let steps = (radius * (1.0 + (1.0 - self.coherence) * f64::from(*out))).ceil();
            count += steps;
            let mut place = center;
            for _ in times(steps) {
                let tile = place.floor();
                let usable = map.is_tile(tile) && {
                    let known = met.at(tile);
                    if known.is_none() {
                        *known = Some(constraint.allows(map, tile));
                        if *known == Some(true) {
                            points.push(tile);
                        }
                    }
                    *known == Some(true)
                };
                failed += usize::from(!usable);
                place += step;
            }
        }
        (!too_many(failed, count, self.failing)).then_some(points)
    }
}

/// Overlapping circles, each around a tile on the border of what is already there.
pub struct Chain {
    min_radius: f64,
    max_radius: f64,
    circles: f64,
    failing: f64,
    reach: f64,
    /// Radii of the first circles, the last one first. They are used up.
    first: RefCell<Vec<f64>>,
}

/// A very irregular patch made of a number of circles. The share `failing` of them may be on unusable tiles.
pub fn chain(min_radius: impl Number, max_radius: impl Number, circles: impl Number, failing: impl Number) -> Chain {
    let (min_radius, max_radius) = (min_radius.number(), max_radius.number());
    Chain {
        min_radius: min_radius.max(1.0).min(max_radius),
        max_radius,
        circles: circles.number(),
        failing: failing.number(),
        reach: f64::INFINITY,
        first: RefCell::default(),
    }
}

impl Chain {
    /// Circles have their center at most this far from that of the area.
    pub fn within(self, reach: impl Number) -> Self {
        Self {
            reach: reach.number(),
            ..self
        }
    }

    /// Radii of the first circles that are placed, the last one first.
    pub fn starting_with(self, radii: &[f64]) -> Self {
        Self {
            first: radii.iter().map(|r| r.floor()).collect::<Vec<_>>().into(),
            ..self
        }
    }
}

impl CenteredPlacer for Chain {
    fn place_around(&self, map: &RandomMap, center: Vec2, constraint: &Constraint) -> Option<Vec<Vec2>> {
        const UNKNOWN: u16 = 0;
        const UNUSABLE: u16 = 1;
        const INSIDE: u16 = 2;
        const FIRST_EDGE: u16 = 3;
        if !map.is_tile(center) || !constraint.allows(map, center) {
            return None;
        }
        let last = map.size() - 1.0;
        let mut points = Vec::new();
        let (mut failed, mut count) = (0, 0.0);
        // Whether a tile was not looked at yet, cannot be used, is inside or has the number of an edge.
        let mut states = Notes::<u16>::new(map);
        let mut edges = vec![center];
        for _ in times(self.circles) {
            if edges.is_empty() {
                break; // There is nothing left within reach.
            }
            let middle = *map.random.pick(&edges);
            let radius = self
                .first
                .borrow_mut()
                .pop()
                .unwrap_or_else(|| map.random.whole(self.min_radius, self.max_radius));
            let box_ = (
                (middle - vec2(radius, radius)).max(vec2(0, 0)),
                (middle + vec2(radius, radius)).min(vec2(last, last)),
            );
            for tile in tiles_between(box_).filter(|t| t.distance_to_squared(middle) < radius * radius) {
                count += 1.0;
                let state = *states.at(tile);
                if state >= FIRST_EDGE {
                    let edge = usize::from(state - FIRST_EDGE);
                    edges.remove(edge);
                    edges[edge..].iter().for_each(|e| *states.at(*e) -= 1);
                    *states.at(tile) = INSIDE;
                } else if state == UNKNOWN && constraint.allows(map, tile) {
                    points.push(tile);
                    *states.at(tile) = INSIDE;
                } else if state != INSIDE {
                    failed += 1;
                    *states.at(tile) = UNUSABLE;
                }
            }
            for tile in tiles_between(box_) {
                let (dx, dy) = ((center.x - tile.x).abs(), (center.y - tile.y).abs());
                if dx > self.reach || dy > self.reach || *states.at(tile) != INSIDE {
                    continue;
                }
                let mut is_outside = |x, y| *states.at(tile + vec2(x, y)) < INSIDE;
                let open = tile.x > 0.0 && is_outside(-1, 0)
                    || tile.y > 0.0 && is_outside(0, -1)
                    || tile.x < last && is_outside(1, 0)
                    || tile.y < last && is_outside(0, 1);
                if open {
                    *states.at(tile) = FIRST_EDGE + edges.len() as u16;
                    edges.push(tile);
                }
            }
        }
        (!too_many(failed, count, self.failing)).then_some(points)
    }
}

/// All usable tiles of a circle.
pub struct Disk(f64);

pub fn disk(radius: impl Number) -> Disk {
    Disk(radius.number())
}

impl CenteredPlacer for Disk {
    fn place_around(&self, map: &RandomMap, center: Vec2, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let (reach, last) = (vec2(self.0, self.0), map.size() - 1.0);
        let min = (center - reach).max(vec2(0, 0)).floor();
        let max = (center + reach).min(vec2(last, last)).ceil();
        let inside = |tile: &Vec2| center.distance_to_squared(*tile) <= self.0 * self.0;
        Some(
            tiles_between((min, max))
                .filter(|t| inside(t) && constraint.allows(map, *t))
                .collect(),
        )
    }
}

/// All usable tiles between two corners.
pub struct Rect {
    corners: (Vec2, Vec2),
    failing: f64,
}

/// Tiles between two corners. The share `failing` of them may be unusable.
pub fn rect(start: Vec2, end: Vec2, failing: impl Number) -> Rect {
    let (min, max) = bounding_box(&[start, end]);
    Rect {
        corners: (min.floor(), max.floor()),
        failing: failing.number(),
    }
}

impl Placer for Rect {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let mut count = 0;
        let points: Vec<Vec2> = tiles_between(self.corners)
            .inspect(|_| count += 1)
            .filter(|t| map.is_tile(*t) && constraint.allows(map, *t))
            .collect();
        ((count - points.len()) as f64 / count as f64 <= self.failing).then_some(points)
    }
}

/// All usable tiles of the map.
pub struct Everywhere;

impl Placer for Everywhere {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let mut tiles = Mask::full(map.side());
        constraint.narrow(map, &mut tiles);
        Some(tiles.points())
    }
}

fn all_tiles(map: &RandomMap) -> impl Iterator<Item = Vec2> {
    tiles_between((vec2(0, 0), vec2(map.size() - 1.0, map.size() - 1.0)))
}

/// Which limits belong to a range of heights.
#[derive(Clone, Copy, PartialEq)]
pub enum Limits {
    Neither,
    Lowest,
    Highest,
    Both,
}

/// All usable tiles in a range of heights.
pub struct ByHeight {
    min: f64,
    max: f64,
    limits: Limits,
}

pub fn by_height(min: impl Number, max: impl Number, limits: Limits) -> ByHeight {
    ByHeight {
        min: min.number(),
        max: max.number(),
        limits,
    }
}

impl Placer for ByHeight {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let inside = |tile: &Vec2| {
            let height = map.height(*tile);
            (height > self.min || height == self.min && matches!(self.limits, Limits::Lowest | Limits::Both))
                && (height < self.max || height == self.max && matches!(self.limits, Limits::Highest | Limits::Both))
        };
        Some(all_tiles(map).filter(|t| inside(t) && constraint.allows(map, *t)).collect())
    }
}

/// All tiles between the outermost of some places.
pub struct Polygon {
    corners: Vec<Vec2>,
    failing: f64,
}

/// Tiles between the outermost of the places. The share `failing` of them may be unusable.
pub fn polygon(places: &[Vec2], failing: impl Number) -> Polygon {
    Polygon {
        corners: hull(places),
        failing: failing.number(),
    }
}

/// The outermost of the places in their order around the others.
fn hull(places: &[Vec2]) -> Vec<Vec2> {
    let mut unique: Vec<Vec2> = Vec::new();
    for place in places.iter().map(|p| p.round()) {
        if !unique.contains(&place) {
            unique.push(place);
        }
    }
    let leftmost = unique.iter().copied().reduce(|left, p| if p.x < left.x { p } else { left });
    let mut result: Vec<Vec2> = leftmost.into_iter().collect();
    while result.len() < unique.len() {
        let last = result[result.len() - 1];
        let next = unique
            .iter()
            .copied()
            .filter(|p| *p != last)
            .reduce(|next, p| if distance_from_line(next, last, p) <= 0.0 { p } else { next });
        match next {
            Some(next) if !result.contains(&next) => result.push(next),
            _ => break,
        }
    }
    result
}

impl Placer for Polygon {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let corners = &self.corners;
        let outside =
            |point: Vec2| (0..corners.len()).any(|i| distance_from_line(corners[i], corners[(i + 1) % corners.len()], point) > 0.0);
        let mut points = Vec::new();
        let (mut failed, mut count) = (0, 0.0);
        for point in tiles_between(bounding_box(corners)).filter(|p| !outside(*p)) {
            count += 1.0;
            if map.is_tile(point) && constraint.allows(map, point) {
                points.push(point);
            } else {
                failed += 1;
            }
        }
        (!too_many(failed, count, self.failing)).then_some(points)
    }
}

/// The ground below some objects.
pub struct Below<'a> {
    pub objects: &'a [Object],
    /// Tiles around every object that belong to it.
    pub margin: f64,
}

impl Placer for Below<'_> {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let below = |object: &Object| {
            let half = map.object_size(object.template, self.margin) / 2.0;
            let corners = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
                .map(|(x, y)| object.position + vec2(x as f64 * half.x, y as f64 * half.y).rotate(-object.angle));
            polygon(&corners, f64::INFINITY).place(map, constraint).unwrap_or_default()
        };
        Some(self.objects.iter().flat_map(below).collect())
    }
}

/// A winding path between two places.
pub struct Path {
    pub start: Vec2,
    pub end: Vec2,
    pub width: f64,
    /// More of it gives more bends, none a straight path.
    pub waviness: f64,
    pub smoothness: f64,
    /// How far bends go to the sides.
    pub offset: f64,
    /// Share of the width that is lost until the end; a negative share is won.
    pub tapering: f64,
    /// Share of unusable tiles that does not matter.
    pub failing: f64,
}

/// A path that must not touch unusable tiles.
#[expect(clippy::too_many_arguments, reason = "all of them are needed for every path")]
pub fn path(
    start: Vec2,
    end: Vec2,
    width: impl Number,
    waviness: impl Number,
    smoothness: impl Number,
    offset: impl Number,
    tapering: impl Number,
    failing: impl Number,
) -> Path {
    Path {
        start,
        end,
        width: width.number(),
        waviness: waviness.number(),
        smoothness: smoothness.number(),
        offset: offset.number(),
        tapering: tapering.number(),
        failing: failing.number(),
    }
}

impl Path {
    /// Pairs of places on both sides along the path.
    fn sides(&self, map: &RandomMap, length: f64) -> Vec<(Vec2, Vec2)> {
        let steps = |amount: f64| 1.0 + (length / 4.0 * amount).floor();
        let (bends, steps_per_bend, offset) = (steps(self.waviness) as usize, steps(self.smoothness) as usize, steps(self.offset));
        let mut values = vec![0f32; bends];
        for value in values.iter_mut().take(bends - 1).skip(1) {
            *value = map.random.float(-offset, offset) as f32;
        }
        let count = bends * steps_per_bend;
        let shift = |i: usize| {
            if i == count {
                return 0.0;
            }
            let value = |offset: usize| f64::from(values[(i / steps_per_bend + offset) % bends]);
            let x = (i % steps_per_bend) as f64 / steps_per_bend as f64;
            f64::from(cubic(1.0, x, [value(bends - 1), value(0), value(1), value(2)]) as f32)
        };
        let sideways = (self.end - self.start).normalize().perpendicular();
        let place = |i: usize| {
            let share = i as f64 / count as f64;
            self.start * (1.0 - share) + self.end * share + sideways * shift(i)
        };
        (0..count)
            .map(|i| {
                let (from, to) = (place(i), place(i + 1));
                let half = (to - from).normalize().perpendicular() * ((1.0 - i as f64 / count as f64 * self.tapering) * self.width / 2.0);
                ((from - half).round(), (to + half).round())
            })
            .collect()
    }
}

impl Placer for Path {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let length = self.start.distance_to(self.end);
        let sides = self.sides(map, length);
        let mut seen = Notes::<bool>::new(map);
        let mut points = Vec::new();
        let mut failed = 0;
        // Most steps are so short that nothing changes: number of failures of the last one that did.
        let mut again = 0;
        for (i, pair) in sides.windows(2).enumerate() {
            if i > 0 && pair[0] == pair[1] && pair[0] == sides[i - 1] {
                failed += again;
                continue;
            }
            let before = failed;
            let corners = hull(&[pair[0].0, pair[1].0, pair[0].1, pair[1].1]);
            let outside = |p: Vec2| (0..corners.len()).any(|i| distance_from_line(corners[i], corners[(i + 1) % corners.len()], p) > 0.0);
            for point in tiles_between(bounding_box(&corners)).filter(|p| map.is_tile(*p) && !outside(*p)) {
                if !constraint.allows(map, point) {
                    if self.failing == 0.0 {
                        return None;
                    }
                    failed += 1;
                } else if !std::mem::replace(seen.at(point), true) {
                    points.push(point);
                }
            }
            again = failed - before;
        }
        (!too_many(failed, self.width * length, self.failing)).then_some(points)
    }
}

/// A path that changes its direction at random with every step.
pub struct RandomPath {
    pub start: Vec2,
    pub end: Vec2,
    pub width: f64,
    /// Tiles that are left out at both ends.
    pub gap: f64,
    /// Swings more to one side.
    pub blended: bool,
}

impl Placer for RandomPath {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let mut at = (self.start + (self.end - self.start).normalize() * self.gap).round();
        let mut seen = Notes::<bool>::new(map);
        let mut points = Vec::new();
        for _ in times(map.tiles(2)) {
            if at.distance_to_squared(self.end) < self.gap * self.gap {
                break;
            }
            let swing = map.random.float(-1, 1) + if self.blended { 0.5 } else { 0.0 };
            at = (at + vec2(1, 0).rotate(-direction(at, self.end) + -PI / 2.0 * swing)).round();
            let tiles = disk(self.width).place_around(map, at, constraint).unwrap_or_default();
            points.extend(tiles.into_iter().filter(|t| !std::mem::replace(seen.at(*t), true)));
        }
        Some(points)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hull_leaves_out_inner_places() {
        let corners = hull(&[
            vec2(5, 5),
            vec2(0, 0),
            vec2(10, 0),
            vec2(5, 6),
            vec2(10, 10),
            vec2(0, 10),
            vec2(0, 0),
        ]);
        assert_eq!(corners.len(), 4);
        assert!(!corners.contains(&vec2(5, 5)));
    }

    #[test]
    fn unlimited_failing_is_never_too_much() {
        assert!(!too_many(5, 0.0, f64::INFINITY) && !too_many(5, 10.0, f64::INFINITY) && too_many(1, 10.0, 0.0));
    }
}
