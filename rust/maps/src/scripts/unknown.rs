//! Unknown: The unknown.
mod landscape;

use super::common::*;
use landscape::{HEIGHT_CLIFF, Landscape};

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let wood_treasure = "gaia/treasure/wood";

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

    let height_hill = 18.0;
    let height_offset_bump = 2.0;
    map.start_tile_centered(-5, biome.water);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let water = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let land = map.new_class();

    let mut landscape = Landscape::new(map, player, water, land);
    landscape.shape();
    let shallow = landscape.shallow;

    map.cover_heights(HEIGHT_CLIFF, 40, Limits::Lowest, biome.cliff);
    map.cover_heights(3, HEIGHT_CLIFF, Limits::Lowest, biome.main_terrain);
    map.cover_heights(1, 3, Limits::Lowest, biome.shore);
    map.cover_heights(-8, 1, Limits::Highest, biome.water);
    map.unmark_heights(0, HEIGHT_CLIFF, Limits::Lowest, water);
    map.unmark_heights(-6, 0, Limits::Lowest, land);
    map.mark_heights(-6, 0, Limits::Lowest, water);
    map.mark_heights(0, HEIGHT_CLIFF, Limits::Lowest, land);
    map.mark_heights(HEIGHT_CLIFF, 40, Limits::Lowest, hill);

    map.place_bases(
        &landscape.players,
        &Base {
            class: None,
            defence: landscape.defence,
            city: Some(City::new(biome.road_wild, biome.road).with(mark(player))),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            treasures: vec![(wood_treasure, if landscape.treasures { 14.0 } else { 0.0 })],
            trees: Some(Trees::usual(biome.tree1)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(base_resource, base_resource)
        },
    );

    // Place resources and decoratives after the player territory was marked.
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![water, 2, player, 10] & stay![land, 3],
        map.random.whole(0, map.scale(1, 2) * 200.0),
    );

    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(20, 150), 0.2, 0.1, f64::INFINITY),
        (
            layered(terrains![biome.cliff, biome.hill], &[2.0]),
            level(height_hill, 2),
            mark(hill),
        ),
        avoid![player, 15, hill, map.random.whole(6, 18)] & stay![land, 0],
        map.random.whole(0, map.scale(4, 8)) * map.random.whole(1, map.scale(4, 9)),
    );
    map.progress(30);
    map.log("Creating forests");
    let (num_forest, num_stragglers) = biome.tree_counts(map, 1);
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

    let size = num_forest / (map.scale(2, 8) * player_count as f64);
    let num = (size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            clump(num_forest / num, 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 20, forest, map.random.whole(5, 15), hill, 2] & stay![land, 4],
            num,
        );
    }
    map.progress(50);
    map.log("Creating dirt patches");
    let patch_count = (if biome.id == "generic/savanna" { 3.0 } else { 1.0 }) * map.scale(15, 45);
    for patch_size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(patch_size, 0.3, 0.06, 0.5),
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
            avoid![forest, 0, hill, 2, dirt, 5, player, 7] & stay![land, 4],
            patch_count,
        );
    }

    map.log("Creating grass patches");
    for patch_size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas(
            clump(patch_size, 0.3, 0.06, 0.5),
            cover(biome.tier4_terrain),
            avoid![forest, 0, hill, 2, dirt, 5, player, 7] & stay![land, 4],
            patch_count,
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
        avoid![forest, 1, player, 10, rock, 10, hill, 2] & stay![land, 3],
        map.random.whole(map.scale(2, 9), map.scale(9, 40)),
    );

    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest, 1, player, 10, rock, 10, hill, 2] & stay![land, 3],
        map.random.whole(map.scale(2, 9), map.scale(9, 40)),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest, 1, player, 10, metal, 10, rock, 5, hill, 2] & stay![land, 3],
        map.random.whole(map.scale(2, 9), map.scale(9, 40)),
    );
    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![water, 0, forest, 0, player, 0, hill, 2] & stay![land, 3],
        map.scale(16, 262),
    );

    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)]),
        avoid![water, 0, forest, 0, player, 0, hill, 2] & stay![land, 3],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating deer");
    map.scatter(
        &group([item(biome.main_huntable_animal, 5, 7, 0, 4)]).marking(food),
        avoid![water, 0, forest, 0, player, 8, hill, 2, food, 20] & stay![land, 2],
        map.random.whole(player_count + 3, 5 * player_count + 4),
    );

    map.log("Creating berry bush");
    map.scatter(
        &group([item(biome.fruit_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water, 0, forest, 0, player, 8, hill, 2, food, 20] & stay![land, 2],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );
    map.progress(75);
    map.log("Creating sheep");
    map.scatter(
        &group([item(biome.secondary_huntable_animal, 2, 3, 0, 2)]).marking(food),
        avoid![water, 0, forest, 0, player, 8, hill, 2, food, 20] & stay![land, 2],
        map.random.whole(player_count + 3, 5 * player_count + 4),
    );

    map.log("Creating fish");
    map.scatter(
        &group([item(biome.fish, 2, 3, 0, 2)]).marking(food),
        avoid![land, 4, forest, 0, player, 0, hill, 2, food, 20],
        map.random.whole(15, 40) * player_count as f64,
    );
    map.progress(85);
    map.log("Creating straggler trees");
    let trees = [biome.tree1, biome.tree2, biome.tree3, biome.tree4];
    let num = (num_stragglers / trees.len() as f64).floor();
    for tree in trees {
        map.scatter(
            &group([item(tree, 1, 1, 0, 3)]).marking(forest),
            avoid![water, 1, forest, 1, hill, 2, player, 0, metal, 6, rock, 6, base_resource, 6] & stay![land, 4],
            num,
        );
    }

    let planetm = if biome.id == "generic/india" { 8.0 } else { 1.0 };
    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(biome.grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![water, 2, hill, 2, player, 2, dirt, 0] & stay![land, 3],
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
        avoid![water, 3, hill, 2, player, 2, dirt, 1, forest, 0] & stay![land, 3],
        planetm * map.scale(13, 200),
    );
    map.progress(95);
    map.log("Creating shallow flora");
    map.scatter(
        &group([item(biome.lilies, 1, 2, 0, 2), item(biome.reeds, 2, 4, 0, 2)]).overlapping(),
        stay![shallow, 1],
        60.0 * map.scale(13, 200),
    );

    map.log("Creating bushes");
    map.scatter(
        &group([item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![water, 1, hill, 2, player, 1, dirt, 1] & stay![land, 3],
        planetm * map.scale(13, 200),
    );

    map.set_sky(
        map.random
            .pick(&["cirrus", "cumulus", "sunny", "sunny 1", "mountainous", "stratus"]),
    );
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(PI * map.random.float(1.0 / 5.0, 1.0 / 3.0));
    map.place_nomads(player, avoid![forest, 1, metal, 4, rock, 4, hill, 4, food, 2, water, 10]);
}
