//! Hills, mountains, rivers and patches of grass and dirt.
use crate::area::Area;
use crate::class::TileClass;
use crate::constraint::{ANYWHERE, Constraint, height};
use crate::group::{group, item};
use crate::map::RandomMap;
use crate::painter::{Slope, cover, layered, level, mark, raise};
use crate::placer::{CenteredPlacer, chain, clump, path};
use crate::terrain::{Name, Terrain};
use crate::vector::{Number, Vec2, disk_area, distance_from_line, round, times, vec2};
use crate::{avoid, stay, terrains};
use std::f64::consts::PI;

/// Size of patches that a map script can change.
#[derive(Clone, Copy, Default)]
pub struct Shape {
    /// Smallest radius of the circles that patches are made of.
    pub min_radius: Option<f64>,
    pub max_radius: Option<f64>,
    /// How many circles belong to one patch.
    pub circles: Option<f64>,
}

/// A mountain, see `create_mountain`.
pub struct Mountain {
    pub height: f64,
    pub min_radius: f64,
    pub max_radius: f64,
    pub circles: f64,
    pub terrain: Option<Terrain>,
    pub class: TileClass,
    /// How far circles may be from the center.
    pub reach: f64,
    /// Radii of the first circles, the last one first.
    pub first: Vec<f64>,
}

impl Mountain {
    pub fn usual(map: &RandomMap, terrain: impl Into<Terrain>, class: TileClass) -> Self {
        Self {
            height: map.scale(30, 50).floor(),
            min_radius: map.scale(3, 4).floor(),
            max_radius: map.scale(6, 12).floor(),
            circles: map.scale(4, 10).floor(),
            terrain: Some(terrain.into()),
            class,
            reach: 14.0,
            first: Vec::new(),
        }
    }
}

/// Which side of a volcano rises: to fixed heights or on top of the ground.
#[derive(Clone, Copy, PartialEq)]
pub enum Rise {
    Fixed,
    OnTop,
}

/// Called for tiles in the water with their new height and the share of the river that lies before them.
pub type InWater<'a> = &'a dyn Fn(Vec2, f64, f64);
/// Called for tiles on land with their distance to both shores.
pub type OnLand<'a> = &'a dyn Fn(Vec2, f64, f64);

/// A winding river between two places.
pub struct River<'a> {
    pub start: Vec2,
    pub end: Vec2,
    /// Both shores bend the same way.
    pub parallel: bool,
    pub width: f64,
    /// Width of the slope at the shores.
    pub fade: f64,
    /// How much the shores fray.
    pub deviation: f64,
    pub bed: f64,
    pub land: f64,
    /// Strength of the many small bends.
    pub meander_short: f64,
    /// Strength of the few large bends.
    pub meander_long: f64,
    pub constraint: Constraint,
    pub in_water: Option<InWater<'a>>,
    pub on_land: Option<OnLand<'a>>,
    /// Only ground below this height changes.
    pub below: f64,
}

impl Default for River<'_> {
    fn default() -> Self {
        Self {
            start: Vec2::default(),
            end: Vec2::default(),
            parallel: false,
            width: 0.0,
            fade: 0.0,
            deviation: 0.0,
            bed: 0.0,
            land: 0.0,
            meander_short: 0.0,
            meander_long: 0.0,
            constraint: ANYWHERE,
            in_water: None,
            on_land: None,
            below: f64::INFINITY,
        }
    }
}

/// Rivers that flow from a large one to the border of the map.
pub struct Tributaries {
    /// Angle of the large river.
    pub angle: f64,
    pub count: f64,
    pub width: f64,
    pub bed: f64,
    /// Heights at which the rivers begin.
    pub heights: (f64, f64),
    /// Smallest angle between the rivers and the large one.
    pub max_angle: f64,
    pub class: TileClass,
    /// Class for shallows, without it there are none.
    pub shallows: Option<TileClass>,
}

/// A smooth way that units can walk on.
pub struct Passage {
    pub start: Vec2,
    pub end: Vec2,
    pub start_width: f64,
    pub end_width: f64,
    /// Width of the slope at the sides.
    pub smooth_width: f64,
    /// Height at the start instead of that of the ground there.
    pub start_height: Option<f64>,
    pub end_height: Option<f64>,
    pub constraint: Constraint,
    pub class: Option<TileClass>,
    pub terrain: Option<Terrain>,
    pub edge_terrain: Option<Terrain>,
}

