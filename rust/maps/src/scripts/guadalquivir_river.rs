//! Guadalquivir River: Players start in the shores of the Mediterranean Sea with a river flowing between them.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass = mix!["medit_grass_field_a", "medit_grass_field_b"];
    let forest_floor_c = "medit_plants_dirt";
    let forest_floor_p = "medit_grass_shrubs";
    let grass_a = "medit_grass_field_b";
    let grass_b = "medit_grass_field_brown";
    let grass_c = "medit_grass_field_dry";
    let road = "medit_city_tile";
    let road_wild = "medit_city_tile";
    let grass_patch = "medit_grass_shrubs";
    let shore = "sand_grass_25";
    let water = "medit_sand_wet";
    let poplar = "gaia/tree/poplar";
    let apple = "gaia/fruit/apple";
    let carob = "gaia/tree/carob";
    let berry_bush = "gaia/fruit/berry_01";
    let deer = "gaia/fauna_deer";
    let fish = "gaia/fish/generic";
    let sheep = "gaia/fauna_sheep";
    let stone_large = "gaia/rock/mediterranean_large";
    let stone_small = "gaia/rock/mediterranean_small";
    let metal_large = "gaia/ore/mediterranean_large";
    let grass_actor = "actor|props/flora/grass_soft_large_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let lillies = "actor|props/flora/water_lillies.xml";
    let rock_large = "actor|geology/stone_granite_large.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let bush_medium = "actor|props/flora/bush_medit_me.xml";
    let bush_small = "actor|props/flora/bush_medit_sm.xml";
    let forest_p = mix![grown(forest_floor_p, poplar), forest_floor_p];
    let forest_c = mix![grown(forest_floor_c, carob), forest_floor_c];
    let height_sea_ground = -3.0;
    let height_shallow = -1.5;
    let height_shore = 2.0;
    let height_land = 3.0;
    map.start(height_sea_ground, water);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let forest = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let land = map.new_class();
    let river = map.new_class();
    let shallow = map.new_class();
    map.log("Create the continent body");
    let start_angle = map.random.angle();
    let continent_center = vec2(map.tiles(0.5), map.tiles(0.7)).rotate_around(start_angle, center).round();

    map.create_area(
        chain(2, map.scale(5, 12).floor(), map.scale(60, 700).floor(), f64::INFINITY)
            .starting_with(&[map.tiles(0.49).floor()])
            .at(continent_center),
        (cover(grass), level(height_land, 4), mark(land)),
        ANYWHERE,
    );

    let player_ids = map.players_by_team();
    let player_position = map.places_on_arcs(
        &player_ids,
        continent_center,
        map.tiles(0.35),
        -start_angle - 0.5 * PI,
        0.0,
        0.65 * PI,
    );

    map.place_bases(
        &Placement::new(player_ids, player_position),
        &Base {
            defence: Defence::None,
            city: Some(City::new(road_wild, road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::new(poplar, 2)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);

    map.create_river(&River {
        parallel: true,
        constraint: stay![land, 0],
        start: vec2(center.x, map.size()).rotate_around(start_angle, center),
        end: vec2(center.x, 0).rotate_around(start_angle, center),
        width: map.tiles(0.07),
        fade: map.scale(3, 12),
        deviation: 1.0,
        bed: height_sea_ground,
        land: height_shore,
        meander_short: 12.0,
        in_water: Some(&|position, height, z| {
            map.mark(river, position);
            map.cover(position, water.into());

            if height < height_shallow && (z > 0.3 && z < 0.4 || z > 0.5 && z < 0.6 || z > 0.7 && z < 0.8) {
                map.set_height(position, height_shallow);
                map.mark(shallow, position);
            }
        }),
        ..River::default()
    });

    map.cover_heights(1, 3, Limits::Neither, shore);
    map.cover_heights(-8, 1, Limits::Highest, water);
    map.create_bumps(avoid![player, 20, river, 1] & stay![land, 3]);
    let (forest_trees, straggler_trees) = map.tree_counts(500, 3000, 0.7);
    map.create_forests(
        Forest::new(grass, forest_floor_p, forest_floor_c, forest_c, forest_p),
        avoid![player, 20, forest, 17, river, 1] & stay![land, 7],
        forest,
        forest_trees,
    );

    map.progress(50);
    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![mix![grass, grass_a], mix![grass_a, grass_b], mix![grass_b, grass_c]],
        &[1.0, 1.0],
        avoid![forest, 0, dirt, 3, player, 8, river, 1] & stay![land, 7],
        map.scale(15, 45),
        dirt,
    );

    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        grass_patch,
        avoid![forest, 0, dirt, 3, player, 8, river, 1] & stay![land, 7],
        map.scale(15, 45),
        dirt,
    );
    map.progress(55);
    map.log("Creating stone mines");
    map.create_mines(
        [
            vec![
                item(stone_small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(stone_large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ],
            vec![item(stone_small, 2, 5, 1, 3)],
        ],
        avoid![forest, 1, player, 20, rock, 10, river, 1] & stay![land, 5],
        rock,
    );

    map.log("Creating metal mines");
    map.create_mines(
        [vec![item(metal_large, 1, 1, 0, 4)]],
        avoid![forest, 1, player, 20, metal, 10, rock, 5, river, 1] & stay![land, 5],
        metal,
    );
    map.progress(65);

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
        avoid![player, 1, dirt, 1, river, 1] & stay![land, 6],
    );

    map.log("Create water decoration in the shallow parts");
    map.create_decoration(
        [
            (vec![item(reeds, 1, 3, 0, 1)], map.scale_area(800)),
            (vec![item(lillies, 1, 2, 0, 1)], map.scale_area(800)),
        ],
        stay![shallow, 0],
    );

    map.progress(70);

    map.create_food(
        [
            (vec![item(deer, 5, 7, 0, 4)], 3 * player_count),
            (vec![item(sheep, 2, 3, 0, 2)], 3 * player_count),
        ],
        avoid![forest, 0, player, 20, food, 20, river, 1] & stay![land, 3],
        food,
    );

    map.create_food(
        [(
            vec![item(berry_bush, 5, 7, 0, 4)],
            map.random.whole(1, 4) * player_count as f64 + 2.0,
        )],
        avoid![forest, 0, player, 20, food, 10, river, 1] & stay![land, 3],
        food,
    );

    map.create_food([(vec![item(fish, 2, 3, 0, 2)], 40 * player_count)], avoid![land, 2, food, 8], food);
    map.progress(85);

    map.create_straggler_trees(
        &[poplar, carob, apple],
        avoid![forest, 1, player, 9, metal, 6, rock, 6, river, 1] & stay![land, 7],
        forest,
        straggler_trees,
    );

    map.place_nomads(player, stay![land, 4] & avoid![forest, 1, metal, 4, rock, 4, food, 2]);
    map.set_sky("cumulus");
    map.set_water_color(0.2, 0.312, 0.522);
    map.set_water_tint(0.1, 0.1, 0.8);
    map.set_water_waviness(4);
    map.set_water_type("lake");
    map.set_water_murkiness(0.73);
    map.set_fog_factor(0.3);
    map.set_fog_thickness(0.25);
    map.set_effect("hdr");
    map.set_contrast(0.62);
    map.set_saturation(0.51);
    map.set_bloom(0.12);
}
