//! Fortress: Players start in a ready-made fortress with piles of resources.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass = mix!["temperate_grass_04", "temperate_grass_03", "temperate_grass_04"];
    let forest_floor = "temperate_forestfloor_01";
    let grass_a = "temperate_grass_05";
    let grass_b = "temperate_grass_02";
    let grass_c = "temperate_grass_mud_01";
    let hill = "temperate_rocks_dirt_01";
    let cliff = mix!["temperate_cliff_01", "temperate_cliff_02"];
    let road = "temperate_paving_03";
    let grass_patch = "temperate_grass_dirt_01";
    let shore = "temperate_grass_mud_01";
    let water = "temperate_mud_01";
    let beech = "gaia/tree/euro_beech_aut";
    let oak = "gaia/tree/oak_aut";
    let pine = "gaia/tree/pine";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let sheep = "gaia/fauna_rabbit";
    let berry_bush = "gaia/fruit/berry_01";
    let stone_large = "gaia/rock/temperate_large";
    let stone_small = "gaia/rock/temperate_small";
    let metal_large = "gaia/ore/temperate_01";
    let metal_small = "gaia/ore/temperate_small";
    let food_treasure = "gaia/treasure/food_bin";
    let wood_treasure = "gaia/treasure/wood";
    let stone_treasure = "gaia/treasure/stone";
    let metal_treasure = "gaia/treasure/metal";
    let grass_actor = "actor|props/flora/grass_soft_dry_small_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_dry_large.xml";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let reeds = "actor|props/flora/reeds_pond_dry.xml";
    let lillies = "actor|props/flora/water_lillies.xml";
    let bush_medium = "actor|props/flora/bush_medit_me_dry.xml";
    let bush_small = "actor|props/flora/bush_medit_sm_dry.xml";
    let forest_d = mix![grown(forest_floor, beech), forest_floor];
    let forest_o = mix![grown(forest_floor, oak), forest_floor];
    let forest_p = mix![grown(forest_floor, pine), forest_floor];
    let height_sea_ground = -4.0;
    let height_land = 3.0;
    map.start(height_land, grass);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill_class = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let treasures = [
        (food_treasure, 5.0),
        (wood_treasure, 5.0),
        (metal_treasure, 4.0),
        (stone_treasure, 2.0),
    ];
    let players = map.place_in_any_circle(map.tiles(0.35));
    map.log("Creating playerbases");
    let player_angle = BUILDING_ANGLE;
    for i in 0..player_count {
        if map.settings.nomad {
            break;
        }

        // CC and units
        let units = map.starting_entities(players.ids[i]);
        let foot: Vec<_> = units
            .iter()
            .copied()
            .filter(|(name, _)| name.contains("female") || name.contains("infantry"))
            .collect();
        map.place_entities(players.positions[i], players.ids[i], &units, 6);
        map.place_entities(players.positions[i], players.ids[i], &foot, 8);

        // Treasure
        for (j, (treasure, count)) in treasures.into_iter().enumerate() {
            map.place_group(
                &group([item(treasure, count, count, 0, 2)]).overlapping().marking(base_resource),
                players.positions[i] + vec2(10, 0).rotate(-(j as f64) * PI / 2.0 - player_angle),
                ANYWHERE,
            );
        }

        // Ground texture
        let half = if map.civ(players.ids[i]) == "cart" { 23.0 } else { 21.0 };
        let corner = |j: usize| vec2(half, 0).rotate(j as f64 * PI / 2.0 - player_angle - PI / 4.0) + players.positions[i];
        map.create_area(
            polygon(&[0, 1, 2, 3].map(corner), f64::INFINITY),
            (cover(road), mark(player)),
            ANYWHERE,
        );

        // Fortress
        let wall = [
            "gate", "tower", "long", "cornerIn", "long", "barracks", "tower", "long", "tower", "long", "cornerIn", "long", "stable",
            "tower", "gate", "tower", "long", "cornerIn", "long", "temple", "tower", "long", "tower", "long", "cornerIn", "long", "market",
            "tower",
        ];

        let style = map.stone_walls(players.ids[i]);
        map.walls(&style)
            .owned_by(players.ids[i])
            .fortress(players.positions[i], &wall, player_angle);
    }

    map.log("Creating lakes");
    let num_lakes = round(map.scale(1, 4) * player_count as f64);
    let water_areas = map.create_areas(
        clump(map.scale(100, 250), 0.8, 0.1, f64::INFINITY),
        (
            layered(terrains![shore, water], &[1.0]),
            level(height_sea_ground, 3),
            mark(water_class),
        ),
        avoid![player, 7, water_class, 20],
        num_lakes,
    );

    map.progress(15);
    map.log("Creating reeds");
    map.scatter_in(
        &water_areas,
        &group([item(reeds, 5, 10, 0, 4), item(lillies, 0, 1, 0, 4)]),
        border(water_class, 3, 0) & stay![water_class, 1],
        num_lakes,
    );

    map.progress(25);
    map.log("Creating fish");
    map.scatter_in(
        &water_areas,
        &group([item(fish, 1, 1, 0, 1)]).marking(food),
        stay![water_class, 4] & avoid![food, 8],
        num_lakes / 4.0,
    );
    map.progress(30);
    map.create_bumps(avoid![water_class, 2, player, 5]);
    map.progress(35);

    map.create_hills(
        terrains![cliff, cliff, hill],
        avoid![player, 5, water_class, 5, hill_class, 15],
        hill_class,
        map.scale(1, 4) * player_count as f64,
    );
    map.progress(40);
    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(500, 2500, 0.7);
    let kinds = [
        terrains![mix![forest_floor, grass, forest_d], mix![forest_floor, forest_d]],
        terrains![mix![forest_floor, grass, forest_o], mix![forest_floor, forest_o]],
        terrains![mix![forest_floor, grass, forest_p], mix![forest_floor, forest_p]],
    ];
    let size = forest_trees / (map.scale(3, 6) * player_count as f64);
    let num = (size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            chain(1, map.scale(3, 5).floor(), forest_trees / num, 0.5),
            (layered(kind, &[2.0]), mark(forest)),
            avoid![player, 5, water_class, 3, forest, 15, hill_class, 1],
            num,
        );
    }
    map.progress(50);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![mix![grass, grass_a], mix![grass_a, grass_b], mix![grass_b, grass_c]],
        &[1.0, 1.0],
        avoid![water_class, 1, forest, 0, hill_class, 0, dirt, 5, player, 1],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        grass_patch,
        avoid![water_class, 1, forest, 0, hill_class, 0, dirt, 5, player, 1],
        map.scale(15, 45),
        dirt,
    );
    map.progress(60);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![water_class, 0, forest, 1, player, 5, rock, 10, hill_class, 1],
        rock,
    );
    map.progress(65);
    map.log("Creating metal mines");
    map.create_metal_mines(
        metal_small,
        metal_large,
        metal,
        avoid![water_class, 0, forest, 1, player, 5, metal, 10, rock, 5, hill_class, 1],
        1,
    );
    map.progress(70);

    map.create_decoration(
        [
            (vec![item(rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (vec![item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)], map.scale_area(8)),
            (vec![item(grass_short, 1, 2, 0, 1)], map.scale_area(13)),
            (
                vec![item(grass_actor, 2, 4, 0, 1.8), item(grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(13),
            ),
            (
                vec![item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)],
                map.scale_area(13),
            ),
        ],
        avoid![water_class, 0, forest, 0, player, 1, hill_class, 0],
    );
    map.progress(80);

    map.create_food(
        [
            (vec![item(sheep, 2, 3, 0, 2)], 3 * player_count),
            (vec![item(deer, 5, 7, 0, 4)], 3 * player_count),
        ],
        avoid![water_class, 0, forest, 0, player, 6, hill_class, 1, food, 20],
        food,
    );
    map.progress(85);

    map.create_food(
        [(
            vec![item(berry_bush, 5, 7, 0, 4)],
            map.random.whole(1, 4) * player_count as f64 + 2.0,
        )],
        avoid![water_class, 2, forest, 0, player, 6, hill_class, 1, food, 10],
        food,
    );

    map.progress(90);

    map.create_straggler_trees(
        &[oak, beech, pine],
        avoid![water_class, 1, forest, 1, hill_class, 1, player, 1, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );
    map.progress(95);

    map.place_nomads(
        player,
        avoid![water_class, 2, hill_class, 2, forest, 1, metal, 4, rock, 4, hill_class, 4, food, 2],
    );

    map.set_sky("sunny");
    map.set_water_color(0.157, 0.149, 0.443);
    map.set_water_tint(0.443, 0.42, 0.824);
    map.set_water_waviness(2);
    map.set_water_type("lake");
    map.set_water_murkiness(0.83);
    map.set_fog_factor(0.35);
    map.set_fog_thickness(0.22);
    map.set_fog_color(0.82, 0.82, 0.73);
    map.set_saturation(0.56);
    map.set_contrast(0.56);
    map.set_bloom(0.38);
    map.set_effect("hdr");
}
