//! Ready-made parts of landscapes in several sizes and amounts, for maps that are different every time.
use crate::area::Area;
use crate::base::{Animals, Base, Berries, City, Decoration, Defence, Mines, Trees};
use crate::biome::Biome;
use crate::class::TileClass;
use crate::constraint::{ANYWHERE, Constraint, border, in_areas, near, next_to_areas, slope};
use crate::group::{Item, group, item};
use crate::map::RandomMap;
use crate::painter::{cover, layered, level, mark, raise, smooth};
use crate::placer::{CenteredPlacer, Everywhere, chain};
use crate::players::Placement;
use crate::terrain::{Name, Terrain, grown};
use crate::vector::{Number, Vec2, bounding_box, distance_from_line, times, vec2};
use crate::{avoid, stay, terrains};
use std::f64::consts::PI;

/// Factors for the size of things.
pub mod size {
    pub const TINY: f64 = 0.5;
    pub const SMALL: f64 = 0.75;
    pub const NORMAL: f64 = 1.0;
    pub const BIG: f64 = 1.25;
    pub const HUGE: f64 = 1.5;
    pub const ALL: &[f64] = &[TINY, SMALL, NORMAL, BIG, HUGE];
}

/// How different things of the same kind are.
pub mod mix {
    pub const SAME: f64 = 0.0;
    pub const SIMILAR: f64 = 0.1;
    pub const NORMAL: f64 = 0.25;
    pub const VARIED: f64 = 0.5;
    pub const UNIQUE: f64 = 0.75;
    pub const ALL: &[f64] = &[SAME, SIMILAR, NORMAL, VARIED, UNIQUE];
}

/// Factors for the number of things.
pub mod amount {
    pub const SCARCE: f64 = 0.2;
    pub const FEW: f64 = 0.5;
    pub const NORMAL: f64 = 1.0;
    pub const MANY: f64 = 1.75;
    pub const TONS: f64 = 3.0;
    pub const ALL: &[f64] = &[SCARCE, FEW, NORMAL, MANY, TONS];
    /// At least the normal amount.
    pub const PLENTY: &[f64] = &[NORMAL, MANY, TONS];
}

/// What tiles are used for.
#[derive(Clone, Copy)]
pub struct Classes {
    pub animals: TileClass,
    pub base_resource: TileClass,
    pub berries: TileClass,
    pub bluff: TileClass,
    /// Too close to other things for bluffs.
    pub bluff_ignore: TileClass,
    pub dirt: TileClass,
    pub fish: TileClass,
    pub food: TileClass,
    pub forest: TileClass,
    pub hill: TileClass,
    pub land: TileClass,
    pub metal: TileClass,
    pub mountain: TileClass,
    pub plateau: TileClass,
    pub player: TileClass,
    pub prop: TileClass,
    pub ramp: TileClass,
    pub rock: TileClass,
    pub settlement: TileClass,
    pub spine: TileClass,
    pub valley: TileClass,
    pub water: TileClass,
}

/// How a part of the landscape should be this time.
#[derive(Clone, Copy)]
pub struct Style {
    size: f64,
    deviation: f64,
    amount: f64,
    base_height: f64,
}

type Part = fn(&Scenery, &Constraint, Style);

/// A part of the landscape together with the choices for it.
#[derive(Clone)]
pub struct Element {
    part: Part,
    constraint: Constraint,
    sizes: Vec<f64>,
    mixes: Vec<f64>,
    amounts: Vec<f64>,
    base_height: f64,
}

/// `part` in one of the sizes, mixes and amounts wherever the constraint allows it.
pub fn element(part: Part, constraint: impl Into<Constraint>, sizes: &[f64], mixes: &[f64], amounts: &[f64]) -> Element {
    Element {
        part,
        constraint: constraint.into(),
        sizes: sizes.into(),
        mixes: mixes.into(),
        amounts: amounts.into(),
        base_height: 0.0,
    }
}

impl Element {
    /// Height of the ground around.
    pub fn on_height(self, height: impl Number) -> Self {
        Self {
            base_height: height.number(),
            ..self
        }
    }
}

