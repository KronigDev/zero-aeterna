//! Snowflake Searocks: Many small islands connected to each other by narrow passages.
use super::common::*;
use std::collections::{BTreeMap, BTreeSet};

const HEIGHT_ISLAND: f64 = 20.0;
/// Distance from the middle and size of the islands in front of the players.
const IN_FRONT: (f64, f64) = (0.16, 0.81);

/// Islands by number: first those of the players, then groups with one island for every player, last the one in the middle.
struct Islands<'a> {
    map: &'a RandomMap<'a>,
    ground: Terrain,
    class: TileClass,
    /// Of an island with a size of one.
    radius: f64,
    start_angle: f64,
    places: BTreeMap<usize, Vec2>,
    connected: BTreeSet<(usize, usize)>,
}

impl Islands<'_> {
    fn create(&mut self, number: usize, place: Vec2, size: f64, class: TileClass) {
        self.places.insert(number, place);
        self.map.create_area(
            clump(size * disk_area(self.radius), 0.95, 0.6, f64::INFINITY).at(place),
            (cover(self.ground), level(HEIGHT_ISLAND, 2), mark(class)),
            ANYWHERE,
        );
    }

    /// An island that belongs to a player. With an offset of one it is between the player and the next one.
    fn create_for(&mut self, player: usize, number: usize, offset: usize, (distance, size): (f64, f64)) {
        let angle = self.start_angle + (player * 2 + offset) as f64 * PI / self.map.player_count() as f64;
        let place = around(self.map.center(), self.map.tiles(distance), angle).round();
        self.create(number, place, size, self.class);
    }

    fn create_center_only(&mut self) {
        let center = self.map.player_count();
        self.map.log("Creating central island");
        self.create(center, self.map.center(), 1.0, self.class);
        self.connected.extend((0..center).map(|player| (player, center)));
    }

    /// One island in front of every player, connected with those of the neighbours.
    fn create_without_center(&mut self) {
        let count = self.map.player_count();
        for player in 0..count {
            let (next, front) = ((player + 1) % count, player + count);
            self.connected.extend([(player, next), (player, front), (front, next + count)]);
            self.create_for(player, front, 0, IN_FRONT);
        }
    }

    /// Islands in the middle, in front of the players, between them and at the border.
    fn create_with_center(&mut self, border: (f64, f64), between: (f64, f64)) {
        let count = self.map.player_count();
        let center = 4 * count;
        self.map.log("Creating central island");
        self.create(center, self.map.center(), 0.36, self.class);
        for player in 0..count {
            let next = (player + 1) % count;
            let [side, front, outer] = [1, 2, 3].map(|group| player + group * count);
            self.map.log("Creating island between the player and their neighbor");
            self.connected.extend([(side, player), (side, next)]);
            self.create_for(player, side, 1, between);
            self.map.log("Creating an island between the player and the center");
            self.connected.extend([(front, player), (front, center), (front, next + 2 * count)]);
            self.create_for(player, front, 0, IN_FRONT);
            self.map.log("Creating tertiary island, at the map border");
            self.connected.insert((outer, side));
            self.create_for(player, outer, 1, border);
        }
    }
}

