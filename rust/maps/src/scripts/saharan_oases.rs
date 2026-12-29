//! Saharan Oases: Each players starts near a lush oasis in a large, desolate desert.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = "desert_sand_dunes_100";
    let city = "desert_city_tile";
    let city_plaza = "desert_city_tile_plaza";
    let fine_sand = "desert_sand_smooth";
    let dirt1 = "desert_dirt_rough_2";
    let sand_dunes = "desert_sand_dunes_50";
    let dirt2 = "desert_dirt_rough";
    let dirt_cracks = "desert_dirt_cracks";
    let shore = "desert_shore_stones";
    let water_deep = "desert_shore_stones_wet";
    let lush = "desert_grass_a";
    let s_lush = "desert_grass_a_sand";
    let grape_bush = "gaia/fruit/grapes";
    let camel = "gaia/fauna_camel";
    let gazelle = "gaia/fauna_gazelle";
    let goat = "gaia/fauna_goat";
    let stone_large = "gaia/rock/badlands_large";
    let stone_small = "gaia/rock/desert_small";
    let metal_large = "gaia/ore/desert_large";
    let date_palm = "gaia/tree/date_palm";
    let s_date_palm = "gaia/tree/cretan_date_palm_short";
    let wood_treasure = "gaia/treasure/wood";
    let food_treasure = "gaia/treasure/food_bin";
    let bush1 = "actor|props/flora/bush_desert_a.xml";
    let bush2 = "actor|props/flora/bush_desert_dry_a.xml";
    let bush3 = "actor|props/flora/bush_medit_sm_dry.xml";
    let bush4 = "actor|props/flora/plant_desert_a.xml";
    let decorative_rock = "actor|geology/stone_desert_med.xml";
    let forest = mix![grown(lush, date_palm), grown(lush, s_date_palm), lush];
    let height_land = 1.0;
    let height_offset_oasis = -3.0;
    map.start(height_land, primary);
    let center = map.center();
    let player = map.new_class();
    let forest_class = map.new_class();
    let water = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let treasure = map.new_class();
    let players = map.place_in_any_circle(map.tiles(0.35));

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(city_plaza, city)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(grape_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::usual(s_date_palm)),
            decoration: Some(Decoration::new(bush1)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(30);
    map.log("Creating oases");
    let oasis_radius = map.tiles(map.scale(0.19, 0.22));
    for &angle in &players.angles {
        let position = around(center, oasis_radius, angle);
        map.create_area(
            clump(disk_area(map.scale(16, 60)) * 0.185, 0.6, 0.15, 0).at(position),
            (
                layered(
                    terrains![s_lush, mix![lush, forest], mix![lush, forest], shore, shore, water_deep],
                    &[2.0, 2.0, 1.0, 3.0, 1.0],
                ),
                raise(height_offset_oasis, 10),
                mark(water),
            ),
            ANYWHERE,
        );
    }
    map.progress(50);
    map.log("Creating grass patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![mix![dirt1, sand_dunes], mix![sand_dunes, dirt2], mix![dirt2, dirt1]],
                    &[1.0, 1.0],
                ),
                mark(dirt),
            ),
            avoid![forest_class, 0, player, 0, water, 1, dirt, 5],
            map.scale(15, 45),
        );
    }
    map.progress(55);
    map.log("Creating dirt patches");
    for size in [map.scale(3, 48), map.scale(5, 84), map.scale(8, 128)] {
        map.create_areas(
            clump(size, 0.3, 0.06, 0.5),
            (
                layered(
                    terrains![mix![dirt2, dirt_cracks], mix![dirt2, fine_sand], mix![dirt_cracks, fine_sand]],
                    &[1.0, 1.0],
                ),
                mark(dirt),
            ),
            avoid![forest_class, 0, dirt, 5, player, 0, water, 1],
            map.scale(15, 45),
        );
    }
    map.progress(60);
    map.log("Creating stone mines");
    map.scatter(
        &group([
            item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
            item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
        ])
        .marking(rock),
        avoid![forest_class, 1, player, 26, rock, 10, water, 1],
        2.0 * map.scale(4, 16),
    );
    map.log("Creating small stone quarries");
    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![forest_class, 1, player, 26, rock, 10, water, 1],
        2.0 * map.scale(4, 16),
    );
    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![forest_class, 1, player, 26, metal, 10, rock, 5, water, 1],
        2.0 * map.scale(4, 16),
    );

    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(decorative_rock, 1, 3, 0, 1)]),
        avoid![water, 1, forest_class, 0, player, 0],
        map.scale(16, 262),
    );
    map.log("Creating shrubs");
    map.scatter(
        &group([
            item(bush2, 1, 2, 0, 1),
            item(bush1, 1, 3, 0, 2),
            item(bush4, 1, 2, 0, 1),
            item(bush3, 1, 3, 0, 2),
        ]),
        avoid![water, 1, player, 0],
        map.scale(10, 100),
    );
    map.log("Creating small decorative rocks on mines");
    map.scatter(
        &group([item(decorative_rock, 1, 3, 0, 1)]),
        stay![rock, 0],
        5.0 * map.scale(16, 262),
    );
    map.scatter(
        &group([item(decorative_rock, 1, 3, 0, 1)]),
        stay![metal, 0],
        5.0 * map.scale(16, 262),
    );
    map.log("Creating gazelles");
    map.scatter(
        &group([item(gazelle, 5, 7, 0, 4)]).marking(food),
        border(water, 8, 5),
        6.0 * map.scale(5, 20),
    );
    map.log("Creating goats");
    map.scatter(
        &group([item(goat, 2, 4, 0, 3)]).marking(food),
        border(water, 8, 5),
        5.0 * map.scale(5, 20),
    );
    map.log("Creating treasures");
    map.scatter(
        &group([item(food_treasure, 1, 1, 0, 2)]).marking(treasure),
        border(water, 8, 5),
        3.0 * map.scale(5, 20),
    );
    map.scatter(
        &group([item(wood_treasure, 1, 1, 0, 2)]).marking(treasure),
        border(water, 8, 5),
        3.0 * map.scale(5, 20),
    );
    map.log("Creating camels");
    map.scatter(
        &group([item(camel, 2, 4, 0, 2)]).marking(food),
        border(water, 14, 5),
        5.0 * map.scale(5, 20),
    );
    map.place_nomads(player, avoid![water, 4, forest_class, 1, metal, 4, rock, 4, food, 2, treasure, 2]);
    map.set_sky("sunny");
    map.set_sun_color(0.746, 0.718, 0.539);
    map.set_water_color(0, 0.227, 0.843);
    map.set_water_tint(0, 0.545, 0.859);
    map.set_water_waviness(1);
    map.set_water_type("clap");
    map.set_water_murkiness(0.5);
}
