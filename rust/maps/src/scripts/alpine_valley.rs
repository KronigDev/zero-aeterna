//! Alpine Valley: High Alpine mountains bordering deep valleys.
mod ranges;

use super::common::*;
use ranges::Ranges;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let height_land = 3.0;
    let height_offset_bump = 2.0;
    let snowline_height = 29.0;
    let height_mountain = 30.0;
    let forest = mix![grown(biome.terrain("forestFloor"), biome.tree1), biome.terrain("forestFloor")];
    map.start_tile_centered(height_land, biome.main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_in_any_circle(map.tiles(0.35));

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::usual(biome.tree1)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);

    // Four points near each player and one in the middle
    let half = PI / player_count as f64;
    let circles = [(half, 0.49), (half * 1.4, 0.34), (half * 0.6, 0.34), (half, 0.18)];
    let points = circles
        .iter()
        .flat_map(|(angle, share)| points_on_circle(player_count, players.start_angle + angle, map.tiles(*share), center).0);
    let ranges = Ranges {
        points: points.chain([center]).collect(),
        width: map.scale(9, 15),
        passage: map.scale(10, 15),
        painter: (
            layered(terrains![biome.cliff, biome.main_terrain], &[3.0]),
            level(height_mountain, 2),
            mark(hill),
        ),
        constraint: avoid![player, 20],
    };
    ranges.create(map);

    map.progress(35);
    map.cover_heights(height_land + 0.1, snowline_height, Limits::Neither, biome.cliff);
    map.cover_heights(snowline_height, height_mountain, Limits::Both, biome.terrain("snowLimited"));
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![player, 10],
        map.scale(100, 200),
    );
    map.progress(40);
    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(40, 150), 0.2, 0.1, f64::INFINITY),
        (
            layered(terrains![biome.cliff, biome.terrain("snowLimited")], &[2.0]),
            level(height_mountain, 2),
            mark(hill),
        ),
        avoid![player, 20, hill, 14],
        map.scale(10, 80) * player_count as f64,
    );
    map.progress(50);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    let kinds = [terrains![
        mix![biome.terrain("forestFloor"), biome.main_terrain, forest],
        mix![biome.terrain("forestFloor"), forest]
    ]];

    let size = forest_trees / (map.scale(2, 8) * player_count as f64);
    let num = (size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            clump(forest_trees / num, 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest_class)),
            avoid![player, 12, forest_class, 10, hill, 0],
            num,
        );
    }
    map.progress(60);
    map.log("Creating dirt patches");
    for patch_size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(patch_size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![
                        mix![biome.dirt, biome.terrain("halfSnow")],
                        mix![biome.terrain("halfSnow"), biome.terrain("snowLimited")]
                    ],
                    &[2.0],
                ),
                mark(dirt),
            ),
            avoid![forest_class, 0, hill, 0, dirt, 5, player, 12],
            map.scale(15, 45),
        );
    }

    map.log("Creating grass patches");
    for patch_size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas(
            clump(patch_size, 0.3, 0.06, 0.5),
            cover(biome.tier2_terrain),
            avoid![forest_class, 0, hill, 0, dirt, 5, player, 12],
            map.scale(15, 45),
        );
    }

    map.progress(65);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, hill, 1],
        map.scale(4, 16),
    );
    map.log("Creating small stone mines");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest_class, 1, player, 20, rock, 10, hill, 1],
        map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest_class, 1, player, 20, metal, 10, rock, 5, hill, 1],
        map.scale(4, 16),
    );
    map.progress(70);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![forest_class, 0, player, 0, hill, 0],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)]),
        avoid![forest_class, 0, player, 0, hill, 0],
        map.scale(8, 131),
    );
    map.progress(75);
    map.log("Creating deer");
    map.scatter(
        &group([item(biome.main_huntable_animal, 5, 7, 0, 4)]).marking(food),
        avoid![forest_class, 0, player, 10, hill, 1, food, 20],
        3 * player_count,
    );
    map.log("Creating berry bush");
    map.scatter(
        &group([item(biome.fruit_bush, 5, 7, 0, 4)]).marking(food),
        avoid![forest_class, 0, player, 20, hill, 1, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.log("Creating rabbit");
    map.scatter(
        &group([item(biome.secondary_huntable_animal, 2, 3, 0, 2)]).marking(food),
        avoid![forest_class, 0, player, 10, hill, 1, food, 20],
        3 * player_count,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1],
        avoid![forest_class, 1, hill, 1, player, 12, metal, 6, rock, 6],
        forest_class,
        straggler_trees,
    );

    map.log("Creating small grass tufts");
    let planetm = 1.0;
    map.scatter(
        &group([item(biome.grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![hill, 2, player, 2, dirt, 0],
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
        avoid![hill, 2, player, 2, dirt, 1, forest_class, 0],
        planetm * map.scale(13, 200),
    );
    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![hill, 1, player, 1, dirt, 1],
        planetm * map.scale(13, 200),
    );
    map.place_nomads(player, avoid![forest_class, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_sky(map.random.pick(&["cirrus", "cumulus", "sunny"]));
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(PI * map.random.float(1.0 / 5.0, 1.0 / 3.0));
}