impl Default for Passage {
    fn default() -> Self {
        Self {
            start: Vec2::default(),
            end: Vec2::default(),
            start_width: 0.0,
            end_width: 0.0,
            smooth_width: 0.0,
            start_height: None,
            end_height: None,
            constraint: ANYWHERE,
            class: None,
            terrain: None,
            edge_terrain: None,
        }
    }
}

/// A wave with bends that depend on the seed. Its period is one.
fn meander(place: f64, seed: f64) -> f64 {
    let mut digits = seed;
    for _ in 0..=place.floor() as i64 {
        digits = 10.0 * (digits % 1.0);
    }
    let x = place % 1.0;
    let side = if place.floor() % 2.0 != 0.0 { -1.0 } else { 1.0 };
    let bend = match digits.floor() as i64 % 5 {
        0 => 2.3 * (x - 0.5) * (x - 0.5),
        1 => 2.6 * (x - 0.3) * (x - 0.7),
        2 => 22.0 * (x - 0.2) * (x - 0.3) * (x - 0.3) * (x - 0.8),
        3 => 180.0 * (x - 0.2) * (x - 0.2) * (x - 0.4) * (x - 0.6) * (x - 0.6) * (x - 0.8),
        _ => 2.6 * (x - 0.5) * (x - 0.7),
    };
    side * x * (x - 1.0) * bend
}