/// Measures of hills, lakes and the like for the normal size of maps.
struct Elevation {
    class: TileClass,
    terrains: [Terrain; 2],
    count: f64,
    radius: (f64, f64),
    circles: f64,
    height: (f64, f64),
    steepness: f64,
}

/// One side of a bluff.
#[derive(Clone, Copy)]
struct Line {
    start: Vec2,
    end: Vec2,
}

impl Line {
    fn middle(self) -> Vec2 {
        Vec2::average(&[self.start, self.end])
    }
}

/// Makes the parts of a landscape.
pub struct Scenery<'a> {
    pub map: &'a RandomMap<'a>,
    pub biome: Biome,
    pub classes: Classes,
}

impl<'a> Scenery<'a> {
    pub fn new(map: &'a RandomMap<'a>, biome: Biome) -> Self {
        let class = || map.new_class();
        let classes = Classes {
            animals: class(),
            base_resource: class(),
            berries: class(),
            bluff: class(),
            bluff_ignore: class(),
            dirt: class(),
            fish: class(),
            food: class(),
            forest: class(),
            hill: class(),
            land: class(),
            metal: class(),
            mountain: class(),
            plateau: class(),
            player: class(),
            prop: class(),
            ramp: class(),
            rock: class(),
            settlement: class(),
            spine: class(),
            valley: class(),
            water: class(),
        };
        Self { map, biome, classes }
    }

    pub fn add(&self, elements: &[Element]) {
        for element in elements {
            let style = Style {
                size: *self.map.random.pick(&element.sizes),
                deviation: *self.map.random.pick(&element.mixes),
                amount: *self.map.random.pick(&element.amounts),
                base_height: element.base_height,
            };
            (element.part)(self, &element.constraint, style);
        }
    }

    /// The same elements in any order.
    pub fn add_shuffled(&self, elements: &[Element]) {
        self.add(&self.map.random.shuffled(elements));
    }

    /// Bases for all players with a bit of everything around them.
    pub fn place_bases(&self, players: &Placement, defence: Defence) {
        self.map.log("Creating bases");
        for (player, position) in players.ids.iter().zip(&players.positions) {
            self.place_base(*player, *position, defence);
        }
    }

    pub fn place_base(&self, player: usize, position: Vec2, defence: Defence) {
        let (biome, c) = (&self.biome, self.classes);
        let trees = if biome.id == "generic/savanna" { 5 } else { 15 };
        self.map.place_base(
            player,
            position,
            &Base {
                constraint: avoid![c.water, 0, c.mountain, 0],
                defence: if self.map.size() > 192.0 { defence } else { Defence::None },
                city: Some(City::new(biome.road_wild, biome.road).with(mark(c.player))),
                animals: Some(Animals::new(biome.starting_animal)),
                berries: Some(Berries::new(biome.fruit_bush)),
                mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
                trees: Some(Trees::new(biome.tree1, trees)),
                decoration: Some(Decoration::new(biome.grass_short)),
                ..Base::new(c.player, c.base_resource)
            },
        );
    }

    /// Keeps bluffs away from the players, with an irregular border around every base.
    pub fn keep_bluffs_off(&self, places: &[Vec2], radius: f64) {
        let map = self.map;
        for place in places {
            map.create_area(
                chain(3, 6, map.scale(25, 60), f64::INFINITY).within(radius).at(*place),
                mark(self.classes.bluff_ignore),
                ANYWHERE,
            );
        }
        map.create_area(Everywhere, mark(self.classes.bluff_ignore), near(self.classes.base_resource, 5));
    }

