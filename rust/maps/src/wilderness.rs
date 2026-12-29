//! Places in the wilderness: decorated mines, groves, camps and farms with fences, and ground that depends on height and slope.
use crate::constraint::{ANYWHERE, Constraint};
use crate::map::RandomMap;
use crate::painter::cover;
use crate::placer::{CenteredPlacer, clump};
use crate::terrain::{Name, Terrain};
use crate::vector::{Vec2, around, vec2};
use crate::walls::{WallStyle, piece};
use std::f64::consts::PI;

/// Textures of which every tile gets one, and objects that some tiles get.
pub struct Ground {
    textures: Vec<Name>,
    objects: Vec<Name>,
    /// Share of the tiles with an object.
    density: f64,
}

pub fn ground(textures: impl Into<Vec<Name>>, objects: impl Into<Vec<Name>>, density: f64) -> Ground {
    Ground {
        textures: textures.into(),
        objects: objects.into(),
        density,
    }
}

/// What lies at a range of heights.
pub struct Layer {
    /// The next layer begins above this height.
    pub highest: f64,
    pub flat: Ground,
    pub steep: Ground,
}

/// A fence around animals with a farmstead at its entrance.
pub struct Farm {
    style: WallStyle,
}

const FARMS: [&[&str]; 5] = [
    &[
        "food_bin", "farmstead", "bench", "turn_0.25", "animal", "turn_0.25", "fence", "turn_0.25", "animal", "turn_0.25", "fence",
        "turn_0.25", "animal", "turn_0.25", "fence",
    ],
    &[
        "food_bin", "farmstead", "fence", "turn_0.25", "animal", "turn_0.25", "fence", "turn_0.25", "animal", "turn_0.25", "bench",
        "animal", "fence", "turn_0.25", "animal", "turn_0.25", "fence",
    ],
    &[
        "food_bin", "farmstead", "turn_0.5", "bench", "turn_-0.5", "fence_short", "turn_0.25", "animal", "turn_0.25", "fence", "turn_0.25",
        "animal", "turn_0.25", "fence", "turn_0.25", "animal", "turn_0.25", "fence_short", "animal", "fence",
    ],
    &[
        "food_bin", "farmstead", "turn_0.5", "fence_short", "turn_-0.5", "bench", "turn_0.25", "animal", "turn_0.25", "fence", "turn_0.25",
        "animal", "turn_0.25", "fence", "turn_0.25", "animal", "turn_0.25", "fence_short", "animal", "fence",
    ],
    &[
        "food_bin", "farmstead", "fence", "turn_0.25", "animal", "turn_0.25", "bench", "animal", "fence", "turn_0.25", "animal",
        "turn_0.25", "fence_short", "animal", "fence", "turn_0.25", "animal", "turn_0.25", "fence_short", "animal", "fence",
    ],
];

impl Farm {
    pub fn new(map: &RandomMap, farmstead: Name, animal: Name) -> Self {
        Self {
            style: WallStyle::new(
                0.0,
                [
                    ("fence", map.wall_piece("structures/fence_long")),
                    ("fence_short", map.wall_piece("structures/fence_short")),
                    ("bench", piece("structures/bench", PI / 2.0, 1.5, 0)),
                    ("food_bin", piece("gaia/treasure/food_bin", PI / 2.0, 1.5, 0)),
                    ("animal", piece(animal, 0.0, 0, 0.75)),
                    ("farmstead", piece(farmstead, PI, 0, -3)),
                ],
            ),
        }
    }
}

/// What stands at places in the wilderness.
pub struct Wilderness {
    pub mine_decoration: Vec<Name>,
    pub grove_centers: Vec<Name>,
    pub trees: Vec<Name>,
    /// Between the trees.
    pub undergrowth: Vec<Name>,
    pub grove_ground: Terrain,
    /// Around the campfire.
    pub camp: Vec<Name>,
    pub farm: Farm,
}

/// First resources of a player.
pub struct FirstResources {
    pub stone: Name,
    pub stone_distance: f64,
    pub metal: Name,
    pub metal_distance: f64,
    pub food: Vec<Name>,
    /// Nearest and farthest tree or food.
    pub distance: (f64, f64),
}

