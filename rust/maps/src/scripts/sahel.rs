//! Sahel: A somewhat open map with an abundance of food and mineral resources, while wood is somewhat scarce.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let primary = "savanna_grass_a";
    let grass2 = "savanna_grass_b";
    let grass3 = "savanna_shrubs_a";
    let dirt1 = "savanna_dirt_rocks_a";
    let dirt2 = "savanna_dirt_rocks_b";
    let dirt3 = "savanna_dirt_rocks_c";
    let dirt4 = "savanna_dirt_b";
    let city_tiles = "savanna_tile_a";
    let shore = "savanna_riparian_bank";
    let water = "savanna_riparian_wet";
    let baobab = "gaia/tree/baobab";
    let berry_bush = "gaia/fruit/berry_05";
    let gazelle = "gaia/fauna_gazelle";
    let giraffe = "gaia/fauna_giraffe";
    let giraffe_infant = "gaia/fauna_giraffe_infant";
    let elephant = "gaia/fauna_elephant_african_bush";
    let elephant_infant = "gaia/fauna_elephant_african_infant";
    let lion = "gaia/fauna_lion";
    let lioness = "gaia/fauna_lioness";
    let zebra = "gaia/fauna_zebra";
    let stone_small = "gaia/rock/savanna_small";
    let metal_large = "gaia/ore/savanna_large";
    let bush = "actor|props/flora/bush_medit_sm_dry.xml";
    let rock = "actor|geology/stone_savanna_med.xml";
    let height_sea_ground = -5.0;
    let height_land = 1.0;
    map.start(height_land, primary);
    let player_count = map.player_count();
    let player = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let rock_class = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    // No decoratives
    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(city_tiles, city_tiles)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large.into(), BaseMine::Formation(stone_small, dirt4.into())])),
            trees: Some(Trees {
                spread: (2.0, 7.0),
                ..Trees::new(baobab, map.scale(2, 7))
            }),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);
    map.log("Creating big patches");
    let patches = [grass2, grass3];
    for &patch in &patches {
        map.create_areas(
            chain(
                map.scale(3, 6).floor(),
                map.scale(10, 20).floor(),
                map.scale(15, 60).floor(),
                f64::INFINITY,
            ),
            cover(patch),
            avoid![player, 10],
            map.scale(5, 20),
        );
    }

    map.log("Creating small patches");
    for size in [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)] {
        for patch in [dirt1, dirt2, dirt3] {
            map.create_areas(
                chain(1, map.scale(3, 5).floor(), size, f64::INFINITY),
                cover(patch),
                avoid![player, 12],
                map.scale(4, 15),
            );
        }
    }

    map.log("Creating water holes");
    map.create_areas(
        chain(1, map.scale(3, 5).floor(), map.scale(20, 60).floor(), f64::INFINITY),
        (
            layered(terrains![shore, water], &[1.0]),
            level(height_sea_ground, 7),
            mark(water_class),
        ),
        avoid![player, 24],
        map.scale(1, 3),
    );
    map.progress(55);
    map.log("Creating stone mines");
    for _ in times(map.scale(12, 30)) {
        let position = vec2(map.random.below(0, map.size()), map.random.below(0, map.size()));
        if avoid![player, 30, rock_class, 25, water_class, 10].allows(map, position) {
            map.create_mine_formation(position, stone_small, dirt4);
            map.mark(rock_class, position);
        }
    }

    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![player, 20, metal, 10, rock_class, 8, water_class, 4],
        map.scale(2, 8),
    );
    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock, 1, 3, 0, 3)]),
        avoid![player, 7, water_class, 1],
        map.scale(200, 1200),
    );
    map.progress(70);
    map.log("Creating gazelle");
    map.scatter(
        &group([item(gazelle, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );
    map.log("Creating zebra");
    map.scatter(
        &group([item(zebra, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );
    map.log("Creating giraffe");
    map.scatter(
        &group([item(giraffe, 2, 4, 0, 4), item(giraffe_infant, 0, 2, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );
    map.log("Creating elephants");
    map.scatter(
        &group([item(elephant, 2, 4, 0, 4), item(elephant_infant, 0, 2, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );
    map.log("Creating lions");
    map.scatter(
        &group([item(lion, 0, 1, 0, 4), item(lioness, 2, 3, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );
    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, player, 20, food, 12, rock_class, 7, metal, 6],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );

    map.progress(85);

    map.create_straggler_trees(
        &[baobab],
        avoid![forest, 1, player, 20, metal, 6, rock_class, 7, water_class, 1],
        forest,
        map.scale(70, 500),
    );

    map.log("Creating large grass tufts");
    map.scatter(
        &group([item(bush, 2, 4, 0, 1.8).turned(-PI / 8.0, PI / 8.0)]).overlapping(),
        avoid![water_class, 3, player, 2, forest, 0],
        map.scale(100, 1200),
    );
    map.place_nomads(player, avoid![water_class, 4, forest, 1, metal, 4, rock_class, 4, food, 2]);
    map.set_sun_color(0.87451, 0.847059, 0.647059);
    map.set_water_color(0.741176, 0.592157, 0.27451);
    map.set_water_tint(0.741176, 0.592157, 0.27451);
    map.set_water_waviness(2);
    map.set_water_type("clap");
    map.set_water_murkiness(0.835938);
    map.set_ambient_color(0.447059, 0.509804, 0.54902);
    map.set_fog_factor(0.25);
    map.set_fog_thickness(0.15);
    map.set_fog_color(0.847059, 0.737255, 0.482353);
    map.set_effect("hdr");
    map.set_contrast(0.57031);
    map.set_bloom(0.34);
}