    /// Ways up to bluffs, which could enclose bases otherwise.
    pub fn create_bluff_passages(&self, places: &[Vec2], class: Option<TileClass>) {
        let map = self.map;
        map.log("Creating passages towards the center");
        for place in places {
            for _ in 0..80 {
                let angle = place.angle_to(map.center()) + map.random.float(-1, 1) * PI / 2.0;
                let away = |distance: f64| (*place + vec2(map.base_radius() * distance, 0).rotate(angle).perpendicular()).round();
                let start = away(0.7);
                let end = away(map.random.float(1.7, 2));
                if map.is_marked(self.classes.forest, end) || !stay![self.classes.bluff, 12].allows(map, end) {
                    continue;
                }
                if (map.height(end) - map.height(start)) / start.distance_to(end) > 1.5 {
                    continue;
                }
                let area = map.create_passage(&crate::landscape::Passage {
                    start,
                    end,
                    start_width: map.scale(10, 20),
                    end_width: map.scale(10, 14),
                    smooth_width: 3.0,
                    terrain: Some(self.biome.main_terrain),
                    class,
                    ..Default::default()
                });
                area.points().iter().for_each(|p| map.clear_grown(*p));
                self.paint_cliffs(&[area]);
                break;
            }
        }
    }

    fn paint_cliffs(&self, areas: &[Area]) {
        self.map
            .create_area(Everywhere, cover(self.biome.cliff), in_areas(areas) & slope(2, f64::INFINITY));
    }

    /// The size with a random deviation.
    fn vary(&self, style: Style) -> f64 {
        style.size + self.map.random.float(-1, 1) * style.size.min(style.deviation)
    }

    /// The first of the choices that names the biome, or else the default.
    fn terrain_for(&self, default: Terrain, choices: &[(&str, Terrain)]) -> Terrain {
        choices
            .iter()
            .find(|(id, _)| *id == self.biome.id)
            .map_or(default, |(_, terrain)| *terrain)
    }

    fn create_elevation(&self, constraint: &Constraint, style: Style, elevation: &Elevation) {
        let map = self.map;
        for _ in times(style.amount * elevation.count) {
            let height = map.random.below(elevation.height.0, elevation.height.1);
            let slope = (height / elevation.steepness).floor();
            let factor = self.vary(style);
            let radius = (elevation.radius.1 * factor).floor().min(elevation.radius.1);
            let circles = (elevation.circles * factor).floor();
            let slope = (slope * factor).floor().abs().max(1.0);
            let height = (height * factor).floor().min(elevation.height.1).max(elevation.height.0);
            let shape = if elevation.class == self.classes.water {
                level(height, slope)
            } else {
                raise(height, slope)
            };
            map.create_areas(
                chain(radius.max(elevation.radius.0), radius, circles, 0.5),
                (layered(elevation.terrains, &[slope]), shape, mark(elevation.class)),
                constraint,
                1,
            );
        }
    }

    fn scatter(&self, items: Vec<Item>, constraint: &Constraint, class: Option<TileClass>, tries: impl Number) {
        let things = group(items);
        self.map.scatter(
            &if let Some(class) = class { things.marking(class) } else { things },
            constraint,
            tries,
        );
    }

    /// How many groups of decoration there are of every kind.
    fn decoration_counts(&self, plants: f64) -> [f64; 5] {
        let map = self.map;
        let plants = plants * map.scale(13, 200);
        [map.scale(16, 262), map.scale(8, 131), plants, plants, plants]
    }
}

/// Large hills with a flat side to climb them, covered with forests, mines and animals.
pub fn bluffs(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating bluffs");
    let contrast = s.terrain_for(
        s.biome.tier2_terrain,
        &[("generic/india", s.biome.dirt), ("generic/autumn", s.biome.tier3_terrain)],
    );
    for _ in times(style.amount * 15.0) {
        s.create_bluff(constraint, style, contrast);
    }
    s.fill_bluffs();
}

