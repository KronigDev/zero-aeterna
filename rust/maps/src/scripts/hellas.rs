//! Hellas: Hellas, home to the Greeks and through them birthplace to the foundation of western civilization.
use super::common::*;

/// Tiles along the border that are not looked at.
const BORDER: f64 = 3.0;

/// What grows at a range of heights.
struct Region {
    ground: Terrain,
    forest_floors: [Name; 2],
    forests: [Terrain; 2],
    patches: &'static [Name],
    trees: &'static [Name],
    fruit_bush: Name,
    animal: Name,
    mushroom: Name,
    place: Constraint,
}

pub fn generate(map: &RandomMap) {
    let map_styles = [
        // Smallest size of the map, whether it can be chosen and the share of land
        (0.0, map.random.chance(0.15), (0.95, 1.0)),
        (384.0, map.random.chance(1.0 / 4.0), (0.3, 0.5)),
        (192.0, true, (0.65, 0.9)),
    ];

    let greece = map.load_heights("hellas");
    let cliff_terrain = mix![
        "medit_cliff_italia_grass",
        "medit_cliff_grass",
        "medit_cliff_aegean",
        "medit_cliff_italia"
    ];
    let shore_terrain = "medit_sand_wet";
    let road = "medit_city_tile";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let metal_small = "gaia/ore/mediterranean_small";
    let oxybeles = "units/athen/siege_oxybeles_unpacked";
    let height_scale = |num| num * map.size() / 320.0;
    let height_sea_ground = height_scale(-6.0);
    let height_reeds_min = height_scale(-2.0);
    let height_reeds_max = height_scale(-0.5);
    let height_shoreline = height_scale(1.0);
    let height_lowlands = height_scale(30.0);
    let height_highlands = height_scale(60.0);
    let lowlands = Region {
        ground: mix![
            "medit_grass_field_a", "medit_grass_field_b", "grass1_spring", "grass_field", "grass_field_a"
        ],
        forest_floors: ["medit_grass_field", "medit_grass_shrubs"],
        forests: [
            mix![
                grown("medit_grass_shrubs", "gaia/tree/oak_large"),
                grown("medit_grass_shrubs", "gaia/tree/oak"),
                "medit_grass_shrubs"
            ],
            mix![
                grown("medit_grass_field", "gaia/tree/euro_beech"),
                grown("medit_grass_field", "gaia/tree/poplar"),
                "medit_grass_field"
            ],
        ],
        patches: &[
            "medit_grass_field_b",
            "medit_grass_field_brown",
            "medit_grass_field_dry",
            "medit_shrubs",
        ],
        trees: &["gaia/tree/euro_beech", "gaia/tree/poplar", "gaia/tree/oak", "gaia/tree/oak_large"],
        fruit_bush: "gaia/fruit/grapes",
        animal: "gaia/fauna_sheep",
        mushroom: "fungi/small_grey",
        place: height(height_shoreline, height_lowlands),
    };
    let highlands = Region {
        ground: mix!["alpine_grass_c", "alpine_grass_d", "alpine_grass_e"],
        forest_floors: ["alpine_grass_d", "alpine_grass_e"],
        forests: [
            mix![
                grown("alpine_grass_e", "gaia/tree/cypress"),
                grown("alpine_grass_e", "gaia/tree/poplar_lombardy"),
                "alpine_grass_e"
            ],
            mix![
                grown("alpine_grass_d", "gaia/tree/cypress"),
                grown("alpine_grass_d", "gaia/tree/aleppo_pine"),
                "alpine_grass_d"
            ],
        ],
        patches: &["medit_grass_wild"],
        trees: &["gaia/tree/poplar_lombardy", "gaia/tree/cypress", "gaia/tree/aleppo_pine"],
        fruit_bush: "gaia/fruit/berry_01",
        animal: "gaia/fauna_goat",
        mushroom: "fungi/medium_beige_reversed",
        place: height(height_lowlands, height_highlands),
    };
    let mountains = height(height_highlands, f64::INFINITY);
    map.start_tile_centered(0, lowlands.ground);
    let center = map.center();
    let player_count = map.player_count();
    let player = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let dock = map.new_class();

    let fitting = |style: &&(f64, bool, (f64, f64))| style.1 && map.size() >= style.0;
    let land_ratio = map_styles.iter().rfind(fitting).unwrap_or(&map_styles[0]).2;
    let is_allowed = |ratio: f64| (land_ratio.0..=land_ratio.1).contains(&ratio);
    let min_cliff_ratio = if land_ratio.1 < 0.75 { 0.0 } else { 0.08 };
    let max_cliff_ratio = 0.18;
    let teams = map.players_by_team();
    let half = map.tiles(0.5);

    // Pick a random subset of the heightmap that meets the mapStyle and has space for all players
    let (water, cliffs, players) = loop {
        let side = (map.random.float(0.01, 0.2) * greece.side as f64).floor();
        let corner = (vec2(map.random.float(0, 1), map.random.float(0, 1)) * (greece.side as f64 - side)).floor();
        let heights = greece.part(corner, side as usize);
        let shape = FromHeights::new(&heights).between(0, 100);

        // Quick area test
        let middle = side / 2.0;
        let tiles = disk(middle - BORDER)
            .at(vec2(middle, middle))
            .place(map, &ANYWHERE)
            .unwrap_or_default();
        let is_land = |tile: &&Vec2| shape.scaled_height(map, heights.at(tile.x as usize, tile.y as usize)) > height_shoreline;
        let ratio = tiles.iter().filter(is_land).count() as f64 / tiles.len() as f64;
        map.log(&format!("Chosen heightmap at {corner:?} of size {side}, land-ratio: {ratio:.3}"));
        if !is_allowed(ratio) {
            continue;
        }

        map.log("Copying heightmap");
        map.create_area(Everywhere, shape, ANYWHERE);
        map.log("Measuring land area");
        let land = map.create_area(disk(half).at(center), (), height(height_shoreline, f64::INFINITY));
        let ratio = land.points().len() as f64 / disk_area(half);
        map.log(&format!("Land ratio: {ratio:.3}"));
        if land.is_empty() || !is_allowed(ratio) {
            continue;
        }

        map.log("Lowering sea ground");
        let water = map.new_class();
        map.create_area(
            Everywhere,
            (level(height_sea_ground, 5), mark(water)),
            height(f64::NEG_INFINITY, height_shoreline),
        );

        let (cliffs, ratio) = loop {
            map.create_area(disk(half - BORDER).at(center), smooth(1, 0.5, 1), ANYWHERE);
            map.progress(25);
            let cliffs = map.new_class();
            let area = map.create_area(Everywhere, mark(cliffs), avoid![water, 2] & slope(2, f64::INFINITY));
            let ratio = area.points().len() as f64 / map.size().powi(2);
            map.log(&format!("Smoothing heightmap, cliff ratio: {ratio:.3}"));
            if ratio < max_cliff_ratio {
                break (cliffs, ratio);
            }
        };
        if ratio < min_cliff_ratio {
            map.log("Too few cliffs");
            continue;
        }

        if map.settings.nomad {
            break (water, cliffs, Placement::default());
        }
        map.log("Finding player locations");
        if let Some(players) = map.find_random_places(&teams, avoid![cliffs, map.scale(6, 15), water, map.scale(10, 20)]) {
            break (water, cliffs, players);
        }
        map.log("Too few player locations, starting over");
    };
    map.progress(35);

    if !map.settings.nomad {
        map.log("Flattening initial CC area");
        let player_radius = map.base_radius() * 0.8;
        for &position in &players.positions {
            map.create_area(
                clump(disk_area(player_radius), 0.95, 0.6, f64::INFINITY).at(position),
                level(map.height(position), player_radius / 2.0),
                ANYWHERE,
            );
        }
        map.progress(38);
    }

    map.log("Painting lowlands");
    map.create_area(Everywhere, cover(lowlands.ground), &lowlands.place);
    map.progress(40);
    map.log("Painting highlands");
    map.create_area(Everywhere, cover(highlands.ground), &highlands.place);
    map.progress(45);
    map.log("Painting mountains");
    map.create_area(Everywhere, cover(cliff_terrain), avoid![water, 2] & &mountains);
    map.progress(48);
    map.log("Painting water and shoreline");
    map.create_area(Everywhere, cover(shore_terrain), height(f64::NEG_INFINITY, height_shoreline));
    map.progress(50);
    map.log("Painting cliffs");
    map.create_area(Everywhere, cover(cliff_terrain), avoid![water, 2] & slope(2, f64::INFINITY));
    map.progress(55);

    for i in 0..player_count {
        if map.settings.nomad {
            break;
        }

        let region = if highlands.place.allows(map, players.positions[i]) {
            &highlands
        } else {
            &lowlands
        };
        // No decoratives
        map.place_base(
            players.ids[i],
            players.positions[i],
            &Base {
                defence: Defence::Towers,
                constraint: avoid![player, 4, water, 1, cliffs, 1],
                city: Some(City::new(road, road)),
                animals: Some(Animals {
                    groups: 1,
                    count: Some((4.0, 4.0)),
                    ..Animals::new(region.animal)
                }),
                berries: Some(Berries {
                    count: (3.0, 3.0),
                    ..Berries::new(region.fruit_bush)
                }),
                mines: Some(Mines {
                    angle: (PI / 2.0, PI),
                    ..Mines::new([metal_large, stone_large])
                }),
                trees: Some(Trees::new(map.random.pick(region.trees), 15)),
                ..Base::new(player, base_resource)
            },
        );
    }
    map.progress(60);
    map.log("Placing docks");
    map.place_docks(
        &Docks {
            template: "structures/athen/dock",
            player: 0,
            count: map.scale(1, 2) * 100.0,
            water,
            class: dock,
            heights: (height_reeds_max, height_shoreline),
            offset: 0.0,
            retries: 50,
        },
        avoid![dock, 50] & avoid![player, 30, cliffs, 8].remembered(map),
    );
    map.progress(65);
    let (forest_trees, straggler_trees) = map.tree_counts(600, 4000, 0.7);
    for (region, share) in [(&lowlands, 0.6), (&highlands, 0.4)] {
        map.create_forests(
            Forest::new(
                region.ground, region.forest_floors[0], region.forest_floors[1], region.forests[0], region.forests[1],
            ),
            &region.place & avoid![player, 20, forest, 18, cliffs, 1, water, 2],
            forest,
            forest_trees * share,
        );
    }
    map.progress(70);
    map.log("Creating stone mines");
    let mines_stone = [
        [item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4)],
        [item(stone_small, 2, 3, 1, 3).turned(0, 2.0 * PI).apart(1)],
    ];
    for mine in &mines_stone {
        map.place_groups(
            &group(mine).marking(rock),
            avoid![forest, 1, player, 20, rock, 18, cliffs, 2, water, 2, dock, 6],
            (map.scale(2, 12), 50),
        );
    }
    map.progress(75);
    map.log("Creating metal mines");
    let mines_metal = [
        [item(metal_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4)],
        [item(metal_small, 2, 3, 1, 3).turned(0, 2.0 * PI).apart(1)],
    ];
    for mine in &mines_metal {
        map.place_groups(
            &group(mine).marking(metal),
            avoid![forest, 1, player, 20, rock, 8, metal, 18, cliffs, 2, water, 2, dock, 6],
            (map.scale(2, 12), 50),
        );
    }
    map.progress(80);

    for (region, share) in [(&lowlands, 0.6), (&highlands, 1.6)] {
        map.create_straggler_trees(
            region.trees,
            &region.place & avoid![forest, 8, cliffs, 1, player, 12, metal, 6, rock, 6, cliffs, 2, water, 2, dock, 6],
            forest,
            straggler_trees * share,
        );
    }
    map.progress(85);

    map.create_food(
        [
            (vec![item("gaia/fauna_horse", 3, 5, 0, 4)], map.scale(2, 16)),
            (vec![item("gaia/fauna_horse_pony", 2, 3, 0, 4)], map.scale(2, 12)),
            (vec![item(highlands.fruit_bush, 5, 7, 0, 4)], map.scale(2, 20)),
        ],
        avoid![forest, 0, player, 20, food, 16, cliffs, 2, water, 2, rock, 4, metal, 4, dock, 6] & &highlands.place,
        food,
    );
    map.progress(90);

    map.create_food(
        [
            (vec![item(lowlands.animal, 2, 3, 0, 2)], map.scale(2, 16)),
            (vec![item("gaia/fauna_rabbit", 2, 3, 0, 2)], map.scale(2, 12)),
            (vec![item(lowlands.fruit_bush, 5, 7, 0, 4)], map.scale(1, 20)),
        ],
        avoid![forest, 0, player, 20, food, 16, cliffs, 2, water, 2, rock, 4, metal, 4, dock, 6] & &lowlands.place,
        food,
    );
    map.progress(93);

    map.create_food(
        [(vec![item(highlands.animal, 3, 5, 0, 4)], 3 * player_count)],
        avoid![forest, 1, player, 20, food, 20, cliffs, 1, rock, 4, metal, 4, dock, 6] & &mountains,
        food,
    );

    map.log("Creating hawk");
    for _ in times(map.scale(0, 2)) {
        map.place_anywhere("birds/buzzard", 0, center, map.random.angle());
    }

    map.log("Creating fish");
    map.place_groups(
        &group([item("gaia/fish/generic", 1, 1, 0, 3)]).marking(food),
        stay![water, 8] & avoid![food, 8, dock, 6],
        (map.scale(15, 50), 100),
    );
    map.progress(95);
    map.log("Creating grass patches");
    for region in [&lowlands, &highlands] {
        for &patch in region.patches {
            map.create_patches(
                [map.scale(3, 7), map.scale(5, 15)],
                patch,
                &region.place & avoid![forest, 0, dirt, 5, player, 12, cliffs, 2, water, 2],
                map.scale(15, 45) / region.patches.len() as f64,
                dirt,
            );
        }
    }
    map.progress(96);

    for region in [&lowlands, &highlands] {
        map.create_decoration(
            [
                (vec![item(actor(region.mushroom), 1, 4, 1, 2)], map.scale_area(20)),
                (
                    vec![
                        item(actor("props/flora/grass_soft_large_tall"), 2, 4, 0, 1.8),
                        item(actor("props/flora/grass_soft_large"), 3, 6, 1.2, 2.5),
                    ],
                    map.scale_area(13),
                ),
                (
                    vec![
                        item(actor("props/flora/bush_medit_me"), 1, 2, 0, 2),
                        item(actor("props/flora/bush_medit_sm"), 2, 4, 0, 2),
                    ],
                    map.scale_area(13),
                ),
            ],
            &region.place & avoid![cliffs, 1, player, 15, forest, 1, rock, 4, metal, 4],
        );
    }
    map.progress(98);
    map.log("Creating temple");
    map.place_groups(
        &group([item("structures/athen/temple", 1, 1, 0, 0)]),
        avoid![cliffs, 4, water, 4, player, 40, forest, 4, rock, 4, metal, 4] & &highlands.place,
        (1, 200),
    );

    map.log("Creating statues");
    map.place_groups(
        &group([item(actor("props/special/eyecandy/statue_aphrodite_huge"), 1, 1, 0, 0)]),
        avoid![cliffs, 2, water, 4, player, 30, forest, 1, rock, 8, metal, 8, dock, 6] & &lowlands.place,
        (map.scale(1, 2), 50),
    );

    map.log("Creating campfire");
    map.place_groups(
        &group([item(actor("props/special/eyecandy/campfire"), 1, 1, 0, 0)]),
        avoid![cliffs, 2, water, 4, player, 30, forest, 1, rock, 8, metal, 8, dock, 6],
        (map.scale(0, 2), 50),
    );

    map.log("Creating oxybeles");
    map.place_groups(
        &group([item(oxybeles, 1, 1, 0, 0)]),
        avoid![cliffs, 2, player, 30, forest, 1, rock, 4, metal, 4] & &highlands.place,
        (map.scale(0, 2), 100),
    );

    map.log("Creating handcart");
    map.place_groups(
        &group([item(actor("props/special/eyecandy/handcart_1_broken"), 1, 1, 0, 0)]),
        avoid![cliffs, 1, player, 15, forest, 1, rock, 4, metal, 4] & &highlands.place,
        (map.scale(1, 4), 50),
    );

    map.log("Creating water log");
    map.place_groups(
        &group([item(actor("props/flora/water_log"), 1, 1, 0, 0)]),
        stay![water, 4],
        map.scale(1, 2),
    );

    map.log("Creating reeds");
    map.place_groups(
        &group([
            item(actor("props/flora/reeds_pond_lush_b"), 5, 12, 1, 4),
            item(actor("props/flora/water_lillies"), 1, 2, 1, 5),
        ])
        .overlapping()
        .marking(dirt),
        height(height_reeds_min, height_reeds_max),
        (map.scale(10, 25), 20),
    );

    map.place_nomads(player, avoid![forest, 1, metal, 4, rock, 4, food, 2, cliffs, 2, water, 15]);
    map.progress(99);
    map.set_sky("sunny");
    map.set_sun_color(0.988166, 0.929297, 0.693819);
    map.set_sun_elevation(0.579592);
    map.set_sun_rotation(-0.566729);
    map.set_ambient_color(0.372549, 0.376471, 0.459608);
    map.set_water_color(0.024, 0.212, 0.024);
    map.set_water_tint(0.133, 0.725, 0.855);
    map.set_water_murkiness(0.8);
    map.set_water_waviness(3);
    map.set_fog_factor(0);
    map.set_effect("hdr");
    map.set_saturation(0.45);
    map.set_contrast(0.62);
    map.set_bloom(0.12);
}
