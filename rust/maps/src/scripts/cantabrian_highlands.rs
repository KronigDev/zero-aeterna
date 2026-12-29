//! Cantabrian Highlands: Each player starts on a hill surrounded by steep cliffs.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let grass = mix![biome.tier1_terrain, biome.tier2_terrain];

    let forest_d = mix![
        grown(biome.forest_floor2, biome.tree1),
        grown(biome.forest_floor2, biome.tree2),
        biome.forest_floor2
    ];
    let forest_p = mix![
        grown(biome.forest_floor1, biome.tree4),
        grown(biome.forest_floor1, biome.tree5),
        biome.forest_floor1
    ];

    let height_sea_ground = -7.0;
    let height_land = 3.0;
    let height_hill = 20.0;
    map.start(height_land, biome.main_terrain);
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
    let player_hill_radius = map.base_radius() / (if map.settings.nomad { 1.5 } else { 1.0 });
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.02) + 7.0, 0.0);
    map.log("Creating player hills and ramps");
    let hills: Vec<Stronghold> = if players.strongholds.is_empty() {
        (0..player_count)
            .map(|i| Stronghold {
                position: players.positions[i],
                angle: players.angles[i],
                radius: 0.0,
            })
            .collect()
    } else {
        players.strongholds.clone()
    };
    for Stronghold { position, angle, radius } in hills {
        let hill_radius = radius + player_hill_radius;
        map.create_area(
            clump(disk_area(hill_radius), 0.95, 0.6, f64::INFINITY).at(position),
            (
                layered(terrains![biome.cliff, biome.hill], &[2.0]),
                level(height_hill, 2),
                mark(player),
            ),
            ANYWHERE,
        );

        let angle = angle + PI * (1.0 + map.random.float(-1, 1) * map.tiles(0.005) / 8.0);
        map.create_passage(&Passage {
            start: around(position, hill_radius + 5.0 + map.tiles(0.02), angle),
            end: around(position, hill_radius - 3.0, angle),
            start_width: 10.0,
            end_width: 10.0,
            smooth_width: 2.0,
            class: Some(player),
            terrain: Some(biome.hill),
            edge_terrain: Some(biome.cliff),
            ..Passage::default()
        });
    }

    map.place_bases(
        &players,
        &Base {
            defence: Defence::None,
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 2)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(10);
    map.log("Creating lakes");
    let num_lakes = round(map.scale(1, 4) * player_count as f64);
    let water_areas = map.create_areas(
        clump(map.scale(100, 250), 0.8, 0.1, f64::INFINITY),
        (
            layered(terrains![biome.shore_blend, biome.shore, biome.water], &[1.0, 1.0]),
            level(height_sea_ground, 6),
            mark(water),
        ),
        avoid![player, 2, water, 20],
        num_lakes,
    );
    map.progress(15);
    map.log("Creating reeds");
    map.place_groups_in(
        &water_areas,
        &group([item(biome.reeds, 5, 10, 0, 4), item(biome.lilies, 0, 1, 0, 4)]),
        border(water, 3, 0) & stay![water, 1],
        (num_lakes, 100),
    );
    map.progress(20);
    map.log("Creating fish");
    map.place_groups_in(
        &water_areas,
        &group([item(biome.fish, 1, 1, 0, 1)]).marking(food),
        stay![water, 4] & avoid![food, 8],
        (num_lakes / 4.0, 50),
    );
    map.progress(25);
    map.create_bumps(avoid![water, 2, player, 0]);
    map.progress(30);

    map.create_hills(
        terrains![biome.cliff, biome.cliff, biome.hill],
        avoid![player, 2, water, 5, hill, 15],
        hill,
        map.scale(1, 4) * player_count as f64,
    );
    map.progress(35);
    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    map.create_default_forests(
        Forest::new(grass, biome.forest_floor2, biome.forest_floor1, forest_p, forest_d),
        avoid![player, 1, water, 3, forest, 17, hill, 1],
        forest,
        forest_trees,
    );
    map.progress(40);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            mix![grass, biome.tier2_terrain],
            mix![biome.tier2_terrain, biome.tier3_terrain],
            mix![biome.tier3_terrain, biome.tier4_terrain]
        ],
        &[1.0, 1.0],
        avoid![water, 1, forest, 0, hill, 0, dirt, 5, player, 0],
        map.scale(15, 45),
        dirt,
    );
    map.progress(45);
    map.log("Creating grass patches");
    map.create_layered_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        terrains![biome.tier2_terrain, biome.tier1_terrain],
        &[1.0],
        avoid![water, 1, forest, 0, hill, 0, dirt, 5, player, 0],
        map.scale(15, 45),
        dirt,
    );
    map.progress(50);
    map.log("Creating metal mines");
    map.create_metal_mines(
        biome.metal_small,
        biome.metal_large,
        metal,
        avoid![water, 0, forest, 0, player, map.scale(15, 25), hill, 1],
        1,
    );

    map.log("Creating stone mines");
    map.create_stone_mines(
        biome.stone_small,
        biome.stone_large,
        rock,
        avoid![water, 0, forest, 0, player, map.scale(15, 25), hill, 1, metal, 10],
        1,
    );

    map.progress(60);

    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], map.scale_area(13)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(13),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                map.scale_area(13),
            ),
        ],
        avoid![water, 0, forest, 0, player, 0, hill, 0],
    );
    map.progress(70);

    map.create_food(
        [
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 3 * player_count),
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * player_count),
        ],
        avoid![water, 0, forest, 0, player, 1, hill, 1, food, 20],
        food,
    );
    map.progress(80);

    map.create_food(
        [(
            vec![item(biome.fruit_bush, 5, 7, 0, 4)],
            map.random.whole(1, 4) * player_count as f64 + 2.0,
        )],
        avoid![water, 3, forest, 0, player, 20, hill, 1, food, 10],
        food,
    );
    map.progress(85);

    map.create_straggler_trees(
        &[biome.tree1, biome.tree2, biome.tree4, biome.tree3],
        avoid![water, 1, forest, 1, hill, 1, player, 1, metal, 6, rock, 6],
        forest,
        straggler_trees,
    );
    map.progress(90);
    map.place_nomads(player, avoid![water, 4, forest, 1, metal, 4, rock, 4, hill, 4, food, 2]);
    map.set_sky("cirrus");
    // muddy brown
    map.set_water_color(0.447, 0.412, 0.322);
    map.set_water_tint(0.447, 0.412, 0.322);
    map.set_water_murkiness(1);
    map.set_water_waviness(3);
    map.set_water_type("lake");
    map.set_fog_thickness(0.25);
    map.set_fog_factor(0.4);
}