impl Scenery<'_> {
    fn create_bluff(&self, constraint: &Constraint, style: Style, contrast: Terrain) {
        const HEIGHT: f64 = 30.0;
        /// Share of the length at its foot that is as low as the ground.
        const MARGIN: f64 = 0.08;
        let (map, main) = (self.map, self.biome.main_terrain);
        let factor = self.vary(style);
        let bluff = map.create_areas(chain(5.0 * factor, 7.0 * factor, 100.0 * factor, 0.5), (), constraint, 1);
        let Some(area) = bluff.first().filter(|a| !a.is_empty()) else {
            return;
        };
        let first = map.random.whole(0, 3) as usize;
        let sides = (first..first + 4).find_map(|angle| {
            let lines = (self.free_line(area, angle % 4)?, self.free_line(area, (angle + 2) % 4)?);
            self.is_climbable(area, lines.1).then_some(lines)
        });
        let Some((top, foot)) = sides else { return };
        map.create_area(
            Everywhere,
            (
                layered(terrains![main, contrast], &[5.0]),
                raise(HEIGHT * factor, 2),
                mark(self.classes.bluff),
            ),
            in_areas(&bluff),
        );
        let length = (1.0 - MARGIN) * top.middle().distance_to(foot.middle());
        for point in area.points() {
            let distance = distance_from_line(top.start, top.end, *point).abs();
            map.set_height(
                *point,
                (map.height(*point) * (1.0 - distance / length) - 2.0).max(style.base_height),
            );
        }
        map.create_area(Everywhere, (smooth(1, 1.0, 1), cover(main)), next_to_areas(&bluff));
        self.paint_cliffs(&bluff);
        map.create_area(Everywhere, mark(self.classes.bluff_ignore), near(self.classes.bluff, 8));
    }

    /// Whether the bluff is in one piece without the border of the map and reaches it nowhere at its low side.
    fn is_climbable(&self, bluff: &Area, foot: Line) -> bool {
        let map = self.map;
        if !map.is_passable(foot.start) && !map.is_passable(foot.end) {
            return false;
        }
        let (min, max) = bounding_box(bluff.points());
        let count = |length: f64| times(length + 1.0).map(|i| i as f64);
        // Every line of tiles has to have at least two of them until the bluff ends.
        let in_one_piece = |lines: f64, tiles: f64, tile: &dyn Fn(f64, f64) -> (Vec2, Vec2)| {
            let (mut inside, mut behind) = (false, false);
            for line in count(lines) {
                let usable = |i: &f64| {
                    let (own, checked) = tile(line, *i);
                    bluff.contains(own) && map.is_passable(checked)
                };
                let found = count(tiles).filter(usable).count();
                if behind && found > 0 {
                    return false;
                }
                inside |= found > 0;
                behind |= inside && found < 2;
            }
            true
        };
        let extent = max - min;
        in_one_piece(extent.x, extent.y, &|x, y| (min + vec2(x, y), min + vec2(x, y)))
            // The original looks at the wrong place here, which makes some bluffs near the upper corner impossible.
            && in_one_piece(extent.y, extent.x, &|y, x| (min + vec2(x, y), min + vec2(x, y) + min))
    }

    /// The last diagonal line at one side of the bluff that does not touch it: 0 is in the north-west, 1 in the north-east and so on.
    fn free_line(&self, bluff: &Area, side: usize) -> Option<Line> {
        let (min, max) = bounding_box(bluff.points());
        let (step, y) = [
            (vec2(-1, -1), max.y),
            (vec2(1, -1), max.y),
            (vec2(1, 1), min.y),
            (vec2(-1, 1), min.y),
        ][side];
        let mut free = None;
        for x in times(max.x - min.x + 1.0).map(|i| min.x + i as f64) {
            let start = vec2(x, y);
            let mut end = start;
            let inside = |p: Vec2| p.x >= min.x && p.x <= max.x && p.y >= min.y && p.y <= max.y;
            let mut touches = false;
            while inside(end) && !touches {
                touches = bluff.contains(end) && self.map.is_passable(end);
                if !touches {
                    end += step;
                }
            }
            if !touches {
                free = Some(Line { start, end: end - step });
            }
            if touches == matches!(side, 0 | 3) {
                break;
            }
        }
        free
    }

    fn fill_bluffs(&self) {
        let c = self.classes;
        let normal = [&[size::NORMAL][..], &[mix::NORMAL], &[amount::NORMAL]];
        let few = [&[size::NORMAL][..], &[mix::NORMAL], &[amount::SCARCE]];
        let same = [&[size::NORMAL][..], &[mix::SAME], &[amount::NORMAL]];
        let plenty = [size::ALL, mix::ALL, amount::PLENTY];
        let on_bluff = |part: Part, constraint: Constraint, distance: i32, [sizes, mixes, amounts]: [&[f64]; 3]| {
            element(part, constraint & stay![c.bluff, distance], sizes, mixes, amounts)
        };
        self.add(&[
            on_bluff(
                hills,
                avoid![c.hill, 3, c.player, 20, c.valley, 2, c.water, 2],
                3,
                [size::ALL, mix::ALL, amount::ALL],
            ),
            on_bluff(
                patches,
                avoid![c.dirt, 5, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3],
                5,
                normal,
            ),
            on_bluff(plants, avoid![c.forest, 2, c.player, 12, c.water, 3], 5, normal),
            on_bluff(
                props,
                avoid![c.forest, 2, c.player, 12, c.prop, 40, c.water, 3] & stay![c.mountain, 7],
                7,
                few,
            ),
        ]);
        self.add_shuffled(&[
            on_bluff(
                forests,
                avoid![
                    c.berries, 5, c.forest, 18, c.metal, 5, c.mountain, 5, c.player, 20, c.rock, 5, c.water, 2
                ],
                6,
                plenty,
            ),
            on_bluff(
                metal,
                avoid![
                    c.berries, 5, c.forest, 5, c.mountain, 2, c.player, 50, c.rock, 15, c.metal, 40, c.water, 3
                ],
                6,
                same,
            ),
            on_bluff(
                stone,
                avoid![
                    c.berries, 5, c.forest, 5, c.mountain, 2, c.player, 50, c.rock, 40, c.metal, 15, c.water, 3
                ],
                6,
                same,
            ),
        ]);
        let savanna = [&[size::BIG][..], &[mix::VARIED], &[amount::TONS]];
        self.add_shuffled(&[
            on_bluff(
                straggler_trees,
                avoid![
                    c.berries, 5, c.forest, 10, c.metal, 5, c.mountain, 1, c.player, 12, c.rock, 5, c.water, 5
                ],
                6,
                if self.biome.id == "generic/savanna" { savanna } else { plenty },
            ),
            on_bluff(
                game,
                avoid![
                    c.animals, 20, c.forest, 5, c.mountain, 1, c.player, 20, c.rock, 5, c.metal, 5, c.water, 3
                ],
                6,
                plenty,
            ),
            on_bluff(
                fruits,
                avoid![
                    c.berries, 50, c.forest, 5, c.metal, 10, c.mountain, 2, c.player, 20, c.rock, 10, c.water, 3
                ],
                6,
                plenty,
            ),
        ]);
    }
}

