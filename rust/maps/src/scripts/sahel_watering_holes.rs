//! Sahel Watering Holes: Players start around the map with lines of water between them The African savanna is chocked full of animal life
//! for hunting, while the nearby mineral deposits are plentiful.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass = "savanna_grass_a";
    let forest_floor = "savanna_forestfloor_a";
    let cliff = "savanna_cliff_b";
    let dirt_rocks_a = "savanna_dirt_rocks_c";
    let dirt_rocks_b = "savanna_dirt_rocks_a";
    let dirt_rocks_c = "savanna_dirt_rocks_b";
    let hill = "savanna_cliff_a";
    let road = "savanna_tile_a_red";
    let road_wild = "savanna_tile_a_red";
    let grass_patch = "savanna_grass_b";
    let shore = "savanna_riparian_bank";
    let water = "savanna_riparian_wet";
    let baobab = "gaia/tree/baobab";
    let fig = "gaia/fruit/date";
    let berry_bush = "gaia/fruit/berry_01";
    let wildebeest = "gaia/fauna_wildebeest";
    let fish = "gaia/fish/generic";
    let gazelle = "gaia/fauna_gazelle";
    let elephant = "gaia/fauna_elephant_african_bush";
    let giraffe = "gaia/fauna_giraffe";
    let zebra = "gaia/fauna_zebra";
    let stone_large = "gaia/rock/desert_large";
    let stone_small = "gaia/rock/savanna_small";
    let metal_large = "gaia/ore/savanna_large";
    let grass_actor = "actor|props/flora/grass_savanna.xml";
    let grass_short = "actor|props/flora/grass_medit_field.xml";
    let rock_large = "actor|geology/stone_savanna_med.xml";
    let rock_medium = "actor|geology/stone_savanna_med.xml";
    let bush_medium = "actor|props/flora/bush_desert_dry_a.xml";
    let bush_small = "actor|props/flora/bush_dry_a.xml";
    let forest = mix![grown(forest_floor, baobab), grown(forest_floor, baobab), forest_floor];
    let height_sea_ground = -4.0;
    let height_shallows = -2.0;
    let height_land = 3.0;
    let height_hill = 35.0;
    let height_offset_bump = 2.0;
    map.start(height_land, grass);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill_class = map.new_class();
    let forest_class = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let shallows = map.new_class();
    let players = map.place_in_any_circle(map.tiles(0.35));

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(baobab, 5)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);
    map.log("Creating rivers");
    let river_start = points_on_circle(
        player_count,
        players.start_angle + PI / player_count as f64,
        map.tiles(0.15),
        center,
    )
    .0;
    let river_end = points_on_circle(
        player_count,
        players.start_angle + PI / player_count as f64,
        map.tiles(0.49),
        center,
    )
    .0;

    for i in 0..player_count {
        let neighbor_id = (i + 1) % player_count;

        // Lake near the center
        map.create_area(
            clump(disk_area(map.scale(5, 30)), 0.95, 0.6, f64::INFINITY).at(river_start[i]),
            (level(height_sea_ground, 4), mark(water_class)),
            avoid![player, 5],
        );

        // River between the players
        map.create_area(
            path(
                river_start[i],
                river_end[i],
                map.scale(10, 50),
                0.2,
                3.0 * map.scale(1, 4),
                0.2,
                0.05,
                0,
            ),
            (
                layered(terrains![shore, water, water], &[1.0, 3.0]),
                level(height_sea_ground, 4),
                mark(water_class),
            ),
            avoid![player, 5],
        );

        // Lake near the map border
        map.create_area(
            clump(disk_area(map.scale(5, 22)), 0.95, 0.6, f64::INFINITY).at(river_end[i]),
            (level(height_sea_ground, 4), mark(water_class)),
            avoid![player, 5],
        );

        // Shallows between neighbors
        map.create_passage(&Passage {
            start: players.positions[i],
            end: players.positions[neighbor_id],
            start_width: 10.0,
            end_width: 10.0,
            smooth_width: 4.0,
            start_height: Some(height_shallows),
            end_height: Some(height_shallows),
            constraint: height(f64::NEG_INFINITY, height_shallows),
            class: Some(shallows),
            ..Passage::default()
        });

        // Animals in shallows
        let shallow_position = Vec2::average(&[players.positions[i], players.positions[neighbor_id]]).round();
        let objects = [item(wildebeest, 5, 6, 0, 4), item(elephant, 2, 3, 0, 4)];

        for animals in objects {
            map.place_group(&group([animals]).marking(food), shallow_position, ANYWHERE);
        }
    }

    map.cover_heights(-6, 2, Limits::Lowest, water);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![water_class, 2, player, 20],
        map.scale(100, 200),
    );

    map.log("Creating hills");
    map.create_areas(
        clump(map.scale(20, 150), 0.2, 0.1, f64::INFINITY),
        (
            layered(terrains![grass, cliff, hill], &[1.0, 2.0]),
            level(height_hill, 3),
            mark(hill_class),
        ),
        avoid![player, 20, hill_class, 15, water_class, 3],
        map.scale(1, 4) * player_count as f64,
    );

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(160, 900, 0.02);
    let kinds = [terrains![mix![forest_floor, grass, forest], mix![forest_floor, forest]]];
    let forest_size = forest_trees / (0.5 * map.scale(2, 8) * player_count as f64);
    let num = (forest_size / kinds.len() as f64).floor();
    for &kind in &kinds {
        map.create_areas(
            clump(forest_trees / num, 0.1, 0.1, f64::INFINITY),
            (layered(kind, &[2.0]), mark(forest_class)),
            avoid![player, 20, forest_class, 10, hill_class, 0, water_class, 2],
            num,
        );
    }
    map.progress(50);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![
                        mix![grass, dirt_rocks_a],
                        mix![dirt_rocks_a, dirt_rocks_b],
                        mix![dirt_rocks_b, dirt_rocks_c]
                    ],
                    &[1.0, 1.0],
                ),
                mark(dirt),
            ),
            avoid![water_class, 3, forest_class, 0, hill_class, 0, player, 20],
            map.scale(15, 45),
        );
    }

    map.log("Creating grass patches");
    for size in [map.scale(2, 32), map.scale(3, 48), map.scale(5, 80)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            cover(grass_patch),
            avoid![water_class, 3, forest_class, 0, hill_class, 0, player, 20],
            map.scale(15, 45),
        );
    }
    map.progress(55);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![water_class, 3, forest_class, 1, player, 20, rock, 10, hill_class, 1],
        map.scale(4, 16),
    );

    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 3, forest_class, 1, player, 20, rock, 10, hill_class, 1],
        map.scale(4, 16),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 3, forest_class, 1, player, 20, metal, 10, rock, 5, hill_class, 1],
        map.scale(4, 16),
    );

    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock_medium, 1, 3, 0, 1)]),
        avoid![water_class, 0, forest_class, 0, player, 0, hill_class, 0],
        map.scale(16, 262),
    );
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![water_class, 0, forest_class, 0, player, 0, hill_class, 0],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating wildebeest");
    map.scatter(
        &group([item(wildebeest, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest_class, 0, player, 20, hill_class, 1, food, 5],
        3 * player_count,
    );

    map.progress(75);
    map.log("Creating gazelle");
    map.scatter(
        &group([item(gazelle, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 3, forest_class, 0, player, 20, hill_class, 1, food, 5],
        3 * player_count,
    );

    map.log("Creating elephant");
    map.scatter(
        &group([item(elephant, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 3, forest_class, 0, player, 20, hill_class, 1, food, 5],
        3 * player_count,
    );

    map.log("Creating giraffe");
    map.scatter(
        &group([item(giraffe, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 3, forest_class, 0, player, 20, hill_class, 1, food, 5],
        3 * player_count,
    );

    map.log("Creating zebra");
    map.scatter(
        &group([item(zebra, 2, 3, 0, 2)]).marking(food),
        avoid![water_class, 3, forest_class, 0, player, 20, hill_class, 1, food, 5],
        3 * player_count,
    );

    map.log("Creating fish");
    map.scatter(
        &group([item(fish, 2, 3, 0, 2)]).marking(food),
        avoid![food, 14] & stay![water_class, 6],
        35 * player_count,
    );
    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest_class, 0, player, 20, hill_class, 1, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[baobab, baobab, baobab, fig],
        avoid![water_class, 5, forest_class, 1, hill_class, 1, player, 12, metal, 6, rock, 6],
        forest_class,
        straggler_trees,
    );

    let planetm = 4.0;
    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![water_class, 2, hill_class, 2, player, 2],
        planetm * map.scale(13, 200),
    );
    map.progress(90);
    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(grass_actor, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![water_class, 3, hill_class, 2, player, 2, forest_class, 0],
        planetm * map.scale(13, 200),
    );

    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![water_class, 2, hill_class, 1, player, 1],
        planetm * map.scale(13, 200),
    );
    map.place_nomads(
        player,
        avoid![water_class, 4, hill_class, 4, forest_class, 1, metal, 4, rock, 4, food, 2],
    );
    map.set_sky("sunny");
    map.set_sun_rotation(map.random.angle());
    map.set_sun_elevation(PI * map.random.float(1.0 / 5.0, 1.0 / 4.0));
    // greyish
    map.set_water_color(0.478, 0.42, 0.384);
    // reddish
    map.set_water_tint(0.58, 0.22, 0.067);
    map.set_water_murkiness(0.87);
    map.set_water_waviness(0.5);
    map.set_water_type("clap");
}
