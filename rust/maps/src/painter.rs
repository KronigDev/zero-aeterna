//! Painters change the tiles of an area.
use crate::area::Area;
use crate::class::TileClass;
use crate::map::{Heights, RandomMap};
use crate::terrain::Terrain;
use crate::vector::{Number, Vec2, bicubic, vec2};
use std::collections::VecDeque;

pub trait Painter {
    fn paint(&self, map: &RandomMap, area: &Area);
}

impl<P: Painter + ?Sized> Painter for &P {
    fn paint(&self, map: &RandomMap, area: &Area) {
        (**self).paint(map, area);
    }
}

impl<P: Painter + ?Sized> Painter for Box<P> {
    fn paint(&self, map: &RandomMap, area: &Area) {
        (**self).paint(map, area);
    }
}

impl<P: Painter> Painter for Option<P> {
    fn paint(&self, map: &RandomMap, area: &Area) {
        self.iter().for_each(|p| p.paint(map, area));
    }
}

/// Painters in a tuple work one after the other.
macro_rules! tuples {
    ($(($($name:ident)*))*) => {
        $(impl<$($name: Painter),*> Painter for ($($name,)*) {
            #[allow(non_snake_case, reason = "the types name the parts of the tuple")]
            fn paint(&self, map: &RandomMap, area: &Area) {
                let ($($name,)*) = self;
                $($name.paint(map, area);)*
            }
        })*
    };
}
tuples!((A) (A B) (A B C) (A B C D) (A B C D E));

impl Painter for () {
    fn paint(&self, _: &RandomMap, _: &Area) {}
}

/// Corners of a tile.
const CORNERS: [(i32, i32); 4] = [(0, 0), (0, 1), (1, 0), (1, 1)];

/// Every corner of the tiles that has a height, some of them several times.
fn corners<'a>(map: &'a RandomMap, area: &'a Area) -> impl Iterator<Item = Vec2> + 'a {
    area.points()
        .iter()
        .flat_map(|p| CORNERS.map(|(x, y)| *p + vec2(x, y)))
        .filter(|c| map.has_height(*c))
}

/// Every corner of the tiles that has a height once.
fn unique_corners(map: &RandomMap, area: &Area) -> Vec<Vec2> {
    let side = map.heights_side();
    let mut seen = vec![false; side * side];
    corners(map, area)
        .filter(|c| !std::mem::replace(&mut seen[c.x as usize * side + c.y as usize], true))
        .collect()
}

/// Covers the area with a terrain.
pub struct Cover(Terrain);

pub fn cover(terrain: impl Into<Terrain>) -> Cover {
    Cover(terrain.into())
}

impl Painter for Cover {
    fn paint(&self, map: &RandomMap, area: &Area) {
        area.points().iter().for_each(|p| map.cover(*p, self.0));
    }
}

/// Covers the area with stripes of terrain from its border to its middle.
pub struct Layered {
    terrains: Vec<Terrain>,
    widths: Vec<f64>,
}

/// Terrains from the border inwards and the width of all but the last one, which covers what is left.
pub fn layered<const N: usize>(terrains: [Terrain; N], widths: &[f64]) -> Layered {
    Layered {
        terrains: terrains.into(),
        widths: widths.into(),
    }
}

impl Painter for Layered {
    fn paint(&self, map: &RandomMap, area: &Area) {
        from_border(area, 1, map.side(), |x, z, distance| {
            let mut width = 0.0;
            let layer = self.widths.iter().take_while(|w| {
                width += **w;
                width < f64::from(distance)
            });
            map.cover(vec2(x, z), self.terrains[layer.count()]);
        });
    }
}