/// Grass, rocks and bushes.
pub fn plants(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating decoration");
    let (biome, f) = (&s.biome, s.vary(style));
    let things = [
        vec![item(biome.rock_medium, f, 3.0 * f, 0, f)],
        vec![
            item(biome.rock_large, f, 2.0 * f, 0, f),
            item(biome.rock_medium, f, 3.0 * f, 0, 2.0 * f),
        ],
        vec![item(biome.grass_short, f, 2.0 * f, 0, f)],
        vec![
            item(biome.grass, 2.0 * f, 4.0 * f, 0, 1.8 * f),
            item(biome.grass_short, 3.0 * f, 6.0 * f, 1.2 * f, 2.5 * f),
        ],
        vec![
            item(biome.bush_medium, f, 2.0 * f, 0, 2.0 * f),
            item(biome.bush_small, 2.0 * f, 4.0 * f, 0, 2.0 * f),
        ],
    ];
    let counts = s.decoration_counts(if biome.id == "generic/india" { 8.0 } else { 1.0 });
    for (items, count) in things.into_iter().zip(counts) {
        s.scatter(items, constraint, None, (count * style.amount).floor());
    }
}

/// Rolling hills.
pub fn hills(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating hills");
    let elevation = Elevation {
        class: s.classes.hill,
        terrains: [s.biome.main_terrain; 2],
        count: 8.0,
        radius: (5.0, 8.0),
        circles: 20.0,
        height: (6.0, 12.0),
        steepness: 1.5,
    };
    s.create_elevation(constraint, style, &elevation);
    s.map.create_area(Everywhere, mark(s.classes.bluff_ignore), near(s.classes.hill, 6));
}