impl RandomMap<'_> {
    /// Small differences in height on otherwise flat ground.
    pub fn create_bumps(&self, constraint: impl Into<Constraint>) {
        self.create_shaped_bumps(constraint, self.scale(100, 200), Shape::default(), 0.0, 2);
    }

    pub fn create_shaped_bumps(
        &self,
        constraint: impl Into<Constraint>,
        count: impl Number,
        shape: Shape,
        failing: f64,
        elevation: impl Number,
    ) {
        self.log("Creating bumps");
        self.create_areas(
            chain(
                shape.min_radius.unwrap_or(1.0),
                shape.max_radius.unwrap_or(self.scale(4, 6).floor()),
                shape.circles.unwrap_or(self.scale(2, 5).floor()),
                failing,
            ),
            raise(elevation, 2),
            constraint,
            count.number(),
        );
    }

    /// Flat hills that nobody can climb.
    pub fn create_hills(&self, terrains: [Terrain; 3], constraint: impl Into<Constraint>, class: TileClass, count: impl Number) {
        self.create_shaped_hills(terrains, constraint, class, count, Shape::default(), 0.5, 18, 2);
    }

    #[expect(clippy::too_many_arguments, reason = "only a few scripts need all of them")]
    pub fn create_shaped_hills(
        &self,
        terrains: [Terrain; 3],
        constraint: impl Into<Constraint>,
        class: TileClass,
        count: impl Number,
        shape: Shape,
        failing: f64,
        elevation: impl Number,
        slope: impl Number,
    ) {
        self.log("Creating hills");
        self.create_areas(
            chain(
                shape.min_radius.unwrap_or(1.0),
                shape.max_radius.unwrap_or(self.scale(4, 6).floor()),
                shape.circles.unwrap_or(self.scale(16, 40).floor()),
                failing,
            ),
            (layered(terrains, &[1.0, slope.number()]), level(elevation, slope), mark(class)),
            constraint,
            count.number(),
        );
    }

    /// Smooth cones that nobody can climb.
    pub fn create_mountains(&self, terrain: impl Into<Terrain>, constraint: impl Into<Constraint>, class: TileClass, count: impl Number) {
        self.create_mountains_like(&Mountain::usual(self, terrain, class), constraint, count);
    }

    /// Mountains that differ from the usual ones.
    pub fn create_mountains_like(&self, mountain: &Mountain, constraint: impl Into<Constraint>, count: impl Number) {
        self.log("Creating mountains");
        let constraint = constraint.into();
        for _ in times(count) {
            let place = vec2(self.random.below(0, self.size()), self.random.below(0, self.size()));
            self.create_mountain(mountain, &constraint, place);
        }
    }

    /// Several overlapping cones, chosen like the circles of a chain. Those that would touch forbidden ground are left out.
    pub fn create_mountain(&self, mountain: &Mountain, constraint: &Constraint, center: Vec2) {
        if !self.is_tile(center) || !constraint.allows(self, center) {
            return;
        }
        for (middle, radius) in self.mountain_circles(mountain, constraint, center) {
            let height = radius / mountain.max_radius * mountain.height * self.random.float(0.8, 1.2);
            for tile in self.box_around(middle, radius) {
                let distance = tile.distance_to(middle);
                let wave = libm::sin(PI * 2.0 / 3.0 * (3.0 / 4.0 - distance / radius)) + 0.5;
                let new = self.random.whole(0, 2) + round(2.0 / 3.0 * height * wave);
                if distance > radius {
                    continue;
                }
                if self.height(tile) < new {
                    self.set_height(tile, new);
                } else if self.height(tile) >= new && self.height(center) < new + 4.0 {
                    self.set_height(tile, new + 4.0);
                }
                if let Some(terrain) = mountain.terrain {
                    self.cover(tile, terrain);
                }
                self.mark(mountain.class, tile);
            }
        }
    }

    /// Tiles of the map in a square.
    fn box_around(&self, middle: Vec2, radius: f64) -> impl Iterator<Item = Vec2> + use<> {
        let (reach, last) = (vec2(radius, radius), vec2(self.size() - 1.0, self.size() - 1.0));
        crate::vector::tiles_between(((middle - reach).max(vec2(0, 0)), (middle + reach).min(last)))
    }

    fn mountain_circles(&self, mountain: &Mountain, constraint: &Constraint, center: Vec2) -> Vec<(Vec2, f64)> {
        #[derive(Clone, Copy, PartialEq)]
        enum State {
            Outside,
            Inside,
            Edge(usize),
        }
        let side = self.side();
        let index = |tile: Vec2| tile.x as usize * side + tile.y as usize;
        let mut states = vec![State::Outside; side * side];
        let min_radius = mountain.min_radius.min(mountain.max_radius).max(1.0);
        let mut first = mountain.first.clone();
        let mut edges = vec![center];
        let mut circles = Vec::new();
        for _ in times(mountain.circles) {
            if edges.is_empty() {
                break;
            }
            let middle = *self.random.pick(&edges);
            let radius = first.pop().unwrap_or_else(|| self.random.whole(min_radius, mountain.max_radius));
            let mut fits = true;
            // The distance is compared with the square of the radius, so that nearly the whole square counts.
            for tile in self.box_around(middle, radius).filter(|t| t.distance_to(middle) <= radius * radius) {
                if !constraint.allows(self, tile) {
                    fits = false;
                    break;
                }
                if let State::Edge(edge) = states[index(tile)] {
                    edges.remove(edge);
                    for (number, moved) in edges.iter().enumerate().skip(edge) {
                        states[index(*moved)] = State::Edge(number);
                    }
                }
                states[index(tile)] = State::Inside;
            }
            if !fits {
                continue;
            }
            circles.push((middle, radius));
            for tile in self.box_around(middle, radius) {
                let distance = center - tile;
                let too_far = mountain.reach > 0.0 && (distance.x.abs() > mountain.reach || distance.y.abs() > mountain.reach);
                let around = [(-1, 0), (0, -1), (1, 0), (0, 1)].map(|(x, y)| tile + vec2(x, y));
                let open = around.iter().any(|n| self.is_tile(*n) && states[index(*n)] == State::Outside);
                if states[index(tile)] == State::Inside && !too_far && !open {
                    states[index(tile)] = State::Edge(edges.len());
                    edges.push(tile);
                }
            }
        }
        circles
    }

    /// A volcano with a crater, which is filled with lava if there are three textures for it, from the outside to the inside.
    pub fn create_volcano(
        &self,
        position: Vec2,
        class: TileClass,
        ground: impl Into<Terrain>,
        lava: Option<[Name; 3]>,
        smoke: bool,
        rise: Rise,
    ) {
        let ground = ground.into();
        self.log("Creating volcano");
        let crater = self.new_class();
        let layers = [
            (self.scale(18, 25), 15, class, 3),
            (self.scale(16, 23), 25, self.new_class(), 3),
            (self.scale(10, 15), 45, self.new_class(), 3),
            (self.scale(8, 11), 62, self.new_class(), 3),
            (self.scale(4, 6), 42, crater, 1),
        ];
        let mut below = ANYWHERE;
        for (radius, height, layer, steepness) in layers {
            let cover = match lava {
                Some([outer, middle, inner]) if layer == crater => layered(terrains![ground, outer, middle, inner], &[1.0; 3]),
                _ => layered(terrains![ground, ground], &[3.0]),
            };
            let slope: Slope = if rise == Rise::Fixed {
                level(height, steepness)
            } else {
                raise(height, steepness)
            };
            self.create_area(
                clump(disk_area(radius), 0.7, 0.05, f64::INFINITY).at(position),
                (cover, slope, mark(layer)),
                &below,
            );
            below = stay![layer, 1];
        }
        if smoke {
            let count = disk_area(self.scale(3, 5)).floor();
            let smoke = group([item("actor|particle/smoke.xml", count, count, 0, 7)])
                .overlapping()
                .marking(crater);
            self.place_group(&smoke, position, stay![class, 1]);
        }
    }

    /// Patches of a terrain in several sizes, so that the ground does not look the same everywhere.
    pub fn create_patches<N: Number>(
        &self,
        sizes: impl IntoIterator<Item = N>,
        terrain: impl Into<Terrain>,
        constraint: impl Into<Constraint>,
        count: impl Number,
        class: TileClass,
    ) {
        let (terrain, constraint) = (terrain.into(), constraint.into());
        for size in sizes {
            self.create_areas(
                chain(1, self.scale(3, 5).floor(), size, 0.5),
                (cover(terrain), mark(class)),
                &constraint,
                count.number(),
            );
        }
    }

    /// Like `create_patches` with terrains from the border of the patches inwards.
    pub fn create_layered_patches<N: Number, const TERRAINS: usize>(
        &self,
        sizes: impl IntoIterator<Item = N>,
        terrains: [Terrain; TERRAINS],
        widths: &[f64],
        constraint: impl Into<Constraint>,
        count: impl Number,
        class: TileClass,
    ) {
        let constraint = constraint.into();
        for size in sizes {
            self.create_areas(
                chain(1, self.scale(3, 5).floor(), size, 0.5),
                (layered(terrains, widths), mark(class)),
                &constraint,
                count.number(),
            );
        }
    }

    pub fn create_river(&self, river: &River) {
        self.log("Creating river");
        let short = self.tiles(river.meander_short / self.scale(35, 160));
        let long = self.tiles(river.meander_long / self.scale(35, 100));
        // Unless the river is parallel, both shores bend in their own way.
        let seeds = (self.random.float(2, 3), self.random.float(2, 3));
        let starts = (self.random.float(0, 1), self.random.float(0, 1));
        let bend = |share: f64, start: f64, seed: f64| {
            short * meander(start + self.tiles(share) / 128.0, seed) + long * meander(start + self.tiles(share) / 256.0, seed)
        };
        let length = river.start.distance_to(river.end);
        let sideways = (river.start - river.end).normalize().perpendicular();
        let (min, max) = crate::vector::bounding_box(&[river.start, river.end]);
        for tile in crate::vector::tiles_between((vec2(0, 0), vec2(self.size() - 1.0, self.size() - 1.0))) {
            if !river.constraint.allows(self, tile) {
                continue;
            }
            let distance = distance_from_line(river.start, river.end, tile);
            let foot = tile - sideways * distance;
            if foot.x < min.x || foot.x > max.x || foot.y < min.y || foot.y > max.y {
                continue;
            }
            let share = foot.distance_to(river.start) / length;
            let bend1 = bend(share, starts.0, seeds.0);
            let bend2 = if river.parallel { bend1 } else { bend(share, starts.1, seeds.1) };
            let deviation = river.deviation * self.random.float(-1, 1);
            let shore1 = bend1 + distance - deviation - river.width / 2.0;
            let shore2 = bend2 + distance - deviation + river.width / 2.0;
            if shore1 < 0.0 && shore2 > 0.0 {
                let slope = if shore1 > -river.fade {
                    1.0 + shore1 / river.fade
                } else if shore2 < river.fade {
                    1.0 - shore2 / river.fade
                } else {
                    0.0
                };
                let height = river.bed + (river.land - river.bed) * slope;
                if height < river.below {
                    self.set_height(tile, height);
                }
                if let Some(in_water) = river.in_water {
                    in_water(tile, height, share);
                }
            } else if let Some(on_land) = river.on_land {
                on_land(tile, shore1, shore2);
            }
        }
    }

    /// Small rivers from a large one to the border of the map, wherever the constraint allows it.
    pub fn create_tributaries(&self, rivers: &Tributaries, constraint: impl Into<Constraint>) {
        const TAPERING: f64 = 0.05;
        const SHALLOW: f64 = -2.0;
        self.log("Creating tributary rivers");
        let constraint = constraint.into();
        let mut apart = avoid![rivers.class, 3];
        if let Some(shallows) = rivers.shallows {
            apart = apart & avoid![shallows, 2];
        }
        let center = self.center();
        for _ in times(rivers.count) {
            let search = vec2(self.tiles(self.random.float(TAPERING, 1.0 - TAPERING)), center.y);
            let sign = if self.random.coin() { 1.0 } else { -1.0 };
            let across = vec2(0, sign * TAPERING);
            let from = (search + across).rotate_around(rivers.angle, center);
            let to = (search - across).rotate_around(rivers.angle, center);
            let Some(start) = self.find_height(from, to, rivers.heights.0, rivers.heights.1, 4) else {
                continue;
            };
            let start = start.round();
            let angle = rivers.angle - sign * self.random.float(rivers.max_angle, 2.0 * PI - rivers.max_angle);
            let end = (center + vec2(self.size(), 0).rotate(angle)).round();
            let made = self.create_area(
                path(start, end, rivers.width, 0.4, self.scale(3, 12), 0.1, TAPERING, 0),
                (level(rivers.bed, 4), mark(rivers.class)),
                constraint.clone() & apart.clone(),
            );
            if !made.is_empty() {
                // Water at the border of the map keeps players apart.
                self.create_area(
                    clump(disk_area(rivers.width / 2.0), 0.95, 0.6, f64::INFINITY).at(end),
                    level(rivers.bed, 3),
                    &constraint,
                );
            }
        }
        if let Some(shallows) = rivers.shallows {
            self.log("Creating shallows in the tributary rivers");
            for z in [0.25, 0.75] {
                self.create_passage(&Passage {
                    start: vec2(0, self.tiles(z)).rotate_around(rivers.angle, center),
                    end: vec2(self.size(), self.tiles(z)).rotate_around(rivers.angle, center),
                    start_width: self.scale(8, 12),
                    end_width: self.scale(8, 12),
                    smooth_width: 2.0,
                    constraint: height(f64::NEG_INFINITY, SHALLOW),
                    start_height: Some(SHALLOW),
                    end_height: Some(SHALLOW),
                    class: Some(shallows),
                    ..Passage::default()
                });
            }
        }
    }

    pub fn create_passage(&self, passage: &Passage) -> Area {
        let ground = |place: Vec2| {
            let last = self.heights_side() as f64 - 1.0;
            self.height(place.round().max(vec2(0, 0)).min(vec2(last, last)))
        };
        let start_height = passage.start_height.unwrap_or_else(|| ground(passage.start));
        let end_height = passage.end_height.unwrap_or_else(|| ground(passage.end));
        let along = passage.end - passage.start;
        let across = along.perpendicular().normalize();
        let step = 1.0 / (2.0 * along.length());
        let constraint = passage.constraint.clone().remembered(self);
        let mut points = Vec::new();
        let mut share = 0.0;
        while share <= 1.0 {
            let middle = passage.start + along * share;
            let half = (passage.start_width + (passage.end_width - passage.start_width) * share) / 2.0;
            let height = start_height + (end_height - start_height) * share;
            for i in times((2.0 * half / 0.5).floor() + 1.0) {
                let aside = -half + i as f64 * 0.5;
                let place = (middle + across * aside).round();
                if !self.is_tile(place) || !constraint.allows(self, place) {
                    continue;
                }
                points.push(place);
                let smooth = passage.smooth_width + aside.abs() - half;
                let new = if smooth > 0.0 {
                    (self.height(place) * smooth + height / smooth) / (smooth + 1.0 / smooth)
                } else {
                    height
                };
                self.set_height(place, new);
                if let Some(class) = passage.class {
                    self.mark(class, place);
                }
                let edge = passage.edge_terrain.filter(|_| smooth > 0.0);
                if let Some(terrain) = edge.or(passage.terrain) {
                    self.cover(place, terrain);
                }
            }
            share += step;
        }
        Area::new(points)
    }

    /// First place on the way to the end with a height in the given range, moved on by some tiles.
    pub fn find_height(&self, start: Vec2, end: Vec2, min: impl Number, max: impl Number, offset: impl Number) -> Option<Vec2> {
        let way = end - start;
        let step = way.normalize();
        times(way.length()).map(|i| start + step * i as f64).find_map(|place| {
            let tile = place.round();
            let fits = self.has_height(tile) && (min.number()..=max.number()).contains(&self.height(tile));
            fits.then(|| place + step * offset.number())
        })
    }
}