/// Visits everything that belongs to the area with its distance to the border, which is one next to it.
///
/// With a `brush` of one that is all tiles, with two all corners of tiles. `side` is the size of the grid that is visited.
fn from_border(area: &Area, brush: i32, side: usize, mut visit: impl FnMut(i32, i32, u16)) {
    let ((left, bottom), (width, height)) = area.bounds();
    // The part of the grid around the area with one more place on every side.
    let (left, bottom, width, height) = (left - 1, bottom - 1, width + brush + 1, height + brush + 1);
    let index = |x: i32, z: i32| ((x - left) * height + z - bottom) as usize;
    let side = side as i32;
    let on_grid = |x: i32, z: i32| x >= 0 && z >= 0 && x < side && z < side;
    let inside = |x: i32, z: i32| (0..brush).any(|dx| (0..brush).any(|dz| area.contains_tile(x - dx, z - dz)));
    let mut distances = vec![u16::MAX; (width * height) as usize];
    let mut queue = VecDeque::new();
    for point in area.points() {
        for x in point.x as i32 - 1..=point.x as i32 + brush {
            for z in point.y as i32 - 1..=point.y as i32 + brush {
                if on_grid(x, z) && distances[index(x, z)] == u16::MAX && !inside(x, z) {
                    distances[index(x, z)] = 0;
                    queue.push_back((x, z));
                }
            }
        }
    }
    while let Some((x, z)) = queue.pop_front() {
        let distance = distances[index(x, z)];
        if distance > 0 {
            visit(x, z, distance);
        }
        for nx in x - 1..=x + 1 {
            for nz in z - 1..=z + 1 {
                if on_grid(nx, nz) && inside(nx, nz) && distances[index(nx, nz)] == u16::MAX {
                    distances[index(nx, nz)] = distance + 1;
                    queue.push_back((nx, nz));
                }
            }
        }
    }
}

/// Changes the height of the area with a slope along its border.
pub struct Slope {
    relative: bool,
    height: f64,
    /// Tiles from the border to the full height.
    width: f64,
    roughness: f64,
}

/// Brings the area to a height, with a slope of the given width along its border.
pub fn level(height: impl Number, width: impl Number) -> Slope {
    Slope {
        relative: false,
        height: height.number(),
        width: width.number(),
        roughness: 0.0,
    }
}

/// Raises the area by a height or lowers it, with a slope of the given width along its border.
pub fn raise(height: impl Number, width: impl Number) -> Slope {
    Slope {
        relative: true,
        ..level(height, width)
    }
}

impl Slope {
    /// Changes every height at random by up to half of the given height.
    pub fn rough(self, roughness: impl Number) -> Self {
        Self {
            roughness: roughness.number(),
            ..self
        }
    }
}

impl Painter for Slope {
    fn paint(&self, map: &RandomMap, area: &Area) {
        let side = map.heights_side();
        let ((left, bottom), (width, depth)) = area.bounds();
        // Heights around the area with one more than needed on every side.
        let (left, bottom, width, depth) = (left - 1, bottom - 1, width + 3, depth + 3);
        let index = |x: i32, z: i32| ((x - left) * depth + z - bottom) as usize;
        let mut heights = vec![f32::NAN; (width * depth) as usize];
        for x in left.max(0)..(left + width).min(side as i32) {
            for z in bottom.max(0)..(bottom + depth).min(side as i32) {
                heights[index(x, z)] = map.height(vec2(x, z)) as f32;
            }
        }
        from_border(area, 2, side, |x, z, distance| {
            let distance = f64::from(distance);
            let share = if distance <= self.width {
                (distance - 1.0) / self.width
            } else {
                1.0
            };
            let old = &mut heights[index(x, z)];
            if !self.relative {
                *old = ((1.0 - share) * f64::from(*old)) as f32;
            }
            *old = (f64::from(*old) + (share * self.height + map.random.float(-0.5, 0.5) * self.roughness)) as f32;
        });
        // Halfway to the average of the heights around.
        for corner in unique_corners(map, area) {
            let (x, z) = (corner.x as i32, corner.y as i32);
            let around = (x - 1..=x + 1).flat_map(|x| (z - 1..=z + 1).map(move |z| (x, z)));
            let around = around
                .filter(|(x, z)| map.has_height(vec2(*x, *z)))
                .map(|(x, z)| f64::from(heights[index(x, z)]));
            let (sum, count) = around.fold((0.0, 0.0), |(sum, count), h| (sum + h, count + 1.0));
            map.set_height(corner, (f64::from(heights[index(x, z)]) + sum / count) / 2.0);
        }
    }
}

/// Gives the whole area exactly one height.
pub struct Flat(f64);

pub fn flat(height: impl Number) -> Flat {
    Flat(height.number())
}

impl Painter for Flat {
    fn paint(&self, map: &RandomMap, area: &Area) {
        corners(map, area).for_each(|c| map.set_height(c, self.0));
    }
}

/// Gives every corner in the area any height in a range.
pub struct AnyHeight(f64, f64);

pub fn any_height(min: impl Number, max: impl Number) -> AnyHeight {
    AnyHeight(min.number(), max.number())
}