/// Lakes with fish.
pub fn lakes(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating lakes");
    let (map, biome, c) = (s.map, &s.biome, s.classes);
    let ground = s.terrain_for(
        biome.water,
        &[
            ("generic/temperate", biome.dirt),
            ("generic/india", biome.dirt),
            ("generic/aegean", biome.tier2_terrain),
            ("generic/autumn", biome.shore),
        ],
    );
    let elevation = Elevation {
        class: c.water,
        terrains: [ground; 2],
        count: 6.0,
        radius: (7.0, 9.0),
        circles: 70.0,
        height: (-15.0, -2.0),
        steepness: 1.5,
    };
    s.create_elevation(constraint, style, &elevation);
    let away = avoid![c.fish, 12, c.hill, 8, c.mountain, 8, c.player, 8];
    s.add(&[element(fish, away & stay![c.water, 7], size::ALL, mix::ALL, amount::PLENTY)]);
    let rocks = item(biome.rock_medium, 1, 3, 1, 3);
    let shore = |distance: i32| stay![c.water, distance] & border(c.water, 4, 3);
    map.scatter(&group([rocks.clone()]).marking(c.dirt), shore(1), 1000);
    map.scatter(&group([item(biome.reeds, 10, 15, 1, 3), rocks]).marking(c.dirt), shore(2), 1000);
}

/// Patches of other grass and dirt.
pub fn patches(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating layered patches");
    let (map, biome) = (s.map, &s.biome);
    let max_radius = map.scale(3, 5).floor();
    let count = style.amount * map.scale(15, 45);
    let terrains = terrains![
        [biome.main_terrain, biome.tier1_terrain],
        [biome.tier1_terrain, biome.tier2_terrain],
        [biome.tier2_terrain, biome.tier3_terrain],
        [biome.tier4_terrain]
    ];
    for circles in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        let factor = s.vary(style);
        map.create_areas(
            chain(factor.floor(), (max_radius * factor).floor(), (circles * factor).floor(), 0.5),
            (layered(terrains, &[1.0, 1.0]), mark(s.classes.dirt)),
            constraint,
            count * factor,
        );
    }
}

/// Steep mountains.
pub fn mountains(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating mountains");
    let elevation = Elevation {
        class: s.classes.mountain,
        terrains: [s.biome.cliff, s.biome.hill],
        count: 8.0,
        radius: (2.0, 4.0),
        circles: 100.0,
        height: (100.0, 120.0),
        steepness: 4.0,
    };
    s.create_elevation(constraint, style, &elevation);
}

/// High plains with small hills on them.
pub fn plateaus(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating plateaus");
    let (map, biome, c) = (s.map, &s.biome, s.classes);
    let ground = s.terrain_for(
        biome.dirt,
        &[
            ("generic/arctic", biome.tier1_terrain),
            ("generic/alpine", biome.tier2_terrain),
            ("generic/savanna", biome.tier2_terrain),
            ("generic/autumn", biome.tier4_terrain),
        ],
    );
    let elevation = Elevation {
        class: c.plateau,
        terrains: [biome.cliff, ground],
        count: 15.0,
        radius: (2.0, 4.0),
        circles: 200.0,
        height: (20.0, 30.0),
        steepness: 8.0,
    };
    s.create_elevation(constraint, style, &elevation);
    for _ in 0..40 {
        let height = map.random.whole(4, 18);
        map.create_areas(
            chain(3, 15, 1, 0.5),
            (layered([ground, ground], &[3.0]), raise(height, height - 2.0), mark(c.hill)),
            avoid![c.hill, 7] & stay![c.plateau, 7],
            1,
        );
    }
    let inside = stay![c.plateau, 8];
    s.add(&[
        element(
            plants,
            avoid![c.dirt, 15, c.forest, 2, c.player, 12, c.water, 3] & inside.clone(),
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::TONS],
        ),
        element(
            props,
            avoid![c.forest, 2, c.player, 12, c.prop, 40, c.water, 3] & inside,
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::SCARCE],
        ),
    ]);
}

