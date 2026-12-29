//! Persian Highlands: A dry central plateau rich in minerals surrounded by rocky hills The southern parts of Zagros Mountains were the
//! heart of the Persian empires and population.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let bushes = [
        biome.actor("bush1"),
        biome.actor("bush2"),
        biome.actor("bush3"),
        biome.actor("bush4"),
    ];

    let forest_o = mix![
        grown(biome.forest_floor1, biome.tree1),
        grown(biome.forest_floor1, biome.tree1),
        biome.forest_floor1,
        biome.main_terrain,
        biome.main_terrain
    ];

    let height_land = 10.0;
    let height_offset_valley = -10.0;
    map.start(height_land, biome.main_terrain);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let patch = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let cp = map.new_class();
    let pattern = map.settings.player_placement;
    let team_dist = if pattern == "river" { 0.50 } else { 0.35 };
    let players = map.place_by_pattern(map.tiles(team_dist), map.tiles(0.1), map.random.angle());

    map.place_bases(
        &players,
        &Base {
            class: None,
            city: Some(City::new(biome.road, biome.road).with(mark(player))),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines {
                around: map.random.shuffled(&bushes).iter().map(|t| item(t, 1, 1, 3, 4)).collect::<Vec<_>>(),
                ..Mines::new([biome.metal_large, biome.stone_large])
            }),
            trees: Some(Trees::new(biome.tree1, 3)),
            ..Base::new(base_resource, base_resource)
        },
    );
    // No decoratives
    map.progress(10);

    map.log("Creating rock patches");
    map.create_areas(
        chain(1, map.scale(3, 6).floor(), map.scale(20, 45).floor(), 0),
        (cover(biome.tier1_terrain), mark(patch)),
        avoid![patch, 2, player, 0],
        map.scale(5, 20),
    );
    map.progress(15);
    map.log("Creating secondary rock patches");
    map.create_areas(
        chain(1, map.scale(3, 5).floor(), map.scale(15, 40).floor(), 0),
        (cover(mix![biome.tier1_terrain, biome.tier2_terrain]), mark(patch)),
        avoid![patch, 2, player, 4],
        map.scale(15, 50),
    );
    map.progress(20);
    map.log("Creating dirt patches");
    map.create_areas(
        chain(1, map.scale(3, 5).floor(), map.scale(15, 40).floor(), 0),
        (cover(mix![biome.tier3_terrain]), mark(patch)),
        avoid![patch, 2, player, 4],
        map.scale(15, 50),
    );
    map.progress(25);
    map.log("Creating centeral plateau");
    map.create_area(
        chain(2, map.scale(5, 13).floor(), map.scale(35, 200).floor(), f64::INFINITY)
            .starting_with(&[map.scale(18, 68).floor()])
            .at(center),
        (
            layered(terrains![biome.terrain("lakebed2"), biome.terrain("lakebed1")], &[6.0]),
            raise(height_offset_valley, 8),
            mark(cp),
        ),
        avoid![player, 18],
    );
    map.progress(30);
    map.log("Creating hills");
    for _ in times(map.scale(20, 80)) {
        map.create_mountain(
            &Mountain {
                height: map.scale(40, 60).floor(),
                min_radius: map.scale(3, 4).floor(),
                max_radius: map.scale(6, 12).floor(),
                circles: map.scale(4, 10).floor(),
                terrain: Some(biome.cliff),
                class: hill,
                reach: 14.0,
                first: Vec::new(),
            },
            &avoid![player, 7, cp, 5, hill, map.scale(18, 25).floor()],
            vec2(map.random.below(0, map.size()), map.random.below(0, map.size())),
        );
    }
    map.progress(35);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(500, 2500, 0.7);
    let kinds = [
        terrains![
            mix![biome.main_terrain, biome.forest_floor1, forest_o],
            mix![biome.forest_floor1, forest_o]
        ],
        terrains![
            mix![biome.main_terrain, biome.forest_floor1, forest_o],
            mix![biome.forest_floor1, forest_o]
        ],
    ];
    let forest_size = forest_trees / (map.scale(3, 6) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(
                map.scale(1, 2).floor(),
                map.scale(2, 5).floor(),
                (forest_size / map.scale(8, 3).floor()).floor(),
                f64::INFINITY,
            ),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 6, forest, 10, hill, 1, cp, 1],
            num,
        );
    }
    map.progress(50);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            any_item(&bushes, 2, 4, 0, 2),
        ])
        .marking(rock),
        avoid![forest, 1, player, 10, rock, 10, hill, 1, cp, 1],
        map.scale(2, 8),
    );

    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3), any_item(&bushes, 2, 4, 0, 2)]).marking(rock),
        avoid![forest, 1, player, 10, rock, 10, hill, 1, cp, 1],
        map.scale(2, 8),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4), any_item(&bushes, 2, 4, 0, 2)]).marking(metal),
        avoid![forest, 1, player, 10, metal, 10, rock, 5, hill, 1, cp, 1],
        map.scale(2, 8),
    );

    map.log("Creating centeral stone mines");
    map.scatter(
        &group([
            item(biome.stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(biome.stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            any_item(&bushes, 2, 4, 0, 2),
        ])
        .marking(rock),
        stay![cp, 6],
        5.0 * map.scale(5, 30),
    );

    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(biome.stone_small, 2, 5, 1, 3), any_item(&bushes, 2, 4, 0, 2)]).marking(rock),
        stay![cp, 6],
        5.0 * map.scale(5, 30),
    );
    map.log("Creating centeral metal mines");
    map.scatter(
        &group([item(biome.metal_large, 1, 1, 0, 4), any_item(&bushes, 2, 4, 0, 2)]).marking(metal),
        stay![cp, 6],
        5.0 * map.scale(5, 30),
    );
    map.progress(60);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(biome.rock_medium, 1, 3, 0, 1)]),
        avoid![forest, 0, player, 0, hill, 0],
        map.scale(16, 262),
    );
    map.progress(65);
    map.log("Creating bushes");
    map.scatter(
        &group([item(biome.actor("bush2"), 1, 2, 0, 1), item(biome.actor("bush1"), 1, 3, 0, 2)]),
        avoid![forest, 0, player, 0, hill, 0],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating goat");
    map.scatter(
        &group([item(biome.object("thirdHuntableAnimal"), 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 1, hill, 1, food, 20, cp, 2],
        3 * player_count,
    );
    map.log("Creating sheep");
    map.scatter(
        &group([item(biome.secondary_huntable_animal, 2, 3, 0, 2)]).marking(food),
        avoid![forest, 0, player, 1, hill, 1, food, 20, cp, 2],
        3 * player_count,
    );
    map.log("Creating grape bush");
    map.scatter(
        &group([item(biome.fruit_bush, 5, 7, 0, 4)]).marking(food),
        avoid![forest, 0, player, 20, hill, 1, food, 10, cp, 2],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.log("Creating camels");
    map.scatter(
        &group([item(biome.main_huntable_animal, 2, 3, 0, 2)]).marking(food),
        stay![cp, 2],
        3 * player_count,
    );
    map.progress(90);

    map.create_straggler_trees(
        &[biome.tree1],
        avoid![forest, 1, hill, 1, player, 1, base_resource, 6, metal, 6, rock, 6, cp, 2],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, avoid![forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
}