impl Painter for AnyHeight {
    fn paint(&self, map: &RandomMap, area: &Area) {
        corners(map, area).for_each(|c| map.set_height(c, map.random.float(self.0, self.1)));
    }
}

/// Moves the heights of the area by a share towards a height.
pub struct Blend {
    pub height: f64,
    pub share: f64,
}

impl Painter for Blend {
    fn paint(&self, map: &RandomMap, area: &Area) {
        area.points()
            .iter()
            .for_each(|p| map.set_height(*p, self.share * self.height + (1.0 - self.share) * map.height(*p)));
    }
}

/// Evens out the heights of the area.
pub struct Smooth {
    size: i32,
    strength: f64,
    rounds: usize,
}

/// Moves heights by the share `strength` towards those up to `size` tiles away, and that several times.
pub fn smooth(size: impl Number, strength: f64, rounds: usize) -> Smooth {
    Smooth {
        size: size.number().floor() as i32,
        strength,
        rounds,
    }
}

impl Painter for Smooth {
    fn paint(&self, map: &RandomMap, area: &Area) {
        let around: Vec<(Vec2, f64)> = (-self.size..=self.size)
            .flat_map(|x| (-self.size..=self.size).map(move |z| (vec2(x, z), f64::from(x.abs() + z.abs()))))
            .filter(|(_, distance)| *distance > 0.0)
            .collect();
        let corners = unique_corners(map, area);
        for _ in 0..self.rounds {
            for corner in &corners {
                let (mut heights, mut weights) = (0.0, 0.0);
                for (offset, distance) in &around {
                    let place = *corner + *offset;
                    if map.has_height(place) {
                        heights += map.height(place) / distance;
                        weights += 1.0 / distance;
                    }
                }
                map.set_height(
                    *corner,
                    self.strength * heights / weights + (1.0 - self.strength) * map.height(*corner),
                );
            }
        }
    }
}

/// Adds the area to a class.
pub struct Mark(TileClass);

pub fn mark(class: TileClass) -> Mark {
    Mark(class)
}

impl Painter for Mark {
    fn paint(&self, map: &RandomMap, area: &Area) {
        area.points().iter().for_each(|p| map.mark(self.0, *p));
    }
}

/// Removes the area from a class.
pub struct Unmark(TileClass);

pub fn unmark(class: TileClass) -> Unmark {
    Unmark(class)
}

impl Painter for Unmark {
    fn paint(&self, map: &RandomMap, area: &Area) {
        area.points().iter().for_each(|p| map.unmark(self.0, *p));
    }
}

/// Gives the area heights from a grid that is stretched over the whole map.
pub struct FromHeights<'a> {
    heights: &'a Heights,
    /// Lowest and highest height on maps with 320 tiles per side; without it heights are only scaled like the map.
    range: Option<(f64, f64)>,
}

impl<'a> FromHeights<'a> {
    pub fn new(heights: &'a Heights) -> Self {
        Self { heights, range: None }
    }

    /// Lowest and highest height that a map with 320 tiles per side would have.
    pub fn between(self, min: impl Number, max: impl Number) -> Self {
        Self {
            range: Some((min.number(), max.number())),
            ..self
        }
    }

    /// Steps of the grid per tile.
    pub fn scale(&self, map: &RandomMap) -> f64 {
        self.heights.side as f64 / (map.size() + 1.0)
    }

    pub fn scaled_height(&self, map: &RandomMap, height: f64) -> f64 {
        let Some((min, max)) = self.range else {
            return height / self.scale(map) / f64::from(data::map::HEIGHT_STEPS);
        };
        let normal = |height: f64| height * (map.size() + 1.0) / 321.0;
        normal(min) + (normal(max) - normal(min)) * height / f64::from(u16::MAX)
    }
}

impl Painter for FromHeights<'_> {
    fn paint(&self, map: &RandomMap, area: &Area) {
        let last = vec2(self.heights.side, self.heights.side) - vec2(4, 4);
        for corner in unique_corners(map, area) {
            let source = corner * self.scale(map);
            let first = (source.floor() - vec2(1, 1)).min(last).max(vec2(0, 0));
            let row = |x| std::array::from_fn(|y| self.scaled_height(map, self.heights.at(first.x as usize + x, first.y as usize + y)));
            map.set_height(corner, bicubic(source - first - vec2(1, 1), std::array::from_fn(row)));
        }
    }
}