/// Things that people have left behind and dead trees.
pub fn props(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating rare actors");
    let f = s.vary(style);
    let things = [
        vec![item("actor|props/special/eyecandy/skeleton.xml", f, 5.0 * f, 0, 3.0 * f + 2.0)],
        vec![
            item("actor|props/special/eyecandy/barrels_buried.xml", f, 2.0 * f, 2, 3.0 * f + 2.0),
            item("actor|props/special/eyecandy/handcart_1_broken.xml", 0, f, 5, 2.5 * f + 5.0),
            item("actor|props/special/eyecandy/crate_a.xml", f, 2.0 * f, 2, 2.0 * f + 2.0),
            item("actor|props/special/eyecandy/well_1_c.xml", 0, 1, 2, 2.0 * f + 2.0),
        ],
    ];
    let counts = s.decoration_counts(1.0);
    for (items, count) in things.into_iter().zip(counts) {
        s.scatter(items, constraint, None, (count * style.amount).floor());
    }
    let trees = item(s.biome.dead_tree, 5.0 * f, 30.0 * f, 2, 3.0 * f + 10.0);
    s.scatter(vec![trees], constraint, None, counts[0] * 5.0 * style.amount);
}

/// Valleys, if the ground is high enough.
pub fn valleys(s: &Scenery, constraint: &Constraint, style: Style) {
    if style.base_height < 6.0 {
        return;
    }
    s.map.log("Creating valleys");
    let biome = &s.biome;
    let slope = s.terrain_for(
        biome.tier1_terrain,
        &[
            ("generic/sahara", biome.tier3_terrain),
            ("generic/aegean", biome.tier2_terrain),
            ("generic/india", biome.dirt),
        ],
    );
    let floor = s.terrain_for(
        biome.tier4_terrain,
        &[
            ("generic/sahara", biome.dirt),
            ("generic/aegean", biome.dirt),
            ("generic/alpine", biome.tier2_terrain),
            ("generic/savanna", biome.tier2_terrain),
            ("generic/autumn", biome.tier3_terrain),
        ],
    );
    let lowest = (-style.base_height).max(1.0 - style.base_height / (style.size * (style.deviation + 1.0)));
    let elevation = Elevation {
        class: s.classes.valley,
        terrains: [slope, floor],
        count: 8.0,
        radius: (5.0, 8.0),
        circles: 30.0,
        height: (lowest, -2.0),
        steepness: 4.0,
    };
    s.create_elevation(constraint, style, &elevation);
}

/// Animals to hunt.
pub fn game(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating animals");
    let f = s.vary(style);
    let herds = [
        item(s.biome.main_huntable_animal, 5.0 * f, 7.0 * f, 0, 4.0 * f),
        item(s.biome.secondary_huntable_animal, 2.0 * f, 3.0 * f, 0, 2.0 * f),
    ];
    for herd in herds {
        s.scatter(vec![herd], constraint, Some(s.classes.animals), (30.0 * style.amount).floor());
    }
}

pub fn fruits(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating berries");
    let f = s.vary(style);
    let bushes = vec![item(s.biome.fruit_bush, 5.0 * f, 5.0 * f, 0, 3.0 * f)];
    s.scatter(bushes, constraint, Some(s.classes.berries), (50.0 * style.amount).floor());
}

pub fn fish(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating fish");
    let f = s.vary(style);
    let shoals = [
        item(s.biome.fish, f, 2.0 * f, 0, 2.0 * f),
        item(s.biome.fish, 2.0 * f, 4.0 * f, 10.0 * f, 20.0 * f),
    ];
    for shoal in shoals {
        s.scatter(vec![shoal], constraint, Some(s.classes.fish), (40.0 * style.amount).floor());
    }
}

