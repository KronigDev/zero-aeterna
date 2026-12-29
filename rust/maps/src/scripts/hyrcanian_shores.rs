//! Hyrcanian Shores: Each player starts in a coastal area between forested hills and the Sea.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let goat = "gaia/fauna_goat";
    let boar = "gaia/fauna_boar";
    let forest_d = mix![grown(biome.forest_floor2, biome.tree1), biome.forest_floor2];
    let forest_p = mix![grown(biome.forest_floor1, biome.tree4), biome.forest_floor1];
    let height_sea_ground1 = -3.0;
    let height_shore1 = -1.5;
    let height_shore2 = 0.0;
    let height_land = 1.0;
    let height_offset_bump = 4.0;
    let height_hill = 15.0;
    map.start(height_land, biome.main_terrain);
    let center = map.center();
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
    let highlands = map.new_class();
    let water_position = map.tiles(0.25);
    let highlands_position = map.tiles(0.75);
    let start_angle = map.random.angle();

    map.place_bases(
        &Placement::new(map.players_by_team(), map.places_on_lines(start_angle, center, map.tiles(0.2))),
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree4, 2)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(10);

    map.create_river(&River {
        parallel: true,
        start: vec2(0, map.size()).rotate_around(start_angle, center),
        end: vec2(map.size(), map.size()).rotate_around(start_angle, center),
        width: 2.0 * water_position,
        fade: map.scale(6, 25),
        bed: height_sea_ground1,
        land: height_land,
        meander_short: 20.0,
        in_water: Some(&|position, height, _| {
            if height < height_shore2 {
                map.mark(water, position);
            }

            map.cover(position, if height < height_shore1 { biome.shore } else { biome.shore_blend });
        }),
        ..River::default()
    });
    map.progress(20);
    map.log("Marking highlands area");
    map.create_area(
        polygon(
            &[
                vec2(0, map.size() - highlands_position),
                vec2(map.size(), map.size() - highlands_position),
                vec2(0, 0),
                vec2(map.size(), 0),
            ]
            .iter()
            .map(|pos| pos.rotate_around(start_angle, center))
            .collect::<Vec<_>>(),
            f64::INFINITY,
        ),
        mark(highlands),
        ANYWHERE,
    );

    map.log("Creating fish");
    for _ in times(map.scale(60, 70)) {
        map.scatter(
            &group([item(biome.fish, 2, 3, 0, 2)]).marking(food),
            stay![water, 4] & avoid![food, 8],
            player_count,
        );
    }
    map.progress(25);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(10, 60), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 3),
        stay![highlands, 1],
        map.scale(300, 600),
    );

    map.progress(30);
    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(20, 150), 0.2, 0.1, f64::INFINITY),
        (
            layered(terrains![biome.cliff, biome.hill], &[2.0]),
            level(height_hill, 2),
            mark(hill),
        ),
        avoid![player, 20, water, 5, hill, 15, highlands, 5],
        map.scale(1, 4) * player_count as f64,
    );

    map.progress(35);
    map.log("Creating mainland forests");
    let (forest_trees, straggler_trees) = map.tree_counts(1000, 3500, 0.85);
    let highland_share = 0.4;
    {
        let kinds = [terrains![
            mix![biome.forest_floor2, biome.tier1_terrain, forest_d],
            mix![biome.forest_floor2, forest_d]
        ]];
        let number_of_forests = map.scale(20, 100) / kinds[0].len() as f64;
        for &kind in &kinds {
            map.create_areas(
                clump(forest_trees * (1.0 - highland_share) / number_of_forests, 0.1, 0.1, f64::INFINITY),
                (layered(kind, &[2.0]), mark(forest)),
                avoid![player, 20, water, 3, forest, 10, hill, 0, base_resource, 3, highlands, 2],
                number_of_forests,
            );
        }
        map.progress(45);
    }

    map.log("Creating highland forests");
    {
        let kinds = [terrains![
            mix![biome.forest_floor2, biome.tier1_terrain, forest_p],
            mix![biome.forest_floor2, forest_p]
        ]];
        let number_of_forests = map.scale(8, 50) / kinds[0].len() as f64;
        for &kind in &kinds {
            map.create_areas(
                clump(forest_trees * highland_share / number_of_forests, 0.1, 0.1, f64::INFINITY),
                (layered(kind, &[2.0]), mark(forest)),
                avoid![player, 20, water, 3, forest, 10, hill, 0, base_resource, 3] & stay![highlands, 2],
                (number_of_forests, 30),
            );
        }
    }

    map.progress(70);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![
                        mix![biome.tier1_terrain, biome.tier2_terrain],
                        mix![biome.tier2_terrain, biome.tier3_terrain],
                        mix![biome.tier3_terrain, biome.tier4_terrain]
                    ],
                    &[1.0, 1.0],
                ),
                mark(dirt),
            ),
            avoid![water, 1, forest, 0, hill, 0, dirt, 5, player, 4],
            map.scale(15, 45),
        );
    }
    map.progress(75);
    map.log("Creating grass patches");
    for size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            layered(terrains![biome.tier4_terrain, biome.dirt], &[2.0]),
            avoid![water, 1, forest, 0, hill, 0, dirt, 5, player, 6, base_resource, 6],
            map.scale(15, 45),
        );
    }

    map.progress(80);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![water, 0, forest, 1, player, 20, rock, 10, hill, 2],
        map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water, 0, forest, 1, player, 20, rock, 10, hill, 2],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water, 0, forest, 1, player, 20, metal, 10, rock, 5, hill, 2],
        map.scale(5, 20),
    );
    map.progress(85);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![water, 0, forest, 0, player, 0, hill, 0],
        map.scale(16, 262),
    );
    map.progress(90);
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)]),
        avoid![water, 0, forest, 0, player, 0, hill, 0],
        map.scale(8, 131),
    );
    map.log("Creating deer");
    map.scatter(
        &group([item(biome.main_huntable_animal, 5, 7, 0, 4)]).marking(food),
        avoid![water, 0, forest, 0, player, 20, hill, 0, food, 5],
        6 * player_count,
    );
    map.log("Creating sheep");
    map.scatter(
        &group([item(goat, 2, 3, 0, 2)]).marking(food),
        avoid![water, 0, forest, 0, player, 20, hill, 0, food, 20],
        3 * player_count,
    );
    map.log("Creating berry bush");
    map.scatter(
        &group([item(biome.fruit_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water, 6, forest, 0, player, 20, hill, 1, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.log("Creating boar");
    map.scatter(
        &group([item(boar, 2, 3, 0, 2)]).marking(food),
        avoid![water, 0, forest, 0, player, 20, hill, 0, food, 20],
        2 * player_count,
    );

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree3],
        avoid![water, 1, forest, 1, hill, 1, player, 10, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );

    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(biome.grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![water, 2, hill, 2, player, 2, dirt, 0],
        map.scale(13, 200),
    );
    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(biome.grass, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(biome.grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![water, 3, hill, 2, player, 2, dirt, 1, forest, 0],
        map.scale(13, 200),
    );
    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![water, 1, hill, 1, player, 1, dirt, 1],
        map.scale(13, 200),
    );
    map.place_nomads(player, avoid![water, 4, forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_water_waviness(2);
    map.set_water_type("ocean");
}
