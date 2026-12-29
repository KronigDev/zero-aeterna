//! Volcanic Lands: A charred dead land where players start around a smoking volcano.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass = mix!["cliff volcanic light", "ocean_rock_a", "ocean_rock_b"];
    let grass_a = "cliff volcanic light";
    let grass_b = "ocean_rock_a";
    let grass_c = "ocean_rock_b";
    let cliff = mix!["cliff volcanic coarse", "cave_walls"];
    let road = "road1";
    let road_wild = "road1";
    let lava1 = "LavaTest05";
    let lava2 = "LavaTest04";
    let lava3 = "LavaTest03";
    let tree = "gaia/tree/dead";
    let stone_large = "gaia/rock/alpine_large";
    let stone_small = "gaia/rock/alpine_small";
    let metal_large = "gaia/ore/alpine_large";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let forest_d = mix![grown(grass_c, tree), grass_c];
    let forest_p = mix![grown(grass_b, tree), grass_b];
    let height_land = 1.0;
    let height_hill = 18.0;
    map.start(height_land, grass_b);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    // No berries, no chicken, no decoratives
    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(road_wild, road)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(tree, map.scale(12, 30))),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(15);
    map.create_volcano(center, hill, cliff, Some([lava1, lava2, lava3]), true, Rise::Fixed);
    map.progress(45);
    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(20, 150), 0.2, 0.1, f64::INFINITY),
        (layered(terrains![cliff, grass], &[2.0]), level(height_hill, 2), mark(hill)),
        avoid![player, 12, hill, 15, base_resource, 2],
        map.scale(2, 8) * player_count as f64,
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(200, 1250, 0.7);
    let kinds = [
        terrains![mix![grass_b, grass_a, forest_d], mix![grass_b, forest_d]],
        terrains![mix![grass_b, grass_a, forest_p], mix![grass_b, forest_p]],
    ];
    let forest_size = forest_trees / (map.scale(2, 8) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            clump(forest_trees / num, 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 12, forest, 10, hill, 0, base_resource, 6],
            num,
        );
    }

    map.progress(70);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (layered(terrains![grass_a, grass_a], &[1.0]), mark(dirt)),
            avoid![forest, 0, hill, 0, player, 12],
            map.scale(20, 80),
        );
    }

    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (cover(grass_b), mark(dirt)),
            avoid![forest, 0, hill, 0, player, 12],
            map.scale(20, 80),
        );
    }

    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (cover(grass_c), mark(dirt)),
            avoid![forest, 0, hill, 0, player, 12],
            map.scale(20, 80),
        );
    }

    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest, 1, player, 10, rock, 10, hill, 1],
        map.scale(4, 16),
    );
    map.log("Creating small stone mines");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest, 1, player, 10, rock, 10, hill, 1],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest, 1, player, 10, metal, 10, rock, 5, hill, 1],
        map.scale(4, 16),
    );
    map.progress(90);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![forest, 0, player, 0, hill, 0],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![forest, 0, player, 0, hill, 0],
        map.scale(8, 131),
    );
    map.progress(95);

    map.create_straggler_trees(
        &[tree],
        avoid![forest, 1, hill, 1, player, 12, metal, 6, rock, 6, base_resource, 6],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, avoid![forest, 1, metal, 4, rock, 4, hill, 4]);
}