/// Four kinds of forests. The savanna has none.
pub fn forests(s: &Scenery, constraint: &Constraint, style: Style) {
    let biome = &s.biome;
    if biome.id == "generic/savanna" {
        return;
    }
    s.map.log("Creating forests");
    let (floor1, floor2) = (biome.forest_floor1, biome.forest_floor2);
    let with_trees = |floor: Name, trees: [Name; 2]| Terrain::from(terrains![grown(floor, trees[0]), grown(floor, trees[1]), floor]);
    let trees = [
        with_trees(floor2, [biome.tree1, biome.tree2]),
        with_trees(floor1, [biome.tree4, biome.tree5]),
    ];
    let kinds = [
        (floor2, floor2, trees[0]),
        (floor2, floor1, trees[1]),
        (floor1, floor2, trees[0]),
        (floor1, floor1, trees[1]),
    ];
    for (outer, inner, trees) in kinds {
        let factor = s.vary(style);
        s.map.create_areas(
            chain(1, (s.map.scale(3, 5) * factor).floor(), (50.0 * factor).floor(), 0.5),
            (
                layered(
                    terrains![terrains![outer, biome.main_terrain, trees], terrains![inner, trees]],
                    &[2.0],
                ),
                mark(s.classes.forest),
            ),
            constraint,
            10.0 * style.amount,
        );
    }
}

pub fn metal(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating metal mines");
    let f = s.vary(style);
    s.scatter(
        vec![item(s.biome.metal_large, f, f, 0, 4.0 * f)],
        constraint,
        Some(s.classes.metal),
        1.0 + 20.0 * style.amount,
    );
}

pub fn small_metal(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating small metal mines");
    let f = s.vary(style);
    let mine = vec![item(s.biome.metal_small, 2.0 * f, 5.0 * f, f, 3.0 * f)];
    s.scatter(mine, constraint, Some(s.classes.metal), 1.0 + 20.0 * style.amount);
}

/// Large mines with small ones around them and small ones alone.
pub fn stone(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating stone mines");
    let (biome, f) = (&s.biome, s.vary(style));
    let mines = [
        vec![
            item(biome.stone_small, 0, 2.0 * f, 0, 4.0 * f),
            item(biome.stone_large, f, f, 0, 4.0 * f),
        ],
        vec![item(biome.stone_small, 2.0 * f, 5.0 * f, f, 3.0 * f)],
    ];
    for mine in mines {
        s.scatter(mine, constraint, Some(s.classes.rock), 1.0 + 20.0 * style.amount);
    }
}

/// Single trees; there are more of them with many players and in the savanna.
pub fn straggler_trees(s: &Scenery, constraint: &Constraint, style: Style) {
    s.map.log("Creating straggler trees");
    let biome = &s.biome;
    let savanna = biome.id == "generic/savanna";
    let (size, amount) = if savanna {
        (style.size.max(1.0), style.amount.max(2.0))
    } else {
        (style.size, style.amount)
    };
    let trees = [biome.tree1, biome.tree2, biome.tree3, biome.tree4];
    let bonus = ((s.map.player_count() as f64 - 3.0) / 2.0).max(1.0);
    let f = s.vary(Style { size, ..style });
    let all = 40.0 * bonus * amount;
    let count = (all / trees.len() as f64).floor() * amount;
    let (mut min, max, nearest, farthest) = if savanna {
        (3.0 * f, 5.0 * f, 2.0 * f + 1.0, 3.0 * f + 2.0)
    } else {
        (f, 4.0 * f, f, 5.0 * f)
    };
    for (i, tree) in trees.into_iter().enumerate() {
        // Fruit trees stand alone.
        let max = if i == 2 && matches!(biome.id, "generic/sahara" | "generic/aegean") {
            1.0
        } else {
            max
        };
        min = min.min(max);
        s.scatter(
            vec![item(tree, min, max, nearest, farthest)],
            constraint,
            Some(s.classes.forest),
            count,
        );
    }
}

/// What the bases of such maps have at the places that players are put in.
pub fn usual_defence(map: &RandomMap) -> Defence {
    if matches!(map.settings.player_placement, "groupedLines" | "stronghold") {
        Defence::None
    } else {
        Defence::Walls
    }
}