pub fn generate(map: &RandomMap) {
    let biome = map.biome();

    let forest1 = mix![
        grown(biome.forest_floor2, biome.tree1),
        grown(biome.forest_floor2, biome.tree2),
        biome.forest_floor2
    ];
    let forest2 = mix![
        grown(biome.forest_floor1, biome.tree4),
        grown(biome.forest_floor1, biome.tree5),
        biome.forest_floor1
    ];

    let height_sea_ground = -5.0;
    map.start_tile_centered(height_sea_ground, biome.water);
    let player_count = map.player_count();
    let player = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let land = map.new_class();
    let player_island_radius = map.scale(15, 30);
    let players = map.place_in_any_circle(map.tiles(0.35));
    let mut islands = Islands {
        map,
        ground: biome.main_terrain,
        class: land,
        radius: player_island_radius,
        start_angle: players.start_angle,
        places: BTreeMap::new(),
        connected: BTreeSet::new(),
    };
    if map.size() <= 128.0 {
        islands.create_center_only();
    } else if map.size() <= 192.0 || map.size() <= 256.0 && player_count >= 6 || map.size() <= 320.0 && player_count >= 8 {
        islands.create_without_center();
    } else if map.size() <= 320.0 {
        islands.create_with_center((0.41, 0.49), (0.26, 1.0));
    } else if player_count < 6 {
        islands.create_with_center((0.41, 0.49), (0.24, 1.0));
    } else {
        islands.create_with_center((0.41, 0.36), (0.28, 0.81));
    }

    map.log("Creating player islands");
    for (i, &position) in players.positions.iter().enumerate() {
        islands.create(i, position, 1.0, if map.settings.nomad { land } else { player });
    }

    map.log("Creating connectors");
    for (from, to) in islands.connected {
        map.create_area(
            path(islands.places[&from], islands.places[&to], 11, 0, 1, 0, 0, f64::INFINITY),
            (level(HEIGHT_ISLAND, 2), cover(biome.main_terrain), mark(land)),
            ANYWHERE,
        );
    }

    map.log("Painting cliffs");
    map.create_area(Everywhere, cover(biome.cliff), slope(2, f64::INFINITY));
    map.progress(30);

    // PlayerTileClass already marked above
    map.place_bases(
        &players,
        &Base {
            class: None,
            constraint: stay![player, 4],
            defence: Defence::Towers,
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries {
                distance: player_island_radius - 4.0,
                ..Berries::new(biome.fruit_bush)
            }),
            mines: Some(Mines {
                distance: player_island_radius - 4.0,
                ..Mines::new([biome.metal_large, biome.stone_large])
            }),
            trees: Some(Trees {
                distance: (11.0, 11.0),
                ..Trees::new(biome.tree1, map.scale(10, 50))
            }),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(base_resource, base_resource)
        },
    );
    map.progress(40);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    let kinds = [
        terrains![
            mix![biome.forest_floor2, biome.main_terrain, forest1],
            mix![biome.forest_floor2, forest1]
        ],
        terrains![
            mix![biome.forest_floor1, biome.main_terrain, forest2],
            mix![biome.forest_floor1, forest2]
        ],
    ];

    let forest_size = forest_trees / (map.scale(2, 8) * player_count as f64) * (if biome.id == "generic/savanna" { 2.0 } else { 1.0 });
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            clump(forest_trees / num, 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 6, forest, 10] & stay![land, 4],
            num,
        );
    }
    map.progress(55);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest, 1, player, 10, rock, 10] & stay![land, 5],
        5.0 * map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest, 1, player, 10, rock, 10] & stay![land, 5],
        5.0 * map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest, 1, player, 10, metal, 10, rock, 5] & stay![land, 5],
        5.0 * map.scale(4, 16),
    );

    map.progress(65);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![
                        mix![biome.main_terrain, biome.tier1_terrain],
                        mix![biome.tier1_terrain, biome.tier2_terrain],
                        mix![biome.tier2_terrain, biome.tier3_terrain]
                    ],
                    &[1.0, 1.0],
                ),
                mark(dirt),
            ),
            avoid![forest, 0, dirt, 5, player, 12] & stay![land, 5],
            map.scale(15, 45),
        );
    }

    map.log("Creating grass patches");
    for size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            cover(biome.tier4_terrain),
            avoid![forest, 0, dirt, 5, player, 12] & stay![land, 5],
            map.scale(15, 45),
        );
    }

    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![forest, 0, player, 0] & stay![land, 4],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)]),
        avoid![forest, 0, player, 0] & stay![land, 4],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating deer");
    map.scatter(
        &group([item(biome.main_huntable_animal, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 10, food, 20] & stay![land, 4],
        3 * player_count,
    );
    map.progress(75);
    map.log("Creating sheep");
    map.scatter(
        &group([item(biome.secondary_huntable_animal, 2, 3, 0, 2)]).marking(food),
        avoid![forest, 0, player, 10, food, 20] & stay![land, 4],
        3 * player_count,
    );
    map.log("Creating fruits");
    map.scatter(
        &group([item(biome.fruit_bush, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 10, food, 20] & stay![land, 4],
        3 * player_count,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![forest, 1, player, 9, metal, 6, rock, 6] & stay![land, 4],
        forest,
        straggler_trees,
    );

    let mut planetm = 1.0;
    if biome.id == "generic/india" {
        planetm = 8.0;
    }

    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(biome.grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![player, 2, dirt, 0] & stay![land, 4],
        planetm * map.scale(13, 200),
    );
    map.progress(90);
    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(biome.grass, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(biome.grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![player, 2, dirt, 1, forest, 0] & stay![land, 4],
        planetm * map.scale(13, 200),
    );
    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![player, 1, dirt, 1] & stay![land, 4],
        planetm * map.scale(13, 200),
    );
    map.place_nomads(player, stay![land, 8] & avoid![forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sky(map.random.pick(&["cirrus", "cumulus", "sunny"]));
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(PI * map.random.float(1.0 / 5.0, 1.0 / 3.0));
}
