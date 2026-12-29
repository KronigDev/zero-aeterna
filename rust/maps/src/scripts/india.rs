//! India: Central India just before the monsoon season - a parched land awaits the life-bringing rain which is already two months late.
use super::common::*;

pub fn generate(map: &RandomMap) {
    let grass1 = "savanna_grass_a";
    let dirt1 = "savanna_dirt_a";
    let dirt4 = "savanna_dirt_b";
    let shore = "savanna_riparian_bank";
    let water = "savanna_riparian_wet";
    let tree = "gaia/tree/palm_tropic";
    let berry_bush = "gaia/fruit/berry_01";
    let rabbit = "gaia/fauna_rabbit";
    let tiger = "gaia/fauna_tiger";
    let crocodile = "gaia/fauna_crocodile_nile";
    let fish = "gaia/fish/generic";
    let elephant = "gaia/fauna_elephant_asian";
    let elephant_infant = "gaia/fauna_elephant_asian_infant";
    let boar = "gaia/fauna_boar";
    let stone_small = "gaia/rock/savanna_small";
    let metal_large = "gaia/ore/savanna_large";
    let bush = "actor|props/flora/bush_medit_sm_dry.xml";
    let rock = "actor|geology/stone_savanna_med.xml";
    let height_sea_ground = -3.0;
    let height_land = 1.0;
    let height_shore = 3.0;
    let height_offset_bump = 2.0;
    map.start(height_land, grass1);
    let player_count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let forest = map.new_class();
    let water_class = map.new_class();
    let rock_class = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());

    // No city patch
    // No decoratives
    map.place_bases(
        &players,
        &Base {
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(berry_bush)),
            mines: Some(Mines::new([metal_large.into(), BaseMine::Formation(stone_small, dirt1.into())])),
            trees: Some(Trees {
                distance: (13.0, 15.0),
                spread: (4.0, 6.0),
                ..Trees::new(tree, map.scale(3, 7))
            }),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);
    map.log("Creating bumps");
    map.create_areas(
        clump(map.scale(20, 50), 0.5, 0.08, f64::INFINITY),
        raise(height_offset_bump, 2),
        avoid![player, 13],
        map.scale(300, 800),
    );

    map.log("Creating the half dried-up lake");
    map.create_area(
        chain(2, map.scale(2, 16).floor(), map.scale(35, 200).floor(), f64::INFINITY)
            .starting_with(&[map.scale(15, 40).floor()])
            .at(center),
        (level(height_sea_ground, 4), mark(water_class)),
        avoid![player, 2],
    );

    map.log("Creating more shore jaggedness");
    map.create_areas(
        chain(2, map.scale(4, 6).floor(), 3, f64::INFINITY),
        (level(height_shore, 4), unmark(water_class)),
        border(water_class, 4, 7),
        (map.scale(12, 130) * 2.0, 150),
    );

    map.cover_heights(2.4, 3.4, Limits::Both, grass1);
    map.cover_heights(1, 2.4, Limits::Neither, shore);
    map.cover_heights(-8, 1, Limits::Highest, water);
    map.mark_heights(-6, 0, Limits::Lowest, water_class);
    map.progress(55);
    map.log("Creating stone mines");
    for _ in times(map.scale(12, 30)) {
        let position = vec2(map.random.whole(1, map.size() - 1.0), map.random.whole(1, map.size() - 1.0));
        if avoid![player, 30, rock_class, 25, water_class, 10].allows(map, position) {
            map.create_mine_formation(position, stone_small, dirt4);
            map.mark(rock_class, position);
        }
    }

    map.log("Creating metal mines");
    map.scatter(
        &group([item(metal_large, 1, 1, 0, 4)]).marking(metal),
        avoid![player, 20, metal, 10, rock_class, 8, water_class, 4],
        map.scale(2, 12),
    );
    map.progress(65);
    map.log("Creating small decorative rocks");
    map.scatter(
        &group([item(rock, 1, 3, 0, 3)]),
        avoid![player, 7, water_class, 1],
        map.scale(200, 1200),
    );
    map.progress(70);
    map.log("Creating boar");
    map.scatter(
        &group([item(boar, 1, 2, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );

    map.log("Creating tigers");
    map.scatter(
        &group([item(tiger, 2, 2, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );

    map.log("Creating crocodiles");
    map.scatter(
        &group([item(crocodile, 2, 4, 0, 4)]).marking(food),
        stay![water_class, 1],
        map.scale(4, 12),
    );
    map.log("Creating elephants");
    map.scatter(
        &group([item(elephant, 2, 4, 0, 4), item(elephant_infant, 1, 2, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );

    map.log("Creating rabbits");
    map.scatter(
        &group([item(rabbit, 5, 6, 0, 4)]).marking(food),
        avoid![water_class, 1, player, 20, food, 11],
        map.scale(4, 12),
    );

    map.create_food(
        [(vec![item(fish, 2, 3, 0, 2)], 40 * player_count)],
        avoid![food, 10] & stay![water_class, 2],
        food,
    );

    map.log("Creating berry bush");
    map.scatter(
        &group([item(berry_bush, 5, 7, 0, 4)]).marking(food),
        avoid![water_class, 3, player, 20, food, 12, rock_class, 4, metal, 4],
        map.random.whole(1, 4) * player_count as f64 + 2.0,
    );
    map.progress(85);
    map.log("Creating trees");
    map.scatter(
        &group([item(tree, 1, 7, 0, 3)]).marking(forest),
        avoid![forest, 1, player, 20, metal, 4, rock_class, 4, water_class, 1],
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
    map.set_ambient_color(0.57, 0.58, 0.55);
    map.set_fog_factor(0.25);
    map.set_fog_thickness(0.15);
    map.set_fog_color(0.847059, 0.737255, 0.482353);
    map.set_effect("hdr");
    map.set_contrast(0.57031);
    map.set_bloom(0.34);
}
