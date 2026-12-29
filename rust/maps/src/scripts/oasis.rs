//! Oasis: Players start around a small oasis in the center of the map which holds much of the available wood on the map.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let sand = mix![
        "desert_sand_dunes_100", "desert_dirt_cracks", "desert_sand_smooth", "desert_dirt_rough", "desert_dirt_rough_2",
        "desert_sand_smooth"
    ];
    let dune = mix!["desert_sand_dunes_50"];
    let forest_floor = "desert_forestfloor_palms";
    let dirt = mix![
        "desert_dirt_rough", "desert_dirt_rough", "desert_dirt_rough", "desert_dirt_rough_2", "desert_dirt_rocks_2"
    ];
    let road = "desert_city_tile";
    let road_wild = "desert_city_tile";
    let shore = "dirta";
    let water = "desert_sand_wet";
    let palm_short = "gaia/tree/cretan_date_palm_short";
    let palm_tall = "gaia/tree/cretan_date_palm_tall";
    let bush = "gaia/fruit/grapes";
    let camel = "gaia/fauna_camel";
    let gazelle = "gaia/fauna_gazelle";
    let lion = "gaia/fauna_lion";
    let lioness = "gaia/fauna_lioness";
    let stone_mine = "gaia/rock/desert_large";
    let metal_mine = "gaia/ore/desert_large";
    let flower1 = "actor|props/flora/decals_flowers_daisies.xml";
    let water_flower = "actor|props/flora/water_lillies.xml";
    let reeds_a = "actor|props/flora/reeds_pond_lush_a.xml";
    let reeds_b = "actor|props/flora/reeds_pond_lush_b.xml";
    let rock = "actor|geology/stone_desert_med.xml";
    let bush_a = "actor|props/flora/bush_desert_dry_a.xml";
    let bush_b = "actor|props/flora/bush_desert_dry_a.xml";
    let sand_actor = "actor|particle/blowing_sand.xml";
    let forest_main = mix![grown(forest_floor, palm_short), grown(forest_floor, palm_tall), forest_floor];
    let oasis_forest_light = mix![
        grown(forest_floor, palm_short),
        grown(forest_floor, palm_tall),
        forest_floor,
        forest_floor,
        forest_floor,
        forest_floor,
        forest_floor,
        forest_floor,
        forest_floor
    ];

    let height_sea_ground = -3.0;
    let height_flora_min = -2.5;
    let height_flora_reeds_max = -1.9;
    let height_flora_max = -1.0;
    let height_land = 1.0;
    let height_sand = 3.4;
    let height_oasis_path = 4.0;
    let height_offset_bump = 4.0;
    let height_offset_dune = 18.0;
    map.start(height_land, sand);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let hill = map.new_class();
    let forest = map.new_class();
    let oasis = map.new_class();
    let passage = map.new_class();
    let rock_class = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let water_radius = map.scale(7, 50);
    let shore_distance = map.scale(4, 10);
    let forest_distance = map.scale(6, 20);
    let players = map.place_in_any_circle(map.tiles(0.35));
    map.log("Creating small oasis near the players...");
    let forest_dist = 1.2 * map.base_radius();
    for &position in &players.positions {
        let mut forest_position;
        let mut forest_angle;
        loop {
            forest_angle = PI / 3.0 * map.random.float(1, 2);
            forest_position = around(position, forest_dist, forest_angle);
            let forest = map.create_area(
                clump(70, 1, 0.5, f64::INFINITY).at(forest_position),
                (layered(terrains![forest_floor, forest_main], &[0.0]), mark(base_resource)),
                avoid![base_resource, 0],
            );
            if !forest.is_empty() {
                break;
            }
        }

        let mut flower_position;
        let mut reeds_position;
        loop {
            let water_angle = forest_angle + map.random.float(1, 5) / 3.0 * PI;
            let place = |distance: f64| around(forest_position, distance, water_angle).round();
            flower_position = place(3.0);
            reeds_position = place(5.0);
            let pond = map.create_area(
                clump(disk_area(4.5), 0.9, 0.4, f64::INFINITY).at(place(6.0)),
                (layered(terrains![shore, water], &[1.0]), level(height_sea_ground, 3)),
                avoid![base_resource, 0],
            );
            if !pond.is_empty() {
                break;
            }
        }

        map.place_group(&group([item(flower1, 1, 5, 0, 3)]), flower_position, ANYWHERE);
        map.place_group(&group([item(reeds_a, 1, 3, 0, 0)]), reeds_position, ANYWHERE);
    }
    map.progress(20);

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(road_wild, road).with(mark(player))),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(bush)),
            mines: Some(Mines {
                distance: map.base_radius(),
                angle: (PI / 6.0, PI / 2.0),
                around: map
                    .random
                    .shuffled(&[bush_a, bush_b, palm_short, palm_tall])
                    .iter()
                    .map(|t| item(t, 1, 1, 3, 4))
                    .collect(),
                ..Mines::new([metal_mine, stone_mine])
            }),
            ..Base::new(player, base_resource)
        },
    );
    // Starting trees were set above
    // No decoratives
    map.progress(30);

    map.log("Creating central oasis");
    map.create_area(
        clump(disk_area(forest_distance + shore_distance + water_radius), 0.8, 0.2, f64::INFINITY).at(center),
        (
            layered(terrains![oasis_forest_light, water], &[forest_distance]),
            level(height_sea_ground, forest_distance + shore_distance),
            mark(oasis),
        ),
        ANYWHERE,
    );

    map.progress(40);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump, 3),
        avoid![player, 10, base_resource, 6, oasis, 4],
        map.scale(30, 70),
    );

    map.log("Creating dirt patches");
    map.create_areas(
        clump(80, 0.3, 0.06, f64::INFINITY),
        cover(dirt),
        avoid![player, 10, base_resource, 6, oasis, 4, forest, 4],
        map.scale(15, 50),
    );

    map.log("Creating dunes");
    map.create_areas(
        clump(120, 0.3, 0.06, f64::INFINITY),
        (cover(dune), raise(height_offset_dune, 30)),
        avoid![player, 10, base_resource, 6, oasis, 4, forest, 4],
        map.scale(15, 50),
    );

    map.progress(50);

    if map.size() > 150.0 && map.random.coin() {
        map.log("Creating path though the oasis");
        let path_width = map.scale(7, 18);
        let points = points_on_circle(
            2,
            map.random.angle(),
            water_radius + shore_distance + forest_distance + path_width,
            center,
        )
        .0;
        map.create_area(
            path(points[0], points[1], path_width, 0.4, 1, 0.2, 0, 0),
            (cover(sand), level(height_oasis_path, 5), mark(passage)),
            ANYWHERE,
        );
    }
    map.log("Creating some straggler trees around the passage");
    map.scatter(
        &group([item(palm_tall, 1, 1, 0, 0), item(palm_short, 1, 2, 1, 2), item(bush_a, 0, 2, 1, 3)]).marking(forest),
        stay![passage, 3],
        map.scale(60, 250),
    );
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_mine, 1, 1, 0, 0),
            item(palm_short, 1, 2, 3, 3),
            item(palm_tall, 0, 1, 3, 3),
            item(bush_b, 1, 1, 2, 2),
            item(bush_a, 0, 2, 1, 3),
        ])
        .marking(rock_class),
        avoid![oasis, 10, forest, 1, player, 30, rock_class, 10, base_resource, 2, hill, 1],
        map.scale(6, 25),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([
            item(metal_mine, 1, 1, 0, 0),
            item(palm_short, 1, 2, 2, 3),
            item(palm_tall, 0, 1, 2, 2),
            item(bush_b, 1, 1, 2, 2),
            item(bush_a, 0, 2, 1, 3),
        ])
        .marking(metal),
        avoid![
            oasis, 10, forest, 1, player, 30, metal, 10, base_resource, 2, rock_class, 10, hill, 1
        ],
        map.scale(6, 25),
    );
    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock, 2, 4, 0, 2)]),
        avoid![oasis, 3, forest, 0, player, 10, hill, 1, food, 20],
        30,
    );
    map.progress(70);
    map.log("Creating camels");
    map.scatter(
        &group([item(camel, 1, 2, 0, 4)]).marking(food),
        avoid![oasis, 3, forest, 0, player, 10, hill, 1, food, 20],
        player_count,
    );
    map.progress(75);
    map.log("Creating gazelles");
    map.scatter(
        &group([item(gazelle, 2, 4, 0, 2)]).marking(food),
        avoid![oasis, 3, forest, 0, player, 10, hill, 1, food, 20],
        player_count,
    );
    map.progress(85);
    map.log("Creating oasis animals");
    for _ in times(map.scale(5, 30)) {
        let animal_pos = center + vec2(forest_distance + shore_distance + water_radius, 0).rotate(map.random.angle());

        map.place_group(
            &group([map
                .random
                .pick(&[
                    item(lion, 1, 2, 0, 4),
                    item(lioness, 1, 2, 2, 4),
                    item(gazelle, 4, 6, 1, 5),
                    item(camel, 1, 2, 1, 5),
                ])
                .clone()])
            .marking(food),
            animal_pos,
            ANYWHERE,
        );
    }
    map.progress(90);
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_b, 1, 2, 0, 2), item(bush_a, 2, 4, 0, 2)]).overlapping(),
        avoid![oasis, 2, hill, 1, player, 1, passage, 1],
        map.scale(10, 40),
    );
    let water_flora = group([item(reeds_a, 5, 12, 0, 2), item(reeds_b, 5, 12, 0, 2)]);
    map.log("Creating sand blows and beautifications");
    let mut sandx = 0.0;
    while sandx < map.size() {
        let mut sandz = 0.0;
        while sandz < map.size() {
            let position = vec2(sandx, sandz);
            let height = map.height(position);

            if height > height_sand {
                if map.random.chance((height - height_sand) / 1.4) {
                    map.place_group(&group([item(sand_actor, 0, 1, 0, 2)]), position, ANYWHERE);
                }
            } else if height > height_flora_min && height < height_flora_max {
                if map.random.chance(0.4) {
                    map.place_group(&group([item(water_flower, 1, 4, 1, 2)]), position, ANYWHERE);
                } else if map.random.chance(0.7) && height < height_flora_reeds_max {
                    map.place_group(&water_flora, position, ANYWHERE);
                }

                if map.count_marked(passage, position, 2) != 0.0 {
                    if map.random.chance(0.4) {
                        map.place_group(&group([item(water_flower, 1, 4, 1, 2)]), position, ANYWHERE);
                    } else if map.random.chance(0.7) && height < height_flora_reeds_max {
                        map.place_group(&water_flora, position, ANYWHERE);
                    }
                }
            }
            sandz += 4.0;
        }
        sandx += 4.0;
    }

    map.place_nomads(player, avoid![oasis, 4, forest, 1, metal, 4, rock_class, 4, hill, 4, food, 2]);
    map.set_sky("sunny");
    map.set_sun_color(0.914, 0.827, 0.639);
    map.set_sun_rotation(PI / 3.0);
    map.set_sun_elevation(0.5);
    map.set_water_color(0, 0.227, 0.843);
    map.set_water_tint(0, 0.545, 0.859);
    map.set_water_waviness(1);
    map.set_water_type("clap");
    map.set_water_murkiness(0.5);
    map.set_ambient_color(0.501961, 0.501961, 0.501961);
}