impl RandomMap<'_> {
    fn place_any(&self, templates: &[Name], position: Vec2) {
        self.place(self.random.pick(templates), 0, position, self.random.angle());
    }

    /// Mine in the middle of rocks and bushes.
    pub fn place_wild_mine(&self, wilderness: &Wilderness, place: Vec2, mine: Name) {
        self.place(mine, 0, place, self.random.angle());
        let count = self.random.whole(11, 23);
        for i in 0..count as usize {
            let decoration = *self.random.pick(&wilderness.mine_decoration);
            let distance = self.random.float(2, 5);
            let angle = 2.0 * PI / count * self.random.float(i, i + 1);
            self.place(decoration, 0, around(place, distance, angle), self.random.angle());
        }
    }

    /// One tree or a plant below them.
    fn place_tree(&self, wilderness: &Wilderness, place: Vec2, is_tree: bool) {
        self.place_any(if is_tree { &wilderness.trees } else { &wilderness.undergrowth }, place);
        self.create_area(clump(5, 1, 1, f64::INFINITY).at(place), cover(wilderness.grove_ground), ANYWHERE);
    }

    pub fn place_grove(&self, wilderness: &Wilderness, place: Vec2) {
        self.place_any(&wilderness.grove_centers, place);
        let count = self.random.whole(20, 30);
        for i in 0..count as usize {
            let angle = 2.0 * PI / count * self.random.float(i, i + 1);
            self.place_tree(wilderness, around(place, self.random.float(2, 5), angle), i % 3 != 0);
        }
    }

    /// A campfire with treasures and guards.
    pub fn place_camp(&self, wilderness: &Wilderness, place: Vec2) {
        self.place("actor|props/special/eyecandy/campfire.xml", 0, place, self.random.angle());
        let count = self.random.whole(5, 11);
        for i in 0..count as usize {
            let angle = 2.0 * PI / count * self.random.float(i, i + 1);
            let distance = self.random.float(1, 3);
            self.place_any(&wilderness.camp, around(place, distance, angle));
        }
    }

    /// One of a few forms of farms, also with everything in reverse order.
    pub fn place_farm(&self, wilderness: &Wilderness, place: Vec2) {
        let number = self.random.below(0, 2 * FARMS.len()) as usize;
        let mut fence = FARMS[number % FARMS.len()].to_vec();
        if number >= FARMS.len() {
            fence.reverse();
        }
        self.walls(&wilderness.farm.style).fortress(place, &fence, self.random.angle());
    }

    /// Stone, wood, metal and food, each in a part of a circle around a player.
    pub fn place_first_resources(&self, wilderness: &Wilderness, resources: &FirstResources, center: Vec2) {
        const TREES: usize = 80;
        const FOOD: usize = 15;
        const PART: f64 = 4.0 / 9.0 * PI;
        let distance = || self.random.float(resources.distance.0, resources.distance.1);
        let mut angle = self.random.angle();

        let mine_angle = angle + self.random.float(PART / 4.0, 3.0 * PART / 4.0);
        self.place_wild_mine(wilderness, around(center, resources.stone_distance, mine_angle), resources.stone);
        angle += PART;

        let step = 2.0 / 3.0 * PI / TREES as f64;
        for i in 0..TREES {
            let tree_angle = angle + self.random.float(0, step);
            self.place_tree(wilderness, around(center, distance(), tree_angle), i % 2 != 0);
            angle += step;
        }

        let mine_angle = angle + self.random.float(PART / 4.0, 3.0 * PART / 4.0);
        self.place_wild_mine(wilderness, around(center, resources.metal_distance, mine_angle), resources.metal);
        angle += PART;

        let step = PART / FOOD as f64;
        for _ in 0..FOOD {
            let food_angle = angle + self.random.float(0, step);
            self.place_any(&resources.food, around(center, distance(), food_angle));
            angle += step;
        }
    }

    /// Covers the map with layers. Tiles are flat below a share of the sum of the least and the greatest slope in their layer.
    pub fn paint_layers(&self, lowest: f64, layers: &[Layer], flat_share: f64, constraint: impl Into<Constraint>) {
        self.log("Painting areas by height and slope");
        let constraint = constraint.into();
        let heights = self.heights().of_tiles();
        let slopes = self.heights().steepness();
        let mut areas = vec![Vec::new(); layers.len()];
        for x in 0..heights.side {
            for y in 0..heights.side {
                let height = heights.at(x, y);
                let layer = layers.iter().position(|layer| height <= layer.highest).filter(|_| height >= lowest);
                if let Some(layer) = layer
                    && constraint.allows(self, vec2(x, y))
                {
                    areas[layer].push((vec2(x, y), slopes.at(x, y)));
                }
            }
        }
        for (layer, tiles) in layers.iter().zip(areas) {
            let least = tiles.iter().map(|tile| tile.1).fold(f64::INFINITY, f64::min);
            let greatest = tiles.iter().map(|tile| tile.1).fold(0.0, f64::max);
            for (tile, slope) in tiles {
                let ground = if slope < flat_share * (least + greatest) {
                    &layer.flat
                } else {
                    &layer.steep
                };
                self.set_texture(tile, self.random.pick(&ground.textures));
                if self.random.chance(ground.density) {
                    let object = *self.random.pick(&ground.objects);
                    let position = tile + vec2(self.random.float(0, 1), self.random.float(0, 1));
                    self.place(object, 0, position, self.random.angle());
                }
            }
        }
    }
}
