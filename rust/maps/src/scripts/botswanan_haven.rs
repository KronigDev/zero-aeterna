//! Botswanan Haven: Botswanan Africa during the wet season, a land which was arid and inhospitable just weeks before has come to life
//! totally transformed.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass_a = "savanna_shrubs_a_wetseason";
    let grass_b = "savanna_shrubs_a";
    let cliff = "savanna_cliff_a";
    let hill = "savanna_grass_a_wetseason";
    let mud = "savanna_mud_a";
    let shore_blend = "savanna_grass_b_wetseason";
    let shore = "savanna_riparian_wet";
    let water = "savanna_mud_a";
    let city_tile = "savanna_tile_a";
    let bush = "gaia/tree/bush_temperate";
    let baobab = "gaia/tree/baobab";
    let toona = "gaia/tree/toona";
    let berry_bush = "gaia/fruit/berry_01";
    let gazelle = "gaia/fauna_gazelle";
    let zebra = "gaia/fauna_zebra";
    let wildebeest = "gaia/fauna_wildebeest";
    let lion = "gaia/fauna_lion";
    let rhino = "gaia/fauna_rhinoceros_white";
    let crocodile = "gaia/fauna_crocodile_nile";
    let elephant = "gaia/fauna_elephant_north_african";
    let elephant_infant = "gaia/fauna_elephant_african_infant";
    let lioness = "gaia/fauna_lioness";
    let rabbit = "gaia/fauna_rabbit";
    let stone_large = "gaia/rock/temperate_large";
    let stone_small = "gaia/rock/savanna_small";
    let metal_large = "gaia/ore/savanna_large";
    let grass = "actor|props/flora/grass_field_lush_tall.xml";
    let grass2 = "actor|props/flora/grass_tropic_field_tall.xml";
    let grass_short = "actor|props/flora/grass_soft_large.xml";
    let rock_large = "actor|geology/stone_granite_med.xml";
    let rock_medium = "actor|geology/stone_granite_med.xml";
    let reeds = "actor|props/flora/reeds_pond_lush_a.xml";
    let reeds2 = "actor|props/flora/reeds_pond_lush_b.xml";
    let lillies = "actor|props/flora/water_lillies.xml";
    let bush_medium = "actor|props/flora/bush_tropic_b.xml";
    let bush_small = "actor|props/flora/bush_tropic_a.xml";
    let shrub = "actor|props/flora/shrub_tropic_plant_flower.xml";
    let flower = "actor|props/flora/flower_bright.xml";
    let palm = "actor|props/flora/shrub_fanpalm.xml";
    let height_marsh = -2.0;
    let height_land = 3.0;
    let height_hill = 15.0;
    let height_offset_bump1 = 2.0;
    let height_offset_bump2 = 1.0;
    map.start(height_land, shore_blend);
    let player_count = map.player_count();
    let player = map.new_class();
    let hill_class = map.new_class();
    let water_class = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let forest = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(city_tile, city_tile)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large, stone_large])),
            trees: Some(Trees::usual(baobab)),
            decoration: Some(Decoration::new(grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(15);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.6, 0.1, f64::INFINITY),
        raise(height_offset_bump1, 2),
        avoid![player, 13],
        map.scale(300, 800),
    );

    map.log("Creating hills");
    map.create_areas(
        chain(1, map.scale(4, 6).floor(), map.scale(16, 40).floor(), 0.5),
        (layered(terrains![cliff, hill], &[2.0]), level(height_hill, 2), mark(hill_class)),
        avoid![player, 20, hill_class, 15, water_class, 0],
        map.scale(1, 4) * player_count as f64 * 3.0,
    );

    map.log("Creating marshes");
    for _ in 0..2 {
        map.create_areas(
            chain(1, map.scale(6, 12).floor(), map.scale(15, 60).floor(), 0.8),
            (
                layered(terrains![shore_blend, shore, water], &[1.0, 1.0]),
                level(height_marsh, 3),
                mark(water_class),
            ),
            avoid![player, 25, water_class, round(map.scale(7, 16) * map.random.float(0.8, 1.35))],
            map.scale(4, 20),
        );
    }

    map.log("Creating reeds");
    map.scatter(
        &group([item(reeds, 20, 40, 0, 4), item(reeds2, 20, 40, 0, 4), item(lillies, 10, 30, 0, 4)]),
        stay![water_class, 1],
        map.scale(400, 1000),
    );
    map.progress(40);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.3, 0.06, f64::INFINITY),
        raise(height_offset_bump2, 2),
        stay![water_class, 2],
        map.scale(50, 100),
    );

    map.log("Creating mud patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        map.create_areas(
            chain(2, map.scale(3, 6).floor(), size, f64::INFINITY),
            (layered(terrains![grass_a, grass_b, mud], &[1.0, 1.0]), mark(dirt)),
            avoid![water_class, 1, hill_class, 0, dirt, 5, player, 8],
            map.scale(15, 45),
        );
    }
    map.progress(50);
    map.log("Creating stone mines");
    map.scatter(
        &group([item(stone_small, 0, 2, 0, 4), item(stone_large, 1, 1, 0, 4)]).marking(rock),
        avoid![water_class, 0, player, 20, rock, 10, hill_class, 1],
        map.scale(4, 16),
    );

    map.scatter(
        &group([item(stone_small, 2, 5, 1, 3)]).marking(rock),
        avoid![water_class, 0, player, 20, rock, 10, hill_class, 1],
        map.scale(4, 16),
    );

    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![water_class, 0, player, 20, metal, 10, rock, 5, hill_class, 1],
        map.scale(4, 16),
    );
    map.progress(60);
    map.log("Creating small decorative rocks");
    map.scatter(&group([item(rock_medium, 1, 3, 0, 1)]), avoid![player, 1], map.scale(16, 262));
    map.progress(65);
    map.log("Creating large decorative rocks");
    map.scatter(
        &group([item(rock_large, 1, 2, 0, 1), item(rock_medium, 1, 3, 0, 2)]),
        avoid![water_class, 0, forest, 0, player, 0, hill_class, 0],
        map.scale(8, 131),
    );
    map.progress(70);
    map.log("Creating lions");
    map.scatter(
        &group([item(lion, 0, 1, 0, 4), item(lioness, 2, 3, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11, hill_class, 1],
        map.scale(4, 12),
    );

    map.log("Creating zebras");
    map.scatter(
        &group([item(zebra, 4, 6, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, hill_class, 1, food, 13],
        3 * player_count,
    );

    map.log("Creating wildebeest");
    map.scatter(
        &group([item(wildebeest, 2, 4, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, hill_class, 1, food, 13],
        3 * player_count,
    );

    map.log("Creating crocodiles");
    map.scatter(
        &group([item(crocodile, 2, 3, 0, 4)]).marking(food),
        avoid![forest, 0, player, 20, hill_class, 1, food, 13] & stay![water_class, 3],
        5 * player_count,
    );

    map.log("Creating gazelles");
    map.scatter(
        &group([item(gazelle, 4, 6, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, hill_class, 1, food, 13],
        3 * player_count,
    );
    map.progress(75);
    map.log("Creating rabbits");
    map.scatter(
        &group([item(rabbit, 6, 8, 0, 2)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, hill_class, 1, food, 13],
        6 * player_count,
    );

    map.log("Creating rhinos");
    map.scatter(
        &group([item(rhino, 1, 1, 0, 2)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, hill_class, 1, food, 13],
        3 * player_count,
    );

    map.log("Creating elephants");
    map.scatter(
        &group([item(elephant, 2, 3, 0, 4), item(elephant_infant, 1, 1, 0, 4)]).marking(food),
        avoid![water_class, 0, forest, 0, player, 20, hill_class, 1, food, 13],
        3 * player_count,
    );

    map.log("Creating berry bushes");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, forest, 0, player, 20, hill_class, 1, food, 10],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );
    map.progress(80);

    map.create_straggler_trees(
        &[toona, baobab, bush, bush],
        avoid![forest, 1, water_class, 1, hill_class, 1, player, 13, metal, 4, rock, 4],
        forest,
        map.scale(60, 500),
    );
    map.progress(85);
    map.log("Creating small grass tufts");
    map.scatter(
        &group([item(grass_short, 1, 2, 0, 1).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![water_class, 2, player, 13, dirt, 0],
        map.scale(13, 200),
    );
    map.progress(90);
    map.log("Creating large grass tufts");
    map.scatter(
        &group([
            item(grass, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0),
            item(grass_short, 3, 6, 1.2, 2.5).turned(-PI / 8.0, PI / 8.0),
        ])
        .overlapping(),
        avoid![water_class, 3, player, 13, dirt, 1, forest, 0],
        map.scale(13, 200),
    );
    map.progress(95);
    map.log("Creating bushes");
    map.scatter(
        &group([item(bush_medium, 1, 2, 0, 2), item(bush_small, 2, 4, 0, 2)]).overlapping(),
        avoid![water_class, 1, player, 13, dirt, 1],
        map.scale(13, 200),
    );

    map.log("Creating flowering shrubs");
    map.scatter(
        &group([item(shrub, 1, 1, 0, 2)]).overlapping(),
        avoid![water_class, 1, player, 13, dirt, 1],
        map.scale(13, 200),
    );

    map.log("Creating decorative palms");
    map.scatter(
        &group([item(palm, 1, 3, 0, 2)]).overlapping(),
        avoid![water_class, 2, player, 12, dirt, 1],
        map.scale(13, 200),
    );

    map.log("Creating shrubs,flowers and other decorations");
    map.scatter(
        &group([item(flower, 0, 6, 0, 2), item(grass2, 2, 5, 0, 2)]).overlapping(),
        avoid![water_class, 1, hill_class, 1, player, 13, dirt, 1],
        map.scale(13, 200),
    );

    map.place_nomads(player, avoid![water_class, 4, forest, 1, metal, 4, rock, 4, hill_class, 4, food, 2]);
    map.set_sky("cirrus");
    map.set_water_color(0.553, 0.635, 0.345);
    map.set_water_tint(0.161, 0.514, 0.635);
    map.set_water_murkiness(0.8);
    map.set_water_waviness(1);
    map.set_water_type("clap");
    map.set_fog_thickness(0.25);
    map.set_fog_factor(0.6);
    map.set_effect("hdr");
    map.set_saturation(0.44);
    map.set_bloom(0.3);
}
